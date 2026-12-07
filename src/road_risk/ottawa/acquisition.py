"""Explicit, bounded official-source acquisition with quarantine and no replacement."""

from dataclasses import dataclass
from datetime import datetime, timezone
import http.client
import io
import json
import os
from pathlib import Path, PurePosixPath
import socket
import stat
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
import re
from urllib.request import HTTPRedirectHandler, Request, build_opener
import zipfile

import pandas as pd

from .bootstrap_storage import atomic_bytes, atomic_json, check_schema, csv_bytes, inspect_snapshot, runtime_path, schema_columns
from .configuration import ContractError, ResearchContext, sha256

USER_AGENT = "RoadRiskIntelligence/APP03 (+https://github.com/GOGSIM/road-risk-intelligence)"
OFFICIAL_HOSTS = {"climate.weather.gc.ca", "maps.ottawa.ca", "services.arcgis.com", "www.arcgis.com", "hub.arcgis.com", "opendata.arcgis.com"}


def validate_url(url: str) -> None:
    parsed = urlparse(url)
    host = parsed.hostname or ""
    allowed_cdn = host.endswith(".amazonaws.com") and (host.startswith("hub-") or host.startswith("opendata-"))
    if parsed.scheme != "https" or parsed.username or parsed.password or parsed.port not in (None, 443) or not (host in OFFICIAL_HOSTS or allowed_cdn):
        raise ContractError("Acquisition URL is not an approved HTTPS provider/CDN")


class _OfficialRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


@dataclass(frozen=True)
class HttpPayload:
    body: bytes
    url: str
    content_type: str
    status: int


class HttpClient:
    """No import-time requests; finite retries, timeouts, redirects and response size."""

    def __init__(self, *, timeout: float = 30, retries: int = 2, max_bytes: int = 64*1024*1024, opener=None, sleeper=time.sleep):
        if not 0 < timeout <= 120 or isinstance(retries, bool) or not isinstance(retries, int) or not 0 <= retries <= 3 or not 0 < max_bytes <= 128*1024*1024:
            raise ContractError("Invalid bounded HTTP client settings")
        self.timeout, self.retries, self.max_bytes = timeout, retries, max_bytes
        self.open = opener or build_opener(_OfficialRedirects()).open
        self.sleep = sleeper

    def get(self, url: str) -> HttpPayload:
        validate_url(url)
        for attempt in range(self.retries + 1):
            try:
                deadline = time.monotonic() + self.timeout
                request = Request(url, headers={"User-Agent": USER_AGENT})
                with self.open(request, timeout=self.timeout) as response:
                    status = response.status
                    if status != 200:
                        raise HTTPError(url, status, "Unexpected HTTP status", response.headers, None)
                    length = response.headers.get("Content-Length")
                    if length is not None and int(length) > self.max_bytes:
                        raise ContractError("Response exceeds bounded download size")
                    chunks, size = [], 0
                    while True:
                        if time.monotonic() >= deadline:
                            raise TimeoutError("Official transfer exceeded attempt deadline")
                        # HTTPResponse.read1 performs at most one underlying
                        # read. Unlike read(n), it cannot wait indefinitely to
                        # fill a large buffer from a slowly trickling server.
                        read = getattr(response, "read1", response.read)
                        chunk = read(min(64*1024, self.max_bytes-size+1))
                        if not chunk:
                            break
                        size += len(chunk)
                        if size > self.max_bytes:
                            raise ContractError("Response exceeds bounded download size")
                        chunks.append(chunk)
                    if length is not None and size != int(length):
                        raise http.client.IncompleteRead(b"", int(length)-size)
                    final_url = response.geturl()
                    validate_url(final_url)
                    return HttpPayload(b"".join(chunks), final_url, response.headers.get("Content-Type", ""), status)
            except HTTPError as exc:
                if exc.code not in {408, 429, 500, 502, 503, 504} or attempt == self.retries:
                    raise ContractError(f"HTTP {exc.code}: official source unavailable") from exc
            except (URLError, TimeoutError, socket.timeout, http.client.IncompleteRead, ConnectionError) as exc:
                if attempt == self.retries:
                    raise ContractError(f"Official source transfer failed after {attempt+1} attempt(s): {type(exc).__name__}") from exc
            if attempt < self.retries:
                self.sleep(min(2**attempt, 4))
        raise ContractError("HTTP acquisition did not complete")

    def json(self, url: str) -> dict:
        payload = self.get(url)
        try:
            result = json.loads(payload.body.decode("utf-8-sig"))
        except (ValueError, UnicodeError) as exc:
            raise ContractError("Official endpoint returned non-JSON content") from exc
        if not isinstance(result, dict) or "error" in result:
            raise ContractError("Official API returned an error or unsupported response")
        return result


