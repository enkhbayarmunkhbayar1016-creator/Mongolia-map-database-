# Mongolia-map-database-

Mongolia atlas with 2002–2025 annual livestock census data by aimag and species.
The map uses the existing GeoPackage only for administrative boundaries.
The atlas also shows national annual affected land-area figures for 2003–2022
from the [NSO land statistics table](https://data.1212.mn/pxweb/mn/NSO/NSO__Economy%2C%20environment__Environment/DT_NSO_2400_009V1.px/),
whose source is the national land administration agency. The series uses
thousand hectares and includes total affected land and the pasture and other
grassland category. It is not an aimag-level or monthly desertification map.

The former monthly desertification figures have not been verified and are no
longer served. The regional charts instead show a separately labelled
**land-degradation indicator**, not Mongolia's official desertification
assessment and not a livestock-caused effect. The source is Zvoleff et al.,
[Trends.Earth SDG Indicator 15.3.1 Datasets, version 1.2](https://doi.org/10.5281/zenodo.17514520),
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The data were
modified by aggregating pixels into provinces. Administrative boundaries come
from [geoBoundaries MNG ADM1](https://www.geoboundaries.org/), based on
OpenStreetMap and Wambacher, 2017, under the
[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). These boundaries are
not the same dataset as the existing map's GeoPackage; border estimates may differ.

The three observations use band 1 for the 2000–2015 baseline, and the
publisher's status bands 9 and 14 for 2019 and 2023 relative to that baseline.
The later values include persistent, recent, and baseline degradation
(status codes 1, 2 and 3), not just newly degraded land. The former use of
bands 5 and 10 counted degradation detected during the reporting periods
without retaining baseline degradation, so it was misleading as a comparison
of degraded land status. These estimates are not annual or monthly measurements
or official desertification areas; an apparent improvement is not proof of
ecological restoration. The publisher's
version 1.2 corrects the soil organic carbon degradation calculation in version
1.1. When a filter contains none of the three periods, the atlas offers a
button to reset the shared year and range filters to all available years; it
does not manufacture values for the selected year. In the baseline band, −1
is degraded and 0 and 1 are valid non-degraded; status codes 1–7 are valid.
No-data pixels are excluded. Pixels are assigned by center to an administrative polygon and
weighted by WGS84 geodesic pixel area. Percentages use only valid pixels.
National and region totals sum those province estimates; they are not official
national statistics. The independent NSO affected-land series remains
available in its own chart and cannot be compared directly to this indicator.
Livestock counts are not evidence of causation.

The atlas map can cycle through the same three satellite raster bands. Orange
marks the degraded classes; green marks all other valid classes; transparent
pixels are unavailable or outside the selected area. The 2015 baseline and
2019/2023 baseline-relative statuses have different class definitions, and
the animation does not establish annual change, causation, restoration, or a
real-time desertification measurement. Frames are nearest-neighbour
downsampled to 3000 pixels wide for display, so use the full-resolution raster
and geodesic aggregation above, not the images, to calculate area. The raster
is masked to geoBoundaries; interactive boundaries use the existing GeoPackage
and may differ slightly.

After downloading the raster and boundaries using the commands below, recreate
the display frames with:

```sh
/usr/bin/python3 code/build_land_map_frames.py mongolia-trends.tif mng-adm1.geojson static/land_status
```

The comparison page instead uses the SDG 15.3.1 baseline in the supplied
`database.qgz` QGIS project, aggregated to the same geoBoundaries provinces.
It is a single mixed-period estimate: the productivity input covers 2001–2012,
while land cover and soil organic carbon cover 2001–2022, as stated in the
project's Trends.Earth band metadata. Although the output band is labelled
2001–2012, it is not an annual result or a consistently timed assessment.
The chart exposes that limitation and must not be interpreted as official
desertification or compared directly to the other satellite series.
The project report gives 66,934.04 km² nationally; the provincial pixel-center
sum is 66,934.02 km², with small differences from boundaries and rounding.

To reproduce it using the referenced local Trends.Earth VRT, its band-key JSON,
and the geoBoundaries file downloaded below:

```sh
/usr/bin/python3 code/build_qgis_comparison.py \
  /path/to/sdg-15-3-1-summary_mongolia-all-regions.vrt \
  /path/to/sdg-15-3-1-summary_mongolia-all-regions_band_key.json \
  mng-adm1.geojson database/qgis_land_comparison.json
```

Additional environmental context uses these NSO snapshots:

- [Annual air temperature](https://data.1212.mn/pxweb/mn/NSO/NSO__Economy%2C%20environment__Environment/DT_NSO_2400_022V3.px/)
  and [monthly precipitation](https://data.1212.mn/pxweb/mn/NSO/NSO__Economy%2C%20environment__Environment/DT_NSO_2400_026V1.px/)
  are measurements at an aimag-center weather station, not an aimag-wide
  average or a drought indicator. Precipitation is summed into annual mm only
  when all 12 months are reported; incomplete years remain missing. The annual
  temperature table reports exactly 0°C for every year from 2019 through 2022
  at Khovd, Bayankhongor, Bulgan and Ulaanbaatar; these suspicious repeated
  zeros are withheld, not replaced. For example, the NSO's
  [monthly temperature table](https://data.1212.mn/pxweb/en/NSO/NSO__Economy%2C%20environment__Environment/DT_NSO_2400_022V2.px/)
  has 2020 observations inconsistent with a 0°C annual average at these stations.
- With all provinces selected, annual precipitation instead uses the national
  spatial mean of annual precipitation from the World Bank Climate Change
  Knowledge Portal's [CRU TS 4.09 time series](https://cckpapi.worldbank.org/cckp/v1/cru-x0.5_timeseries_pr_timeseries_annual_1901-2024_mean_historical_cru_ts4.09_mean/MNG?_format=json).
  The local snapshot covers 1901–2024 and is based on interpolated 0.5° station
  observations; it is not directly equivalent to an individual station. The
  `-07` date suffix in the annual API series denotes its annual time index,
  not a July measurement. Years outside the snapshot have no value.
- The climate charts also show national or individual province spatial means of
  annual temperature and precipitation from the same
  [CRU TS 4.09 dataset](https://cckpapi.worldbank.org/cckp/v1/cru-x0.5_timeseries_tas,pr_timeseries_annual_1901-2024_mean_historical_cru_ts4.09_mean/all_countries_subnationals?_format=json),
  separately from station measurements. Province codes were checked against
  names in the portal's
  [spreadsheet](https://cckpapi.worldbank.org/cckp/v1/cru-x0.5_timeseries_tas_timeseries_annual_1901-2024_mean_historical_cru_ts4.09_mean/all_countries_subnationals?_format=xlsx).
  Its boundary definitions differ from the map's geoBoundaries dataset. For
  multi-province selections no area climate aggregate is calculated. Credit:
  Climatic Research Unit, University of East Anglia, via the World Bank Climate
  Change Knowledge Portal; [CRU TS methodology](https://doi.org/10.1038/s41597-020-0453-3).
- [Forest and steppe fires](https://data.1212.mn/pxweb/mn/NSO/NSO__Economy%2C%20environment__Environment/DT_NSO_2400_005V1.px/)
  are annual, potentially duplicated fire counts, not burned area or timber
  loss. The source has no Ömnögovi category. A region sum is omitted if an
  included aimag is absent or has a missing value; the national total is taken
  directly from the national category.
- [Physical use of water](https://data.1212.mn/pxweb/en/NSO/NSO__Economy%2C%20environment__Environmental-Economic%20Account__PHYSICAL%20FLOW%20ACCOUNT%20%20FOR%20%20WATER/DT_NSO_2023_001V1.px/)
  reports national annual water extraction in million m³ for 2019–2023. The
  national total includes hydroelectric use. Extraction is not itself a
  measure of water scarcity or salinity.
- [Affected land categories](https://data.1212.mn/pxweb/mn/NSO/NSO__Economy%2C%20environment__Environment/DT_NSO_2400_009V1.px/)
  include national excavated/damaged land attributable to mineral extraction
  and to road, transport and communications construction or maintenance,
  in thousand hectares. Values after 2022 are missing in those categories.
  The mining category displays the latest available year in the selected
  interval: area in km² = thousand hectares × 10; share = mining area ÷ total
  excavated/damaged area × 100. If either value is missing, the denominator is
  zero, or the numerator exceeds the denominator, the share is not computed.
  This is a share of excavated/damaged land, **not** a share of all degraded
  land or a causal weight in desertification.
- The provincial mining-work chart transcribes the separately listed aimag
  rows from the Mineral Resources and Petroleum Authority's [2020 table 3.5](https://invest.mrpam.gov.mn/public/pages/169/2021.10.stat.report.mon.pdf)
  and [2021 table 3.7](https://mrpam.gov.mn/public/pages/196/2023.07.stat.report.mon.pdf),
  in hectares. These are reported mining-work areas, not road damage,
  accumulated damaged land, or desertification. Reporting is not necessarily
  complete: the 2020 table excludes common minerals and its two cross-province
  rows are not allocated to Bulgan, Selenge or Töv. The 2021 report's national
  mining-work figures in tables 3.6 and 3.7 differ; the provincial chart uses
  only the individual rows in 3.7, not a recalculated national total. The
  reports omit Bayan-Ölgiy in 2020 and Hövsgöl in 2021; these are missing,
  not zero. No multi-province aggregate is calculated.

The national water and mining/roads series do not change with the province
selection; provincial water extraction data is not available in the snapshot.
The separately labelled mining-work chart changes with the selected province.
These indicators describe different phenomena and do not establish
how much each caused desertification; monthly filtering does not apply to the
annual charts. Users can select one factor or display all; the livestock
category is shown initially. The category order is not a ranking of causal
impact, which these data cannot establish. A general weighted
index would be Σ(wᵢ × xᵢ) ÷ Σwᵢ for common-scale indicators and justified
weights; this application does not compute one because comparable inputs and
scientifically established weights are unavailable.

To reproduce the snapshot with GDAL, its Python bindings, NumPy and pyproj:

```sh
curl -L -o mng-adm1.geojson 'https://www.geoboundaries.org/data/snapshots/1c423398df24ddf6e730b116567d2181c9782778d0459c3f3b76ca2f9f12b6bc/gbOpen/MNG/ADM1/geoBoundaries-MNG-ADM1.geojson'
GDAL_DISABLE_READDIR_ON_OPEN=EMPTY_DIR CPL_VSIL_CURL_ALLOWED_EXTENSIONS=.tif \
  gdal_translate -projwin 87.6 52.3 120.1 41.4 -b 1 -b 9 -b 14 \
  -co COMPRESS=DEFLATE -co TILED=YES \
  '/vsicurl/https://storage.googleapis.com/trendsearth-public/unccd_reporting/2016-2023/TrendsEarth_SDG15.3.1_2000-2023_Trends.Earth.tif' mongolia-trends.tif
/usr/bin/python3 code/build_satellite_land.py mongolia-trends.tif mng-adm1.geojson database/trends_earth_land_degradation.json
```

The former 2020 Arkhangai assessment is preserved in the API as a separate
[MONTSAME report](https://montsame.mn/mn/read/315494); it uses a different
methodology and is not mixed into the satellite series.

The local JSON snapshot contains data retrieved from the [National Statistics
Office livestock census table](https://data.1212.mn/pxweb/en/NSO/NSO__Regional%20development__Livestock/DT_NSO_1001_109V1.px/)
for all 21 aimags and Ulaanbaatar, five livestock types, and 2002–2025.
Values are in thousands of animals. Its source, units, categories and update
date are retained in the JSON-stat response. National totals are taken directly
from the official national series; they need not equal sums of rounded regional
values. The interface describes research on grazing, climate and vegetation
change; it does not calculate an effect.

## Project structure

- `app.py` — root entry point for the web application
- `code/` — FastAPI application and analysis scripts
- `database/` — official livestock snapshot, legacy files, and GeoPackage

The GeoPackage is stored with Git LFS. Install Git LFS before cloning or
downloading this repository so the actual dataset is available.

## Deploy to Fly.io

The app is configured to run in a Docker container on port `8080`. The
GeoPackage and NSO snapshots are included as read-only application data.
The GeoPackage is about 354 MB, so the first image build and deploy may take
longer and use substantial image storage.

Requirements:

- A Fly.io account and `flyctl`
- The GeoPackage downloaded through Git LFS
- A Fly.io deploy token saved as the GitHub Actions repository secret
  `FLY_API_TOKEN`

Create the Fly app once from the project root. Replace `<your-org>` with the
organization slug shown by `fly orgs list`:

```sh
fly auth login
fly apps create mongolia-desert-atlas-enhuush --org <your-org>
# Create a 90-day deploy token. Before it expires, rerun this command
# and replace the FLY_API_TOKEN repository secret with the new token.
fly tokens create deploy -x 2160h
```

Copy the full deploy token into GitHub repository **Settings → Secrets and
variables → Actions** as `FLY_API_TOKEN`. Do not commit the token or paste it
into chat. After this setup, pushes to `main` deploy the app automatically.
If Fly.io says the app name is already taken, choose another unique name and
update the `app` value in `fly.toml` before creating the app.

Fly.io builds the Docker image remotely, so a local Docker daemon is optional.
The `/healthz` endpoint checks that the NSO snapshots loaded and the GeoPackage
is present. Fly.io uses it to verify that the app is ready.
