"""Official WGS84 point acquisition and static GeoJSON contracts; no GIS inference."""

from datetime import datetime, timezone
import json
import math
from urllib.parse import urlencode

from .acquisition import HttpClient, load_sources
from .bootstrap_storage import atomic_bytes, atomic_json, runtime_path, prepared_runtime
from .configuration import ContractError, ResearchContext, sha256
from .data import load_cohort

LAYER_URL = "https://maps.ottawa.ca/arcgis/rest/services/Intersections/MapServer/0"


def application_cohort(context: ResearchContext, *, runtime_directory=None) -> tuple[str, ...]:
    """Use canonical cohort if present, otherwise the byte-verified generated copy."""
    original = context.root / "data/processed/ottawa/ottawa_historical_cohort.csv"
    return load_cohort(context) if original.exists() else load_cohort(context, directory=prepared_runtime(context, runtime_directory)/"preparation/generated/ottawa")


def validate_geojson(collection: dict, cohort: tuple[str, ...]) -> dict:
    """Require exact cohort membership and finite [longitude, latitude] near Ottawa."""
    if not isinstance(collection, dict) or collection.get("type") != "FeatureCollection" or not isinstance(collection.get("features"), list):
        raise ContractError("Expected a GeoJSON FeatureCollection")
    if "crs" in collection:
        raise ContractError("GeoJSON uses standard WGS84 coordinates, without a legacy CRS override")
    ids, longitudes, latitudes = [], [], []
    for feature in collection["features"]:
        if not isinstance(feature, dict) or feature.get("type") != "Feature":
            raise ContractError("Invalid GeoJSON Feature")
        props, geometry = feature.get("properties"), feature.get("geometry")
        if not isinstance(props, dict) or not {"intersection_id", "display_name", "primary_road", "secondary_road"}.issubset(props):
            raise ContractError("Missing geographic properties")
        identifier = props["intersection_id"]
        if not isinstance(identifier, str) or len(identifier) != 7 or not identifier.isascii() or not identifier.isdecimal():
            raise ContractError("Geographic IDs must be seven-digit strings")
        if any(not isinstance(props[k], str) for k in ["display_name", "primary_road", "secondary_road"]) or not props["display_name"].strip():
            raise ContractError("Invalid source-derived intersection names")
        if any(key in props for key in ["calibrated_probability", "raw_probability", "daily_rank", "target"]):
            raise ContractError("Dynamic predictions/outcomes cannot be static geography properties")
        if not isinstance(geometry, dict) or geometry.get("type") != "Point":
            raise ContractError("Each intersection requires Point geometry")
        xy = geometry.get("coordinates")
        if not isinstance(xy, list) or len(xy) != 2 or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in xy):
            raise ContractError("Point coordinates must be finite longitude/latitude pairs")
        lon, lat = xy
        if not -180 <= lon <= 180 or not -90 <= lat <= 90:
            raise ContractError("Invalid WGS84 coordinate ranges")
        if not -76.6 <= lon <= -74.9 or not 44.8 <= lat <= 46.0:
            raise ContractError("Coordinates/axis order are inconsistent with the Ottawa region")
        ids.append(identifier)
        longitudes.append(lon)
        latitudes.append(lat)
    if len(ids) != len(set(ids)):
        raise ContractError("Duplicate geographic intersection IDs")
    missing, unexpected = set(cohort)-set(ids), set(ids)-set(cohort)
    if missing or unexpected or len(ids) != len(cohort):
        raise ContractError(f"Geographic cohort mismatch: {len(missing)} missing, {len(unexpected)} unexpected")
    if not ids:
        raise ContractError("Empty geographic cohort")
    return dict(feature_count=len(ids), missing_ids=sorted(missing), unexpected_ids=sorted(unexpected), duplicate_ids=0, bounds=[min(longitudes), min(latitudes), max(longitudes), max(latitudes)])


def collection_from_arcgis(responses: list[dict], cohort: tuple[str, ...]) -> dict:
    features = []
    for response in responses:
        sr = response.get("spatialReference", {})
        if sr.get("latestWkid", sr.get("wkid")) != 4326 or response.get("geometryType") != "esriGeometryPoint":
            raise ContractError("Official geometry response must explicitly be WGS84 points")
        if response.get("exceededTransferLimit"):
            raise ContractError("ArcGIS response exceeded transfer limit; no incomplete geometry accepted")
        if not isinstance(response.get("features"), list):
            raise ContractError("Missing official feature results")
        for feature in response["features"]:
            attributes, geometry = feature.get("attributes", {}), feature.get("geometry")
            identifier = attributes.get("GEO_ID")
            if not isinstance(identifier, str) or len(identifier) != 7 or not identifier.isascii() or not identifier.isdecimal():
                raise ContractError("Official geometry GEO_ID is invalid")
            if not isinstance(geometry, dict) or not {"x", "y"}.issubset(geometry):
                raise ContractError("Official intersection geometry is missing")
            description = attributes.get("LOCATION_DESCRIPTION")
            display = description.strip() if isinstance(description, str) and description.strip() else f"Intersection {identifier}"
            roads = [part.strip() for part in description.split(",")] if isinstance(description, str) else []
            properties = dict(intersection_id=identifier, display_name=display, primary_road=roads[0] if roads else "", secondary_road=roads[1] if len(roads)>1 else "")
            if len(roads)>2:
                properties["additional_roads"] = roads[2:]
            features.append(dict(type="Feature", geometry=dict(type="Point", coordinates=[geometry["x"], geometry["y"]]), properties=properties))
    result = dict(type="FeatureCollection", features=sorted(features, key=lambda feature: feature["properties"]["intersection_id"]))
    validate_geojson(result, cohort)
    return result