def load_sources(context: ResearchContext) -> dict[str, dict]:
    """Enrich original manifest records with minimal acquisition overrides."""
    path = context.root / "configs/application/data_sources.json"
    configuration = json.loads(path.read_text(encoding="utf-8"))
    if configuration.get("version") != 1 or not isinstance(configuration.get("sources"), list):
        raise ContractError("Invalid application source configuration")
    overrides = configuration["sources"]
    if not all(isinstance(row, dict) for row in overrides):
        raise ContractError("Source overrides must be objects")
    ids = [row.get("source_id") for row in overrides]
    originals = {row["source_id"]: row for row in context.manifest["sources"]}
    if not all(isinstance(value, str) and re.fullmatch(r"[A-Z0-9_-]+", value) for value in ids) or len(set(ids)) != len(ids) or set(ids) != set(originals):
        raise ContractError("Source identifiers must match the registered manifest exactly")
    fingerprints = {r["source_id"]: r for r in context.manifest["raw_data"]}
    result = {}
    for row in overrides:
        required = {"source_id", "method", "licence_status", "redistribution_status", "source_availability"}
        if not required.issubset(row) or row["method"] not in {"direct_csv", "arcgis_attributes_csv", "manual_official_csv"}:
            raise ContractError("Missing/invalid source acquisition fields")
        source_id = row["source_id"]
        canonical = {**originals[source_id], **fingerprints[source_id]}
        # Identity, schema, paths and SHA remain owned by the research manifest.
        for key in canonical:
            if key in row and row[key] != canonical[key]:
                raise ContractError("Application source override changes research identity")
        source = {**canonical, **row}
        expected_host = "climate.weather.gc.ca" if source["provider"] == "Environment and Climate Change Canada" else None
        for key in ["download_url", "official_layer_url"]:
            if source.get(key):
                validate_url(source[key])
                if expected_host and urlparse(source[key]).hostname != expected_host:
                    raise ContractError("Weather acquisition must use the recorded ECCC source")
        if expected_host and source.get("download_url") != source["source_url"]:
            raise ContractError("Weather source must retain the recorded station/year download URL")
        if source.get("arcgis_item_id"):
            if not isinstance(source["arcgis_item_id"], str) or not re.fullmatch(r"[0-9a-f]{32}", source["arcgis_item_id"]) or source.get("download_url") != "https://hub.arcgis.com/api/download/v1/items/"+source["arcgis_item_id"]+"/csv?layers=0":
                raise ContractError("ArcGIS download URL and verified item identity disagree")
        if source["method"] == "direct_csv" and not source.get("download_url"):
            raise ContractError("Direct CSV source has no download URL")
        if source["method"] == "arcgis_attributes_csv" and not source.get("official_layer_url"):
            raise ContractError("ArcGIS source has no official layer URL")
        context.path(source["local_path"])
        result[source_id] = source
    return result


def csv_from_response(body: bytes, *, max_bytes: int = 64*1024*1024) -> tuple[bytes, str]:
    """Accept CSV or a single safe CSV ZIP member; never extract arbitrary paths."""
    if body.startswith(b"PK"):
        try:
            with zipfile.ZipFile(io.BytesIO(body)) as archive:
                entries = archive.infolist()
                if len(entries) > 1000:
                    raise ContractError("Archive contains too many entries")
                selected = []
                for entry in entries:
                    name = entry.filename.replace("\\", "/")
                    path = PurePosixPath(name)
                    mode = entry.external_attr >> 16
                    if path.is_absolute() or ".." in path.parts or ":" in name or stat.S_ISLNK(mode):
                        raise ContractError("Unsafe archive path or symlink")
                    if entry.file_size > max_bytes or entry.file_size > max(1, entry.compress_size)*1000:
                        raise ContractError("Archive expansion limit exceeded")
                    if not entry.is_dir() and path.suffix.lower() == ".csv":
                        selected.append(entry)
                if len(selected) != 1:
                    raise ContractError("Archive must contain exactly one unambiguous CSV dataset")
                content = archive.read(selected[0])
                if content.startswith(b"PK"):
                    raise ContractError("Nested archives are not CSV datasets")
                return csv_from_response(content, max_bytes=max_bytes)[0], "ZIP_CSV"
        except (zipfile.BadZipFile, RuntimeError) as exc:
            raise ContractError("Invalid/incomplete ZIP archive") from exc
    head = body.lstrip(b"\xef\xbb\xbf \r\n\t").lower()
    if not head or head.startswith((b"<", b"{", b"[")):
        raise ContractError("Expected CSV; received empty/HTML/JSON content")
    try:
        body.decode("utf-8-sig")
    except UnicodeError as exc:
        raise ContractError("Dataset is not valid UTF-8 CSV") from exc
    return body, "CSV"


