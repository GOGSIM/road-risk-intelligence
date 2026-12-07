"""APP-03 data-only bootstrap. No dependency installation, server or notebook run."""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"src"))

from road_risk.ottawa.acquisition import acquire_source, load_sources
from road_risk.ottawa.bootstrap_storage import atomic_json, runtime_path
from road_risk.ottawa.configuration import ContractError, load_context
from road_risk.ottawa.data_readiness import data_readiness
from road_risk.ottawa.geography import prepare_geography
from road_risk.ottawa.preparation import build_datasets
from road_risk.ottawa.preparation_verification import cached_verification, verify_generated


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    for mode in ["check", "download", "build", "geography", "verify", "all"]:
        modes.add_argument("--"+mode, action="store_true", help={"check":"Read-only local hashes, schemas and workflow readiness (default)","download":"Acquire missing registered raw files directly from linked official sources; use is subject to their linked licences","build":"Reconstruct all five datasets in isolated runtime storage","geography":"Acquire exact-cohort official WGS84 point geometry","verify":"Compare generated datasets and actual official inference","all":"Acquire, build, prepare geography and verify; reuse valid existing work"}[mode])
    modes.add_argument("--import-source", metavar="SOURCE_ID", help="Import an exact-hash original CSV obtained from its official provider")
    parser.add_argument("--file", type=Path, help="Local original snapshot for --import-source")
    parser.add_argument("--source", action="append", help="Limit --download to these registered source IDs (repeatable)")
    parser.add_argument("--refresh-geography", action="store_true", help="Explicitly acquire a new geographic snapshot, preserving the old generated copy")
    parser.add_argument("--json", action="store_true", help="Print complete machine-readable results")
    parser.add_argument("--report", type=Path, help="Explicit aggregate JSON report destination within repository .runtime/")
    args = parser.parse_args(argv)
    if args.json:
        # A redirected Windows console may default to a legacy code page.
        # Machine-readable JSON has an explicit, portable UTF-8 byte stream.
        sys.stdout.reconfigure(encoding="utf-8")
    if args.import_source and args.file is None or args.file is not None and not args.import_source:
        parser.error("--import-source and --file must be used together")
    if args.source and not args.download:
        parser.error("--source is valid only with --download")
    if args.refresh_geography and not (args.geography or args.all):
        parser.error("--refresh-geography requires --geography or --all")
    try:
        context = load_context(ROOT)
        report_path = None
        if args.report:
            report_path = (ROOT/args.report).resolve()
            if not report_path.is_relative_to(runtime_path(context,"")) or report_path.suffix != ".json":
                parser.error("--report must name a JSON file within repository .runtime/")
        stages = {}
        emit = lambda message: print(message, file=sys.stderr, flush=True)
        failed = False
        if args.download or args.all or args.import_source:
            sources = load_sources(context)
            selected = [args.import_source] if args.import_source else (args.source or list(sources))
            if not set(selected).issubset(sources):
                parser.error("Unknown registered --source identifier")
            acquisitions = []
            for identifier in selected:
                emit(f"Check/acquire source: {identifier}")
                result = acquire_source(context, identifier, candidate=args.file if args.import_source else None)
                acquisitions.append(result)
                failed |= result["status"] != "READY"
            stages["acquisition"] = acquisitions
        if (args.build or args.all) and not failed:
            stages["build"] = build_datasets(context, progress=emit)
        if (args.geography or args.all) and not failed:
            emit("Prepare exact-cohort WGS84 geometry")
            stages["geography"] = prepare_geography(context, refresh=args.refresh_geography)
        if (args.verify or args.all) and not failed:
            cached = cached_verification(context) if args.all else None
            if cached is not None:
                emit("Reuse verified reconstruction/inference evidence")
            stages["verification"] = cached or verify_generated(context, progress=emit)
        readiness = data_readiness(context)
        if not any([args.download,args.build,args.geography,args.verify,args.all,args.import_source]):
            failed = any(r["status"] != "READY" for r in readiness["raw_datasets"]+readiness["processed_datasets"]) or any(w["status"] != "READY" for w in readiness["workflows"].values()) or not readiness["model_artifact_available"]
        result = dict(stages=stages, readiness=readiness, status="FAILED" if failed else "COMPLETED")
        if report_path:
            atomic_json(report_path, result)
        if args.json:
            print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
        else:
            for dataset in readiness["raw_datasets"]+readiness["processed_datasets"]:
                print(f"{dataset['status']:22s} {dataset['local_path']}")
            for workflow, status in readiness["workflows"].items():
                print(f"{status['status']:22s} workflow: {workflow}")
            print("Local technical readiness does not grant data redistribution rights.")
        return 2 if failed else 0
    except (ContractError, OSError, ValueError, KeyError, AssertionError) as exc:
        print(f"Data preparation failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