def geography_status(context: ResearchContext, *, runtime_directory=None) -> dict:
    folder = prepared_runtime(context, runtime_directory)/"geography/ottawa"
    geo, meta = folder/"intersections.geojson", folder/"metadata.json"
    if not geo.is_file() or not meta.is_file():
        return dict(status="MISSING", next_action="Run prepare_data.py --geography after cohort preparation")
    try:
        metadata = json.loads(meta.read_text(encoding="utf-8"))
        actual = sha256(geo)
        if metadata.get("geojson_sha256") != actual:
            return dict(status="HASH_MISMATCH", expected_sha256=metadata.get("geojson_sha256"), actual_sha256=actual, next_action="Preserve the changed generated artifact; explicitly refresh from the official layer")
        if metadata.get("crs") != "EPSG:4326" or metadata.get("official_layer_url") != LAYER_URL:
            raise ContractError("Geographic provenance/CRS does not match the official contract")
        cohort = application_cohort(context, runtime_directory=runtime_directory)
        statistics = validate_geojson(json.loads(geo.read_text(encoding="utf-8")), cohort)
        cohort_record = next(r for r in context.manifest["processed_data"] if r["dataset_role"] == "Fixed historical cohort")
        if metadata.get("cohort_sha256") != cohort_record["sha256"]:
            raise ContractError("Geography was prepared for another cohort")
        return dict(status="READY", path=geo.relative_to(context.root).as_posix(), actual_sha256=actual, crs="EPSG:4326", licence_status=metadata.get("licence_status"), redistribution_status="REVIEW_REQUIRED", **statistics)
    except (ContractError, OSError, ValueError, KeyError) as exc:
        return dict(status="SCHEMA_MISMATCH", error=str(exc), next_action="Prepare a verified cohort and refresh official geometry")


def prepare_geography(context: ResearchContext, *, client: HttpClient | None = None, refresh: bool = False) -> dict:
    """Acquire only the exact fixed cohort, requesting outSR=4326 from the server."""
    status = geography_status(context)
    if status["status"] == "READY" and not refresh:
        return {**status, "reused": True, "network_requested": False}
    if status["status"] not in {"MISSING", "READY"} and not refresh:
        raise ContractError("Existing generated geography is invalid; inspect it or request explicit refresh")
    cohort = application_cohort(context)
    source = load_sources(context)["OTT-INTERSECTIONS"]
    layer = source["official_layer_url"]
    if layer != LAYER_URL:
        raise ContractError("Unexpected official geometry source")
    client = client or HttpClient()
    acquired_at = datetime.now(timezone.utc).isoformat()
    layer_metadata = client.json(layer+"?f=json")
    required = {"GEO_ID", "LOCATION_DESCRIPTION", "INT_RDNAME"}
    if layer_metadata.get("geometryType") != "esriGeometryPoint" or not required.issubset({f["name"] for f in layer_metadata.get("fields", [])}):
        raise ContractError("Official intersection layer schema/type changed")
    batch_size = min(100, int(layer_metadata.get("maxRecordCount", 1000)))
    if batch_size < 1:
        raise ContractError("Invalid official query record limit")
    responses, queries = [], []
    for offset in range(0, len(cohort), batch_size):
        identifiers = cohort[offset:offset+batch_size]
        where = "GEO_ID IN ("+",".join("'"+key+"'" for key in identifiers)+")"
        params = dict(f="json", where=where, outFields="GEO_ID,LOCATION_DESCRIPTION,INT_RDNAME", returnGeometry="true", outSR=4326)
        response = client.json(layer+"/query?"+urlencode(params))
        responses.append(response)
        queries.append(dict(requested_ids=len(identifiers), returned_features=len(response.get("features", []))))
    collection = collection_from_arcgis(responses, cohort)
    encoded = (json.dumps(collection, ensure_ascii=False, separators=(",", ":"), allow_nan=False)+"\n").encode("utf-8")
    restored = json.loads(encoded.decode("utf-8"))
    statistics = validate_geojson(restored, cohort)
    folder = runtime_path(context, "geography/ottawa")
    geo = folder/"intersections.geojson"
    if geo.is_file():
        atomic_bytes(runtime_path(context, f"geography/history/{sha256(geo)}.geojson"), geo.read_bytes())
    atomic_bytes(geo, encoded)
    cohort_record = next(r for r in context.manifest["processed_data"] if r["dataset_role"] == "Fixed historical cohort")
    metadata = dict(geographic_artifact_version=1, source_provider="City of Ottawa", official_layer_url=layer, acquisition_started_at=acquired_at, acquisition_completed_at=datetime.now(timezone.utc).isoformat(), query_method="bounded GEO_ID IN batches; returnGeometry=true; outSR=4326", query_batches=queries, source_geometry_crs=layer_metadata.get("sourceSpatialReference", layer_metadata.get("extent", {}).get("spatialReference")), requested_crs=4326, returned_crs=sorted({r["spatialReference"].get("latestWkid",r["spatialReference"].get("wkid")) for r in responses}), crs="EPSG:4326", coordinate_order="longitude, latitude", feature_count=len(cohort), cohort_sha256=cohort_record["sha256"], geojson_sha256=sha256(geo), matching_statistics=statistics, licence_status=source["licence_status"], licence_url=source["licence_url"], redistribution_status="REVIEW_REQUIRED", attribution=source["attribution"], limitations=["Contemporary geometry; identifier equality does not prove historical road-network continuity.", "The CRS of saved X_COORDINATE/Y_COORDINATE attributes remains unverified; those attributes were not transformed or used.", "Geometry is visualization metadata, never an ML feature.", "Layer-specific redistribution clearance is not inferred from an empty copyright field; keep this artifact outside Git."])
    atomic_json(folder/"metadata.json", metadata)
    return {**geography_status(context), "reused": False, "network_requested": True}
