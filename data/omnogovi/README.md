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

## Database-driven suitability (no uploaded files needed)

`GET /api/omnogovi/database-suitability` builds aimag-level criteria from the
repo's `database/` files and returns Ömnögovi's result plus a ranking of all
aimags. Criteria, units and thresholds are in `app/services/omnogovi_criteria.py`:

| Criterion | Source | Reclass (suitability 1 = best) | Weight |
|---|---|---|---|
| `degradation_pct` | `trends_earth_land_degradation.json`, latest period | linear 0% → 1, 20% → 0 | 0.30 |
| `desert_change_pct` | `mongolia_desert_monthly_aimags.csv`, 2002 → 2022 mean | linear 0% → 1, 50% → 0 | 0.25 |
| `fire_alerts_per_1000km2_yr` | `data/omnogovi/viirs_alerts__count.csv` (VIIRS alerts, confidence n/h), mean of 2021–2025 per 1000 km2 of valid area | <0.25 → 1, 0.25–1.0 → 0.5, ≥1.0 → 0 | 0.25 |
| `mining_ha` | `mrpam_mining_work_area.json`, latest year | <100 → 1, 100–500 → 0.5, ≥500 → 0 | 0.20 |

Caveats:
- The thresholds are documented assumptions for review, not source values.
- Fire density comes only from the VIIRS file, which covers Ömnögovi; the NSO
  forest-fire JSON is not used because it has no Ömnögovi record and its unit
  (occurrences, no area) does not match.
- In `mongolia_desert_monthly_aimags.csv` every aimag has the same 2002 → 2022
  ratio (1.1596), so `desert_change_pct` does not separate aimags.
- `desertification_2020.json` covers only Arhangay and
  `Mongolia_Yearly_Aimag_Desertification.xlsx` needs `openpyxl` (not installed),
  so neither is used.

## Fire alert data (Ömnögovi)

Files copied from `Alertes d'incendie historiques en Ömnögovi, Mongolia`
(original names kept):

- `viirs_alerts__count.csv`: weekly VIIRS fire alert counts with columns
  `alert__week`, `alert__year`, `alert__count`, `confidence__cat` (`h`, `n`, `l`).
  Coverage: 2012 to 2026 week 47 (2026 is partial).
- `metadata.csv`: dataset metadata. Source: Global Nature Watch / Resource Watch
  (GFW fire alerts, VIIRS). Downloaded 2026-12-08; range 2000-01-01 to 2026-12-07.
- `adm1_metadata.csv`: aimag IDs. Ömnögovi is `adm1__id` 15.
- `adm2_metadata.csv`: district-level IDs (e.g. Dalanzadgad), not used by the model.

What the counts mean: each row is a count of satellite fire alert detections,
not burned area. The model does not convert them to hectares or km2.

How the model uses them: confidence `l` (low) is excluded; `n` and `h` are
summed per year. The criterion is the mean over 2021–2025 (2026 excluded as
partial, and years with no rows count as zero), divided by Ömnögovi's valid
area from Trends.Earth (164,132.34 km2) and multiplied by 1000 to give alerts
per 1000 km2 per year. Reclass: <0.25 → 1, 0.25–1.0 → 0.5, ≥1.0 → 0. The
thresholds are documented assumptions for review.

## Endpoints

- `GET /api/omnogovi/database-suitability`: desertification, fire and mining
  criteria per aimag, with Ömnögovi's result.
- `GET /api/omnogovi/status`: which expected files are present.
- `POST /api/omnogovi/run`: WLC scores per criterion feature, boolean AND of
  threshold criteria, and areas in km2.
- `GET /api/omnogovi/gdd?last_spring_frost=YYYY-MM-DD&first_fall_frost=YYYY-MM-DD&base=10`:
  growing degree-days (C*day) between the frost dates, plus monthly and annual totals.
