"""Aggregate the SDG baseline displayed in the supplied QGIS project."""

import argparse
import json
from pathlib import Path

from osgeo import gdal, osr

from build_satellite_land import aggregate_regions

gdal.UseExceptions()


def build(raster_path, band_key_path, boundaries_path, output_path):
    with Path(band_key_path).open(encoding="utf-8") as file:
        bands = json.load(file)["bands"]
    expected = [
        (0, "SDG 15.3.1 Indicator", 2001, 2012),
        (1, "Land Productivity Dynamics (from Trends.Earth)", 2001, 2012),
        (2, "Land cover (degradation)", 2001, 2022),
        (7, "Soil organic carbon (degradation)", 2001, 2022),
    ]
    for index, name, start, end in expected:
        band = bands[index]
        metadata = band["metadata"]
        if (band["name"] != name or metadata.get("period") != "baseline"
                or metadata.get("year_initial") != start or metadata.get("year_final") != end):
            raise ValueError(f"Unexpected QGIS band metadata: {name}")

    raster = gdal.Open(str(raster_path))
    if raster.GetRasterBand(1).GetDescription() != "SDG_15_3_1_Indicator_2001_2012":
        raise ValueError("Expected the QGIS project's SDG baseline band")
    wgs84 = osr.SpatialReference()
    wgs84.ImportFromEPSG(4326)
    wgs84.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    if not raster.GetSpatialRef() or not raster.GetSpatialRef().IsSame(wgs84):
        raise ValueError("Expected a WGS84 raster")
    codes, totals = aggregate_regions(raster, boundaries_path, [(1, [-1, 0, 1], [-1])])
    records = []
    for code, name in codes.items():
        valid, degraded = totals[0, code]
        if valid <= 0:
            raise ValueError(f"No valid data for {name}")
        records.append({
            "aimag_name": name,
            "valid_area_sqkm": round(float(valid), 2),
            "degraded_area_sqkm": round(float(degraded), 2),
        })
    output = {
        "source": "QGIS project database.qgz, Trends.Earth SDG 15.3.1 baseline",
        "productivity_period": "2001–2012",
        "land_cover_and_soil_carbon_period": "2001–2022",
        "boundaries": "geoBoundaries MNG ADM1, OpenStreetMap and Wambacher, 2017, ODbL 1.0",
        "method": "SDG band 1: -1 degraded, 0 stable, 1 improved; pixel-center rasterization; WGS84 geodesic pixel areas; no-data excluded.",
        "records": records,
    }
    Path(output_path).write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raster", type=Path)
    parser.add_argument("band_key", type=Path)
    parser.add_argument("boundaries", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.raster, args.band_key, args.boundaries, args.output)
