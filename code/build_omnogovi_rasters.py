"""Build aligned Omnogovi (Ömnögovi) raster inputs on one CRS and grid.

Usage:
    python code/build_omnogovi_rasters.py <dem_tile_dir>

<dem_tile_dir> holds the Copernicus DEM GLO-30 one-degree GeoTIFFs named
Copernicus_DSM_COG_10_N{lat}_00_E{lon}_00_DEM.tif (see data/omnogovi/README.md).
Trends.Earth SDG 15.3.1 is read over HTTP (/vsicurl) from the public GCS bucket.
"""

import math
import sys
import tempfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from rasterio.windows import Window, from_bounds
from whitebox import WhiteboxTools

ROOT = Path(__file__).resolve().parent.parent
GPKG = ROOT / "database" / "mongolia_desert_db.gpkg"
OUT = ROOT / "data" / "omnogovi"
CRS = "EPSG:32648"
CELL = 90.0
NODATA_F = -9999.0
NODATA_U8 = 255
TRENDS_URL = (
    "/vsicurl/https://storage.googleapis.com/trendsearth-public/"
    "unccd_reporting/2016-2023/TrendsEarth_SDG15.3.1_2000-2023_Trends.Earth.tif"
)


def load_boundary():
    aimags = gpd.read_file(GPKG, layer="mongolia_aimags")
    omnogovi = aimags[aimags["name"] == "Ömnögovi"]
    if len(omnogovi) != 1:
        raise SystemExit(f"Expected one Ömnögovi feature, found {len(omnogovi)}")
    return omnogovi.to_crs(CRS)


def target_grid(bounds):
    xmin, ymin, xmax, ymax = bounds
    x0 = math.floor(xmin / CELL) * CELL
    y0 = math.ceil(ymax / CELL) * CELL
    width = math.ceil((xmax - x0) / CELL)
    height = math.ceil((y0 - ymin) / CELL)
    transform = from_origin(x0, y0, CELL, CELL)
    return transform, width, height


def write_raster(path, arr, transform, nodata, dtype, predictor=True, scale=None):
    profile = {
        "driver": "GTiff",
        "height": arr.shape[0],
        "width": arr.shape[1],
        "count": 1,
        "dtype": dtype,
        "crs": CRS,
        "transform": transform,
        "nodata": nodata,
        "compress": "deflate",
        "tiled": True,
        "blockxsize": 256,
        "blockysize": 256,
    }
    if predictor and np.dtype(dtype).kind == "f":
        profile["predictor"] = 3
    with rasterio.open(path, "w", **profile) as dst:
        dst.write(arr, 1)
        if scale is not None:
            dst.scales = (scale,)


def build_dem(tile_dir, transform, width, height, inside):
    canvas = np.full((height, width), NODATA_F, dtype=np.float32)
    for tif in sorted(Path(tile_dir).glob("Copernicus_DSM_COG_10_*_DEM.tif")):
        with rasterio.open(tif) as src:
            tmp = np.full((height, width), NODATA_F, dtype=np.float32)
            reproject(
                source=rasterio.band(src, 1),
                destination=tmp,
                src_nodata=src.nodata,
                dst_nodata=NODATA_F,
                dst_transform=transform,
                dst_crs=CRS,
                resampling=Resampling.average,
            )
        fill = (canvas == NODATA_F) & (tmp != NODATA_F)
        canvas[fill] = tmp[fill]
    canvas[~inside] = NODATA_F
    return canvas


def horn_slope_deg(dem):
    z = np.where(dem == NODATA_F, np.nan, dem.astype(np.float64))
    a, b, c = z[:-2, :-2], z[:-2, 1:-1], z[:-2, 2:]
    d, f = z[1:-1, :-2], z[1:-1, 2:]
    g, h, i = z[2:, :-2], z[2:, 1:-1], z[2:, 2:]
    dzdx = ((c + 2 * f + i) - (a + 2 * d + g)) / (8 * CELL)
    dzdy = ((g + 2 * h + i) - (a + 2 * b + c)) / (8 * CELL)
    slope = np.full(dem.shape, np.nan)
    slope[1:-1, 1:-1] = np.degrees(np.arctan(np.hypot(dzdx, dzdy)))
    return np.where(np.isnan(slope), NODATA_F, slope).astype(np.float32)


