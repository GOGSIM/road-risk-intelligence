# Ottawa geographic metadata and basemap

APP-03 verification date: 2026-12-07. Static geometry is visualization metadata;
it never enters the official model's feature vector. [Bootstrap](DATA_BOOTSTRAP.md),
[machine evidence](audit/app03_verification.json).

## Official geometry

Source: [City of Ottawa Intersections MapServer layer 0](https://maps.ottawa.ca/arcgis/rest/services/Intersections/MapServer/0).
The layer exposes point geometry with source Web Mercator WKID 102100 / latest
WKID 3857. Its saved `X_COORDINATE`/`Y_COORDINATE` attribute columns have no
independently verified attribute CRS. Those columns were neither transformed nor
used to create this artifact. A layer's geometry CRS does not establish arbitrary
attribute-column CRS.

The adapter requests official point geometry using bounded exact-cohort `GEO_ID
IN (...)` queries, `returnGeometry=true`, `outSR=4326`, and only source name/ID
fields. It verifies that every response explicitly declares WGS84 points, rejects
transfer truncation and matches exactly the 666 frozen IDs. No geocoding,
coordinate guessing, synthetic location or GIS dependency is involved.

| Check | Actual result |
| --- | --- |
| Query batches | 7, at most 100 IDs each |
| Expected / matched | 666 / 666 |
| Missing / unexpected / duplicated | 0 / 0 / 0 |
| Output | EPSG:4326, coordinates `[longitude, latitude]` |
| Bounds | [-76.26820622335269, 45.0373280225936, -75.30977109452036, 45.52470204008876] |
| GeoJSON | `.runtime/geography/ottawa/intersections.geojson` |
| Metadata | `.runtime/geography/ottawa/metadata.json` |
| GeoJSON SHA-256 | `1e84352c0c6366cff876b9df0480813f2994bb0b7aa66a89d9ad77504b9d268e` |

The metadata records actual UTC acquisition start/completion, source/query,
requested/returned CRS, source geometry CRS, cohort and geographic fingerprints,
join counts, attribution, linked licence and limitations. A second isolated
checkout independently acquired the same geographic bytes; actual timestamps
belong to each metadata file and are not invented historical download dates.

The contract is a GeoJSON FeatureCollection of Points. Required properties are
seven-digit string `intersection_id`, `display_name`, `primary_road`,
`secondary_road`; additional source road parts are optional. Names come directly
from `LOCATION_DESCRIPTION`; missing names fall back to `Intersection <ID>` with
empty road strings. The adapter does not invent road names or append predictions,
ranks, outcomes or model features to static properties.

Validation checks type, finite numeric coordinates, world ranges, Ottawa bounds,
axis order, exact membership and unique IDs. Serialization round-trip validation
precedes atomic writes. Existing valid files are reused without HTTP; damaged
ones require explicit refresh after inspection. Refresh preserves the previous
generated artifact under `.runtime/geography/history/`.

Current source geometry is contemporary. Equality of IDs does not establish
historical location/road-network continuity during 2017–2020. Geometry supports
display; it does not improve the scientific validity or causal meaning of scores.
Layer-specific redistribution clearance is still `REVIEW_REQUIRED`: blank layer
copyright/item licence fields do not establish permission. Original municipal
attribution is retained, and the municipal licence is linked for review. GeoJSON,
source responses and detailed metadata stay ignored; only code, decisions and
aggregate verification are committed.

## Basemap decision

The future MapLibre client uses the light OpenFreeMap Positron style. The decision
is machine-readable in [basemap.json](../configs/application/basemap.json).
The live style was fetched and validated as style specification version 8; no
tiles were downloaded and no UI/map has been implemented in this stage.

| Option | Current official terms / integration | Decision |
| --- | --- | --- |
| OpenFreeMap Positron | [Public service](https://openfreemap.org/), MapLibre-compatible style, no account/API key/mandatory payment; no SLA | Selected, light visual style fits the existing design |
| OSM Standard raster | [Tile usage policy](https://operations.osmfoundation.org/policies/tiles/): attribution, identification/caching requirements, no bulk/offline acquisition, best effort availability | Not selected for the styled vector map |
| MapTiler Cloud | [Cloud terms](https://www.maptiler.com/terms/cloud/): account/key and plan-dependent restrictions | Not selected for the no-registration default |

Style: `https://tiles.openfreemap.org/styles/positron`. It references vector
TileJSON, sprites and fonts on `tiles.openfreemap.org`. Normal rendering requires
network access for style, TileJSON, tiles, glyphs and sprites. Never send prediction
tables, collision records or research datasets to the basemap provider.

Display linked attribution for OpenMapTiles and OpenStreetMap contributors; the
configuration also credits OpenFreeMap. Preserve attribution from source metadata
and follow the provider's [terms](https://openfreemap.org/tos/), checked after their
2026-11-24 update. Public service availability is best effort. No API key, account
registration or mandatory paid service is required by the selected public setup.
Terms and endpoints can change and must be rechecked before release.

No offline map package is implemented. No bulk tile fetching/prefetching is part
of bootstrap. Provider offline collection conditions are not a promise of complete
offline operation. A future client must handle basemap failure by displaying local
WGS84 points over a neutral `#F7F5F1` background while retaining local ranking,
selection and analytics. This is a documented APP-06 frontend contract; actual
map rendering, camera behavior, attribution UI and failure handling remain to be
implemented and tested there.
