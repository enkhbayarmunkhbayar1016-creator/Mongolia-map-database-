from pathlib import Path
from itertools import product
import json
import math

import geopandas as gpd
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATABASE_DIR = PROJECT_DIR / "database"
GPKG_PATH = DATABASE_DIR / "mongolia_desert_db.gpkg"
LIVESTOCK_PATH = DATABASE_DIR / "nso_livestock_2002_2025.json"
LAND_PATH = DATABASE_DIR / "nso_land_degradation_2003_2022.json"
DESERT_PATH = DATABASE_DIR / "desertification_2020.json"
SATELLITE_LAND_PATH = DATABASE_DIR / "trends_earth_land_degradation.json"
QGIS_LAND_PATH = DATABASE_DIR / "qgis_land_comparison.json"
NATIONAL_PRECIPITATION_PATH = DATABASE_DIR / "cckp_national_precipitation.json"
AREA_CLIMATE_PATH = DATABASE_DIR / "cckp_mongolia_climate.json"
MINING_WORK_PATH = DATABASE_DIR / "mrpam_mining_work_area.json"
STATIC_DIR = PROJECT_DIR / "static"

app = FastAPI(title="Монголын Цөлжилтийн Атлас")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

df = pd.DataFrame(columns=["aimag_name", "year", "month", "desert_area_sqkm"])

REGION_NAMES = {
    "165": "Arhangay", "164": "Bayanhongor", "162": "Övörhangay",
    "283": "Bayan-Ölgiy", "282": "Govi-Altay", "281": "Dzavhan",
    "285": "Uvs", "284": "Hovd", "363": "Bulgan", "361": "Orhon",
    "367": "Hövsgöl", "445": "Darhan-Uul", "443": "Selenge",
    "441": "Töv", "521": "Dornod", "522": "Sühbaatar", "523": "Hentiy",
    "642": "Govĭ-Sümber", "644": "Dornogovi", "648": "Dundgovi",
    "646": "Ömnögovi", "711": "Ulaanbaatar", "0": "Улсын дүн",
}
SPECIES_NAMES = {"0": "Нийт", "1": "Адуу", "2": "Үхэр", "3": "Тэмээ", "4": "Хонь", "5": "Ямаа"}
ENVIRONMENT_REGIONS = {
    "183": "Bayan-Ölgiy", "182": "Govi-Altay", "181": "Dzavhan", "185": "Uvs",
    "184": "Hovd", "265": "Arhangay", "264": "Bayanhongor", "263": "Bulgan",
    "262": "Övörhangay", "267": "Hövsgöl", "261": "Orhon", "344": "Dornogovi",
    "348": "Dundgovi", "343": "Selenge", "341": "Töv", "345": "Darhan-Uul",
    "342": "Govĭ-Sümber", "421": "Dornod", "422": "Sühbaatar", "423": "Hentiy",
    "511": "Ulaanbaatar", "0": "Улсын дүн",
}
TEMPERATURE_STATIONS = {
    "Arhangay": ("14", "Цэцэрлэг"), "Bayan-Ölgiy": ("2", "Өлгий"),
    "Bayanhongor": ("9", "Баянхонгор"), "Bulgan": ("10", "Булган"),
    "Darhan-Uul": ("19", "Дархан"), "Dornod": ("31", "Чойбалсан"),
    "Dornogovi": ("24", "Сайншанд"), "Dundgovi": ("20", "Мандалговь"),
    "Dzavhan": ("4", "Улиастай"), "Govi-Altay": ("1", "Алтай"),
    "Govĭ-Sümber": ("27", "Чойр"), "Hentiy": ("30", "Өндөрхаан"),
    "Hovd": ("6", "Ховд"), "Hövsgöl": ("11", "Мөрөн"), "Orhon": ("15", "Эрдэнэт"),
    "Selenge": ("25", "Сүхбаатар"), "Sühbaatar": ("29", "Баруун-Урт"),
    "Töv": ("22", "Зуунмод"), "Ulaanbaatar": ("32", "Улаанбаатар"),
    "Uvs": ("3", "Улаангом"), "Ömnögovi": ("18", "Даланзадгад"),
    "Övörhangay": ("8", "Арвайхээр"),
}
PRECIPITATION_STATIONS = {
    "Өлгий": "0", "Алтай": "1", "Улиастай": "2", "Улаангом": "4", "Ховд": "5",
    "Цэцэрлэг": "6", "Баянхонгор": "7", "Булган": "8", "Эрдэнэт": "9",
    "Арвайхээр": "10", "Мөрөн": "12", "Чойр": "14", "Дархан": "15",
    "Сайншанд": "16", "Мандалговь": "18", "Даланзадгад": "19",
    "Сүхбаатар": "21", "Зуунмод": "24", "Чойбалсан": "25",
    "Баруун-Урт": "26", "Өндөрхаан": "27", "Улаанбаатар": "29",
}
AREA_CLIMATE_CODES = {
    "Arhangay": "MNG.1672075", "Bayan-Ölgiy": "MNG.1672076",
    "Bayanhongor": "MNG.1672077", "Bulgan": "MNG.1672078",
    "Darhan-Uul": "MNG.1672079", "Dornod": "MNG.1672081",
    "Dornogovi": "MNG.1672082", "Dundgovi": "MNG.1672083",
    "Govĭ-Sümber": "MNG.1672084", "Govi-Altay": "MNG.1672085",
    "Hentiy": "MNG.1672086", "Hovd": "MNG.1672087",
    "Hövsgöl": "MNG.1672088", "Ömnögovi": "MNG.1672089",
    "Orhon": "MNG.1672090", "Övörhangay": "MNG.1672091",
    "Selenge": "MNG.1672092", "Sühbaatar": "MNG.1672093",
    "Töv": "MNG.1672094", "Ulaanbaatar": "MNG.1672095",
    "Uvs": "MNG.1672096", "Dzavhan": "MNG.1672097",
}


def _load_nso_environment(filename, dimensions, unit):
    with (DATABASE_DIR / filename).open(encoding="utf-8") as file:
        dataset = json.load(file)
    if dataset["id"] != dimensions or dataset["dimension"]["ContentsCode"]["category"]["unit"]["EliminatedValue"]["base"] != unit:
        raise ValueError(f"Unexpected NSO dimensions or unit in {filename}")
    codes = [
        sorted(dataset["dimension"][key]["category"]["index"],
               key=dataset["dimension"][key]["category"]["index"].get)
        for key in dimensions
    ]
    if dataset["size"] != [len(items) for items in codes] or len(dataset["value"]) != pd.Series(dataset["size"]).prod():
        raise ValueError(f"Invalid NSO data dimensions in {filename}")
    time_key = dimensions[-1]
    time_labels = dataset["dimension"][time_key]["category"]["label"]
    return [
        {**dict(zip(dimensions, combinations)), "year": int(time_labels[combinations[-1]][:4]), "value": value}
        for combinations, value in zip(product(*codes), dataset["value"])
    ]


temperature_rows = _load_nso_environment("nso_air_temperature.json", ["Үзүүлэлт", "Станцын байршил", "Он"], "Degree celsius")
precipitation_rows = _load_nso_environment("nso_precipitation.json", ["Станцын байршил", "Сар"], "mm")
with NATIONAL_PRECIPITATION_PATH.open(encoding="utf-8") as file:
    national_precipitation = json.load(file)
if national_precipitation["metadata"]["status"] != "success" or not national_precipitation["data"]["MNG"]:
    raise ValueError("Invalid national precipitation dataset")
national_precipitation_rows = [
    {"year": int(date[:4]), "value": value}
    for date, value in national_precipitation["data"]["MNG"].items()
]
with AREA_CLIMATE_PATH.open(encoding="utf-8") as file:
    area_climate = json.load(file)
if area_climate["metadata"]["status"] != "success":
    raise ValueError("Invalid area climate dataset")
for variable in ("tas", "pr"):
    if set(area_climate["data"][variable]) != {"MNG", *AREA_CLIMATE_CODES.values()}:
        raise ValueError(f"Unexpected {variable} area climate regions")
    for series in area_climate["data"][variable].values():
        if set(series) != {f"{year}-07" for year in range(1901, 2025)} or any(
            not isinstance(value, (int, float)) or not math.isfinite(value)
            or (variable == "pr" and value < 0)
            for value in series.values()
        ):
            raise ValueError(f"Invalid {variable} area climate series")
fire_rows = _load_nso_environment("nso_forest_fires.json", ["Бүс", "Он"], "Number")
water_rows = _load_nso_environment("nso_water_use.json", ["Урсгал", "Үзүүлэлт", "Эдийн засгийн салбар", "Он"], "million cubic meter")
affected_land_rows = _load_nso_environment("nso_affected_land_categories.json", ["Үндсэн ангилал", "Он"], "Thousand hectares")
with MINING_WORK_PATH.open(encoding="utf-8") as file:
    mining_work = json.load(file)
if mining_work["unit"] != "hectares" or set(mining_work["records"]) != set(AREA_CLIMATE_CODES):
    raise ValueError("Invalid provincial mining work dataset")
for series in mining_work["records"].values():
    if not series or not set(series) <= {"2020", "2021"} or any(
        not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0
        for value in series.values()
    ):
        raise ValueError("Invalid provincial mining work series")


def _load_livestock():
    with LIVESTOCK_PATH.open(encoding="utf-8") as file:
        dataset = json.load(file)
    if dataset["id"] != ["Малын төрөл", "Бүс", "Он"]:
        raise ValueError("Unexpected NSO livestock dimensions")
    dimensions = dataset["dimension"]
    codes = [
        sorted(dimensions[key]["category"]["index"], key=dimensions[key]["category"]["index"].get)
        for key in dataset["id"]
    ]
    if set(codes[0]) != set(SPECIES_NAMES) or set(codes[1]) != set(REGION_NAMES):
        raise ValueError("Unexpected NSO livestock categories")
    if dataset["size"] != [len(values) for values in codes] or len(dataset["value"]) != len(codes[0]) * len(codes[1]) * len(codes[2]):
        raise ValueError("Invalid NSO livestock data dimensions")
    if dimensions["ContentsCode"]["category"]["unit"]["EliminatedValue"]["base"] != "Thousand heads":
        raise ValueError("Unexpected NSO livestock unit")
    if any(value is None for value in dataset["value"]):
        raise ValueError("NSO livestock data contains missing values")
    rows = []
    for species_index, species in enumerate(codes[0]):
        for region_index, region in enumerate(codes[1]):
            for year_index, year in enumerate(codes[2]):
                value = dataset["value"][(species_index * len(codes[1]) + region_index) * len(codes[2]) + year_index]
                rows.append({
                    "aimag_name": REGION_NAMES[region],
                    "species": SPECIES_NAMES[species],
                    "year": int(dimensions["Он"]["category"]["label"][year]),
                    "thousand_heads": value,
                })
    return pd.DataFrame(rows)


livestock = _load_livestock()
with DESERT_PATH.open(encoding="utf-8") as file:
    desertification = json.load(file)

def _load_land_degradation():
    with LAND_PATH.open(encoding="utf-8") as file:
        dataset = json.load(file)
    if dataset["id"] != ["Үндсэн ангилал", "Он"]:
        raise ValueError("Unexpected NSO land degradation dimensions")
    dimensions = dataset["dimension"]
    categories = dimensions["Үндсэн ангилал"]["category"]
    years = dimensions["Он"]["category"]
    category_codes = sorted(categories["index"], key=categories["index"].get)
    year_codes = sorted(years["index"], key=years["index"].get)
    if category_codes != ["0", "2"] or dataset["size"] != [2, len(year_codes)] or len(dataset["value"]) != 2 * len(year_codes):
        raise ValueError("Invalid NSO land degradation data dimensions")
    if dimensions["ContentsCode"]["category"]["unit"]["EliminatedValue"]["base"] != "Мянган га":
        raise ValueError("Unexpected NSO land degradation unit")
    if any(value is None for value in dataset["value"]):
        raise ValueError("NSO land degradation data contains missing values")
    return [
        {
            "year": int(years["label"][year]),
            "total_thousand_ha": dataset["value"][index],
            "pasture_and_other_grassland_thousand_ha": dataset["value"][len(year_codes) + index],
        }
        for index, year in enumerate(year_codes)
    ]


land_degradation = _load_land_degradation()
with SATELLITE_LAND_PATH.open(encoding="utf-8") as file:
    satellite_land = json.load(file)
with QGIS_LAND_PATH.open(encoding="utf-8") as file:
    qgis_land = json.load(file)


def _get_gpkg_layers():
    if not GPKG_PATH.exists():
        return []
    try:
        layers = gpd.list_layers(GPKG_PATH)
        if isinstance(layers, pd.DataFrame):
            return layers["name"].dropna().astype(str).tolist()
        return [str(layer) for layer in layers]
    except Exception:
        return []


@app.get("/api/summary")
def api_summary():
    latest_land_year = max(row["year"] for row in satellite_land["records"])
    latest_land = [row for row in satellite_land["records"] if row["year"] == latest_land_year]
    return {
        "aimag_count": int(livestock["aimag_name"].nunique() - 1),
        "record_count": int(len(livestock)),
        "year_start": int(livestock["year"].min()),
        "year_end": int(livestock["year"].max()),
        "latest_livestock_thousand": float(livestock.loc[
            (livestock["aimag_name"] == "Улсын дүн")
            & (livestock["species"] == "Нийт")
            & (livestock["year"] == livestock["year"].max()), "thousand_heads"
        ].iloc[0]),
        "total_area": None,
        "latest_land_area_sqkm": sum(row["degraded_area_sqkm"] for row in latest_land),
        "latest_land_period": latest_land[0]["period"],
        "land_period_count": len({row["year"] for row in satellite_land["records"]}),
    }


@app.get("/healthz")
def health_check():
    if livestock.empty or not land_degradation or not satellite_land["records"] or not qgis_land["records"] or not LIVESTOCK_PATH.is_file() or not LAND_PATH.is_file() or not SATELLITE_LAND_PATH.is_file() or not QGIS_LAND_PATH.is_file() or not GPKG_PATH.is_file():
        raise HTTPException(status_code=503, detail="Required atlas data is unavailable")
    return {"status": "ok"}


@app.get("/api/aimags")
def get_aimags():
    return {"aimags": sorted(name for name in livestock["aimag_name"].unique() if name != "Улсын дүн")}


@app.get("/api/years")
def get_years():
    return {"years": sorted(livestock["year"].unique().tolist())}


def _filter_aimags(data: pd.DataFrame, aimag: str | None, aimags: str | None) -> pd.DataFrame:
    if aimags and aimags.strip():
        names = [name.strip().casefold() for name in aimags.split(",") if name.strip()]
        return data[data["aimag_name"].str.casefold().isin(names)]
    if aimag and aimag.strip().casefold() not in {"all", ""}:
        return data[data["aimag_name"].str.casefold() == aimag.strip().casefold()]
    return data


@app.get("/api/livestock")
def get_livestock(aimag: str | None = None, aimags: str | None = None, year: int | None = None, start_year: int | None = None, end_year: int | None = None):
    if (aimags and aimags.strip()) or (aimag and aimag.strip().casefold() not in {"all", ""}):
        data = _filter_aimags(livestock[livestock["aimag_name"] != "Улсын дүн"], aimag, aimags)
    else:
        data = livestock[livestock["aimag_name"] == "Улсын дүн"]
    if year is not None:
        data = data[data["year"] == year]
    if start_year is not None:
        data = data[data["year"] >= start_year]
    if end_year is not None:
        data = data[data["year"] <= end_year]
    grouped = data.groupby(["year", "species"], as_index=False)["thousand_heads"].sum(min_count=1)
    totals = grouped[grouped["species"] == "Нийт"][["year", "thousand_heads"]]
    grouped = grouped[grouped["species"] != "Нийт"]
    return {"records": grouped.to_dict(orient="records"), "totals": totals.to_dict(orient="records"), "unit": "thousand heads"}


@app.get("/api/province-desertification")
def get_province_desertification(aimag: str, year: int | None = None, start_year: int | None = None, end_year: int | None = None):
    assessment_year = desertification["year"]
    if ((year is not None and year != assessment_year)
            or (start_year is not None and start_year > assessment_year)
            or (end_year is not None and end_year < assessment_year)):
        return {"assessment": None}
    region = desertification["regions"].get(aimag)
    if region is None:
        return {"assessment": None}
    return {"assessment": {
        "year": assessment_year,
        **region,
        "estimated_area_sqkm": round(region["territory_thousand_sqkm"] * 1000 * region["affected_percent"] / 100, -2),
    }}


@app.get("/api/land-degradation")
def get_land_degradation(year: int | None = None, start_year: int | None = None, end_year: int | None = None):
    records = [
        row for row in land_degradation
        if (year is None or row["year"] == year)
        and (start_year is None or row["year"] >= start_year)
        and (end_year is None or row["year"] <= end_year)
    ]
    return {"records": sorted(records, key=lambda row: row["year"]), "unit": "thousand hectares", "scope": "national"}


@app.get("/api/satellite-land")
def get_satellite_land(aimag: str | None = None, aimags: str | None = None, year: int | None = None, start_year: int | None = None, end_year: int | None = None):
    names = {name.strip().casefold() for name in aimags.split(",") if name.strip()} if aimags else set()
    if not names and aimag and aimag.strip().casefold() != "all":
        names.add(aimag.strip().casefold())
    records = [
        row for row in satellite_land["records"]
        if (not names or row["aimag_name"].casefold() in names)
        and (year is None or row["year"] == year)
        and (start_year is None or row["year"] >= start_year)
        and (end_year is None or row["year"] <= end_year)
    ]
    return {"records": sorted(records, key=lambda row: (row["year"], row["aimag_name"])), "unit": "km²"}


@app.get("/api/qgis-land-comparison")
def get_qgis_land_comparison(aimags: str | None = None):
    names = {name.strip().casefold() for name in aimags.split(",") if name.strip()} if aimags else set()
    records = [row for row in qgis_land["records"] if not names or row["aimag_name"].casefold() in names]
    return {"records": records, "unit": "km²"}


