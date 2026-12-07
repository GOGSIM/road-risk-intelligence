"""Verify the extracted core against local research; never overwrite research files."""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from road_risk.ottawa.configuration import load_context
from road_risk.ottawa.verification import verify_research


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-retraining", action="store_true", help="Verify only the existing artifact, without the separate training check")
    parser.add_argument("--output", type=Path, help="Optional aggregate JSON under repository .runtime/; never official reports")
    args = parser.parse_args()
    output = None
    if args.output is not None:
        output = (ROOT / args.output).resolve()
        if not output.is_relative_to((ROOT / ".runtime").resolve()) or output.suffix != ".json":
            parser.error("--output must be a JSON file inside repository .runtime/")
    result = verify_research(load_context(), include_retraining=not args.skip_retraining, progress=lambda message: print(message, file=sys.stderr, flush=True))
    text = json.dumps(result, indent=2, allow_nan=False) + "\n"
    if output is not None:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
