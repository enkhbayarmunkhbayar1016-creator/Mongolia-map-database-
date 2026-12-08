# Omnogovi suitability inputs

Place the Omnogovi source files in this folder. The routes in
`app/api/omnogovi_routes.py` read them; no values are generated or assumed.
Missing files return HTTP 404 with the list of absent names.

## Expected files

| File | Contents | Requirements |
|---|---|---|
| `study_area.geojson` | Omnogovi aimag boundary (polygon) | Projected CRS in metres (e.g. a UTM zone). Areas are reported in km2. |
| `criteria.geojson` | Criteria per polygon, one numeric attribute column per criterion | Same CRS as the study area, or it is reprojected. Attribute names must match `config.json`. |
| `config.json` | Reclass rules, weights and optional exclusions | See schema below. |
| `temperature_daily.csv` | Daily temperatures for the GDD endpoint | Columns `date` (YYYY-MM-DD), `tmax`, `tmin` in degrees Celsius. |
| Exclusion layers (optional) | e.g. protected areas, wells, roads | Any vector format GeoPandas reads, with a CRS. Named in `config.json`. |

## `config.json` schema

```json
{
  "weighting": "expert",
  "criteria": {
    "slope_deg": {
      "reclass": {"type": "linear", "low": 0, "high": 15, "increasing": false},
      "weight": 0.4
    },
    "forage_index": {
      "reclass": {"type": "threshold", "threshold": 0.3},
      "weight": 0.6
    }
  },
  "rank_order": ["forage_index", "slope_deg"],
  "exclusions": ["protected_areas.geojson"],
  "exclusion_buffers": [{"file": "wells.geojson", "distance_m": 1000}]
}
```

- `weighting`: `expert` (normalizes the `weight` values), `equal`, or `rank`
  (uses `rank_order`, the first entry being the most important).
- `reclass.type`: `threshold` (binary step), `linear` (fuzzy ramp between
  `low` and `high`), `triangle` (`a`, `b`, `c`), or `classes` (`breaks` and
  `scores`, one more score than breaks; lower bounds inclusive).
- `exclusion_buffers`: each feature is buffered by `distance_m` metres
  *before* clipping to the study area, then erased from it.

## Endpoints

- `GET /api/omnogovi/status`: which expected files are present.
- `POST /api/omnogovi/run`: WLC scores per criterion feature, boolean AND of
  threshold criteria, and areas in km2.
- `GET /api/omnogovi/gdd?last_spring_frost=YYYY-MM-DD&first_fall_frost=YYYY-MM-DD&base=10`:
  growing degree-days (C*day) between the frost dates, plus monthly and annual totals.

## Generated raster inputs

Built by `code/build_omnogovi_rasters.py` from the sources below. Re-run with
`python code/build_omnogovi_rasters.py <dem_tile_dir>` after downloading the DEM tiles.

**Common grid for every raster:** EPSG:32648 (WGS 84 / UTM zone 48N), 90 m
cells, 7737 × 4454 pixels, origin (left, top) = (54540, 5004630) m, extent
X 54540–750870, Y 4603770–5004630 m. Every output is clipped to the Ömnögovi
polygon; cells outside it are nodata.

| File | Type / nodata | Content |
|---|---|---|
| `omnogovi_boundary.geojson` | Vector, EPSG:32648 | Ömnögovi aimag polygon (1 feature). |
| `omnogovi_dem.tif` | int16, −32768 | Elevation, m. |
| `omnogovi_slope.tif` | int16 ×0.01, −32768 | Slope, degrees (Horn). Multiply stored values by 0.01. |
| `omnogovi_wetness.tif` | int16 ×0.01, −32768 | Topographic wetness index ln(a/tan β), dimensionless. Multiply by 0.01. |
| `omnogovi_desert_baseline_2015.tif` | uint8, 255 | 1 = degraded, 0 = non-degraded, 2000–2015 baseline (SDG 15.3.1). |
| `omnogovi_desert_status_2019.tif` | uint8, 255 | 1 = degraded (status codes 1–3), 0 = not, 2019 vs baseline. |
| `omnogovi_desert_status_2023.tif` | uint8, 255 | 1 = degraded (status codes 1–3), 0 = not, 2023 vs baseline. |

