"""Aggregate the Trends.Earth indicator raster by geoBoundaries MNG ADM1."""

import argparse
import json
from pathlib import Path

import numpy as np
from osgeo import gdal, ogr
from pyproj import Geod

gdal.UseExceptions()
ogr.UseExceptions()

NAMES = {
    "Arkhangai": "Arhangay", "Bayankhongor": "Bayanhongor",
    "Övörkhangai": "Övörhangay", "Bayan-Ölgii": "Bayan-Ölgiy",
    "Govi-Altai": "Govi-Altay", "Zavkhan": "Dzavhan", "Uvs": "Uvs",
    "Khovd": "Hovd", "Bulgan": "Bulgan", "Orkhon": "Orhon",
    "Hovsgel": "Hövsgöl", "Darkhan-Uul": "Darhan-Uul", "Selenge": "Selenge",
    "Töv": "Töv", "Dornod": "Dornod", "Sükhbaatar": "Sühbaatar",
    "Khentii": "Hentiy", "Govisumber": "Govĭ-Sümber",
    "Dornogovi": "Dornogovi", "Dundgovi": "Dundgovi",
    "Ömnögovi": "Ömnögovi", "Ulaanbaatar": "Ulaanbaatar",
}
PERIODS = [
    (2015, "2000–2015"),
    (2019, "2000–2015 суурьтай, 2019"),
    (2023, "2000–2015 суурьтай, 2023"),
]


def aggregate_regions(raster, boundaries_path, band_classes):
    transform = raster.GetGeoTransform()
    if transform[2] != 0 or transform[4] != 0:
        raise ValueError("Rotated raster is unsupported")
    boundaries = ogr.Open(str(boundaries_path))
    layer = boundaries.GetLayer()
    if layer.GetFeatureCount() != len(NAMES):
        raise ValueError("Unexpected boundary count")

    memory = ogr.GetDriverByName("Memory").CreateDataSource("")
    features = memory.CreateLayer("regions", srs=layer.GetSpatialRef(), geom_type=ogr.wkbMultiPolygon)
    features.CreateField(ogr.FieldDefn("code", ogr.OFTInteger))
    codes = {}
    for feature in layer:
        name = feature.GetField("shapeName")
        if name not in NAMES or NAMES[name] in codes.values():
            raise ValueError(f"Unexpected boundary name: {name}")
        code = len(codes) + 1
        codes[code] = NAMES[name]
        copy = ogr.Feature(features.GetLayerDefn())
        copy.SetField("code", code)
        copy.SetGeometry(feature.GetGeometryRef())
        features.CreateFeature(copy)

    mask = gdal.GetDriverByName("MEM").Create("", raster.RasterXSize, raster.RasterYSize, 1, gdal.GDT_Byte)
    mask.SetGeoTransform(transform)
    mask.SetProjection(raster.GetProjection())
    gdal.RasterizeLayer(mask, [1], features, options=["ATTRIBUTE=code"])
    geod = Geod(ellps="WGS84")
    totals = np.zeros((len(band_classes), len(codes) + 1, 2), dtype=np.float64)
    for y in range(0, raster.RasterYSize, 256):
        height = min(256, raster.RasterYSize - y)
        regions = mask.GetRasterBand(1).ReadAsArray(0, y, raster.RasterXSize, height)
        latitudes = transform[3] + (np.arange(y, y + height) * transform[5])
        areas = np.array([
            abs(geod.polygon_area_perimeter(
                [0, transform[1], transform[1], 0],
                [lat, lat, lat + transform[5], lat + transform[5]],
            )[0]) / 1_000_000 for lat in latitudes
        ])
        weights = np.broadcast_to(areas[:, None], regions.shape)
        for index, (band_number, valid_classes, degraded_classes) in enumerate(band_classes):
            values = raster.GetRasterBand(band_number).ReadAsArray(0, y, raster.RasterXSize, height)
            valid = (regions > 0) & np.isin(values, valid_classes)
            degraded = valid & np.isin(values, degraded_classes)
            totals[index, :, 0] += np.bincount(regions[valid], weights=weights[valid], minlength=len(codes) + 1)
            totals[index, :, 1] += np.bincount(regions[degraded], weights=weights[degraded], minlength=len(codes) + 1)
    return codes, totals


def build(raster_path, boundaries_path, output_path):
    raster = gdal.Open(str(raster_path))
    if raster.RasterCount != 3 or raster.GetProjection() == "":
        raise ValueError("Expected a three-band georeferenced raster")
    expected_bands = [
        "SDG Indicator 15.3.1 for baseline (2000-2015)",
        "SDG Indicator 15.3.1 status in 2019 (compared to 2000-2015 baseline)",
        "SDG Indicator 15.3.1 status in 2023 (compared to 2000-2015 baseline)",
    ]
    if [raster.GetRasterBand(i).GetDescription() for i in range(1, 4)] != expected_bands:
        raise ValueError("Expected Trends.Earth baseline and 2019/2023 status bands")
    codes, totals = aggregate_regions(raster, boundaries_path, [
        (1, [-1, 0, 1], [-1]),
        (2, [1, 2, 3, 4, 5, 6, 7], [1, 2, 3]),
        (3, [1, 2, 3, 4, 5, 6, 7], [1, 2, 3]),
    ])
    records = []
    for index, (year, period) in enumerate(PERIODS):
        for code, name in codes.items():
            valid, degraded = totals[index, code]
            if valid <= 0:
                raise ValueError(f"No valid data for {name} in {year}")
            records.append({
                "aimag_name": name, "year": year, "period": period,
                "valid_area_sqkm": round(float(valid), 2),
                "degraded_area_sqkm": round(float(degraded), 2),
                "degraded_percent": round(float(100 * degraded / valid), 2),
            })
    output = {
        "source": "Zvoleff et al., Trends.Earth SDG Indicator 15.3.1 Datasets, version 1.2",
        "source_url": "https://doi.org/10.5281/zenodo.17514520",
        "license": "CC BY 4.0",
        "boundaries": "geoBoundaries MNG ADM1, OpenStreetMap and Wambacher, 2017, ODbL 1.0",
        "boundaries_url": "https://www.geoboundaries.org/",
        "method": "Band 1 baseline degradation (-1); bands 9 and 14 status degradation (1 persistent, 2 recent, 3 baseline); pixel-center rasterization; WGS84 geodesic pixel areas; no-data excluded.",
        "records": records,
    }
    Path(output_path).write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raster", type=Path)
    parser.add_argument("boundaries", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.raster, args.boundaries, args.output)