def twi(dem, slope_deg, scratch, inside):
    dem_path = scratch / "dem.tif"
    filled_path = scratch / "dem_filled.tif"
    sca_path = scratch / "sca.tif"
    wbt = WhiteboxTools()
    wbt.verbose = False
    wbt.fill_depressions(str(dem_path), str(filled_path))
    wbt.d8_flow_accumulation(
        str(filled_path), str(sca_path), out_type="specific contributing area"
    )
    with rasterio.open(sca_path) as src:
        sca = src.read(1).astype(np.float64)
    tan_beta = np.tan(np.radians(np.where(slope_deg == NODATA_F, np.nan, slope_deg)))
    tan_beta = np.clip(tan_beta, 1e-3, None)
    index = np.log(np.clip(sca, 1e-6, None) / tan_beta)
    index = np.where(inside & (slope_deg != NODATA_F), index, NODATA_F)
    return index.astype(np.float32)


def build_trends(transform, width, height, inside, bounds_wgs):
    with rasterio.open(TRENDS_URL) as src:
        w = from_bounds(*bounds_wgs, src.transform).round_offsets().round_lengths()
        w = w.intersection(Window(0, 0, src.width, src.height))
        out = {}
        for band, name, valid in [
            (1, "omnogovi_desert_baseline_2015", (-1, 0, 1)),
            (9, "omnogovi_desert_status_2019", range(1, 8)),
            (14, "omnogovi_desert_status_2023", range(1, 8)),
        ]:
            raw = src.read(band, window=w)
            raw_transform = src.window_transform(w)
            resampled = np.full((height, width), -32768, dtype=np.int16)
            reproject(
                source=raw,
                destination=resampled,
                src_transform=raw_transform,
                src_crs=src.crs,
                src_nodata=src.nodata,
                dst_nodata=-32768,
                dst_transform=transform,
                dst_crs=CRS,
                resampling=Resampling.nearest,
            )
            is_valid = np.isin(resampled, list(valid)) & inside
            if band == 1:
                degraded = resampled == -1
            else:
                degraded = np.isin(resampled, [1, 2, 3])
            binary = np.where(is_valid, degraded.astype(np.uint8), NODATA_U8).astype(np.uint8)
            out[name] = binary
    return out


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    tile_dir = Path(sys.argv[1])
    OUT.mkdir(parents=True, exist_ok=True)

    boundary = load_boundary()
    boundary.to_file(OUT / "omnogovi_boundary.geojson", driver="GeoJSON")

    transform, width, height = target_grid(boundary.total_bounds)
    inside = geometry_mask(
        boundary.geometry, out_shape=(height, width), transform=transform, invert=True
    )

    dem = build_dem(tile_dir, transform, width, height, inside)
    dem_i16 = np.where(dem == NODATA_F, -32768, np.round(dem)).astype(np.int16)
    write_raster(OUT / "omnogovi_dem.tif", dem_i16, transform, -32768, "int16")

    slope = horn_slope_deg(dem)
    slope_i16 = np.where(slope == NODATA_F, -32768, np.round(slope * 100)).astype(np.int16)
    write_raster(OUT / "omnogovi_slope.tif", slope_i16, transform, -32768, "int16", scale=0.01)

    scratch = Path(tempfile.mkdtemp(prefix="omnogovi_"))
    write_raster(scratch / "dem.tif", dem, transform, NODATA_F, "float32", predictor=False)
    wet = twi(dem, slope, scratch, inside)
    wet_i16 = np.where(wet == NODATA_F, -32768, np.round(wet * 100)).astype(np.int16)
    write_raster(OUT / "omnogovi_wetness.tif", wet_i16, transform, -32768, "int16", scale=0.01)

    b = boundary.to_crs(4326).total_bounds
    for name, arr in build_trends(transform, width, height, inside, b.tolist()).items():
        write_raster(OUT / f"{name}.tif", arr, transform, NODATA_U8, "uint8")


if __name__ == "__main__":
    main()