The int16 slope and wetness rasters store `round(value × 100)`. Rasterio and
GDAL report the 0.01 scale in the dataset metadata, but reading the band does
not apply it automatically.

### Sources and retrieval

- **Boundary:** `database/mongolia_desert_db.gpkg`, layer `mongolia_aimags`
  (EPSG:4326, 22 aimags). Feature `name = "Ömnögovi"`, `adm1_code = MNG-3298`,
  `ne_id = 1159315395`. The layer is built in `code/download_aimags.py` from
  Natural Earth `world_provinces` (admin = Mongolia). Retrieved 2026-12-08.
- **DEM:** Copernicus DEM GLO-30, AWS Open Data bucket `copernicus-dem-30m`.
  Tiles `https://copernicus-dem-30m.s3.eu-central-1.amazonaws.com/Copernicus_DSM_COG_10_N{lat}_00_E{lon}_00_DEM/Copernicus_DSM_COG_10_N{lat}_00_E{lon}_00_DEM.tif`
  for N41–N45 × E99–E108 (50 tiles, all retrieved 2026-12-08, none failed).
  The product is a digital **surface** model (includes vegetation and buildings),
  not bare earth. Over the Gobi it is mostly bare ground, but slope and wetness
  reflect the surface model. Licence: Copernicus DEM, free use with attribution.
- **Desertification (spatial):** Trends.Earth SDG 15.3.1,
  `https://storage.googleapis.com/trendsearth-public/unccd_reporting/2016-2023/TrendsEarth_SDG15.3.1_2000-2023_Trends.Earth.tif`
  (EPSG:4326, about 250 m). Bands 1 (baseline 2000–2015), 9 (status 2019) and
  14 (status 2023). Read by window and resampled to 90 m with nearest-neighbour,
  so no detail finer than the source is added. Mapping follows the atlas
  README: baseline −1 = degraded; status 1–3 = degraded; valid codes only.
  Dataset DOI 10.5281/zenodo.17514520, CC BY 4.0. Retrieved 2026-12-08.
  Check against the published aimag values in `database/trends_earth_land_degradation.json`:
  2015 2.83 %, 2019 2.90 %, 2023 18.44 % degraded. The rasters give 2.9 %, 2.97 % and 18.31 % of valid cells.

### Tabular or unsuitable sources (not rasterised)

- `database/Mongolia_Yearly_Aimag_Desertification.xlsx`: Ömnögovi desert area in km², 2002–2022, aimag level only. The annual
  increments are constant (about 11.87 km² per year), which suggests interpolation. Its provenance is not documented in the repo, so the values should not be treated as measurements. No spatial pattern is available.
- `database/desertification_2020.json`: aimag level, Arkhangai only. Not usable for Ömnögovi.
- `database/nso_forest_fires.json` (NSO table DT_NSO_2400_005V1, updated 2025-06-25):
  annual forest and wildland fire counts by aimag. **Ömnögovi is not a category in this table**,
  so no fire input is produced. The data are counts, not burned area, and have no spatial component.
- `database/mongolia_desert_db.gpkg` layers `mongolia_degraded_areas`, `desert_areas_ranked` and `degraded_with_aimags`:
  spatial polygons with no source metadata in the repo, and `degraded_with_aimags` assigns only 142,800 of 396,059 polygons to an aimag. Ömnögovi
  totals 1,484 km² there, against 4,648 km² in the Trends.Earth 2015 figure. These layers were **not** used.
- The two uploaded images are not data sources (one has no coordinates, one is a watermarked stock photo).

### Module compatibility

The routes above read `study_area.geojson` and `criteria.geojson`, not these
rasters. Zonal statistics (or a rasterised criteria table) are needed before the
model can consume these layers. This work did not change the module.
