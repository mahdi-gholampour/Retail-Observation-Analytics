"""Command-line entry point for the offline analytics demonstration."""

import argparse
import csv
import io
import json
from pathlib import Path
import sys
from typing import Any

from .core import MODES, Settings, analyze

MAX_BYTES = 2 * 1024 * 1024
CSV_FIELDS = (
    "product", "category", "observed_count", "expected", "minimum",
    "status", "review_required",
)


def _reject_constant(value: str) -> None:
    raise ValueError("nonfinite JSON constant")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key")
        result[key] = value
    return result


def read_observation(path: Path) -> Any:
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("input exceeds 2 MiB limit")
    return json.loads(
        raw.decode("utf-8"),
        parse_constant=_reject_constant,
        object_pairs_hook=_unique_object,
    )


def review_csv(report: dict) -> str:
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=CSV_FIELDS, lineterminator="\n")
    writer.writeheader()
    for row in report["inventory_review"]:
        if row["review_required"]:
            writer.writerow({**row, "review_required": "true"})
    return buffer.getvalue()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="UTF-8 observation JSON")
    parser.add_argument("--confidence", type=float, default=0.25)
    parser.add_argument("--iou-threshold", type=float, default=0.85)
    parser.add_argument("--overlap-mode", choices=MODES, default="same-product")
    parser.add_argument("--format", choices=("json", "review-csv"), default="json")
    args = parser.parse_args(argv)
    try:
        settings = Settings(args.confidence, args.iou_threshold, args.overlap_mode)
        report = analyze(read_observation(args.input), settings)
        output = (
            json.dumps(report, indent=2, allow_nan=False) + "\n"
            if args.format == "json" else review_csv(report)
        )
    except (OSError, ValueError, RecursionError) as exc:
        # Avoid echoing raw input or filesystem paths in a user-facing error.
        message = "cannot read input" if isinstance(exc, OSError) else (
            "JSON nesting exceeds supported depth" if isinstance(exc, RecursionError)
            else str(exc)
        )
        print(f"Input error: {message}", file=sys.stderr)
        return 2
    sys.stdout.write(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
