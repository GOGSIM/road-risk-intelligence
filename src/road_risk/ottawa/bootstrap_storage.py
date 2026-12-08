"""Bounded runtime storage and schema checks shared by APP-03 workflows."""

import json
import os
from pathlib import Path
import tempfile

import pandas as pd

from .configuration import ContractError, ResearchContext, sha256, verify_hash
from .data import _read_table, validate_dataset


def runtime_path(context: ResearchContext, relative: str) -> Path:
    """Resolve only within the repository's ignored runtime directory."""
    root = (context.root / ".runtime").resolve()
    path = (root / relative).resolve()
    if not root.is_relative_to(context.root) or not path.is_relative_to(root):
        raise ContractError("Runtime destination escapes repository .runtime")
    return path


def prepared_runtime(context: ResearchContext, directory=None) -> Path:
    """Resolve an optional read root inside ignored runtime storage (APP-04)."""
    root = runtime_path(context, "")
    path = root if directory is None else Path(directory).resolve()
    if not path.is_relative_to(root):
        raise ContractError("Prepared-data read root escapes repository runtime")
    return path


def atomic_bytes(path: Path, payload: bytes) -> None:
    """Replace a designated runtime file only after a complete, flushed write."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".pending-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def atomic_json(path: Path, record: dict) -> None:
    atomic_bytes(path, (json.dumps(record, indent=2, ensure_ascii=False, allow_nan=False)+"\n").encode("utf-8"))


def csv_bytes(table: pd.DataFrame) -> bytes:
    """Recorded Windows research CSV convention, explicit on every platform."""
    return table.to_csv(index=False, lineterminator="\r\n").encode("utf-8")


def schema_columns(context: ResearchContext, local_path: str) -> list[str]:
    path = context.root / "reports/ottawa/provenance/dataset_schema_registry.csv"
    expected_hash = next(r["sha256"] for r in context.manifest["provenance_reports"] if r["filename"] == path.name)
    verify_hash(path, expected_hash)
    table = pd.read_csv(path)
    selected = table.loc[table["local_path"].eq(local_path)].sort_values("column_position")
    if selected.empty:
        raise ContractError(f"No registered schema for {local_path}")
    return selected["column_name"].tolist()


def check_schema(context: ResearchContext, record: dict, path: Path) -> dict:
    """Inspect content rather than trusting extension/HTTP Content-Type."""
    with path.open("rb") as stream:
        head = stream.read(512).lstrip(b"\xef\xbb\xbf \r\n\t").lower()
    if not head or head.startswith((b"<", b"{", b"[")):
        return dict(valid=False, error="Empty, HTML or JSON response instead of a CSV dataset")
    try:
        raw = record["local_path"].startswith("data/raw/")
        table = pd.read_csv(path, dtype="string" if raw else {"intersection_id": "string"}, encoding="utf-8-sig")
        expected = schema_columns(context, record["local_path"])
        if table.columns.tolist() != expected:
            return dict(valid=False, error="Column names/order differ", missing_columns=sorted(set(expected)-set(table)), unexpected_columns=sorted(set(table)-set(expected)))
        if len(table) != record["rows"]:
            return dict(valid=False, error="Row count differs", expected_rows=record["rows"], actual_rows=len(table))
        if not raw and "prediction_date" in table:
            for name in ["prediction_date", "target_date"]:
                table[name] = pd.to_datetime(table[name], format="%Y-%m-%d", errors="raise")
            validate_dataset(table, [f for f in context.features if f in table], require_target=True)
        if not raw and "intersection_id" in table and table["intersection_id"].nunique() != record["unique_intersections"]:
            return dict(valid=False, error="Unique intersection count differs")
        return dict(valid=True, rows=len(table), columns=len(table.columns))
    except (ValueError, TypeError, UnicodeError, pd.errors.ParserError) as exc:
        return dict(valid=False, error=f"CSV/schema validation failed ({type(exc).__name__})")


def inspect_snapshot(context: ResearchContext, record: dict, path: Path | None = None) -> dict:
    path = context.path(record["local_path"]) if path is None else Path(path)
    result = dict(local_path=record["local_path"], expected_sha256=record["sha256"], actual_sha256=None, status="MISSING", schema=None)
    if not path.is_file():
        result["next_action"] = "Acquire registered raw snapshot or build processed data separately"
        return result
    result["actual_sha256"] = sha256(path)
    result["schema"] = check_schema(context, record, path)
    if result["actual_sha256"] != result["expected_sha256"]:
        result.update(status="HASH_MISMATCH", next_action="Preserve this file; obtain the exact registered snapshot; do not repair the expected hash")
    elif not result["schema"]["valid"]:
        result.update(status="SCHEMA_MISMATCH", next_action="Investigate registered schema disagreement; do not silently substitute data")
    else:
        result.update(status="READY", next_action=None)
    return result


def read_generated(path: Path) -> pd.DataFrame:
    """Use the ML Core's prepared-table parser, including original CSV precision."""
    return _read_table(path)
