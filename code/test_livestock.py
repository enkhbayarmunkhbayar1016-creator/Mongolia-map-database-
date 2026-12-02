import unittest

from code.app import AREA_CLIMATE_CODES, api_summary, get_aimag_map, get_desert_data, get_environment, get_land_degradation, get_livestock, get_province_desertification, get_qgis_land_comparison, get_satellite_land, get_series


class LivestockTests(unittest.TestCase):
    def test_official_arkhangai_values_and_units(self):
        response = get_livestock(aimag="Arhangay", year=2015)
        values = {row["species"]: row["thousand_heads"] for row in response["records"]}
        self.assertEqual(response["unit"], "thousand heads")
        self.assertEqual(values["Адуу"], 324.15)
        self.assertEqual(values["Ямаа"], 1270.59)
        self.assertEqual(len(values), 5)

    def test_region_sum_and_year_filter(self):
        region = get_livestock(aimags="Arhangay,Hovd", start_year=2015, end_year=2015)["records"]
        arkhangai = get_livestock(aimag="Arhangay", year=2015)["records"]
        hovd = get_livestock(aimag="Hovd", year=2015)["records"]
        for result, first, second in zip(region, arkhangai, hovd):
            self.assertEqual(result["species"], first["species"])
            self.assertEqual(result["year"], 2015)
            self.assertAlmostEqual(result["thousand_heads"], first["thousand_heads"] + second["thousand_heads"])

    def test_unverified_desert_data_not_served(self):
        self.assertEqual(get_desert_data(), [])
        self.assertEqual(get_series(), {"labels": [], "values": []})
        features = get_aimag_map()["features"]
        self.assertEqual(len(features), 22)
        self.assertTrue(all(feature["area_sqkm"] is None for feature in features))

    def test_national_land_degradation_is_annual_and_sourced(self):
        response = get_land_degradation(year=2015)
        self.assertEqual(response["scope"], "national")
        self.assertEqual(response["unit"], "thousand hectares")
        self.assertEqual(response["records"], [{
            "year": 2015,
            "total_thousand_ha": 9575.4,
            "pasture_and_other_grassland_thousand_ha": 9099.9,
        }])
        self.assertEqual(get_land_degradation(year=2002)["records"], [])

    def test_2025_national_livestock_uses_official_total(self):
        response = get_livestock(year=2025)
        self.assertEqual(response["totals"], [{"year": 2025, "thousand_heads": 58104.21}])
        values = {row["species"]: row["thousand_heads"] for row in response["records"]}
        self.assertEqual(values["Хонь"], 23862.46)
        self.assertEqual(values["Ямаа"], 23170.31)

    def test_2020_province_assessment_and_missing_data(self):
        result = get_province_desertification("Arhangay", year=2020)["assessment"]
        self.assertEqual(result["affected_percent"], 82.6)
        self.assertEqual(result["estimated_area_sqkm"], 45700)
        self.assertIsNone(get_province_desertification("Arhangay", year=2021)["assessment"])
        self.assertIsNone(get_province_desertification("Hovd", year=2020)["assessment"])
        self.assertIsNone(get_province_desertification("Arhangay", start_year=2021)["assessment"])

    def test_satellite_covers_aimags_and_only_available_periods(self):
        rows = get_satellite_land()["records"]
        self.assertEqual(len(rows), 66)
        self.assertEqual({row["year"] for row in rows}, {2015, 2019, 2023})
        self.assertEqual(len({row["aimag_name"] for row in rows}), 22)
        for row in rows:
            self.assertGreater(row["valid_area_sqkm"], 0)
            self.assertGreaterEqual(row["degraded_area_sqkm"], 0)
            self.assertLessEqual(row["degraded_area_sqkm"], row["valid_area_sqkm"])
            rounding_error = 0.005 + 100 * 0.01 / (row["valid_area_sqkm"] - 0.005)
            self.assertAlmostEqual(row["degraded_percent"], 100 * row["degraded_area_sqkm"] / row["valid_area_sqkm"], delta=rounding_error)

    def test_satellite_status_includes_baseline_degradation(self):
        rows = get_satellite_land(aimag="Dornogovi")["records"]
        self.assertEqual([(row["year"], row["degraded_area_sqkm"]) for row in rows], [
            (2015, 16256.83), (2019, 14274.8), (2023, 25681.64),
        ])

    def test_home_summary_uses_latest_satellite_area(self):
        summary = api_summary()
        rows = get_satellite_land(year=2023)["records"]
        self.assertEqual(summary["latest_land_period"], "2000–2015 суурьтай, 2023")
        self.assertEqual(summary["land_period_count"], 3)
        self.assertAlmostEqual(summary["latest_land_area_sqkm"], sum(row["degraded_area_sqkm"] for row in rows))

    def test_satellite_filters_compare_distinct_aimags_and_missing_year(self):
        arkhangai = get_satellite_land(aimag="Arhangay", start_year=2019, end_year=2023)["records"]
        hovd = get_satellite_land(aimag="Hovd", start_year=2019, end_year=2023)["records"]
        combined = get_satellite_land(aimags="Arhangay,Hovd", start_year=2019, end_year=2023)["records"]
        self.assertEqual([row["year"] for row in arkhangai], [2019, 2023])
        self.assertNotEqual(arkhangai[0]["degraded_area_sqkm"], hovd[0]["degraded_area_sqkm"])
        self.assertEqual(len(combined), 4)
        self.assertEqual(get_satellite_land(aimag="Hovd", year=2020)["records"], [])
        self.assertEqual(get_satellite_land(aimag="not-a-region")["records"], [])

    def test_qgis_comparison_uses_project_baseline_for_each_aimag(self):
        response = get_qgis_land_comparison(aimags="Bayanhongor,Hovd")
        self.assertEqual(response["unit"], "km²")
        values = {row["aimag_name"]: row["degraded_area_sqkm"] for row in response["records"]}
        self.assertEqual(values, {"Bayanhongor": 2351.26, "Hovd": 3226.22})
        self.assertEqual(len(get_qgis_land_comparison()["records"]), 22)
        self.assertEqual(get_qgis_land_comparison(aimags="not-a-region")["records"], [])

    def test_environment_uses_station_and_official_national_categories(self):
        result = get_environment(aimag="Hovd", year=2020)
        self.assertEqual(result["temperature"], {"station": "Ховд", "records": [{"year": 2020, "value": None}]})
        self.assertEqual(result["precipitation"]["records"], [{"year": 2020, "value": None}])
        self.assertEqual(result["fires"]["records"], [{"year": 2020, "value": 2}])
        self.assertEqual(result["water"]["records"], [{"year": 2020, "agriculture": 352.9, "mining": 92.8, "total": 2809.9}])
        mining = result["mining"]["records"][0]
        self.assertEqual(mining["mining"], 27.1)
        self.assertEqual(mining["roads"], 0.9)
        self.assertEqual(mining["excavated"], 36.1)
        self.assertEqual(mining["mining_area_sqkm"], 271.0)
        self.assertAlmostEqual(mining["mining_share_percent"], 100 * 27.1 / 36.1)
        missing = get_environment(year=2025)["mining"]["records"][0]
        self.assertIsNone(missing["mining_area_sqkm"])
        self.assertIsNone(missing["mining_share_percent"])
        self.assertEqual(get_environment(aimag="Hovd", year=2025)["precipitation"]["records"], [{"year": 2025, "value": 77.3}])
        self.assertEqual(get_environment(aimag="Hovd", year=2026)["precipitation"]["records"], [{"year": 2026, "value": None}])
        self.assertEqual(get_environment(aimag="Govi-Altay", year=2019)["temperature"]["records"], [{"year": 2019, "value": 0}])

    def test_environment_missing_and_region_scope(self):
        self.assertEqual(get_environment(aimag="Ömnögovi", year=2020)["fires"]["records"], [])
        self.assertEqual(get_environment(aimag="Hovd", year=2018)["water"]["records"], [])
        national = get_environment(year=2020)
        self.assertIsNone(national["temperature"]["station"])
        self.assertEqual(national["temperature"]["records"], [])
        self.assertEqual(national["water"], get_environment(aimag="Hovd", year=2020)["water"])
        group = get_environment(aimags="Hovd,Ömnögovi", year=2020)
        self.assertEqual(group["fires"]["records"], [])
        self.assertEqual(group["temperature"]["records"], [])

    def test_national_precipitation_is_filtered_without_replacing_station_data(self):
        national = get_environment(start_year=2023, end_year=2024)["precipitation"]
        self.assertEqual(national["scope"], "national")
        self.assertEqual(national["records"], [
            {"year": 2023, "value": 252.01},
            {"year": 2024, "value": 275.82},
        ])
        self.assertEqual(get_environment(year=2025)["precipitation"]["records"], [])
        station = get_environment(aimag="Hovd", year=2020)["precipitation"]
        self.assertEqual(station["scope"], "station")
        self.assertEqual(station["records"], [{"year": 2020, "value": None}])
        group = get_environment(aimags="Hovd,Ömnögovi", year=2020)["precipitation"]
        self.assertEqual(group["scope"], "unavailable")
        self.assertEqual(group["records"], [])

    def test_area_climate_covers_national_and_selected_provinces(self):
        national = get_environment(year=2020)["area_climate"]
        self.assertEqual(national["scope"], "national")
        self.assertEqual(national["temperature"], [{"year": 2020, "value": 1.61}])
        self.assertEqual(national["precipitation"], [{"year": 2020, "value": 265.15}])
        for aimag, temperature, precipitation in [
            ("Arhangay", -1.33, 379.52),
            ("Hovd", 0.71, 182.16),
            ("Ömnögovi", 6.77, 74.06),
        ]:
            area = get_environment(aimag=aimag, year=2020)["area_climate"]
            self.assertEqual(area["scope"], "province")
            self.assertEqual(area["temperature"], [{"year": 2020, "value": temperature}])
            self.assertEqual(area["precipitation"], [{"year": 2020, "value": precipitation}])
        missing = get_environment(aimag="Hovd", year=2025)["area_climate"]
        self.assertEqual(missing["temperature"], [])
        self.assertEqual(missing["precipitation"], [])
        group = get_environment(aimags="Hovd,Ömnögovi", year=2020)["area_climate"]
        self.assertEqual(group["scope"], "unavailable")
        self.assertEqual(group["temperature"], [])
        self.assertEqual(group["precipitation"], [])

    def test_provincial_mining_work_rows_and_missing_years(self):
        for aimag in AREA_CLIMATE_CODES:
            response = get_environment(aimag=aimag)["mining_work"]
            self.assertEqual(response["scope"], "province")
            self.assertTrue(response["records"], aimag)
        self.assertEqual(get_environment(aimag="Hovd", year=2020)["mining_work"]["records"], [
            {"year": 2020, "value": 270.7},
        ])
        self.assertEqual(get_environment(aimag="Ulaanbaatar", year=2021)["mining_work"]["records"], [
            {"year": 2021, "value": 0.0},
        ])
        self.assertEqual(get_environment(aimag="Bayan-Ölgiy", year=2020)["mining_work"]["records"], [])
        self.assertEqual(get_environment(aimag="Hövsgöl", year=2021)["mining_work"]["records"], [])
        self.assertEqual(get_environment(aimag="Hovd", start_year=2021)["mining_work"]["records"], [
            {"year": 2021, "value": 93.1},
        ])
        self.assertEqual(get_environment(aimag="Hovd", year=2023)["mining_work"]["records"], [])
        self.assertEqual(get_environment()["mining_work"]["scope"], "unavailable")
        self.assertEqual(get_environment(aimags="Hovd,Ömnögovi")["mining_work"]["records"], [])
        self.assertEqual(get_environment(aimag="unknown")["mining_work"]["scope"], "unavailable")


if __name__ == "__main__":
    unittest.main()