@app.get("/api/environment")
def get_environment(aimag: str | None = None, aimags: str | None = None, year: int | None = None, start_year: int | None = None, end_year: int | None = None):
    def selected(row):
        return ((year is None or row["year"] == year)
                and (start_year is None or row["year"] >= start_year)
                and (end_year is None or row["year"] <= end_year))

    names = [name.strip() for name in aimags.split(",") if name.strip()] if aimags else []
    if not names and aimag and aimag.strip().casefold() != "all":
        names = [aimag.strip()]
    station = TEMPERATURE_STATIONS.get(names[0]) if len(names) == 1 else None
    climate = [
        {"year": row["year"], "value": None if row["Станцын байршил"] in {"6", "9", "10", "32"} and 2019 <= row["year"] <= 2022 and row["value"] == 0 else row["value"]}
        for row in temperature_rows
        if station and row["Станцын байршил"] == station[0] and selected(row)
    ]
    precipitation = {}
    if station:
        for row in precipitation_rows:
            if row["Станцын байршил"] == PRECIPITATION_STATIONS[station[1]] and selected(row):
                precipitation.setdefault(row["year"], []).append(row["value"])
    rain = [
        {"year": item_year, "value": round(sum(values), 1) if len(values) == 12 and all(value is not None for value in values) else None}
        for item_year, values in precipitation.items()
    ]
    if not names:
        rain = [row for row in national_precipitation_rows if selected(row)]

    area_code = "MNG" if not names else AREA_CLIMATE_CODES.get(names[0]) if len(names) == 1 else None
    def area_series(variable):
        if area_code is None:
            return []
        rows = ({"year": int(date[:4]), "value": value}
                for date, value in area_climate["data"][variable][area_code].items())
        return sorted((row for row in rows if selected(row)), key=lambda row: row["year"])

    available = {name: code for code, name in ENVIRONMENT_REGIONS.items()}
    fire_codes = [available[name] for name in names if name in available] if names else ["0"]
    fires = []
    if len(fire_codes) == (len(names) if names else 1):
        by_year = {}
        for row in fire_rows:
            if row["Бүс"] in fire_codes and selected(row):
                by_year.setdefault(row["year"], []).append(row["value"])
        fires = [
            {"year": item_year, "value": sum(values) if len(values) == len(fire_codes) and all(value is not None for value in values) else None}
            for item_year, values in by_year.items()
        ]

    def national_series(rows, category_key, category_codes, restrictions=None):
        output = {}
        for row in rows:
            if selected(row) and row[category_key] in category_codes and all(row[key] == value for key, value in (restrictions or {}).items()):
                output.setdefault(row["year"], {"year": row["year"]})[category_codes[row[category_key]]] = row["value"]
        return sorted(output.values(), key=lambda row: row["year"])

    mining_records = national_series(affected_land_rows, "Үндсэн ангилал", {"7": "excavated", "9": "mining", "12": "roads"})
    for row in mining_records:
        total, mining = row.get("excavated"), row.get("mining")
        row["mining_area_sqkm"] = mining * 10 if mining is not None else None
        row["mining_share_percent"] = (
            100 * mining / total
            if total is not None and mining is not None and total > 0 and 0 <= mining <= total
            else None
        )
    mining_work_records = [
        {"year": int(item_year), "value": value}
        for item_year, value in mining_work["records"].get(names[0], {}).items()
        if selected({"year": int(item_year)})
    ] if len(names) == 1 else []
    return {
        "temperature": {"station": station[1] if station else None, "records": sorted(climate, key=lambda row: row["year"])},
        "precipitation": {
            "station": station[1] if station else None,
            "scope": "national" if not names else "station" if station else "unavailable",
            "records": sorted(rain, key=lambda row: row["year"]),
        },
        "area_climate": {
            "scope": "national" if not names else "province" if area_code else "unavailable",
            "temperature": area_series("tas"),
            "precipitation": area_series("pr"),
        },
        "fires": {"records": sorted(fires, key=lambda row: row["year"])},
        "water": {"records": national_series(water_rows, "Эдийн засгийн салбар", {"10": "total", "0": "agriculture", "1": "mining"}, {"Урсгал": "0", "Үзүүлэлт": "0"})},
        "mining": {"records": mining_records},
        "mining_work": {
            "scope": "province" if len(names) == 1 and names[0] in mining_work["records"] else "unavailable",
            "records": sorted(mining_work_records, key=lambda row: row["year"]),
        },
    }


@app.get("/api/desert-data")
def get_desert_data(aimag: str | None = None, aimags: str | None = None, year: str | None = None, month: str | None = None, start_year: int | None = None, end_year: int | None = None):
    if df.empty:
        return []
    res = _filter_aimags(df, aimag, aimags)
    if year is not None and str(year).strip().lower() not in {"all", ""}:
        try:
            res = res[res["year"] == int(year)]
        except ValueError:
            pass
    if month is not None and str(month).strip().lower() not in {"all", ""}:
        try:
            res = res[res["month"] == int(month)]
        except ValueError:
            pass
    if start_year is not None:
        res = res[res["year"] >= start_year]
    if end_year is not None:
        res = res[res["year"] <= end_year]
    return res.to_dict(orient="records")


@app.get("/api/series")
def get_series(aimag: str | None = None, aimags: str | None = None, year: str | None = None, month: str | None = None, start_year: int | None = None, end_year: int | None = None):
    if df.empty:
        return {"labels": [], "values": []}
    res = _filter_aimags(df, aimag, aimags)
    if year is not None and str(year).strip().lower() not in {"all", ""}:
        try:
            res = res[res["year"] == int(year)]
        except ValueError:
            pass
    if month is not None and str(month).strip().lower() not in {"all", ""}:
        try:
            res = res[res["month"] == int(month)]
        except ValueError:
            pass
    if start_year is not None:
        res = res[res["year"] >= start_year]
    if end_year is not None:
        res = res[res["year"] <= end_year]

    if res.empty:
        return {"labels": [], "values": []}

    if year is not None and str(year).strip().lower() not in {"all", ""}:
        monthly = res.groupby("month", as_index=False)["desert_area_sqkm"].sum().sort_values("month")
        return {
            "labels": [int(value) for value in monthly["month"].tolist()],
            "values": [round(float(value), 2) for value in monthly["desert_area_sqkm"].tolist()],
        }

    yearly = res.groupby("year", as_index=False)["desert_area_sqkm"].sum().sort_values("year")
    return {
        "labels": [int(value) for value in yearly["year"].tolist()],
        "values": [round(float(value), 2) for value in yearly["desert_area_sqkm"].tolist()],
    }


@app.get("/api/geopackage")
def get_geopackage_summary():
    layers = [layer for layer in _get_gpkg_layers() if layer == "mongolia_aimags"]
    return {"layers": layers, "count": len(layers), "status": "ok" if layers else "missing"}


@app.get("/api/aimag-map")
def get_aimag_map(year: str | None = None, month: str | None = None, start_year: int | None = None, end_year: int | None = None):
    if not GPKG_PATH.exists():
        return {"features": [], "bounds": None}

    aimags = gpd.read_file(GPKG_PATH, layer="mongolia_aimags")
    aimags = aimags[["name", "geometry"]].copy()
    aimags["geometry"] = aimags.geometry.simplify(0.02, preserve_topology=True)
    min_x, min_y, max_x, max_y = aimags.total_bounds.tolist()

    filtered = df
    if year and year.strip().lower() not in {"all", ""}:
        filtered = filtered[filtered["year"] == int(year)]
    if month and month.strip().lower() not in {"all", ""}:
        filtered = filtered[filtered["month"] == int(month)]
    if start_year is not None:
        filtered = filtered[filtered["year"] >= start_year]
    if end_year is not None:
        filtered = filtered[filtered["year"] <= end_year]
    features = []
    for _, row in aimags.iterrows():
        geometry = row.geometry
        label = geometry.representative_point()
        features.append({
            "name": str(row["name"]),
            "geometry": geometry.__geo_interface__,
            "label": [float(label.x), float(label.y)],
            "area_sqkm": None,
        })

    return {
        "features": features,
        "bounds": [float(min_x), float(min_y), float(max_x), float(max_y)],
    }