def arcgis_attributes(context: ResearchContext, source: dict, client: HttpClient) -> bytes:
    """Reacquire a registered CSV through its official bounded attribute query."""
    layer = source["official_layer_url"]
    metadata = client.json(layer+"?"+urlencode({"f": "json"}))
    fields = schema_columns(context, source["local_path"])
    if not set(fields).issubset({f["name"] for f in metadata.get("fields", [])}):
        raise ContractError("Official ArcGIS field schema changed")
    query = layer+"/query?"
    count = client.json(query+urlencode({"f": "json", "where": "1=1", "returnCountOnly": "true"})).get("count")
    if count != source["rows"]:
        raise ContractError(f"Official source row count changed: expected {source['rows']}, got {count}")
    limit = min(int(metadata.get("maxRecordCount", 1000)), 1000)
    if limit < 1:
        raise ContractError("Invalid ArcGIS record limit")
    oid = metadata.get("objectIdField", metadata.get("objectIdFieldName", "OBJECTID"))
    rows = []
    for offset in range(0, count, limit):
        params = dict(f="json", where="1=1", outFields=",".join(fields), returnGeometry="false", orderByFields=oid+" ASC", resultOffset=offset, resultRecordCount=min(limit,count-offset))
        response = client.json(query+urlencode(params))
        features = response.get("features")
        if not isinstance(features, list) or not features or len(features) > limit:
            raise ContractError("Incomplete ArcGIS attribute page")
        rows.extend(feature["attributes"] for feature in features)
        if len(features) != min(limit, count-offset):
            raise ContractError("ArcGIS page length differs from bounded request")
    table = pd.DataFrame(rows)
    if len(table) != count or oid in table and table[oid].duplicated().any():
        raise ContractError("Incomplete/duplicate ArcGIS attribute export")
    return csv_bytes(table[fields])


def acquire_source(context: ResearchContext, source_id: str, *, client: HttpClient | None = None, candidate: Path | None = None) -> dict:
    """Reuse valid snapshots; install only matching missing files, never replace."""
    sources = load_sources(context)
    if source_id not in sources:
        raise ContractError(f"Unknown source ID: {source_id}")
    source = sources[source_id]
    target = context.path(source["local_path"])
    status = inspect_snapshot(context, source)
    if target.exists():
        return {**status, "source_id": source_id, "reused": status["status"] == "READY", "network_requested": False}
    if candidate is None and source["method"] == "manual_official_csv":
        return {**status, "source_id": source_id, "status": "SOURCE_UNAVAILABLE", "source_url": source["source_url"], "next_action": "Download CSV from the linked official catalogue or import a verified original snapshot"}
    client = client or HttpClient()
    staging = runtime_path(context, f"acquisition/{source_id}/candidate.csv")
    url = source.get("download_url") or source.get("official_layer_url") or source["source_url"]
    result = dict(source_id=source_id, local_path=source["local_path"], expected_sha256=source["sha256"], source_url=url, acquired_at=datetime.now(timezone.utc).isoformat(), network_requested=candidate is None, reused=False)
    try:
        if candidate is not None:
            if candidate.stat().st_size > client.max_bytes:
                raise ContractError("Imported candidate exceeds bounded size")
            body, actual_format = csv_from_response(candidate.read_bytes(), max_bytes=client.max_bytes)
        elif source["method"] == "arcgis_attributes_csv":
            body, actual_format = arcgis_attributes(context, source, client), "ARCGIS_ATTRIBUTES_CSV"
        else:
            payload = client.get(url)
            body, actual_format = csv_from_response(payload.body, max_bytes=client.max_bytes)
        atomic_bytes(staging, body)
        inspected = inspect_snapshot(context, source, staging)
        result.update(inspected, actual_format=actual_format)
        if inspected["status"] != "READY":
            # Keep the filename short enough for common Windows checkouts; the
            # complete SHA remains in result.json. Refuse a prefix collision.
            quarantine = runtime_path(context, f"quarantine/{source_id}/{inspected['actual_sha256'][:16]}.csv")
            if quarantine.exists() and sha256(quarantine) != inspected["actual_sha256"]:
                raise ContractError("Quarantine fingerprint prefix collision; existing candidate preserved")
            atomic_bytes(quarantine, body)
            result.update(quarantine_path=quarantine.relative_to(context.root).as_posix(), possible_reason="Upstream snapshot, export encoding/order or schema differs; byte identity is not established")
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            # Hard-link finalization is atomic and refuses an existing target on
            # Windows and POSIX. Staging and raw data share the repository volume.
            try:
                os.link(staging, target)
            except FileExistsError:
                final = inspect_snapshot(context, source)
                if final["status"] != "READY":
                    raise ContractError("A conflicting destination appeared; no file was replaced")
            staging.unlink(missing_ok=True)
            result["status"] = "READY"
    except (ContractError, OSError, ValueError, KeyError) as exc:
        result.update(status="SOURCE_UNAVAILABLE" if candidate is None else "FAILED", actual_sha256=sha256(staging) if staging.is_file() else None, schema=None, error=str(exc), next_action="Check provider availability/terms and restore the exact registered snapshot; reference files were not replaced")
    atomic_json(runtime_path(context, f"acquisition/{source_id}/result.json"), result)
    return result
