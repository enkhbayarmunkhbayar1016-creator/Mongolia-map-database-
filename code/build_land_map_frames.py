"""Create display-only classified frames from the Trends.Earth status raster."""

import argparse
import json
from pathlib import Path

import numpy as np
from osgeo import gdal, ogr, osr

gdal.UseExceptions()
ogr.UseExceptions()

FRAMES = [
    (2015, "SDG Indicator 15.3.1 for baseline (2000-2015)", [-1], [-1, 0, 1]),
    (2019, "SDG Indicator 15.3.1 status in 2019 (compared to 2000-2015 baseline)", [1, 2, 3], [1, 2, 3, 4, 5, 6, 7]),
    (2023, "SDG Indicator 15.3.1 status in 2023 (compared to 2000-2015 baseline)", [1, 2, 3], [1, 2, 3, 4, 5, 6, 7]),
]


def build(raster_path, boundaries_path, output_dir):
    raster = gdal.Open(str(raster_path))
    if raster.RasterCount != len(FRAMES):
        raise ValueError("Expected the three baseline and status bands")
    if [raster.GetRasterBand(i).GetDescription() for i in range(1, 4)] != [f[1] for f in FRAMES]:
        raise ValueError("Unexpected Trends.Earth bands")
    wgs84 = osr.SpatialReference()
    wgs84.ImportFromEPSG(4326)
    wgs84.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    if not raster.GetSpatialRef() or not raster.GetSpatialRef().IsSame(wgs84):
        raise ValueError("Expected a WGS84 raster")
    transform = raster.GetGeoTransform()
    if transform[2] != 0 or transform[4] != 0 or transform[1] <= 0 or transform[5] >= 0:
        raise ValueError("Expected a north-up raster")
    width = min(raster.RasterXSize, 3000)
    height = round(raster.RasterYSize * width / raster.RasterXSize)
    dx = transform[1] * raster.RasterXSize / width
    dy = transform[5] * raster.RasterYSize / height
    display_transform = (transform[0], dx, 0, transform[3], 0, dy)

    boundary_data = ogr.Open(str(boundaries_path))
    boundary_layer = boundary_data.GetLayer()
    if boundary_layer.GetFeatureCount() != 22 or not boundary_layer.GetSpatialRef().IsSame(wgs84):
        raise ValueError("Expected 22 WGS84 provincial boundaries")
    mask = gdal.GetDriverByName("MEM").Create("", width, height, 1, gdal.GDT_Byte)
    mask.SetProjection(raster.GetProjection())
    mask.SetGeoTransform(display_transform)
    gdal.RasterizeLayer(mask, [1], boundary_layer, burn_values=[1])
    within = mask.ReadAsArray() == 1

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    colors = gdal.ColorTable()
    colors.SetColorEntry(0, (0, 0, 0, 0))
    colors.SetColorEntry(1, (217, 95, 59, 255))
    colors.SetColorEntry(2, (95, 128, 108, 255))
    for band_number, (year, _, degraded, valid) in enumerate(FRAMES, 1):
        values = raster.GetRasterBand(band_number).ReadAsArray(buf_xsize=width, buf_ysize=height)
        classes = np.zeros(values.shape, dtype=np.uint8)
        classes[within & np.isin(values, valid)] = 2
        classes[within & np.isin(values, degraded)] = 1
        frame = gdal.GetDriverByName("MEM").Create("", width, height, 1, gdal.GDT_Byte)
        frame.GetRasterBand(1).WriteArray(classes)
        frame.GetRasterBand(1).SetRasterColorTable(colors)
        frame.GetRasterBand(1).SetRasterColorInterpretation(gdal.GCI_PaletteIndex)
        result = gdal.GetDriverByName("PNG").CreateCopy(str(output_dir / f"{year}.png"), frame)
        result = None

    manifest = {
        "bounds": [transform[0], transform[3] + dy * height, transform[0] + dx * width, transform[3]],
        "width": width,
        "height": height,
        "years": [frame[0] for frame in FRAMES],
    }
    (output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raster", type=Path)
    parser.add_argument("boundaries", type=Path)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    build(args.raster, args.boundaries, args.output_dir)