HTML_PAGE = """
<!DOCTYPE html>
<html lang="mn" class="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Монголын Цөлжилтийн Атлас (2002–2025)</title>
  <link rel="icon" type="image/png" href="/static/favicon.png" />
  <script src="https://cdn.tailwindcss.com"></script>
  <script>
    tailwind.config = {
      darkMode: 'class',
      theme: {
        extend: {
          colors: {
            desert: {
              50: '#fdfbf7',
              100: '#f7f2e7',
              200: '#ebdcc4',
              300: '#dfc29c',
              400: '#ce9f6b',
              500: '#bf8346',
              600: '#a66839',
              700: '#874f31',
              800: '#6f412d',
              900: '#5c3729',
              950: '#1c1512',
              dark: '#14100e',
              panel: '#1e1815',
              card: '#261f1b',
              border: '#3b2f28'
            },
            accent: {
              amber: '#d97706',
              gold: '#f59e0b',
              sand: '#e5c158',
              danger: '#ef4444',
              teal: '#14b8a6'
            }
          },
          fontFamily: {
            sans: ['Inter', 'sans-serif']
          }
        }
      }
    }
  </script>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
  <style>
    :root {
      --bg: #14100e;
      --panel: #1e1815;
      --card: #261f1b;
      --border: #3b2f28;
      --amber: #f59e0b;
      --gold: #d97706;
      --text: #ebdcc4;
      --muted: #a68d7a;
    }

    html { scroll-behavior: smooth; }
    body {
      font-family: 'Inter', sans-serif;
      background: var(--bg);
      color: var(--text);
      overflow-x: hidden;
    }

    ::-webkit-scrollbar { width: 8px; height: 8px; }
    ::-webkit-scrollbar-track { background: #1c1512; }
    ::-webkit-scrollbar-thumb { background: #3b2f28; border-radius: 4px; }
    ::-webkit-scrollbar-thumb:hover { background: #bf8346; }

    .glass-panel {
      background: rgba(30, 24, 21, 0.76);
      backdrop-filter: blur(12px);
      border: 1px solid rgba(191, 131, 70, 0.15);
    }
    .glow-amber { box-shadow: 0 0 25px -5px rgba(217, 119, 6, 0.35); }
    .tab-content { display: none; }
    .tab-content.active { display: block; }
    .nav-btn.active {
      background: #DCE878;
      color: #141712;
      box-shadow: none;
      font-weight: 600;
    }
    .side-btn.active {
      background: rgba(38, 31, 27, 0.95);
      color: #f7d38d;
      box-shadow: inset 0 0 0 1px rgba(191, 131, 70, 0.2);
    }
      color: #141712;
      box-shadow: none;
      font-weight: 600;
    }
    .omnogovi-jump {
      border: 1px solid rgba(191, 131, 70, 0.25);
      background: rgba(38, 31, 27, 0.6);
    }
    [id^="omnogovi-"][id$="-title"] { scroll-margin-top: 7rem; }
    .map-aimag {
      transition: all 0.2s ease;
      cursor: pointer;
      opacity: 0.92;
    }
    .map-aimag:hover { fill: #f59e0b !important; }
    .map-aimag.active { fill: #ef4444 !important; }
    .map-tile {
      background: linear-gradient(135deg, rgba(164,110,69,0.90), rgba(113,72,53,0.95));
      border: 1px solid rgba(255,255,255,0.08);
      border-radius: 10px 14px 12px 10px;
      box-shadow: inset 0 0 0 1px rgba(255,255,255,0.04);
    }
    .aimag-map { width: 100%; height: auto; min-height: 260px; scroll-margin-top: 6rem; }
    .aimag-map-path { stroke: #1c1512; stroke-width: 1.5; vector-effect: non-scaling-stroke; cursor: pointer; transition: fill 0.15s ease, stroke 0.15s ease; }
    .aimag-map-path:hover, .aimag-map-path:focus { fill: #f59e0b !important; stroke: #fff; stroke-width: 2.5; outline: none; }
    .aimag-map-path.selected { stroke: #fff; stroke-width: 3; }
    .aimag-map-label { fill: #fff8eb; font-size: 11px; font-weight: 600; text-anchor: middle; paint-order: stroke; stroke: #1c1512; stroke-width: 2.5px; stroke-linejoin: round; pointer-events: none; }
  </style>
</head>
<body class="min-h-screen flex flex-col justify-between selection:bg-desert-600 selection:text-white">
  <header class="sticky top-0 z-50 glass-panel border-b border-desert-border/50 px-4 lg:px-8 py-3 transition-all duration-300">
    <div class="max-w-7xl mx-auto flex items-center justify-between">
      <div class="flex items-center space-x-3">
        <div class="w-10 h-10 rounded-xl bg-gradient-to-br from-desert-500 to-accent-amber flex items-center justify-center text-desert-950 font-bold text-xl shadow-lg glow-amber">Г</div>
        <div>
          <span class="text-[10px] uppercase tracking-[0.28rem] text-desert-400 font-semibold block">Монгол улс</span>
          <h1 class="text-sm md:text-base font-bold text-desert-100 tracking-tight leading-none">Монголын Улсын мэдээллийн сангийн төв</h1>
        </div>
      </div>

      <nav class="hidden md:flex items-center space-x-1 lg:space-x-2 bg-desert-950/60 p-1.5 rounded-xl border border-desert-border/40">
        <button data-tab="home" class="nav-btn active px-4 py-2 rounded-lg text-sm font-medium transition-all text-accent-gold"> <i class="fa-solid fa-house mr-2 text-xs"></i>Нүүр</button>
        <button data-tab="atlas" class="nav-btn px-4 py-2 rounded-lg text-sm font-medium transition-all text-desert-300 hover:text-desert-100 hover:bg-desert-card/50"> <i class="fa-solid fa-map-location-dot mr-2 text-xs"></i>Атлас</button>
        <button data-tab="compare" class="nav-btn px-4 py-2 rounded-lg text-sm font-medium transition-all text-desert-300 hover:text-desert-100 hover:bg-desert-card/50"> <i class="fa-solid fa-code-compare mr-2 text-xs"></i>Харьцуулах</button>
        <button data-tab="database" class="nav-btn px-4 py-2 rounded-lg text-sm font-medium transition-all text-desert-300 hover:text-desert-100 hover:bg-desert-card/50"> <i class="fa-solid fa-database mr-2 text-xs"></i>Мэдээллийн сан</button>
        <button data-tab="omnogovi" class="nav-btn px-4 py-2 rounded-lg text-sm font-medium transition-all text-desert-300 hover:text-desert-100 hover:bg-desert-card/50"> <i class="fa-solid fa-layer-group mr-2 text-xs"></i>Өмнөговь</button>
        <button data-tab="methodology" class="nav-btn px-4 py-2 rounded-lg text-sm font-medium transition-all text-desert-300 hover:text-desert-100 hover:bg-desert-card/50"> <i class="fa-solid fa-book-bookmark mr-2 text-xs"></i>Арга зүй</button>
      </nav>

      <div class="flex items-center space-x-3">
        <div class="hidden sm:flex items-center bg-desert-card px-3 py-1.5 rounded-lg border border-desert-border text-xs text-desert-300">
          <span class="w-2 h-2 rounded-full bg-emerald-500 mr-2"></span>
          МАЛЫН ТООЛЛОГО 2002–2025
        </div>
        <button id="mobile-menu-btn" class="md:hidden text-desert-200 hover:text-white p-2 text-lg">
          <i class="fa-solid fa-bars"></i>
        </button>
      </div>
    </div>

    <div id="mobile-menu" class="hidden md:hidden mt-3 pt-3 border-t border-desert-border flex flex-col space-y-2">
      <button data-tab="home" class="nav-btn active text-left px-4 py-2 rounded-lg text-sm text-desert-100 hover:bg-desert-card">Нүүр</button>
      <button data-tab="atlas" class="nav-btn text-left px-4 py-2 rounded-lg text-sm text-desert-100 hover:bg-desert-card">Атлас үзэх</button>
      <button data-tab="compare" class="nav-btn text-left px-4 py-2 rounded-lg text-sm text-desert-100 hover:bg-desert-card">Харьцуулах</button>
      <button data-tab="database" class="nav-btn text-left px-4 py-2 rounded-lg text-sm text-desert-100 hover:bg-desert-card">Мэдээллийн сан</button>
      <button data-tab="omnogovi" class="nav-btn text-left px-4 py-2 rounded-lg text-sm text-desert-100 hover:bg-desert-card">Өмнөговь</button>
      <button data-tab="methodology" class="nav-btn text-left px-4 py-2 rounded-lg text-sm text-desert-100 hover:bg-desert-card">Арга зүй</button>
    </div>
  </header>

  <div class="flex-grow w-full max-w-7xl mx-auto px-4 lg:px-8 py-6 lg:grid lg:grid-cols-[200px_minmax(0,1fr)] lg:gap-8">
    <aside class="hidden lg:block">
      <div class="sticky top-24 space-y-1 rounded-2xl border border-desert-border bg-desert-panel p-4">
        <p class="mb-3 text-[10px] font-semibold uppercase tracking-[0.2em] text-desert-400">Шүүлтүүр</p>
        <button data-tab="home" class="side-btn active w-full text-left px-3 py-2 rounded-lg text-sm text-desert-300 hover:text-desert-100 hover:bg-desert-card/50">Бүгд</button>
        <button data-tab="atlas" class="side-btn w-full text-left px-3 py-2 rounded-lg text-sm text-desert-300 hover:text-desert-100 hover:bg-desert-card/50">Атлас</button>
        <button data-tab="compare" class="side-btn w-full text-left px-3 py-2 rounded-lg text-sm text-desert-300 hover:text-desert-100 hover:bg-desert-card/50">Харьцуулах</button>
        <button data-tab="database" class="side-btn w-full text-left px-3 py-2 rounded-lg text-sm text-desert-300 hover:text-desert-100 hover:bg-desert-card/50">Мэдээллийн сан</button>
        <button data-tab="omnogovi" class="side-btn w-full text-left px-3 py-2 rounded-lg text-sm text-desert-300 hover:text-desert-100 hover:bg-desert-card/50">Өмнөговь</button>
        <button data-tab="methodology" class="side-btn w-full text-left px-3 py-2 rounded-lg text-sm text-desert-300 hover:text-desert-100 hover:bg-desert-card/50">Арга зүй</button>
      </div>
    </aside>

    <main class="min-w-0 w-full">
    <section id="home" class="tab-content active space-y-10">
      <div class="relative rounded-3xl overflow-hidden border border-accent-amber/20 bg-gradient-to-br from-desert-950 via-desert-panel to-desert-card p-8 md:p-14 shadow-[0_30px_80px_-30px_rgba(217,119,6,0.35)]">
        <div class="absolute inset-0 opacity-10 bg-[radial-gradient(#d97706_1px,transparent_1px)] [background-size:16px_16px]"></div>
        <div class="absolute -top-24 -right-20 h-72 w-72 rounded-full bg-accent-amber/15 blur-3xl"></div>
        <div class="relative z-10 max-w-2xl space-y-6">
          <span class="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-semibold tracking-wide bg-desert-500/20 text-accent-gold border border-desert-500/30">
            <i class="fa-solid fa-earth-asia"></i> Орон зайн ГИС Атлас
          </span>
          <h1 class="text-4xl md:text-6xl font-black text-desert-100 tracking-tight leading-[1.05]">
            Өөрчлөгдөж буй<br>
            <span class="text-transparent bg-clip-text bg-gradient-to-r from-accent-gold via-accent-amber to-desert-400">газар нутаг.</span>
          </h1>
          <div class="h-1 w-16 rounded-full bg-gradient-to-r from-accent-amber to-transparent"></div>
          <p class="text-desert-200/90 text-base md:text-lg leading-relaxed max-w-xl">
            Урт хугацааны чиг хандлага: газрын доройтлын үнэлгээ болон байгаль орчны мэдээллийг нэг дороос үзнэ үү.
          </p>
        </div>
        <div class="relative z-10 mt-10 grid grid-cols-1 sm:grid-cols-3 gap-4 text-center max-w-3xl">
          <div class="rounded-2xl border border-desert-border/60 bg-desert-950/70 backdrop-blur p-5 shadow-lg">
            <div id="home-aimags" class="text-3xl font-extrabold text-accent-gold">22</div>
            <div class="mt-1 text-xs text-desert-400">Аймаг, нийслэл</div>
          </div>
          <div class="rounded-2xl border border-desert-border/60 bg-desert-950/70 backdrop-blur p-5 shadow-lg">
            <div id="home-records" class="text-3xl font-extrabold text-accent-gold">—</div>
            <div id="home-land-label" class="mt-1 text-xs text-desert-400">Доройтсон талбай (км²)</div>
          </div>
          <div class="rounded-2xl border border-desert-border/60 bg-desert-950/70 backdrop-blur p-5 shadow-lg">
            <div id="home-years" class="text-3xl font-extrabold text-accent-gold">—</div>
            <div class="mt-1 text-xs text-desert-400">Үнэлгээний хугацаа</div>
          </div>
        </div>
      </div>

      <div>
        <div class="flex flex-wrap items-end justify-between gap-2 mb-6 pb-3 border-b border-desert-border/60">
          <div>
            <p class="text-[10px] font-bold uppercase tracking-[0.2em] text-accent-amber mb-1">Бүс нутаг</p>
            <h2 class="text-2xl font-extrabold text-desert-100 flex items-center"><i class="fa-solid fa-layer-group text-accent-gold mr-3 text-xl"></i> Бүсчилсэн шинжилгээ</h2>
          </div>
          <span class="text-xs text-desert-400">Бүс нутгийн ангилал</span>
        </div>
        <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div class="relative overflow-hidden bg-desert-panel rounded-2xl p-6 border border-desert-border hover:-translate-y-1 hover:border-accent-amber/50 hover:shadow-[0_20px_50px_-25px_rgba(217,119,6,0.5)] transition duration-300 group">
            <div class="absolute inset-x-0 top-0 h-0.5 bg-gradient-to-r from-accent-amber to-transparent opacity-70"></div>
            <div class="flex items-center justify-between mb-3">
              <span class="text-xs font-bold text-accent-amber uppercase tracking-wider">Өмнөд Бүс</span>
              <i class="fa-solid fa-sun text-desert-500 group-hover:scale-110 transition"></i>
            </div>
            <h3 class="text-lg font-bold text-desert-100 mb-2">Говь ба тал хээр</h3>
            <p class="text-xs text-desert-300 leading-relaxed mb-4">Өмнөговь, Дорноговь, Дундговь аймгийн газрын доройтлын үнэлгээг үзэх.</p>
            <button data-region-name="Өмнөд Бүс" data-aimags="Ömnögovi,Dornogovi,Dundgovi" class="region-btn text-xs font-semibold text-accent-gold hover:underline flex items-center">
              Бүсээр шүүх <i class="fa-solid fa-chevron-right ml-1 text-[10px]"></i>
            </button>
          </div>

          <div class="relative overflow-hidden bg-desert-panel rounded-2xl p-6 border border-desert-border hover:-translate-y-1 hover:border-accent-amber/50 hover:shadow-[0_20px_50px_-25px_rgba(217,119,6,0.5)] transition duration-300 group">
            <div class="absolute inset-x-0 top-0 h-0.5 bg-gradient-to-r from-accent-amber to-transparent opacity-70"></div>
            <div class="flex items-center justify-between mb-3">
              <span class="text-xs font-bold text-accent-amber uppercase tracking-wider">Баруун Бүс</span>
              <i class="fa-solid fa-mountain text-desert-500 group-hover:scale-110 transition"></i>
            </div>
            <h3 class="text-lg font-bold text-desert-100 mb-2">Алтай ба уулархаг нутаг</h3>
            <p class="text-xs text-desert-300 leading-relaxed mb-4">Ховд, Говь-Алтай, Баян-Өлгий аймгийн газрын доройтлын үнэлгээг үзэх.</p>
            <button data-region-name="Баруун Бүс" data-aimags="Hovd,Govi-Altay,Bayan-Ölgiy" class="region-btn text-xs font-semibold text-accent-gold hover:underline flex items-center">
              Бүсээр шүүх <i class="fa-solid fa-chevron-right ml-1 text-[10px]"></i>
            </button>
          </div>

          <div class="relative overflow-hidden bg-desert-panel rounded-2xl p-6 border border-desert-border hover:-translate-y-1 hover:border-accent-amber/50 hover:shadow-[0_20px_50px_-25px_rgba(217,119,6,0.5)] transition duration-300 group">
            <div class="absolute inset-x-0 top-0 h-0.5 bg-gradient-to-r from-accent-amber to-transparent opacity-70"></div>
            <div class="flex items-center justify-between mb-3">
              <span class="text-xs font-bold text-accent-amber uppercase tracking-wider">Зүүн Бүс</span>
              <i class="fa-solid fa-wind text-desert-500 group-hover:scale-110 transition"></i>
            </div>
            <h3 class="text-lg font-bold text-desert-100 mb-2">Тал хээрийн бүс нутаг</h3>
            <p class="text-xs text-desert-300 leading-relaxed mb-4">Дорнод, Сүхбаатар, Хэнтий аймгийн газрын доройтлын үнэлгээг үзэх.</p>
            <button data-region-name="Зүүн Бүс" data-aimags="Dornod,Sühbaatar,Hentiy" class="region-btn text-xs font-semibold text-accent-gold hover:underline flex items-center">
              Бүсээр шүүх <i class="fa-solid fa-chevron-right ml-1 text-[10px]"></i>
            </button>
          </div>
        </div>
      </div>
    </section>

    <section id="atlas" class="tab-content space-y-6">
      <div class="rounded-2xl border border-desert-border bg-desert-panel p-5">
        <div class="flex flex-wrap items-center justify-between gap-3 mb-3">
          <div>
            <h2 class="text-base font-bold text-desert-100"><i class="fa-solid fa-map text-accent-gold mr-2"></i> Монгол Улсын Аймгуудын Зураг</h2>
            <p class="text-xs text-desert-300 mt-1">Аймаг дээр дарж сонгоно; нэг аймаг сонгоход зураг томорно.</p>
          </div>
          <div class="flex items-center gap-3">
            <span id="atlas-map-selected" class="text-xs text-accent-gold">Бүх аймаг</span>
            <button type="button" data-map-reset class="text-xs text-desert-300 hover:text-white underline">Сонголт арилгах</button>
          </div>
        </div>
        <div class="rounded-xl border border-desert-border/60 bg-desert-dark/60 p-2 overflow-hidden">
          <svg id="atlas-aimag-map" class="aimag-map" viewBox="0 0 960 500" role="group" aria-label="Монгол Улсын аймгуудын сонголттой зураг"></svg>
        </div>
        <div class="flex flex-wrap items-center gap-3 mt-3">
          <label for="land-map-year" class="text-xs text-desert-300">Үнэлгээний үе</label>
          <select id="land-map-year" class="bg-desert-card border border-desert-border text-desert-100 text-xs rounded-xl px-3 py-2">
            <option value="2015">2000–2015 суурь</option>
            <option value="2019">2019, суурьтай харьцуулсан</option>
            <option value="2023">2023, суурьтай харьцуулсан</option>
          </select>
          <button type="button" id="land-map-play" aria-pressed="false" class="text-xs px-3 py-2 rounded-xl border border-desert-border text-desert-100">▶ Ээлжлэн үзүүлэх</button>
          <span class="text-xs text-desert-300"><span class="inline-block w-3 h-3 rounded-sm bg-[#d95f3b]"></span> Доройтсон гэж ангилсан</span>
          <span class="text-xs text-desert-300"><span class="inline-block w-3 h-3 rounded-sm bg-[#5f806c]"></span> Бусад хүчинтэй төлөв</span>
          <span class="text-xs text-desert-300">Бараан: мэдээлэлгүй / сонголтоос гадуур</span>
        </div>
        <p class="text-[11px] text-desert-400 mt-2">Хиймэл дагуулын газрын доройтлын үнэлгээ; цөлжилтийн албан ёсны зураг биш. Зөвхөн гурван үнэлгээг ээлжлүүлнэ, бодит цагийн болон жилийн хэмжилт биш. Өнгө буурах нь бодит сэргэлтийг батлахгүй. Зургийг жижигрүүлсэн тул талбай хэмжихэд ашиглахгүй. Зургийн үе нь доорх бусад шүүлтээс тусдаа.</p>
        <p id="land-map-status" class="text-xs text-desert-300 mt-1" aria-live="polite"></p>
      </div>

      <div class="rounded-2xl border border-desert-border bg-desert-panel p-5 space-y-3">
        <h2 class="text-lg font-semibold text-desert-100">Аймгийн газрын доройтлын үнэлгээ</h2>
        <p id="province-desertification" class="text-sm text-desert-200" aria-live="polite">Аймаг сонгоно уу.</p>
        <p class="text-xs text-desert-400">Хувь нь үнэлэгдсэн газрын талбайд эзлэх хувь; мэдээлэлгүй пикселийг тооцоогүй.</p>
      </div>

      <div class="bg-desert-panel p-4 rounded-2xl border border-desert-border flex flex-wrap items-center justify-between gap-4">
        <div class="flex flex-wrap items-center gap-3 w-full lg:w-auto">
          <div class="flex flex-col">
            <label class="text-[10px] text-desert-400 font-semibold mb-1 uppercase tracking-wider">Аймаг сонгох</label>
            <select id="filter-aimag" class="bg-desert-card border border-desert-border text-desert-100 text-xs rounded-xl px-3 py-2 outline-none focus:border-accent-gold transition min-w-[170px]">
              <option value="ALL">Бүх аймаг, нийслэл</option>
            </select>
          </div>
          <div class="flex flex-col">
            <label class="text-[10px] text-desert-400 font-semibold mb-1 uppercase tracking-wider">Он</label>
            <select id="filter-year" class="bg-desert-card border border-desert-border text-desert-100 text-xs rounded-xl px-3 py-2 outline-none focus:border-accent-gold transition min-w-[120px]">
              <option value="ALL">Бүх он</option>
            </select>
          </div>
          <div class="flex flex-col">
            <label class="text-[10px] text-desert-400 font-semibold mb-1 uppercase tracking-wider">Сар</label>
            <select id="filter-month" class="bg-desert-card border border-desert-border text-desert-100 text-xs rounded-xl px-3 py-2 outline-none focus:border-accent-gold transition min-w-[120px]">
              <option value="ALL">Бүх сар</option>
            </select>
          </div>
          <div class="flex flex-col">
            <label class="text-[10px] text-desert-400 font-semibold mb-1 uppercase tracking-wider">Эхлэх он</label>
            <select id="filter-start-year" class="bg-desert-card border border-desert-border text-desert-100 text-xs rounded-xl px-3 py-2 outline-none focus:border-accent-gold transition"></select>
          </div>
          <div class="flex flex-col">
            <label class="text-[10px] text-desert-400 font-semibold mb-1 uppercase tracking-wider">Дуусгах он</label>
            <select id="filter-end-year" class="bg-desert-card border border-desert-border text-desert-100 text-xs rounded-xl px-3 py-2 outline-none focus:border-accent-gold transition"></select>
          </div>
        </div>
        <p class="text-xs text-desert-300 mt-3">2002–2025 он нь мал тооллогын хугацаа. Газрын доройтлын хиймэл дагуулын үнэлгээ 2015 оны суурь болон түүнтэй харьцуулсан 2019, 2023 оны байдлаар бий.</p>
      </div>

      <div class="rounded-2xl border-2 border-accent-gold bg-desert-panel p-5 glow-amber">
        <label for="factor-category" class="block text-lg font-bold text-accent-gold mb-2">Газрын доройтолд нөлөөлж болох хүчин зүйл сонгох</label>
        <select id="factor-category" class="w-full sm:w-auto sm:min-w-[280px] bg-desert-card border border-accent-gold text-desert-100 text-base rounded-xl px-4 py-3 outline-none focus:ring-2 focus:ring-accent-gold">
          <option value="all">Бүх хүчин зүйлийг харах</option>
          <option value="livestock" selected>Мал, бэлчээр</option>
          <option value="climate">Уур амьсгал</option>
          <option value="fire">Ой, хээрийн түймэр</option>
          <option value="water">Усны таталт</option>
          <option value="mining">Уул уурхай, зам</option>
        </select>
        <p class="text-xs text-desert-300 mt-2">Нэг хүчин зүйлийг сонгох эсвэл бүгдийг зэрэг харна. Баталгаагүй нөлөөллийн хувь, талбайг тооцохгүй.</p>
        <p class="text-xs text-desert-300 mt-2">Хүчин зүйлсийн цөлжилтөд үзүүлсэн нөлөөг харьцуулах баталгаатай тоон мэдээлэл байхгүй тул ихээс бага руу эрэмбэлээгүй. Жагсаалтын дараалал нь нөлөөний эрэмбэ биш.</p>
        <details class="text-xs text-desert-300 mt-2">
          <summary class="cursor-pointer text-accent-gold">Жинлэсэн индексийн томьёо</summary>
          <p class="mt-2">I = Σ(wᵢ × xᵢ) ÷ Σwᵢ. Энд xᵢ нь ижил хэмжүүрт стандартчилсан үзүүлэлт, wᵢ нь баталгаатай аргачлалаар тогтоосон жин. Өөр хэмжээс, хамрах хүрээтэй одоогийн өгөгдөлд найдвартай жин ба стандартчилал байхгүй тул нийлмэл индекс тооцоогүй.</p>
        </details>
      </div>

      <div data-factor="livestock" class="rounded-2xl border border-desert-border bg-desert-panel p-5 space-y-3">
        <h2 class="text-lg font-semibold text-desert-100">Малын тоо ба бэлчээрийн дарамт</h2>
        <p class="text-xs text-desert-300">ҮСХ-ны жилийн эцсийн мал тооллого, мянган толгой. Аймаг, бүс, он эсвэл хугацааг дээрээс сонгоно. Сарын мэдээлэл биш.</p>
        <div class="h-[320px]"><canvas id="livestock-chart"></canvas></div>
        <p id="livestock-status" class="text-xs text-desert-300" aria-live="polite"></p>
        <div class="max-h-64 overflow-auto">
          <table class="w-full text-left text-xs text-desert-200">
            <thead><tr><th class="p-2">Он</th><th class="p-2">Нийт</th><th class="p-2">Адуу</th><th class="p-2">Үхэр</th><th class="p-2">Тэмээ</th><th class="p-2">Хонь</th><th class="p-2">Ямаа</th></tr></thead>
            <tbody id="livestock-table"></tbody>
          </table>
        </div>
        <p class="text-xs text-desert-400">Хүснэгт дэх тоо толгойгоор; график мянган толгойгоор.</p>
        <p class="text-xs text-desert-300">Бэлчээрийн хэт ашиглалт нь ургамалжилтыг бууруулж болзошгүй. 1988–2008 оны судалгаанд ямааны нягтралын өсөлт, түймэр ба ургамалжилтын бууралт хоорондын хамаарлыг тэмдэглэсэн; уур амьсгал мөн чухал хүчин зүйл байв. Малын тоо дангаараа цөлжилтийн хэмжээг эсвэл шалтгааныг тогтоохгүй.</p>
        <p class="text-xs text-desert-300">Малаас шалтгаалсан талбай, нөлөөллийн жин: тооцоогүй. Малын тоо нь тухайн талбайг тогтооход хангалтгүй.</p>
      </div>

      <div id="other-factors" class="hidden rounded-2xl border border-desert-border bg-desert-panel p-5 space-y-4">
        <h2 class="text-lg font-semibold text-desert-100">Газрын доройтолд нөлөөлж болох бусад хүчин зүйл</h2>
        <p class="text-xs text-desert-300">Доорх нь тус тусдаа жилийн статистик бөгөөд цөлжилтөд үзүүлсэн нөлөөний хэмжээг тогтоохгүй. Сарын сонголт нөлөөлөхгүй; байхгүй мэдээллийг тэг гэж үзэхгүй.</p>
        <p class="text-xs text-desert-300">Хүчин зүйл бүрийн цөлжилтөд эзлэх нөлөөллийн жинг одоогийн өгөгдлөөс тогтоох боломжгүй.</p>
        <div class="grid grid-cols-1 xl:grid-cols-2 gap-4">
          <article data-factor="climate" class="rounded-xl border border-desert-border bg-desert-card p-4">
            <h3 class="font-semibold text-desert-100">Уур амьсгал — температур ба хур тунадас</h3>
            <p class="text-xs text-desert-300 mt-2">Улс эсвэл сонгосон аймгийн жилийн дундаж температур (°C), жилийн хур тунадасны нутаг дэвсгэрийн дундаж (мм) нь 0.5° торон үнэлгээ (1901–2024). Аймаг сонгоход төвийн станцын хэмжилтийг тусад нь харуулна; энэ нь аймгийн дундаж биш. Станцын хур тунадасыг зөвхөн 12 сарын бүрэн мэдээлэлтэй үед нийлүүлсэн; баталгаажаагүй зарим температурын утгыг хоосон үлдээсэн. Эдгээр нь гангийн шууд хэмжилт биш.</p>
            <div class="h-[240px] mt-3"><canvas id="temperature-chart"></canvas></div>
            <p id="temperature-status" class="text-xs text-desert-300 mt-2" aria-live="polite"></p>
            <div class="h-[240px] mt-3"><canvas id="precipitation-chart"></canvas></div>
            <p id="precipitation-status" class="text-xs text-desert-300 mt-2" aria-live="polite"></p>
          </article>
          <article data-factor="fire" class="rounded-xl border border-desert-border bg-desert-card p-4">
            <h3 class="font-semibold text-desert-100">Ой, хээрийн түймэр</h3>
            <p class="text-xs text-desert-300 mt-2">Жилд бүртгэгдсэн түймрийн давхардсан тоо. Бүс сонгоход аймгуудын тоог нийлүүлнэ; энэ нь шатсан талбай эсвэл мод бэлтгэлийн хэмжээ биш.</p>
            <div class="h-[240px] mt-3"><canvas id="fire-chart"></canvas></div>
            <p id="fire-status" class="text-xs text-desert-300 mt-2" aria-live="polite"></p>
          </article>
          <article data-factor="water" class="rounded-xl border border-desert-border bg-desert-card p-4">
            <h3 class="font-semibold text-desert-100">Усны таталт — улсын дүн</h3>
            <p class="text-xs text-desert-300 mt-2">Байгалиас эдийн засагт татсан ус, сая м³; нийт дүнд усан цахилгаан станцын ус орно. Аймгийн задаргаа болон усны хомсдол, давсжилтын хэмжилт биш.</p>
            <p id="water-scope" class="text-xs text-desert-300 mt-2" aria-live="polite"></p>
            <div class="h-[240px] mt-3"><canvas id="water-chart"></canvas></div>
            <p id="water-status" class="text-xs text-desert-300 mt-2" aria-live="polite"></p>
          </article>
          <article data-factor="mining" class="rounded-xl border border-desert-border bg-desert-card p-4">
            <h3 class="font-semibold text-desert-100">Уулын ажилд хамрагдсан талбай — аймаг, нийслэл</h3>
            <p id="mining-work-scope" class="text-xs text-accent-gold mt-2" aria-live="polite"></p>
            <p class="text-xs text-desert-300 mt-2">2020, 2021 оны уулын ажлын тайланд бүртгэсэн талбай, га. Бүрэн хамралттай нийт талбай гэж үзэхгүй; 2020 онд олон аймаг хамарсан тусдаа мөрүүдийг аймагт хуваарилаагүй. Цөлжилт болон замын эвдрэлийн талбай биш.</p>
            <div class="h-[240px] mt-3"><canvas id="mining-work-chart"></canvas></div>
            <p id="mining-work-status" class="text-xs text-desert-300 mt-2" aria-live="polite"></p>
            <h3 class="font-semibold text-desert-100">Уул уурхай, замаас эвдэрсэн газар — улсын дүн</h3>
            <p class="text-xs text-desert-300 mt-2">Олборлолт болон зам, тээвэр, холбооны барилга, засвар, үйлчилгээний улмаас ухагдаж эвдэрсэн газрын бүртгэл, мянган га. Аймгийн задаргаа биш.</p>
            <div class="h-[240px] mt-3"><canvas id="mining-chart"></canvas></div>
            <p id="mining-status" class="text-xs text-desert-300 mt-2" aria-live="polite"></p>
            <p id="mining-index" class="text-xs text-desert-200 mt-2" aria-live="polite"></p>
            <p class="text-xs text-desert-400 mt-2">Эзлэх хувь = олборлолтоос ухагдаж эвдэрсэн талбай ÷ нийт ухагдаж эвдэрсэн талбай × 100. Талбайг мянган га × 10-аар км²-д хөрвүүлнэ.</p>
          </article>
        </div>
      </div>

      <div class="grid grid-cols-1 xl:grid-cols-[1.7fr_0.9fr] gap-6">
        <div class="rounded-2xl border border-desert-border bg-desert-panel p-5">
          <div class="flex items-center justify-between mb-4">
            <h2 class="text-lg font-semibold text-desert-100">Доройтсон газрын талбай — хиймэл дагуулын үнэлгээ</h2>
            <span id="atlas-selected" class="text-xs uppercase tracking-[0.14em] text-desert-400">Бүх аймаг</span>
          </div>
          <p class="text-xs text-desert-300 mb-3">2015 оны суурь үнэлгээ ба түүнтэй харьцуулсан 2019, 2023 оны газрын байдлын хиймэл дагуулын тооцоо, км². Бодит сэргэлтийг батлахгүй; цөлжилтийн албан ёсны талбай биш. Сарын сонголт нөлөөлөхгүй. Малын шалтгаант нөлөө гэж үзэхгүй.</p>
          <div class="h-[340px]">
            <canvas id="atlas-chart"></canvas>
          </div>
          <p id="atlas-status" class="text-xs text-desert-300 mt-2" aria-live="polite"></p>
          <button id="atlas-show-all-years" type="button" class="hidden mt-2 text-xs text-accent-gold underline">Бүх он (2002–2025)-ыг сонгох</button>
        </div>
        <div class="space-y-6">
          <div class="rounded-2xl border border-desert-border bg-desert-panel p-5">
            <h3 class="text-base font-semibold text-desert-100 mb-4">Үндсэн үзүүлэлт</h3>
            <div class="space-y-4 text-sm text-desert-300">
              <div class="flex justify-between border-b border-desert-border pb-2"><span>Хамгийн их</span><span id="peak-value" class="font-semibold text-accent-gold">—</span></div>
              <div class="flex justify-between border-b border-desert-border pb-2"><span>Талбай</span><span id="peak-area" class="font-semibold text-accent-gold">—</span></div>
              <div class="flex justify-between border-b border-desert-border pb-2"><span>Сүүлчийн жил</span><span id="latest-year" class="font-semibold text-desert-100">—</span></div>
              <div class="flex justify-between"><span>Хугацааны дундаж</span><span id="avg-area" class="font-semibold text-accent-gold">—</span></div>
            </div>
          </div>

          <div class="rounded-2xl border border-desert-border bg-desert-panel p-5">
            <h3 class="text-base font-semibold text-desert-100 mb-3">Бүсийн жагсаалт — сүүлийн үнэлгээ</h3>
            <div id="region-list" class="space-y-2 text-sm text-desert-300"></div>
          </div>
        </div>
      </div>
      <div class="rounded-2xl border border-desert-border bg-desert-panel p-5">
        <h2 class="text-lg font-semibold text-desert-100">Хохирол учирсан газрын талбай — улсын дүн</h2>
        <p class="text-xs text-desert-300 my-3">ҮСХ-ны 2003–2022 оны жилийн бүртгэл, мянган га. Аймаг, сарын задаргаагүй бөгөөд хиймэл дагуулын үнэлгээтэй өөр аргачлалтай.</p>
        <div class="h-[300px]"><canvas id="national-land-chart"></canvas></div>
        <p id="national-land-status" class="text-xs text-desert-300 mt-2" aria-live="polite"></p>
      </div>
    </section>

    <section id="compare" class="tab-content">
      <div class="rounded-2xl border border-desert-border bg-desert-panel p-5">
        <h2 class="text-lg font-semibold text-desert-100 mb-2">Аймгуудын газрын доройтлыг харьцуулах</h2>
        <p class="text-xs text-desert-300 mb-4">QGIS төслийн газрын доройтлын нэг суурь үнэлгээ, км². Газрын бүтээмж 2001–2012, харин газрын бүрхэвч ба хөрсний органик нүүрстөрөгч 2001–2022 оны мэдээлэлтэй: оролтын хугацаа зөрүүтэй тул дүнг болгоомжтой тайлбарлана. Энэ нь цөлжилтийн албан ёсны хэмжилт эсвэл жилийн цуваа биш; атласын бусад хиймэл дагуулын үнэлгээтэй шууд харьцуулахгүй.</p>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4 mb-5">
          <label class="flex flex-col text-[10px] text-desert-400 font-semibold uppercase tracking-wider">
            1-р аймаг
            <select id="compare-a" class="mt-2 bg-desert-card border border-desert-border text-desert-100 text-xs rounded-xl px-3 py-2 outline-none focus:border-accent-gold transition"></select>
          </label>
          <label class="flex flex-col text-[10px] text-desert-400 font-semibold uppercase tracking-wider">
            2-р аймаг
            <select id="compare-b" class="mt-2 bg-desert-card border border-desert-border text-desert-100 text-xs rounded-xl px-3 py-2 outline-none focus:border-accent-gold transition"></select>
          </label>
        </div>
        <div class="h-[350px]"><canvas id="compare-chart"></canvas></div>
        <p id="compare-status" class="text-xs text-desert-300 mt-2" aria-live="polite"></p>
      </div>
    </section>

    <section id="database" class="tab-content space-y-6">
      <div class="rounded-2xl border border-desert-border bg-desert-panel p-5">
        <div class="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div>
            <h2 class="text-base font-bold text-desert-100"><i class="fa-solid fa-plug text-accent-gold mr-2"></i> REST эндпойнтууд</h2>
            <p class="text-xs text-desert-300 mt-1">Энэ апп үйлчилдэг API-ийн жагсаалт. Дарвал шинэ цонхонд нээгдэнэ.</p>
          </div>
        </div>
        <div class="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3 text-xs">
          <a href="/api/summary" target="_blank" rel="noopener" class="rounded-xl border border-desert-border bg-desert-card p-4 hover:border-accent-amber/50 transition"><span class="inline-block rounded bg-desert-950 px-2 py-0.5 font-mono text-[10px] text-desert-300">GET</span> <span class="font-mono text-desert-100">/api/summary</span><p class="mt-2 text-desert-400">Улсын хэмжээний цөлжилт, газрын доройтлын нэгтгэл.</p></a>
          <a href="/api/aimags" target="_blank" rel="noopener" class="rounded-xl border border-desert-border bg-desert-card p-4 hover:border-accent-amber/50 transition"><span class="inline-block rounded bg-desert-950 px-2 py-0.5 font-mono text-[10px] text-desert-300">GET</span> <span class="font-mono text-desert-100">/api/aimags</span><p class="mt-2 text-desert-400">Аймгийн жагсаалт.</p></a>
          <a href="/api/province-desertification" target="_blank" rel="noopener" class="rounded-xl border border-desert-border bg-desert-card p-4 hover:border-accent-amber/50 transition"><span class="inline-block rounded bg-desert-950 px-2 py-0.5 font-mono text-[10px] text-desert-300">GET</span> <span class="font-mono text-desert-100">/api/province-desertification</span><p class="mt-2 text-desert-400">Аймаг тус бүрийн цөлжилтийн зэрэглэл.</p></a>
          <a href="/api/satellite-land" target="_blank" rel="noopener" class="rounded-xl border border-desert-border bg-desert-card p-4 hover:border-accent-amber/50 transition"><span class="inline-block rounded bg-desert-950 px-2 py-0.5 font-mono text-[10px] text-desert-300">GET</span> <span class="font-mono text-desert-100">/api/satellite-land</span><p class="mt-2 text-desert-400">Trends.Earth хиймэл дагуулын 2000–2015 оны үзүүлэлт.</p></a>
          <a href="/api/qgis-land-comparison" target="_blank" rel="noopener" class="rounded-xl border border-desert-border bg-desert-card p-4 hover:border-accent-amber/50 transition"><span class="inline-block rounded bg-desert-950 px-2 py-0.5 font-mono text-[10px] text-desert-300">GET</span> <span class="font-mono text-desert-100">/api/qgis-land-comparison</span><p class="mt-2 text-desert-400">QGIS-ээр тооцсон аймгуудын талбайн харьцуулалт.</p></a>
          <a href="/api/geopackage" target="_blank" rel="noopener" class="rounded-xl border border-desert-border bg-desert-card p-4 hover:border-accent-amber/50 transition"><span class="inline-block rounded bg-desert-950 px-2 py-0.5 font-mono text-[10px] text-desert-300">GET</span> <span class="font-mono text-desert-100">/api/geopackage</span><p class="mt-2 text-desert-400">GeoPackage давхаргуудын мета мэдээлэл.</p></a>
          <a href="/api/omnogovi/status" target="_blank" rel="noopener" class="rounded-xl border border-desert-border bg-desert-card p-4 hover:border-accent-amber/50 transition"><span class="inline-block rounded bg-desert-950 px-2 py-0.5 font-mono text-[10px] text-desert-300">GET</span> <span class="font-mono text-desert-100">/api/omnogovi/status</span><p class="mt-2 text-desert-400">Өмнөговийн оролтын файлуудын бэлэн байдал.</p></a>
          <div class="rounded-xl border border-desert-border bg-desert-card p-4"><span class="inline-block rounded bg-accent-amber px-2 py-0.5 font-mono text-[10px] text-desert-950">POST</span> <span class="font-mono text-desert-100">/api/omnogovi/run</span><p class="mt-2 text-desert-400">WLC тохиромжтой байдлыг шалгуур бүрээр тооцоолно. Өмнөговь хуудасны «Шинжилгээ ажиллуулах» товчоор дуудна.</p></div>
          <a href="/api/omnogovi/database-suitability" target="_blank" rel="noopener" class="rounded-xl border border-desert-border bg-desert-card p-4 hover:border-accent-amber/50 transition"><span class="inline-block rounded bg-desert-950 px-2 py-0.5 font-mono text-[10px] text-desert-300">GET</span> <span class="font-mono text-desert-100">/api/omnogovi/database-suitability</span><p class="mt-2 text-desert-400">Аймаг тус бүрийн доройтол, галын дохио, уул уурхайн шалгуур.</p></a>
          <a href="/api/omnogovi/gdd" target="_blank" rel="noopener" class="rounded-xl border border-desert-border bg-desert-card p-4 hover:border-accent-amber/50 transition"><span class="inline-block rounded bg-desert-950 px-2 py-0.5 font-mono text-[10px] text-desert-300">GET</span> <span class="font-mono text-desert-100">/api/omnogovi/gdd</span><p class="mt-2 text-desert-400">Өсөлтийн улирлын дулааны нийлбэр (GDD). Огноо шаардана.</p></a>
        </div>
      </div>

      <div class="rounded-2xl border border-desert-border bg-desert-panel p-5">
        <div class="flex flex-wrap items-center justify-between gap-3 mb-3">
          <div>
            <h2 class="text-base font-bold text-desert-100"><i class="fa-solid fa-map text-accent-gold mr-2"></i> Монгол Улсын Аймгуудын Зураг</h2>
            <p class="text-xs text-desert-300 mt-1">Аймаг сонгоход доорх хүснэгт тухайн аймгийн мэдээллээр шүүгдэнэ.</p>
          </div>
          <div class="flex items-center gap-3">
            <span id="database-map-selected" class="text-xs text-accent-gold">Бүх аймаг</span>
            <button type="button" data-map-reset class="text-xs text-desert-300 hover:text-white underline">Сонголт арилгах</button>
          </div>
        </div>
        <div class="rounded-xl border border-desert-border/60 bg-desert-dark/60 p-2 overflow-hidden">
          <svg id="database-aimag-map" class="aimag-map" viewBox="0 0 960 500" role="group" aria-label="Мэдээллийн сангийн аймаг сонгох зураг"></svg>
        </div>
        <p class="text-[11px] text-desert-400 mt-2">Зөвхөн аймгийн хил; өнгө нь доройтлын түвшин биш.</p>
      </div>

      <div class="rounded-2xl border border-desert-border bg-desert-panel p-5 md:p-6 space-y-5">
        <div class="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <h2 class="text-lg font-bold text-desert-100 flex items-center">
              <i class="fa-solid fa-database text-accent-gold mr-2.5"></i> Мэдээллийн сан
            </h2>
            <p class="text-xs text-desert-300 mt-1">2015 оны суурь ба түүнтэй харьцуулсан 2019, 2023 оны газрын байдлын хиймэл дагуулын үнэлгээ. Албан ёсны цөлжилтийн талбай биш. Сарын шүүлт нөлөөлөхгүй.</p>
          </div>
          <div class="flex flex-wrap items-center gap-3">
            <label class="flex flex-col gap-1 text-[10px] text-desert-400 font-semibold">
              Аймаг
              <select id="database-filter-aimag" class="bg-desert-card border border-desert-border text-desert-100 text-xs rounded-xl px-3 py-2 outline-none focus:border-accent-gold">
                <option value="ALL">Бүх аймаг</option>
              </select>
            </label>
            <label class="flex flex-col gap-1 text-[10px] text-desert-400 font-semibold">
              Он
              <select id="database-filter-year" class="bg-desert-card border border-desert-border text-desert-100 text-xs rounded-xl px-3 py-2 outline-none focus:border-accent-gold">
                <option value="ALL">Бүх он</option>
              </select>
            </label>
            <label class="flex flex-col gap-1 text-[10px] text-desert-400 font-semibold">
              Сар
              <select id="database-filter-month" class="bg-desert-card border border-desert-border text-desert-100 text-xs rounded-xl px-3 py-2 outline-none focus:border-accent-gold">
                <option value="ALL">Бүх сар</option>
              </select>
            </label>
            <label class="relative min-w-[220px]">
              <span class="sr-only">Өгөгдөл хайх</span>
              <i class="fa-solid fa-magnifying-glass absolute left-3 top-3 text-desert-400 text-xs"></i>
              <input id="table-search" type="search" placeholder="Аймаг, он, хугацаа хайх..."
                class="w-full bg-desert-card border border-desert-border text-desert-100 text-xs rounded-xl pl-9 pr-4 py-2 outline-none focus:border-accent-gold">
            </label>
            <button id="export-csv" type="button" class="px-4 py-2 rounded-xl bg-desert-card border border-desert-border text-accent-gold text-xs hover:bg-desert-border transition flex items-center font-medium">
              <i class="fa-solid fa-file-csv mr-2 text-sm"></i> CSV файлаар татах
            </button>
            <span id="table-count" class="text-xs uppercase tracking-[0.12em] text-desert-400">0 мөр</span>
          </div>
        </div>

        <div class="overflow-x-auto rounded-xl border border-desert-border/60">
          <table class="w-full text-left border-collapse text-xs">
            <thead class="bg-desert-950/90 text-desert-400 uppercase tracking-wider font-semibold border-b border-desert-border">
              <tr>
                <th class="p-3.5"><button type="button" data-sort="aimag_name" class="hover:text-white">Аймаг <i class="fa-solid fa-sort ml-1"></i></button></th>
                <th class="p-3.5"><button type="button" data-sort="year" class="hover:text-white">Он <i class="fa-solid fa-sort ml-1"></i></button></th>
                <th class="p-3.5"><button type="button" data-sort="period" class="hover:text-white">Хугацаа <i class="fa-solid fa-sort ml-1"></i></button></th>
                <th class="p-3.5"><button type="button" data-sort="degraded_area_sqkm" class="hover:text-white">Доройтсон талбай (км²) <i class="fa-solid fa-sort ml-1"></i></button></th>
              </tr>
            </thead>
            <tbody id="data-table-body" class="divide-y divide-desert-border/40 text-desert-200"></tbody>
          </table>
        </div>

        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs text-desert-400">
          <span id="pagination-info" aria-live="polite">Үр дүн: 0-0 / 0</span>
          <div class="flex items-center space-x-2">
            <button id="btn-prev-page" type="button" class="px-3 py-1.5 rounded-lg bg-desert-card border border-desert-border disabled:opacity-40 disabled:cursor-not-allowed">
              <i class="fa-solid fa-chevron-left mr-1"></i> Өмнөх
            </button>
            <span id="page-number-display" class="font-semibold text-desert-200 px-2">1 / 1</span>
            <button id="btn-next-page" type="button" class="px-3 py-1.5 rounded-lg bg-desert-card border border-desert-border disabled:opacity-40 disabled:cursor-not-allowed">
              Дараах <i class="fa-solid fa-chevron-right ml-1"></i>
            </button>
          </div>
        </div>
      </div>

      <div class="rounded-2xl border border-desert-border bg-desert-panel p-5 md:p-6">
        <div class="flex items-center justify-between gap-3 mb-4">
          <div>
            <h3 class="text-base font-bold text-desert-100 flex items-center"><i class="fa-solid fa-layer-group text-accent-gold mr-2.5"></i> Орон зайн мэдээллийн сан</h3>
            <p class="text-xs text-desert-300 mt-1">GeoPackage файлд хадгалагдсан ГИС давхаргууд</p>
          </div>
          <span id="geopackage-status" class="text-xs text-desert-400">Уншиж байна...</span>
        </div>
        <ul id="geopackage-layers" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs text-desert-200" aria-live="polite"></ul>
      </div>
    </section>

    <section id="resources" class="tab-content space-y-6">
      <div class="relative overflow-hidden rounded-3xl border border-desert-border bg-gradient-to-br from-desert-950 via-desert-panel to-desert-card p-8 md:p-12">
        <div class="absolute -right-16 -bottom-36 h-80 w-80 rounded-full border border-accent-gold/20 shadow-[0_0_0_28px_rgba(245,158,11,0.04),0_0_0_58px_rgba(245,158,11,0.025)]"></div>
        <div class="relative z-10 max-w-3xl space-y-4">
          <span class="inline-flex items-center gap-2 rounded-full border border-desert-400/30 bg-desert-500/10 px-3 py-1 text-[11px] font-semibold tracking-wide text-desert-200">
            <span class="h-2 w-2 rounded-full bg-accent-amber"></span>
            МЭДЭЭЛЭЛ · СУДАЛГАА · ЭХ СУРВАЛЖ
          </span>
          <h2 class="text-3xl font-extrabold leading-tight tracking-tight text-desert-100 md:text-5xl">
            Монгол орны <span class="text-accent-gold">цөлжилтийн тухай</span>
          </h2>
          <p class="max-w-2xl text-sm leading-relaxed text-desert-300 md:text-base">
            Цөлжилт, газрын доройтлын талаарх үндэсний мэдээ, олон улсын туршлага,
            эрдэм шинжилгээний өгүүллүүдийг нэг дороос үзэж, эх сурвалж руу нь шууд нэвтэрнэ.
          </p>
          <div class="flex flex-wrap gap-2 pt-1 text-[11px]">
            <span class="rounded-full border border-desert-border bg-desert-dark/50 px-3 py-1.5 text-desert-200">Үндэсний мэдээ</span>
            <span class="rounded-full border border-desert-border bg-desert-dark/50 px-3 py-1.5 text-desert-200">Олон улсын байгууллага</span>
            <span class="rounded-full border border-desert-border bg-desert-dark/50 px-3 py-1.5 text-desert-200">Эрдэм шинжилгээ</span>
          </div>
        </div>
      </div>

      <div class="flex flex-wrap items-end justify-between gap-3 pt-2">
        <div>
          <h3 class="text-lg font-bold text-desert-100">Онцлох үндэсний мэдээлэл</h3>
          <p class="mt-1 text-xs text-desert-400">Шинэчилсэн улсын хэмжээний үнэлгээний тухай</p>
        </div>
        <span class="text-xs text-desert-400">01 · онцлох эх сурвалж</span>
      </div>

      <article class="grid grid-cols-1 gap-5 rounded-2xl border border-accent-amber/30 bg-gradient-to-r from-desert-card to-desert-panel p-5 md:grid-cols-[1fr_240px] md:p-6">
        <div>
          <div class="text-[10px] font-bold uppercase tracking-[0.12em] text-accent-gold">MONTSAME · 2026 оны 8-р сар</div>
          <h3 class="mb-2 mt-2 text-lg font-bold leading-snug text-desert-100 md:text-xl">
            Монгол Улсын нутаг дэвсгэрийн 81.9 хувь цөлжилт, газрын доройтолд өртжээ
          </h3>
          <p class="text-xs leading-relaxed text-desert-300">
            2026 онд танилцуулсан шинэчилсэн атласын дүнгээр улсын нийт нутаг дэвсгэрийн
            0.9% маш хүчтэй, 6.2% хүчтэй, 42.9% дунд, 31.9% бага доройтлын ангилалд орсон тухай мэдээ.
          </p>
          <a href="https://www.montsame.mn/en/read/407137" target="_blank" rel="noopener noreferrer"
             class="mt-4 inline-flex items-center gap-2 text-xs font-semibold text-accent-gold hover:text-desert-200">
            MONTSAME мэдээг унших <i class="fa-solid fa-arrow-up-right-from-square text-[10px]"></i>
          </a>
        </div>
        <div class="flex flex-col justify-center border-t border-desert-border pt-4 md:border-l md:border-t-0 md:pl-6 md:pt-0">
          <strong class="text-4xl font-extrabold tracking-tight text-desert-200">81.9%</strong>
          <span class="mt-2 text-xs text-desert-300">ямар нэг түвшинд цөлжилт, газрын доройтолд өртсөн</span>
          <small class="mt-1 text-[10px] text-desert-400">2026 оны шинэчилсэн атласын мэдээлэл</small>
        </div>
      </article>

      <div class="flex flex-wrap items-end justify-between gap-3 pt-3">
        <div>
          <h3 class="text-lg font-bold text-desert-100">Судалгаа ба нийтлэлүүд</h3>
          <p class="mt-1 text-xs text-desert-400">Мэдээ, олон улсын байгууллага, эрдэм шинжилгээний эх сурвалж</p>
        </div>
        <span class="text-xs text-desert-400">3 эх сурвалж</span>
      </div>

      <div class="grid grid-cols-1 gap-4 md:grid-cols-3">
        <article class="group flex min-h-[230px] flex-col rounded-2xl border border-desert-border bg-desert-panel p-5 transition hover:-translate-y-1 hover:border-desert-500/60">
          <div class="flex items-center justify-between">
            <span class="text-[10px] font-bold uppercase tracking-wider text-desert-300">Олон улсын байгууллага</span>
            <span class="grid h-8 w-8 place-items-center rounded-lg border border-desert-border bg-desert-dark text-xs font-bold text-desert-200">UN</span>
          </div>
          <h4 class="mb-2 mt-5 text-base font-bold leading-snug text-desert-100">Говийн тэсвэр ба нөхөн сэргээлт</h4>
          <p class="mb-5 text-xs leading-relaxed text-desert-300">
            Монголын говьд цөлжилттэй тэмцэх, орон нутгийн тэсвэрийг дэмжих болон байгаль сэргээх тухай UNDP-ийн өгүүлэл.
          </p>
          <a href="https://www.undp.org/mongolia/stories/combating-desertification-mongolias-gobi-story-resilience-and-restoration"
             target="_blank" rel="noopener noreferrer"
             class="mt-auto flex items-center justify-between border-t border-desert-border pt-3 text-xs font-semibold text-accent-gold hover:text-desert-200">
            UNDP Mongolia-д унших <i class="fa-solid fa-arrow-up-right-from-square text-[10px]"></i>
          </a>
        </article>

        <article class="group flex min-h-[230px] flex-col rounded-2xl border border-desert-border bg-desert-panel p-5 transition hover:-translate-y-1 hover:border-desert-500/60">
          <div class="flex items-center justify-between">
            <span class="text-[10px] font-bold uppercase tracking-wider text-desert-300">Эрдэм шинжилгээний өгүүлэл</span>
            <span class="grid h-8 w-8 place-items-center rounded-lg border border-desert-border bg-desert-dark text-xs font-bold text-desert-200">JP</span>
          </div>
          <h4 class="mb-2 mt-5 text-base font-bold leading-snug text-desert-100">Mongolian Journal of Geography and Geocology</h4>
          <p class="mb-5 text-xs leading-relaxed text-desert-300">
            Таны өгсөн сэтгүүлийн өгүүллийн хуудсыг нээж, нийтлэлийн дэлгэрэнгүй болон судалгааны эхийг үзнэ үү.
          </p>
          <a href="https://mongoliajol.info/index.php/MJGG/article/view/4248" target="_blank" rel="noopener noreferrer"
             class="mt-auto flex items-center justify-between border-t border-desert-border pt-3 text-xs font-semibold text-accent-gold hover:text-desert-200">
            Өгүүллийг нээх <i class="fa-solid fa-arrow-up-right-from-square text-[10px]"></i>
          </a>
        </article>

        <article class="group flex min-h-[230px] flex-col rounded-2xl border border-desert-border bg-desert-panel p-5 transition hover:-translate-y-1 hover:border-desert-500/60">
          <div class="flex items-center justify-between">
            <span class="text-[10px] font-bold uppercase tracking-wider text-desert-300">Үндэсний мэдээ</span>
            <span class="grid h-8 w-8 place-items-center rounded-lg border border-desert-border bg-desert-dark text-xs font-bold text-desert-200">M</span>
          </div>
          <h4 class="mb-2 mt-5 text-base font-bold leading-snug text-desert-100">Цөлжилт ба газрын доройтлын шинэчилсэн атлас</h4>
          <p class="mb-5 text-xs leading-relaxed text-desert-300">
            2026 оны шинэчилсэн үнэлгээ, Монгол орны цөлжилтийн хамрах хүрээ болон атласын гол үр дүнгийн талаарх мэдээ.
          </p>
          <a href="https://www.montsame.mn/en/read/407137" target="_blank" rel="noopener noreferrer"
             class="mt-auto flex items-center justify-between border-t border-desert-border pt-3 text-xs font-semibold text-accent-gold hover:text-desert-200">
            MONTSAME-д унших <i class="fa-solid fa-arrow-up-right-from-square text-[10px]"></i>
          </a>
        </article>
      </div>

      <p class="rounded-xl border border-desert-border bg-desert-panel/70 p-4 text-[11px] leading-relaxed text-desert-400">
        Тайлбар: 81.9%-ийн үзүүлэлт нь 2026 онд танилцуулсан шинэчилсэн атласт хамаарна.
        Энэ нь малын тооллогын өгөгдлөөс тусдаа эх сурвалж юм.
        Гадаад холбоосууд шинэ цонхонд нээгдэнэ.
      </p>
    </section>

    <section id="omnogovi" class="tab-content space-y-6">
      <div class="bg-desert-panel rounded-2xl border border-desert-border p-6 md:p-8 space-y-2">
        <h2 class="text-xl font-bold text-desert-100 flex items-center"><i class="fa-solid fa-layer-group text-accent-gold mr-2.5"></i> Өмнөговь аймгийн үнэлгээ</h2>
        <p class="text-sm text-desert-300">Цөлжилт, гал, уул уурхайн шалгуураар бодсон тохиромжтой байдал, дулааны нийлбэр (GDD)</p>
        <nav class="mt-4 flex flex-wrap gap-2 text-xs text-desert-200" aria-label="Өмнөговийн хэсгүүд">
          <a href="#omnogovi-status-title" class="omnogovi-jump rounded-full px-4 py-2 hover:text-accent-gold">Статус ↓</a>
          <a href="#omnogovi-run-title" class="omnogovi-jump rounded-full px-4 py-2 hover:text-accent-gold">Тохиромжтой байдал ↓</a>
          <a href="#omnogovi-db-title" class="omnogovi-jump rounded-full px-4 py-2 hover:text-accent-gold">Мэдээллийн сан ↓</a>
          <a href="#omnogovi-gdd-title" class="omnogovi-jump rounded-full px-4 py-2 hover:text-accent-gold">GDD ↓</a>
        </nav>
      </div>

      <div class="bg-desert-panel rounded-2xl border border-desert-border p-6 md:p-8 space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-3">
          <h3 id="omnogovi-status-title" class="text-sm font-bold text-desert-100"><i class="fa-solid fa-circle-check text-accent-gold mr-2"></i>Өгөгдлийн статус</h3>
          <span id="omnogovi-status-text" class="text-xs text-desert-400" aria-live="polite">Ачаалж байна…</span>
        </div>
        <ul id="omnogovi-status-list" class="grid grid-cols-1 gap-2 md:grid-cols-2 text-xs text-desert-200"></ul>
      </div>

      <div class="bg-desert-panel rounded-2xl border border-desert-border p-6 md:p-8 space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 id="omnogovi-run-title" class="text-sm font-bold text-desert-100"><i class="fa-solid fa-play text-accent-gold mr-2"></i>Тохиромжтой байдлын шинжилгээ</h3>
            <p class="mt-1 text-xs text-desert-400">data/omnogovi дахь оролтоор WLC тооцоолно</p>
          </div>
          <button id="omnogovi-run-btn" type="button" class="px-6 py-3 rounded-xl bg-gradient-to-r from-desert-500 to-accent-amber text-desert-950 font-semibold text-sm hover:brightness-110 transition shadow-lg glow-amber disabled:opacity-60 disabled:cursor-wait">Шинжилгээ ажиллуулах</button>
        </div>
        <p id="omnogovi-run-status" class="text-xs text-desert-300" aria-live="polite"></p>
        <div id="omnogovi-run-result" class="grid grid-cols-2 gap-3 md:grid-cols-4 text-xs"></div>
        <div id="omnogovi-run-table-wrap" class="hidden overflow-x-auto rounded-xl border border-desert-border/50">
          <table class="w-full text-left text-xs border-collapse">
            <thead class="bg-desert-950 text-desert-400">
              <tr>
                <th class="p-3 border-b border-desert-border"><button type="button" data-run-sort="id" class="font-semibold hover:text-accent-gold">ID</button></th>
                <th class="p-3 border-b border-desert-border"><button type="button" data-run-sort="wlc_score" class="font-semibold hover:text-accent-gold">WLC оноо (0–1)</button></th>
                <th class="p-3 border-b border-desert-border"><button type="button" data-run-sort="boolean_pass" class="font-semibold hover:text-accent-gold">Босго давсан</button></th>
                <th class="p-3 border-b border-desert-border"><button type="button" data-run-sort="area_km2" class="font-semibold hover:text-accent-gold">Талбай (км²)</button></th>
              </tr>
            </thead>
            <tbody id="omnogovi-run-body" class="divide-y divide-desert-border/30 text-desert-300"></tbody>
          </table>
        </div>
        <details id="omnogovi-run-json-wrap" class="hidden">
          <summary class="cursor-pointer text-xs text-desert-400">Хариултын JSON</summary>
          <pre id="omnogovi-run-json" class="mt-2 max-h-80 overflow-auto rounded-xl bg-desert-950 p-4 text-[11px] text-desert-300"></pre>
        </details>
      </div>

      <div class="bg-desert-panel rounded-2xl border border-desert-border p-6 md:p-8 space-y-4">
        <div>
          <h3 id="omnogovi-db-title" class="text-sm font-bold text-desert-100"><i class="fa-solid fa-database text-accent-gold mr-2"></i>Мэдээллийн сангийн тохиромжтой байдал</h3>
          <p class="mt-1 text-xs text-desert-400">Доройтол, цөлжилтийн өөрчлөлт, галын дохио, уул уурхай. Утга өндөр байх тусам тохиромжтой (0–1).</p>
        </div>
        <p id="omnogovi-db-status" class="text-xs text-desert-300" aria-live="polite">Ачаалж байна…</p>
        <div id="omnogovi-db-summary" class="grid grid-cols-2 gap-3 md:grid-cols-5 text-xs"></div>
        <div class="overflow-x-auto rounded-xl border border-desert-border/50">
          <table class="w-full text-left text-xs border-collapse">
            <thead class="bg-desert-950 text-desert-400">
              <tr>
                <th class="p-3 border-b border-desert-border">Аймаг</th>
                <th class="p-3 border-b border-desert-border">Доройтол (%)</th>
                <th class="p-3 border-b border-desert-border">Цөлжилтийн өөрчлөлт (%)</th>
                <th class="p-3 border-b border-desert-border">Галын дохио / 1000 км²·жил</th>
                <th class="p-3 border-b border-desert-border">Уул уурхай (га)</th>
                <th class="p-3 border-b border-desert-border">Тохиромжтой байдал</th>
              </tr>
            </thead>
            <tbody id="omnogovi-db-body" class="divide-y divide-desert-border/30 text-desert-300"></tbody>
          </table>
        </div>
      </div>

      <div class="bg-desert-panel rounded-2xl border border-desert-border p-6 md:p-8 space-y-4">
        <div>
          <h3 id="omnogovi-gdd-title" class="text-sm font-bold text-desert-100"><i class="fa-solid fa-temperature-half text-accent-gold mr-2"></i>Дулааны нийлбэр (GDD)</h3>
          <p class="mt-1 text-xs text-desert-400">Сүүлчийн хавар ба эхний намрын хүйтнийн огноо хооронд, base-ээс дээш температурын нийлбэр (°C·өдөр)</p>
        </div>
        <form id="omnogovi-gdd-form" class="flex flex-wrap items-end gap-3 text-xs text-desert-300">
          <label class="flex flex-col gap-1">Сүүлчийн хавар<input id="omnogovi-spring" type="date" required class="bg-desert-card border border-desert-border text-desert-100 rounded-xl px-3 py-2 outline-none focus:border-accent-gold"></label>
          <label class="flex flex-col gap-1">Эхний намар<input id="omnogovi-fall" type="date" required class="bg-desert-card border border-desert-border text-desert-100 rounded-xl px-3 py-2 outline-none focus:border-accent-gold"></label>
          <label class="flex flex-col gap-1">Base (°C)<input id="omnogovi-base" type="number" step="0.5" value="10" class="w-24 bg-desert-card border border-desert-border text-desert-100 rounded-xl px-3 py-2 outline-none focus:border-accent-gold"></label>
          <button id="omnogovi-gdd-btn" type="submit" class="px-6 py-2.5 rounded-xl bg-desert-card border border-desert-border text-desert-200 font-medium hover:bg-desert-border transition disabled:opacity-60">GDD тооцоолох</button>
        </form>
        <p id="omnogovi-gdd-status" class="text-xs text-desert-300" aria-live="polite"></p>
        <div id="omnogovi-gdd-result" class="grid grid-cols-2 gap-3 md:grid-cols-4 text-xs"></div>
      </div>
    </section>

    <section id="methodology" class="tab-content">
      <div class="bg-desert-panel rounded-2xl border border-desert-border p-6 md:p-8 space-y-6">
        <div>
          <h2 class="text-xl font-bold text-desert-100 flex items-center mb-2"><i class="fa-solid fa-book-bookmark text-accent-gold mr-2.5"></i> Арга Зүй</h2>
          <p class="text-sm text-desert-300">Цөлжилтийн орон зайн шинжилгээний математик болон ГИС боловсруулалтын зарчим</p>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 gap-6 text-xs text-desert-300 leading-relaxed">
          <div class="bg-desert-card p-5 rounded-xl border border-desert-border/60 space-y-3">
            <h3 class="font-bold text-accent-gold text-sm flex items-center"><i class="fa-solid fa-satellite mr-2"></i> Өгөгдөл Боловсруулалт</h3>
            <p>Өмнөх цөлжилтийн сарын тоон цувааны гарал, аргачлал баталгаажаагүй тул ашиглахаа зогсоосон. Одоогийн зураг зөвхөн аймгийн хилийг харуулна.</p>
            <p>Архангайн 2020 оны үнэлсэн хувийг аймгийн нийт талбайгаар үржүүлж ойролцоо талбайг гаргасан. Энэ нь газрын зургийн полигоноор хэмжсэн талбай биш.</p>
          </div>

          <div class="bg-desert-card p-5 rounded-xl border border-desert-border/60 space-y-3">
            <h3 class="font-bold text-accent-gold text-sm flex items-center"><i class="fa-solid fa-calculator mr-2"></i> Тооцооллын Томьёо</h3>
            <p>ҮСХ-ны 2002–2025 оны жилийн эцсийн мал тооллогыг малын төрөл, аймгаар харуулна. Графикийн нэгж нь мянган толгой.</p>
            <p>Эдгээр нь цөлжилтийн хэмжилт биш бөгөөд нэгж талбай дахь бэлчээрийн ачаалал, шалтгаант нөлөөг шууд илэрхийлэхгүй.</p>
          </div>
        </div>

        <div class="space-y-3">
          <h3 class="text-sm font-bold text-desert-100">Нэр Томьёоны Толь</h3>
          <div class="overflow-x-auto rounded-xl border border-desert-border/50">
            <table class="w-full text-left text-xs border-collapse">
              <thead class="bg-desert-950 text-desert-400">
                <tr>
                  <th class="p-3 border-b border-desert-border">Нэр томьёо</th>
                  <th class="p-3 border-b border-desert-border">Англи нэршил</th>
                  <th class="p-3 border-b border-desert-border">Тайлбар</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-desert-border/30 text-desert-300">
                <tr><td class="p-3 font-semibold text-desert-100">Цөлжилтийн талбай</td><td class="p-3 font-mono text-accent-gold">Desertified Area (sq km)</td><td class="p-3">Хөрс болон ургамалжилтын доройтолд орсон нийт талбайн хэмжээ.</td></tr>
                <tr><td class="p-3 font-semibold text-desert-100">Орон зайн нэгдэл</td><td class="p-3 font-mono text-accent-gold">Spatial Join (sjoin)</td><td class="p-3">ГИС давхаргуудыг солбицлын системээр тохируулан давхардуулах процесс.</td></tr>
                <tr><td class="p-3 font-semibold text-desert-100">Малын тоо</td><td class="p-3 font-mono text-accent-gold">Livestock census</td><td class="p-3">Жилийн эцэст тоолсон малын тоо, мянган толгой.</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </section>
    </main>
  </div>

  <footer class="glass-panel border-t border-desert-border/60 py-6 px-4 lg:px-8 mt-12">
    <div class="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between text-xs text-desert-400 gap-4">
      <div>
        <p class="font-semibold text-desert-200">МОНГОЛЫН УЛСЫН МЭДЭЭЛЛИЙН САНГИЙН ТӨВ &copy; 2002–2025</p>
        <p class="text-[11px] mt-0.5">Цөлжилтийн орон зайн шинжилгээний веб портал</p>
        <p class="text-[11px] mt-1">Газрын доройтлын өгөгдөл: <a class="underline" href="https://doi.org/10.5281/zenodo.17514520">Zvoleff болон бусад, Trends.Earth v1.2</a>, <a class="underline" href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>; аймгийн хил: <a class="underline" href="https://www.geoboundaries.org/">geoBoundaries / OpenStreetMap</a>, ODbL 1.0. Боловсруулсан.</p>
        <p class="text-[11px] mt-1">Уур амьсгалын торон өгөгдөл: Climatic Research Unit, University of East Anglia, Met Office; <a class="underline" href="https://climateknowledgeportal.worldbank.org/">World Bank Climate Change Knowledge Portal</a>, <a class="underline" href="https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/">OGL 3.0</a>.</p>
      </div>
      <div class="flex items-center space-x-6">
        <button data-tab="home" class="tab-btn hover:text-accent-gold transition">Нүүр</button>
        <button data-tab="atlas" class="tab-btn hover:text-accent-gold transition">Атлас</button>
        <button data-tab="database" class="tab-btn hover:text-accent-gold transition">Мэдээллийн сан</button>
        <a href="#top" class="text-desert-300 hover:text-white"><i class="fa-solid fa-arrow-up mr-1"></i> Дээшээ</a>
      </div>
    </div>
  </footer>

  <script>
    const state = { aimag: 'ALL', aimags: [], regionName: '', year: 'ALL', month: 'ALL', startYear: 2002, endYear: 2025 };
    let atlasChart = null;
    let nationalLandChart = null;
    let compareChart = null;
    let compareRequest = 0;
    let databaseRequest = 0;
    let livestockChart = null;
    let livestockRequest = 0;
    let environmentRequest = 0;
    const environmentCharts = {};
    let atlasRequest = 0;
    let databaseRows = [];
    let filteredDatabaseRows = [];
    let databasePage = 1;
    let databaseSort = { column: 'aimag_name', ascending: true };
    const databasePageSize = 25;
    let aimagMapFeatures = [];
    let aimagMapBounds = null;
    let landMapManifest = null;
    let landMapManifestRequest = null;
    let landMapTimer = null;
    let aimagMapRequest = 0;
    const aimagNames = {
      'Arhangay': 'Архангай', 'Bayanhongor': 'Баянхонгор', 'Övörhangay': 'Өвөрхангай',
      'Bayan-Ölgiy': 'Баян-Өлгий', 'Govi-Altay': 'Говь-Алтай', 'Dzavhan': 'Завхан',
      'Uvs': 'Увс', 'Hovd': 'Ховд', 'Bulgan': 'Булган', 'Orhon': 'Орхон',
      'Hövsgöl': 'Хөвсгөл', 'Darhan-Uul': 'Дархан-Уул', 'Selenge': 'Сэлэнгэ',
      'Töv': 'Төв', 'Dornod': 'Дорнод', 'Sühbaatar': 'Сүхбаатар', 'Hentiy': 'Хэнтий',
      'Govĭ-Sümber': 'Говьсүмбэр', 'Dornogovi': 'Дорноговь', 'Dundgovi': 'Дундговь',
      'Ömnögovi': 'Өмнөговь', 'Ulaanbaatar': 'Улаанбаатар'
    };
    const aimagLabel = name => aimagNames[name] || name;

    const allTabs = ['home', 'atlas', 'compare', 'database', 'resources', 'omnogovi', 'methodology'];

    function setActiveTab(tab) {
      if (tab !== 'atlas') stopLandMap();
      if (tab === 'omnogovi') initOmnogoviTab();
      allTabs.forEach(name => {
        document.getElementById(name)?.classList.toggle('active', name === tab);
      });
      document.querySelectorAll('.nav-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.tab === tab);
      });
      document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.tab === tab);
      });
      document.querySelectorAll('.side-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.tab === tab);
      });
    }

    document.querySelectorAll('.side-btn').forEach(btn => {
      btn.addEventListener('click', () => setActiveTab(btn.dataset.tab));
    });

    document.querySelectorAll('.tab-btn').forEach(btn => {
      btn.addEventListener('click', () => setActiveTab(btn.dataset.tab));
    });

    document.getElementById('mobile-menu-btn')?.addEventListener('click', () => {
      const menu = document.getElementById('mobile-menu');
      if (menu) menu.classList.toggle('hidden');
    });

    document.querySelectorAll('.nav-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        setActiveTab(btn.dataset.tab);
        const menu = document.getElementById('mobile-menu');
        if (menu) menu.classList.add('hidden');
      });
    });

    document.getElementById('table-search').addEventListener('input', () => {
      databasePage = 1;
      applyDatabaseFilters();
    });
    document.querySelectorAll('[data-sort]').forEach(button => {
      button.addEventListener('click', () => sortDatabaseTable(button.dataset.sort));
    });
    document.getElementById('btn-prev-page').addEventListener('click', () => changeDatabasePage(-1));
    document.getElementById('btn-next-page').addEventListener('click', () => changeDatabasePage(1));
    document.getElementById('export-csv').addEventListener('click', exportDatabaseCsv);
    document.getElementById('land-map-year').addEventListener('change', () => updateLandMapFrame());
    document.getElementById('land-map-play').addEventListener('click', () => {
      if (landMapTimer) {
        stopLandMap();
        return;
      }
      if (!landMapManifest) return;
      const button = document.getElementById('land-map-play');
      button.textContent = '❚❚ Зогсоох';
      button.setAttribute('aria-pressed', 'true');
      landMapTimer = setInterval(() => {
        const select = document.getElementById('land-map-year');
        select.selectedIndex = (select.selectedIndex + 1) % select.options.length;
        updateLandMapFrame();
      }, 2000);
    });
    document.getElementById('atlas-show-all-years').addEventListener('click', () => {
      state.year = 'ALL';
      const start = document.getElementById('filter-start-year');
      const end = document.getElementById('filter-end-year');
      start.selectedIndex = 0;
      end.selectedIndex = end.options.length - 1;
      state.startYear = Number(start.value);
      state.endYear = Number(end.value);
      document.getElementById('filter-year').value = 'ALL';
      document.getElementById('database-filter-year').value = 'ALL';
      refreshAtlas();
      renderDatabaseTable();
      renderAimagMap();
    });
    document.getElementById('factor-category').addEventListener('change', event => {
      const selected = event.target.value;
      document.querySelectorAll('[data-factor]').forEach(item => {
        item.classList.toggle('hidden', selected !== 'all' && item.dataset.factor !== selected);
      });
      document.getElementById('other-factors').classList.toggle('hidden', selected === 'livestock');
      requestAnimationFrame(() => {
        if (selected === 'all' || selected === 'livestock') livestockChart?.resize();
        Object.values(environmentCharts).forEach(chart => {
          if (!chart.canvas.closest('[data-factor]')?.classList.contains('hidden')) chart.resize();
        });
      });
    });
    document.querySelectorAll('.aimag-map').forEach(map => {
      map.addEventListener('click', event => {
        const path = event.target.closest('[data-aimag]');
        if (path) selectAimag(path.dataset.aimag);
      });
      map.addEventListener('keydown', event => {
        const path = event.target.closest('[data-aimag]');
        if (path && (event.key === 'Enter' || event.key === ' ')) {
          event.preventDefault();
          selectAimag(path.dataset.aimag);
        }
      });
    });
    document.querySelectorAll('[data-map-reset]').forEach(button => {
      button.addEventListener('click', () => selectAimag('ALL'));
    });

    document.querySelectorAll('.region-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        const names = (btn.dataset.aimags || '').split(',').map(name => name.trim()).filter(Boolean);
        const available = new Set(Array.from(document.getElementById('filter-aimag').options, option => option.value));
        if (names.length && names.every(name => available.has(name))) {
          selectRegion(names, btn.dataset.regionName || 'Бүс');
          setActiveTab('atlas');
        } else {
          console.error('Regional analysis contains an unknown aimag:', names);
        }
      });
    });

    function populateSelect(selectEl, values, placeholder = null) {
      selectEl.innerHTML = '';
      if (placeholder) {
        const option = document.createElement('option');
        option.value = placeholder.value;
        option.textContent = placeholder.label;
        selectEl.appendChild(option);
      }
      values.forEach(value => {
        const option = document.createElement('option');
        option.value = value;
        option.textContent = aimagLabel(value);
        selectEl.appendChild(option);
      });
    }

    async function fetchJson(url) {
      const r = await fetch(url);
      if (!r.ok) throw new Error('Request failed');
      return r.json();
    }

    async function initDashboard() {
      try {
        const [summary, aimags, years] = await Promise.all([
          fetchJson('/api/summary'),
          fetchJson('/api/aimags'),
          fetchJson('/api/years')
        ]);

        document.getElementById('home-aimags').textContent = summary.aimag_count || 22;
        document.getElementById('home-records').textContent = Math.round(summary.latest_land_area_sqkm).toLocaleString();
        document.getElementById('home-land-label').textContent = `${summary.latest_land_period} оны газрын доройтол, км²`;
        document.getElementById('home-years').textContent = summary.land_period_count;
        state.startYear = summary.year_start;
        state.endYear = summary.year_end;

        populateSelect(document.getElementById('filter-aimag'), aimags.aimags, { value: 'ALL', label: 'Бүх аймаг, нийслэл' });
        populateSelect(document.getElementById('compare-a'), aimags.aimags, { value: '', label: 'Аймаг сонгох' });
        populateSelect(document.getElementById('compare-b'), aimags.aimags, { value: '', label: 'Аймаг сонгох' });
        populateSelect(document.getElementById('filter-start-year'), years.years, null);
        populateSelect(document.getElementById('filter-end-year'), years.years, null);
        populateSelect(document.getElementById('filter-year'), years.years, { value: 'ALL', label: 'Бүх он' });
        populateSelect(document.getElementById('filter-month'), [1,2,3,4,5,6,7,8,9,10,11,12], { value: 'ALL', label: 'Бүх сар' });
        populateSelect(document.getElementById('database-filter-aimag'), aimags.aimags, { value: 'ALL', label: 'Бүх аймаг' });
        populateSelect(document.getElementById('database-filter-year'), years.years, { value: 'ALL', label: 'Бүх он' });
        populateSelect(document.getElementById('database-filter-month'), [1,2,3,4,5,6,7,8,9,10,11,12], { value: 'ALL', label: 'Бүх сар' });

        document.getElementById('filter-start-year').value = summary.year_start;
        document.getElementById('filter-end-year').value = summary.year_end;
        document.getElementById('filter-year').value = 'ALL';
        document.getElementById('filter-month').value = 'ALL';
        document.getElementById('database-filter-year').value = 'ALL';
        document.getElementById('database-filter-month').value = 'ALL';

        document.getElementById('filter-aimag').addEventListener('change', () => {
          selectAimag(document.getElementById('filter-aimag').value);
        });

        document.getElementById('database-filter-aimag').addEventListener('change', () => {
          selectAimag(document.getElementById('database-filter-aimag').value);
        });

        document.getElementById('filter-year').addEventListener('change', () => {
          state.year = document.getElementById('filter-year').value;
          document.getElementById('database-filter-year').value = state.year;
          refreshAtlas();
          renderDatabaseTable();
          renderAimagMap();
        });

        document.getElementById('filter-month').addEventListener('change', () => {
          state.month = document.getElementById('filter-month').value;
          document.getElementById('database-filter-month').value = state.month;
          refreshAtlas();
          renderDatabaseTable();
          renderAimagMap();
        });

        document.getElementById('database-filter-year').addEventListener('change', () => {
          state.year = document.getElementById('database-filter-year').value;
          document.getElementById('filter-year').value = state.year;
          refreshAtlas();
          renderDatabaseTable();
          renderAimagMap();
        });

        document.getElementById('database-filter-month').addEventListener('change', () => {
          state.month = document.getElementById('database-filter-month').value;
          document.getElementById('filter-month').value = state.month;
          refreshAtlas();
          renderDatabaseTable();
          renderAimagMap();
        });

        document.getElementById('filter-start-year').addEventListener('change', () => {
          state.startYear = Number(document.getElementById('filter-start-year').value);
          refreshAtlas();
          renderDatabaseTable();
          renderAimagMap();
        });

        document.getElementById('filter-end-year').addEventListener('change', () => {
          state.endYear = Number(document.getElementById('filter-end-year').value);
          refreshAtlas();
          renderDatabaseTable();
          renderAimagMap();
        });

        document.getElementById('compare-a').addEventListener('change', renderCompareChart);
        document.getElementById('compare-b').addEventListener('change', renderCompareChart);

        const defaultA = aimags.aimags.find((name) => name === 'Arhangay') || aimags.aimags[0];
        const defaultB = aimags.aimags.find((name) => name === 'Hovd') || aimags.aimags[1] || aimags.aimags[0];
        if (defaultA) document.getElementById('compare-a').value = defaultA;
        if (defaultB) document.getElementById('compare-b').value = defaultB;

        refreshAtlas();
        renderCompareChart();
        renderDatabaseTable();
        renderGeopackageLayers();
        await renderAimagMap();
      } catch (error) {
        console.error(error);
      }
    }

    async function refreshAtlas() {
      const request = ++atlasRequest;
      const aimag = state.aimag === 'ALL' ? null : state.aimag;
      const params = new URLSearchParams({
        start_year: String(state.startYear),
        end_year: String(state.endYear)
      });
      if (state.aimags.length) params.set('aimags', state.aimags.join(','));
      else if (aimag) params.set('aimag', aimag);
      if (state.year && state.year !== 'ALL') params.set('year', String(state.year));
      if (state.month && state.month !== 'ALL') params.set('month', String(state.month));

      renderLivestock();
      renderEnvironment();
      const landParams = new URLSearchParams({ start_year: String(state.startYear), end_year: String(state.endYear) });
      if (state.year !== 'ALL') landParams.set('year', state.year);
      let land, rows;
      try {
        [land, { records: rows }] = await Promise.all([
          fetchJson(`/api/land-degradation?${landParams}`),
          fetchJson(`/api/satellite-land?${params.toString()}`)
        ]);
      } catch (error) {
        if (request === atlasRequest) document.getElementById('atlas-status').textContent = 'Газрын мэдээллийг ачаалж чадсангүй.';
        console.error('Land data loading failed:', error);
        return;
      }
      if (request !== atlasRequest) return;
      const labels = [...new Set(rows.map(row => row.year))].sort((a, b) => a - b);
      const values = labels.map(year => rows.filter(row => row.year === year).reduce((sum, row) => sum + row.degraded_area_sqkm, 0));
      const detail = document.getElementById('province-desertification');
      const latestRows = rows.filter(row => row.year === labels[labels.length - 1]);
      if (latestRows.length) {
        const valid = latestRows.reduce((sum, row) => sum + row.valid_area_sqkm, 0);
        const degraded = latestRows.reduce((sum, row) => sum + row.degraded_area_sqkm, 0);
        detail.textContent = `${state.regionName || (aimag ? aimagLabel(aimag) : 'Бүх аймаг, нийслэл')} · ${latestRows[0].period}: ${degraded.toLocaleString(undefined, {maximumFractionDigits: 2})} км², үнэлэгдсэн газрын ${(100 * degraded / valid).toFixed(2)}%.`;
      } else {
        detail.textContent = 'Сонгосон хугацаанд хиймэл дагуулын үнэлгээ байхгүй. 2015 оны суурь, 2019 болон 2023 оны байдал бий.';
      }
      document.getElementById('atlas-status').textContent = labels.length ? '' : 'Энэ хугацаанд үнэлгээ байхгүй. Бүх оныг сонговол байгаа гурван үнэлгээг харна.';
      document.getElementById('atlas-show-all-years').classList.toggle('hidden', labels.length > 0);

      const selectionLabel = state.regionName || (aimag ? aimagLabel(aimag) : 'Бүх аймаг');
      document.getElementById('atlas-selected').textContent = selectionLabel;
      const peak = values.length ? Math.max(...values) : 0;
      const avg = values.length ? (values.reduce((sum, v) => sum + v, 0) / values.length) : 0;
      document.getElementById('peak-value').textContent = values.length ? labels[values.indexOf(peak)] : '—';
      document.getElementById('peak-area').textContent = values.length ? `${Number(peak).toLocaleString(undefined, {maximumFractionDigits: 2})} км²` : 'Мэдээлэл байхгүй';
      document.getElementById('latest-year').textContent = labels[labels.length - 1] || '—';
      document.getElementById('avg-area').textContent = values.length ? `${Number(avg).toLocaleString(undefined, { maximumFractionDigits: 2 })} км²` : 'Мэдээлэл байхгүй';

      const aimagAreas = new Map();
      latestRows.forEach(row => {
        aimagAreas.set(row.aimag_name, { total: row.degraded_area_sqkm, count: 1 });
      });
      const aimagStats = Array.from(aimagAreas, ([name, area]) => ({
        name,
        mean: area.count ? area.total / area.count : 0
      }));
      const displayedStats = state.aimags.length
        ? aimagStats
        : state.aimag !== 'ALL'
          ? aimagStats
          : aimagStats.sort((a, b) => b.mean - a.mean).slice(0, 6);
      const regionList = document.getElementById('region-list');
      regionList.replaceChildren();
      if (!displayedStats.length) regionList.textContent = 'Сонгосон хугацаанд мэдээлэл байхгүй.';
      displayedStats.forEach(({ name, mean }) => {
        const item = document.createElement('div');
        item.className = 'flex justify-between border-b border-desert-border pb-2';
        const label = document.createElement('span');
        label.textContent = aimagLabel(name);
        const value = document.createElement('span');
        value.className = 'font-semibold text-accent-gold';
        value.textContent = `${mean.toLocaleString(undefined, { maximumFractionDigits: 2 })} км²`;
        item.append(label, value);
        regionList.appendChild(item);
      });

      const ctx = document.getElementById('atlas-chart');
      if (atlasChart) atlasChart.destroy();
      atlasChart = new Chart(ctx, {
        type: 'bar',
        data: {
          labels,
          datasets: [{
            label: 'Доройтсон талбай (км²)',
            data: values,
            borderColor: '#f59e0b',
            backgroundColor: '#f59e0b',
            borderRadius: 4
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { labels: { color: '#f5f5f4' } } },
          scales: {
            x: { ticks: { color: '#d6c5ae' }, grid: { color: 'rgba(255,255,255,0.05)' } },
            y: { ticks: { color: '#d6c5ae' }, grid: { color: 'rgba(255,255,255,0.05)' } }
          }
        }
      });
      if (nationalLandChart) nationalLandChart.destroy();
      nationalLandChart = new Chart(document.getElementById('national-land-chart'), {
        type: 'line',
        data: {
          labels: land.records.map(row => row.year),
          datasets: [
            { label: 'Нийт', data: land.records.map(row => row.total_thousand_ha), borderColor: '#f59e0b' },
            { label: 'Бэлчээр ба бусад өвслөг газар', data: land.records.map(row => row.pasture_and_other_grassland_thousand_ha), borderColor: '#14b8a6' }
          ]
        },
        options: {
          responsive: true, maintainAspectRatio: false,
          plugins: { legend: { labels: { color: '#f5f5f4' } } },
          scales: {
            x: { ticks: { color: '#d6c5ae' }, grid: { display: false } },
            y: { title: { display: true, text: 'Мянган га', color: '#d6c5ae' }, ticks: { color: '#d6c5ae' }, grid: { color: 'rgba(255,255,255,0.05)' } }
          }
        }
      });
      document.getElementById('national-land-status').textContent = land.records.length ? '' : 'Сонгосон хугацаанд улсын бүртгэл байхгүй.';
    }

    async function renderEnvironment() {
      const request = ++environmentRequest;
      const params = new URLSearchParams({ start_year: String(state.startYear), end_year: String(state.endYear) });
      if (state.aimags.length) params.set('aimags', state.aimags.join(','));
      else if (state.aimag !== 'ALL') params.set('aimag', state.aimag);
      if (state.year !== 'ALL') params.set('year', state.year);
      let data;
      try {
        data = await fetchJson(`/api/environment?${params}`);
      } catch (error) {
        if (request !== environmentRequest) return;
        ['temperature', 'precipitation', 'fire', 'water', 'mining', 'mining-work'].forEach(id => {
          if (environmentCharts[id]) environmentCharts[id].destroy();
          delete environmentCharts[id];
          document.getElementById(`${id}-status`).textContent = 'Мэдээллийг ачаалж чадсангүй.';
        });
        document.getElementById('water-scope').textContent = '';
        document.getElementById('mining-work-scope').textContent = '';
        document.getElementById('mining-index').textContent = 'Талбайн үзүүлэлтийг ачаалж чадсангүй.';
        console.error('Environment data loading failed:', error);
        return;
      }
      if (request !== environmentRequest) return;
      const draw = (id, records, series, unit, emptyMessage) => {
        if (environmentCharts[id]) environmentCharts[id].destroy();
        const hasValues = records.some(row => series.some(item => row[item.key] != null));
        document.getElementById(`${id}-status`).textContent = hasValues ? '' : emptyMessage;
        environmentCharts[id] = new Chart(document.getElementById(`${id}-chart`), {
          type: 'line',
          data: {
            labels: records.map(row => row.year),
            datasets: series.map(item => ({
              label: item.label,
              data: records.map(row => row[item.key] ?? null),
              borderColor: item.color, backgroundColor: item.color, pointRadius: 3
            }))
          },
          options: {
            responsive: true, maintainAspectRatio: false,
            plugins: { legend: { labels: { color: '#f5f5f4' } } },
            scales: {
              x: { ticks: { color: '#d6c5ae', maxTicksLimit: 8 }, grid: { display: false } },
              y: { title: { display: true, text: unit, color: '#d6c5ae' }, ticks: { color: '#d6c5ae' }, grid: { color: 'rgba(255,255,255,0.05)' } }
            }
          }
        });
      };
      const climateLabel = data.area_climate.scope === 'national'
        ? 'Улсын нутаг дэвсгэрийн дундаж'
        : 'Аймгийн нутаг дэвсгэрийн дундаж';
      const climateEmpty = data.area_climate.scope === 'unavailable'
        ? 'Нэг аймаг эсвэл бүх аймгийг сонгоно уу.'
        : 'Сонгосон хугацаанд мэдээлэл байхгүй.';
      const drawClimate = (id, areaRecords, stationData, unit, areaColor, stationColor) => {
        const byYear = new Map();
        areaRecords.forEach(row => byYear.set(row.year, {year: row.year, area: row.value}));
        if (stationData.station) stationData.records.forEach(row => {
          if (!byYear.has(row.year)) byYear.set(row.year, {year: row.year});
          byYear.get(row.year).station = row.value;
        });
        const series = [];
        if (data.area_climate.scope !== 'unavailable') series.push({key: 'area', label: climateLabel, color: areaColor});
        if (stationData.station) series.push({key: 'station', label: stationData.station + ' станц', color: stationColor});
        draw(id, Array.from(byYear.values()).sort((a, b) => a.year - b.year), series, unit, climateEmpty);
      };
      drawClimate('temperature', data.area_climate.temperature, data.temperature, '°C', '#f59e0b', '#f87171');
      drawClimate('precipitation', data.area_climate.precipitation, data.precipitation, 'мм', '#60a5fa', '#14b8a6');
      draw('fire', data.fires.records, [{key: 'value', label: 'Түймрийн давхардсан тоо', color: '#f87171'}], 'Тоо',
        'Сонгосон аймаг, хугацаанд түймрийн мэдээлэл байхгүй.');
      document.getElementById('water-scope').textContent = state.aimags.length || state.aimag !== 'ALL'
        ? 'Сонгосон аймаг, нийслэлийн усны таталтын задаргаа байхгүй; доор зөвхөн улсын дүнг харуулав.'
        : '';
      draw('water', data.water.records, [
        {key: 'total', label: 'Нийт', color: '#60a5fa'},
        {key: 'agriculture', label: 'Хөдөө, ойн аж ахуй', color: '#14b8a6'},
        {key: 'mining', label: 'Уул уурхай', color: '#f59e0b'}
      ], 'Сая м³', 'Сонгосон хугацаанд улсын усны мэдээлэл байхгүй.');
      draw('mining-work', data.mining_work.records, [
        {key: 'value', label: 'Тайланд бүртгэсэн уулын ажлын талбай', color: '#f59e0b'}
      ], 'Га', data.mining_work.scope === 'province'
        ? 'Сонгосон аймаг, хугацаанд тайлангийн мэдээлэл байхгүй.'
        : 'Нэг аймаг эсвэл нийслэл сонгоно уу; бүсийн нийлбэр тооцоогүй.');
      document.getElementById('mining-work-scope').textContent = data.mining_work.scope === 'province'
        ? aimagLabel(state.aimags.length === 1 ? state.aimags[0] : state.aimag)
        : '';
      draw('mining', data.mining.records, [
        {key: 'mining', label: 'Ашигт малтмалын олборлолт', color: '#f59e0b'},
        {key: 'roads', label: 'Зам, тээвэр, холбоо', color: '#14b8a6'}
      ], 'Мянган га', 'Сонгосон хугацаанд улсын мэдээлэл байхгүй.');
      const miningIndex = data.mining.records.filter(row => row.mining_share_percent != null).at(-1);
      document.getElementById('mining-index').textContent = miningIndex
        ? `${miningIndex.year} он, улсын дүн: олборлолтоос ${miningIndex.mining_area_sqkm.toLocaleString(undefined, {maximumFractionDigits: 2})} км²; нийт ухагдаж эвдэрсэн ${(miningIndex.excavated * 10).toLocaleString(undefined, {maximumFractionDigits: 2})} км²; эзлэх хувь ${miningIndex.mining_share_percent.toLocaleString(undefined, {maximumFractionDigits: 2})}%. Энэ нь нийт цөлжилтөд эзлэх нөлөөллийн жин биш.`
        : 'Сонгосон хугацаанд олборлолтын талбайн эзлэх хувийг тооцох бүрэн мэдээлэл байхгүй.';
    }

    async function renderLivestock() {
      const request = ++livestockRequest;
      const params = new URLSearchParams({
        start_year: String(state.startYear),
        end_year: String(state.endYear)
      });
      if (state.aimags.length) params.set('aimags', state.aimags.join(','));
      else if (state.aimag !== 'ALL') params.set('aimag', state.aimag);
      if (state.year !== 'ALL') params.set('year', state.year);
      const status = document.getElementById('livestock-status');
      try {
        const { records, totals } = await fetchJson(`/api/livestock?${params}`);
        if (request !== livestockRequest) return;
        const labels = [...new Set(records.map(row => row.year))].sort((a, b) => a - b);
        const colors = { 'Адуу': '#f59e0b', 'Үхэр': '#14b8a6', 'Тэмээ': '#e879f9', 'Хонь': '#60a5fa', 'Ямаа': '#f87171' };
        const datasets = Object.entries(colors).map(([species, color]) => ({
          label: species,
          data: labels.map(year => records.find(row => row.year === year && row.species === species)?.thousand_heads ?? null),
          borderColor: color,
          backgroundColor: color,
          pointRadius: 3,
          tension: 0.2
        }));
        if (livestockChart) livestockChart.destroy();
        livestockChart = new Chart(document.getElementById('livestock-chart'), {
          type: 'line',
          data: { labels, datasets },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { labels: { color: '#f5f5f4' } } },
            scales: {
              x: { ticks: { color: '#d6c5ae' }, grid: { display: false } },
              y: { title: { display: true, text: 'Мянган толгой', color: '#d6c5ae' }, ticks: { color: '#d6c5ae' }, grid: { color: 'rgba(255,255,255,0.05)' } }
            }
          }
        });
        const table = document.getElementById('livestock-table');
        table.replaceChildren();
        const heads = value => value == null ? '—' : Math.round(value * 1000).toLocaleString();
        labels.slice().reverse().forEach(year => {
          const row = table.insertRow();
          const total = totals.find(item => item.year === year);
          const values = [year, total?.thousand_heads, ...Object.keys(colors).map(species =>
            records.find(item => item.year === year && item.species === species)?.thousand_heads
          )];
          values.forEach((value, index) => {
            const cell = row.insertCell();
            cell.className = 'p-2 border-t border-desert-border';
            cell.textContent = index === 0 ? String(value) : heads(value);
          });
        });
        const latest = totals.reduce((result, item) => !result || item.year > result.year ? item : result, null);
        status.textContent = latest
          ? `${latest.year} онд нийт ${heads(latest.thousand_heads)} толгой. Сарын шүүлт жилийн тооллогод нөлөөлөхгүй.`
          : 'Сонгосон хугацаанд малын тоо олдсонгүй.';
      } catch (error) {
        if (request !== livestockRequest) return;
        status.textContent = 'Малын тооллогын мэдээллийг ачаалж чадсангүй.';
        document.getElementById('livestock-table').replaceChildren();
        console.error('Livestock data loading failed:', error);
      }
    }

    async function renderCompareChart() {
      const request = ++compareRequest;
      const a = document.getElementById('compare-a').value;
      const b = document.getElementById('compare-b').value;
      if (!a || !b) {
        if (compareChart) { compareChart.destroy(); compareChart = null; }
        document.getElementById('compare-status').textContent = 'Хоёр аймаг сонгоно уу.';
        return;
      }

      let result;
      try {
        result = await fetchJson(`/api/qgis-land-comparison?aimags=${encodeURIComponent(`${a},${b}`)}`);
      } catch (error) {
        if (request === compareRequest) {
          if (compareChart) { compareChart.destroy(); compareChart = null; }
          document.getElementById('compare-status').textContent = 'Харьцуулах мэдээллийг ачаалж чадсангүй.';
        }
        console.error('Comparison data loading failed:', error);
        return;
      }
      if (request !== compareRequest) return;
      const valueA = result.records.find(row => row.aimag_name === a)?.degraded_area_sqkm ?? null;
      const valueB = result.records.find(row => row.aimag_name === b)?.degraded_area_sqkm ?? null;
      document.getElementById('compare-status').textContent = valueA === null || valueB === null ? 'Сонгосон аймгийн үнэлгээ байхгүй.' : '';

      const ctx = document.getElementById('compare-chart');
      if (compareChart) compareChart.destroy();
      compareChart = new Chart(ctx, {
        type: 'bar',
        data: {
          labels: ['QGIS суурь үнэлгээ'],
          datasets: [
            { label: aimagLabel(a), data: [valueA], backgroundColor: '#f59e0b', borderRadius: 4 },
            { label: aimagLabel(b), data: [valueB], backgroundColor: '#14b8a6', borderRadius: 4 }
          ]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { labels: { color: '#f5f5f4' } } },
          scales: {
            x: { ticks: { color: '#d6c5ae' }, grid: { display: false } },
            y: { title: { display: true, text: 'Доройтсон талбай (км²)', color: '#d6c5ae' }, ticks: { color: '#d6c5ae' }, grid: { color: 'rgba(255,255,255,0.05)' } }
          }
        }
      });
    }

    async function renderDatabaseTable() {
      const request = ++databaseRequest;
      const params = new URLSearchParams({
        start_year: String(state.startYear),
        end_year: String(state.endYear)
      });
      if (state.aimags.length) params.set('aimags', state.aimags.join(','));
      else if (state.aimag && state.aimag !== 'ALL') params.set('aimag', state.aimag);
      if (state.year && state.year !== 'ALL') params.set('year', String(state.year));
      if (state.month && state.month !== 'ALL') params.set('month', String(state.month));
      try {
        const { records } = await fetchJson(`/api/satellite-land?${params}`);
        if (request !== databaseRequest) return;
        databaseRows = records;
      } catch (error) {
        if (request !== databaseRequest) return;
        databaseRows = [];
        document.getElementById('data-table-body').textContent = 'Мэдээллийг ачаалж чадсангүй.';
        console.error('Database loading failed:', error);
        return;
      }
      databasePage = 1;
      applyDatabaseFilters();
    }

    function selectAimag(aimag) {
      state.aimag = aimag || 'ALL';
      state.aimags = [];
      state.regionName = '';
      document.getElementById('filter-aimag').value = state.aimag;
      document.getElementById('database-filter-aimag').value = state.aimag;
      refreshAtlas();
      renderDatabaseTable();
      renderAimagMap();
    }

    function selectRegion(aimags, regionName) {
      state.aimag = 'ALL';
      state.aimags = aimags;
      state.regionName = regionName;
      document.getElementById('filter-aimag').value = 'ALL';
      document.getElementById('database-filter-aimag').value = 'ALL';
      refreshAtlas();
      renderDatabaseTable();
      renderAimagMap();
    }

    function mapPoint([longitude, latitude]) {
      const [minX, minY, maxX, maxY] = aimagMapBounds;
      const width = 900;
      const height = 440;
      const scale = Math.min(width / (maxX - minX), height / (maxY - minY));
      const mapWidth = (maxX - minX) * scale;
      const mapHeight = (maxY - minY) * scale;
      const offsetX = (960 - mapWidth) / 2;
      const offsetY = (500 - mapHeight) / 2;
      return [
        offsetX + (longitude - minX) * scale,
        500 - offsetY - (latitude - minY) * scale
      ];
    }

    function geometryPath(geometry) {
      const polygons = geometry.type === 'Polygon' ? [geometry.coordinates] : geometry.coordinates;
      return polygons.map(rings => rings.map(ring => {
        return ring.map((point, index) => {
          const [x, y] = mapPoint(point);
          return `${index === 0 ? 'M' : 'L'}${x.toFixed(1)},${y.toFixed(1)}`;
        }).join(' ') + ' Z';
      }).join(' ')).join(' ');
    }

    function focusAimagMap(map, feature) {
      if (!feature) {
        map.setAttribute('viewBox', '0 0 960 500');
        return 1;
      }
      const polygons = feature.geometry.type === 'Polygon' ? [feature.geometry.coordinates] : feature.geometry.coordinates;
      const points = polygons.flat(2).map(mapPoint);
      const xs = points.map(point => point[0]);
      const ys = points.map(point => point[1]);
      const minX = Math.min(...xs), maxX = Math.max(...xs);
      const minY = Math.min(...ys), maxY = Math.max(...ys);
      const width = Math.max((maxX - minX) * 1.3, 80);
      const height = Math.max((maxY - minY) * 1.3, 50, width * 500 / 960);
      const viewWidth = Math.max(width, height * 960 / 500);
      map.setAttribute('viewBox', `${(minX + maxX - viewWidth) / 2} ${(minY + maxY - height) / 2} ${viewWidth} ${height}`);
      return viewWidth / 960;
    }

    function stopLandMap() {
      if (landMapTimer) clearInterval(landMapTimer);
      landMapTimer = null;
      const button = document.getElementById('land-map-play');
      button.textContent = '▶ Ээлжлэн үзүүлэх';
      button.setAttribute('aria-pressed', 'false');
    }

    function updateLandMapFrame() {
      const image = document.getElementById('land-map-image');
      if (!image || !landMapManifest) return;
      const year = Number(document.getElementById('land-map-year').value);
      if (!landMapManifest.years.includes(year)) {
        stopLandMap();
        document.getElementById('land-map-status').textContent = 'Сонгосон үеийн зураг байхгүй.';
        return;
      }
      image.setAttribute('href', `/static/land_status/${year}.png`);
      document.getElementById('land-map-status').textContent = '';
    }

    async function renderAimagMap() {
      const request = ++aimagMapRequest;
      try {
        const params = new URLSearchParams({
          start_year: String(state.startYear),
          end_year: String(state.endYear)
        });
        if (state.year && state.year !== 'ALL') params.set('year', String(state.year));
        if (state.month && state.month !== 'ALL') params.set('month', String(state.month));

        const result = await fetchJson(`/api/aimag-map?${params.toString()}`);
        if (request !== aimagMapRequest) return;
        aimagMapFeatures = result.features || [];
        aimagMapBounds = result.bounds;
        if (!aimagMapBounds || !aimagMapFeatures.length) {
          throw new Error('No aimag boundary features were returned');
        }

        if (!landMapManifest) {
          try {
            landMapManifestRequest ||= fetchJson('/static/land_status/manifest.json');
            landMapManifest = await landMapManifestRequest;
          } catch (error) {
            landMapManifestRequest = null;
            document.getElementById('land-map-status').textContent = 'Газрын доройтлын зураг ачаалагдсангүй.';
            console.error('Land map manifest loading failed:', error);
          }
        }
        if (request !== aimagMapRequest) return;
        document.querySelectorAll('.aimag-map').forEach(map => {
          map.replaceChildren();
          const focused = map.id === 'atlas-aimag-map' && !state.aimags.length && state.aimag !== 'ALL'
            ? aimagMapFeatures.find(feature => feature.name === state.aimag) : null;
          const labelScale = focusAimagMap(map, focused);
          if (map.id === 'atlas-aimag-map' && landMapManifest) {
            const selectedNames = state.aimags.length ? state.aimags : (state.aimag === 'ALL' ? [] : [state.aimag]);
            const clip = document.createElementNS('http://www.w3.org/2000/svg', 'clipPath');
            clip.setAttribute('id', 'land-map-clip');
            aimagMapFeatures.filter(feature => !selectedNames.length || selectedNames.includes(feature.name)).forEach(feature => {
              const boundary = document.createElementNS('http://www.w3.org/2000/svg', 'path');
              boundary.setAttribute('d', geometryPath(feature.geometry));
              boundary.setAttribute('clip-rule', 'evenodd');
              clip.appendChild(boundary);
            });
            map.appendChild(clip);
            const [west, south, east, north] = landMapManifest.bounds;
            const [x, y] = mapPoint([west, north]);
            const [right, bottom] = mapPoint([east, south]);
            const image = document.createElementNS('http://www.w3.org/2000/svg', 'image');
            image.id = 'land-map-image';
            image.setAttribute('x', x);
            image.setAttribute('y', y);
            image.setAttribute('width', right - x);
            image.setAttribute('height', bottom - y);
            image.setAttribute('preserveAspectRatio', 'none');
            image.setAttribute('clip-path', 'url(#land-map-clip)');
            image.setAttribute('pointer-events', 'none');
            image.addEventListener('error', () => {
              stopLandMap();
              document.getElementById('land-map-status').textContent = 'Газрын доройтлын зураг ачаалагдсангүй.';
            });
            map.appendChild(image);
            updateLandMapFrame();
          }
          aimagMapFeatures.forEach(feature => {
            const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
            path.setAttribute('d', geometryPath(feature.geometry));
            path.setAttribute('fill', map.id === 'atlas-aimag-map' && landMapManifest ? 'transparent' : '#6b7280');
            path.setAttribute('fill-rule', 'evenodd');
            const selected = state.aimag === feature.name || state.aimags.includes(feature.name);
            path.setAttribute('class', `aimag-map-path${selected ? ' selected' : ''}`);
            path.setAttribute('data-aimag', feature.name);
            path.setAttribute('tabindex', '0');
            path.setAttribute('role', 'button');
            path.setAttribute('aria-pressed', String(selected));
            path.setAttribute('aria-label', `${aimagLabel(feature.name)}: аймаг сонгох`);
            const title = document.createElementNS('http://www.w3.org/2000/svg', 'title');
            title.textContent = `${aimagLabel(feature.name)}: аймаг сонгох`;
            path.appendChild(title);
            map.appendChild(path);

            const [labelX, labelY] = mapPoint(feature.label);
            const label = document.createElementNS('http://www.w3.org/2000/svg', 'text');
            label.setAttribute('x', labelX.toFixed(1));
            label.setAttribute('y', labelY.toFixed(1));
            label.setAttribute('class', 'aimag-map-label');
            label.style.fontSize = `${11 * labelScale}px`;
            label.style.strokeWidth = `${2.5 * labelScale}px`;
            label.textContent = aimagLabel(feature.name);
            map.appendChild(label);
          });
        });
        const selectedLabel = state.regionName || (state.aimag === 'ALL' ? 'Бүх аймаг' : aimagLabel(state.aimag));
        document.getElementById('atlas-map-selected').textContent = selectedLabel;
        document.getElementById('database-map-selected').textContent = selectedLabel;
      } catch (error) {
        if (request !== aimagMapRequest) return;
        console.error('Aimag map loading failed:', error);
        document.querySelectorAll('.aimag-map').forEach(map => {
          map.replaceChildren();
          const message = document.createElementNS('http://www.w3.org/2000/svg', 'text');
          message.setAttribute('x', '480');
          message.setAttribute('y', '250');
          message.setAttribute('class', 'aimag-map-label');
          message.textContent = 'Аймгийн хил ачааллахад алдаа гарлаа.';
          map.appendChild(message);
        });
      }
    }

    function applyDatabaseFilters() {
      const query = document.getElementById('table-search').value.trim().toLocaleLowerCase();
      filteredDatabaseRows = databaseRows.filter(row =>
        [row.aimag_name, aimagLabel(row.aimag_name), row.year, row.period, row.degraded_area_sqkm]
          .some(value => String(value).toLocaleLowerCase().includes(query))
      );
      filteredDatabaseRows.sort((left, right) => {
        const a = left[databaseSort.column];
        const b = right[databaseSort.column];
        const comparison = typeof a === 'number' && typeof b === 'number'
          ? a - b
          : String(a).localeCompare(String(b), 'mn', { numeric: true, sensitivity: 'base' });
        return databaseSort.ascending ? comparison : -comparison;
      });
      renderDatabasePage();
    }

    function renderDatabasePage() {
      const body = document.getElementById('data-table-body');
      body.replaceChildren();

      const total = filteredDatabaseRows.length;
      const totalPages = Math.max(1, Math.ceil(total / databasePageSize));
      databasePage = Math.min(Math.max(databasePage, 1), totalPages);
      const start = (databasePage - 1) * databasePageSize;
      const pageRows = filteredDatabaseRows.slice(start, start + databasePageSize);

      if (pageRows.length === 0) {
        const row = body.insertRow();
        const cell = row.insertCell();
        cell.colSpan = 4;
        cell.className = 'p-6 text-center text-desert-400';
        cell.textContent = 'Тохирох өгөгдөл олдсонгүй.';
      } else {
        pageRows.forEach(record => {
          const row = body.insertRow();
          const values = [
            aimagLabel(record.aimag_name),
            record.year,
            record.period,
            `${Number(record.degraded_area_sqkm).toLocaleString()} км²`
          ];
          values.forEach((value, index) => {
            const cell = row.insertCell();
            cell.className = `p-3.5${index === 0 ? ' font-medium text-desert-100' : ''}${index === 3 ? ' font-mono text-accent-gold font-semibold' : ''}`;
            cell.textContent = String(value);
          });
          row.className = 'hover:bg-desert-card/80 transition';
        });
      }

      document.getElementById('table-count').textContent = `${total.toLocaleString()} мөр`;
      document.getElementById('pagination-info').textContent =
        `Үр дүн: ${total ? start + 1 : 0}-${Math.min(start + pageRows.length, total)} / нийт ${total.toLocaleString()}`;
      document.getElementById('page-number-display').textContent = `${databasePage} / ${totalPages}`;
      document.getElementById('btn-prev-page').disabled = databasePage === 1;
      document.getElementById('btn-next-page').disabled = databasePage === totalPages;
    }

    function sortDatabaseTable(column) {
      if (!['aimag_name', 'year', 'period', 'degraded_area_sqkm'].includes(column)) return;
      databaseSort = {
        column,
        ascending: databaseSort.column === column ? !databaseSort.ascending : true
      };
      databasePage = 1;
      applyDatabaseFilters();
    }

    function changeDatabasePage(offset) {
      databasePage += offset;
      renderDatabasePage();
    }

    function exportDatabaseCsv() {
      const columns = [
        ['aimag_name', 'Аймаг'],
        ['year', 'Он'],
        ['period', 'Хугацаа'],
        ['degraded_area_sqkm', 'Доройтсон талбай (км²)']
      ];
      const escapeCsv = value => `"${String(value ?? '').replaceAll('"', '""')}"`;
      const content = [
        columns.map(([, label]) => escapeCsv(label)).join(','),
        ...filteredDatabaseRows.map(row => columns.map(([key]) => escapeCsv(row[key])).join(','))
      ].join('\\r\\n');
      const url = URL.createObjectURL(new Blob(['\\uFEFF', content], { type: 'text/csv;charset=utf-8' }));
      const link = document.createElement('a');
      link.href = url;
      link.download = 'mongolia_land_degradation_aimags.csv';
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 0);
    }

    async function renderGeopackageLayers() {
      const status = document.getElementById('geopackage-status');
      const list = document.getElementById('geopackage-layers');
      try {
        const summary = await fetchJson('/api/geopackage');
        list.replaceChildren();
        if (!summary.layers.length) {
          status.textContent = 'Давхарга олдсонгүй';
          return;
        }
        summary.layers.forEach(layer => {
          const item = document.createElement('li');
          item.className = 'rounded-xl border border-desert-border/60 bg-desert-card px-4 py-3 flex items-center';
          const icon = document.createElement('i');
          icon.className = 'fa-solid fa-map text-accent-gold mr-2.5';
          const name = document.createElement('span');
          name.textContent = layer;
          item.append(icon, name);
          list.appendChild(item);
        });
        status.textContent = `${summary.count} давхарга`;
      } catch (error) {
        status.textContent = 'Давхаргыг уншиж чадсангүй';
        console.error('GeoPackage layer loading failed:', error);
      }
    }

    initDashboard();

    const omnogoviWeightingLabels = { expert: 'Шинжээчийн жин', equal: 'Тэнцүү жин', rank: 'Эрэмбэ' };
    const omnogoviNumber = (value, digits = 2) => (value === null || value === undefined || Number.isNaN(Number(value)))
      ? '—'
      : Number(value).toLocaleString('mn-MN', { maximumFractionDigits: digits });
    let omnogoviTabLoaded = false;

    function omnogoviErrorText(error) {
      return `Алдаа гарлаа: ${error.message}`;
    }

    async function fetchOmnogovi(url, options) {
      const response = await fetch(url, options);
      let body = null;
      try {
        body = await response.json();
      } catch (parseError) {
        body = null;
      }
      if (!response.ok) {
        const detail = body && body.detail;
        const message = typeof detail === 'string'
          ? detail
          : Array.isArray(detail) ? detail.map(item => item.msg).join('; ') : `HTTP ${response.status}`;
        throw new Error(message);
      }
      return body;
    }

    function addOmnogoviStat(container, label, value) {
      const card = document.createElement('div');
      card.className = 'bg-desert-card p-4 rounded-xl border border-desert-border/60';
      const valueEl = document.createElement('div');
      valueEl.className = 'text-lg font-bold text-accent-gold';
      valueEl.textContent = value;
      const labelEl = document.createElement('div');
      labelEl.className = 'text-[11px] text-desert-400 mt-1';
      labelEl.textContent = label;
      card.append(valueEl, labelEl);
      container.appendChild(card);
    }

    function initOmnogoviTab() {
      if (omnogoviTabLoaded) return;
      omnogoviTabLoaded = true;
      loadOmnogoviStatus();
      loadOmnogoviDatabase();
    }

    async function loadOmnogoviStatus() {
      const text = document.getElementById('omnogovi-status-text');
      const list = document.getElementById('omnogovi-status-list');
      text.textContent = 'Ачаалж байна…';
      list.replaceChildren();
      try {
        const data = await fetchOmnogovi('/api/omnogovi/status');
        const entries = Object.entries(data.files);
        entries.forEach(([name, present]) => {
          const item = document.createElement('li');
          item.className = 'rounded-xl border border-desert-border/60 bg-desert-card px-4 py-2.5 flex items-center justify-between';
          const label = document.createElement('span');
          label.textContent = name;
          const badge = document.createElement('span');
          badge.className = present ? 'text-emerald-400 font-semibold' : 'text-desert-400';
          badge.textContent = present ? 'Бэлэн' : 'Дутуу';
          item.append(label, badge);
          list.appendChild(item);
        });
        const readyCount = entries.filter(([, present]) => present).length;
        text.textContent = `${readyCount}/${entries.length} файл бэлэн`;
      } catch (error) {
        text.textContent = omnogoviErrorText(error);
        console.error('Omnogovi status failed:', error);
      }
    }

    let omnogoviRunRows = [];
    let omnogoviRunSort = { key: 'wlc_score', asc: false };

    function renderOmnogoviRunTable() {
      const body = document.getElementById('omnogovi-run-body');
      const sorted = [...omnogoviRunRows].sort((a, b) => {
        const av = a[omnogoviRunSort.key];
        const bv = b[omnogoviRunSort.key];
        if (av === null || av === undefined) return 1;
        if (bv === null || bv === undefined) return -1;
        const cmp = typeof av === 'boolean' ? Number(av) - Number(bv) : (av > bv ? 1 : av < bv ? -1 : 0);
        return omnogoviRunSort.asc ? cmp : -cmp;
      });
      body.replaceChildren();
      sorted.forEach(row => {
        const tr = document.createElement('tr');
        const pass = row.boolean_pass === null ? 'мэдээлэл байхгүй' : (row.boolean_pass ? 'Тийм' : 'Үгүй');
        [row.id, omnogoviNumber(row.wlc_score, 3), pass, omnogoviNumber(row.area_km2, 2)].forEach(value => {
          const td = document.createElement('td');
          td.className = 'p-3';
          td.textContent = value ?? 'мэдээлэл байхгүй';
          tr.appendChild(td);
        });
        body.appendChild(tr);
      });
    }

    document.querySelectorAll('[data-run-sort]').forEach(button => {
      button.addEventListener('click', () => {
        const key = button.dataset.runSort;
        omnogoviRunSort = { key, asc: omnogoviRunSort.key === key ? !omnogoviRunSort.asc : true };
        renderOmnogoviRunTable();
      });
    });

    async function runOmnogoviSuitability() {
      const button = document.getElementById('omnogovi-run-btn');
      const status = document.getElementById('omnogovi-run-status');
      const result = document.getElementById('omnogovi-run-result');
      button.disabled = true;
      status.textContent = 'Тооцоолж байна…';
      result.replaceChildren();
      document.getElementById('omnogovi-run-table-wrap').classList.add('hidden');
      document.getElementById('omnogovi-run-json-wrap').classList.add('hidden');
      try {
        const data = await fetchOmnogovi('/api/omnogovi/run', { method: 'POST' });
        const features = data.features || [];
        const scores = features.map(feature => feature.wlc_score).filter(score => score !== null);
        const meanScore = scores.length ? scores.reduce((sum, score) => sum + score, 0) / scores.length : null;
        const passCount = features.filter(feature => feature.boolean_pass === true).length;
        addOmnogoviStat(result, 'Судалгааны талбай (км²)', omnogoviNumber(data.study_area_km2, 1));
        addOmnogoviStat(result, 'Жингийн арга', omnogoviWeightingLabels[data.weighting] || data.weighting);
        addOmnogoviStat(result, 'Шалгуурын объект', omnogoviNumber(features.length, 0));
        addOmnogoviStat(result, 'Дундаж WLC оноо (0–1)', omnogoviNumber(meanScore, 3));
        if (data.boolean_and_criteria && data.boolean_and_criteria.length) {
          addOmnogoviStat(result, 'Босго шалгуур давсан объект', `${omnogoviNumber(passCount, 0)} / ${features.length}`);
        }
        omnogoviRunRows = features.map(feature => ({ ...feature, id: String(feature.id) }));
        renderOmnogoviRunTable();
        document.getElementById('omnogovi-run-table-wrap').classList.remove('hidden');
        document.getElementById('omnogovi-run-json').textContent = JSON.stringify(data, null, 2);
        document.getElementById('omnogovi-run-json-wrap').classList.remove('hidden');
        status.textContent = 'Тооцоолол дууслаа';
      } catch (error) {
        status.textContent = omnogoviErrorText(error);
        console.error('Omnogovi run failed:', error);
      } finally {
        button.disabled = false;
      }
    }

    async function loadOmnogoviDatabase() {
      const status = document.getElementById('omnogovi-db-status');
      const body = document.getElementById('omnogovi-db-body');
      const summary = document.getElementById('omnogovi-db-summary');
      status.textContent = 'Ачаалж байна…';
      body.replaceChildren();
      summary.replaceChildren();
      try {
        const data = await fetchOmnogovi('/api/omnogovi/database-suitability');
        const cellClass = 'p-3';
        data.aimags.forEach(row => {
          const isOmnogovi = row.aimag === 'Ömnögovi';
          const tr = document.createElement('tr');
          tr.className = isOmnogovi ? 'bg-accent-amber/10 font-semibold text-desert-100' : '';
          const values = [
            aimagLabel(row.aimag),
            omnogoviNumber(row.degradation_pct, 1),
            omnogoviNumber(row.desert_change_pct, 1),
            omnogoviNumber(row.fire_alerts_per_1000km2_yr, 2),
            omnogoviNumber(row.mining_ha, 0),
            omnogoviNumber(row.suitability, 3)
          ];
          values.forEach(value => {
            const td = document.createElement('td');
            td.className = cellClass;
            td.textContent = value;
            tr.appendChild(td);
          });
          body.appendChild(tr);
        });
        const omnogovi = data.omnogovi;
        if (omnogovi) {
          addOmnogoviStat(summary, 'Тохиромжтой байдал (0–1)', omnogoviNumber(omnogovi.suitability, 3));
          addOmnogoviStat(summary, 'Доройтол (%)', omnogoviNumber(omnogovi.degradation_pct, 1));
          addOmnogoviStat(summary, 'Цөлжилтийн өөрчлөлт (%)', omnogoviNumber(omnogovi.desert_change_pct, 1));
          addOmnogoviStat(summary, 'Галын дохио / 1000 км²·жил', omnogoviNumber(omnogovi.fire_alerts_per_1000km2_yr, 2));
          addOmnogoviStat(summary, 'Уул уурхай (га)', omnogoviNumber(omnogovi.mining_ha, 0));
        }
        status.textContent = `${data.aimags.length} аймгийн үнэлгээ`;
      } catch (error) {
        status.textContent = omnogoviErrorText(error);
        console.error('Omnogovi database suitability failed:', error);
      }
    }

    async function loadOmnogoviGdd(event) {
      event.preventDefault();
      const button = document.getElementById('omnogovi-gdd-btn');
      const status = document.getElementById('omnogovi-gdd-status');
      const result = document.getElementById('omnogovi-gdd-result');
      const params = new URLSearchParams({
        last_spring_frost: document.getElementById('omnogovi-spring').value,
        first_fall_frost: document.getElementById('omnogovi-fall').value,
        base: document.getElementById('omnogovi-base').value
      });
      button.disabled = true;
      status.textContent = 'Тооцоолж байна…';
      result.replaceChildren();
      try {
        const data = await fetchOmnogovi(`/api/omnogovi/gdd?${params}`);
        addOmnogoviStat(result, 'Өсөлтийн улирлын GDD (°C·өдөр)', omnogoviNumber(data.growing_season_gdd, 1));
        addOmnogoviStat(result, 'Суурь температур (°C)', omnogoviNumber(data.units.base_c, 1));
        addOmnogoviStat(result, 'Сүүлчийн хаварын хүйтэн', data.last_spring_frost);
        addOmnogoviStat(result, 'Эхний намрын хүйтэн', data.first_fall_frost);
        status.textContent = 'Тооцоолол дууслаа';
      } catch (error) {
        status.textContent = omnogoviErrorText(error);
        console.error('Omnogovi GDD failed:', error);
      } finally {
        button.disabled = false;
      }
    }

    document.getElementById('omnogovi-run-btn').addEventListener('click', runOmnogoviSuitability);
    document.getElementById('omnogovi-gdd-form').addEventListener('submit', loadOmnogoviGdd);
  </script>

</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def serve_frontend():
    return HTML_PAGE


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
