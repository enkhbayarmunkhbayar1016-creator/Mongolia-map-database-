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
