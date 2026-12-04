"""Validate and aggregate one image's detection records; never infer physical stock."""

from collections import Counter
from dataclasses import dataclass
import re
from typing import Any

MAX_ROWS = 1000
MAX_DIMENSION = 100_000
MAX_QUANTITY = 1_000_000
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
MODES = ("same-product", "class-agnostic", "off")
Box = tuple[float, float, float, float]


def _object(value: Any, fields: set[str], context: str) -> dict:
    if not isinstance(value, dict) or set(value) != fields:
        raise ValueError(f"{context}: expected exactly {', '.join(sorted(fields))}")
    return value


def _identifier(value: Any, context: str) -> str:
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise ValueError(f"{context}: expected a 1-64 character ASCII identifier")
    return value


def _integer(value: Any, low: int, high: int, context: str) -> int:
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{context}: expected an integer in [{low}, {high}]")
    return value


def _number(value: Any, low: float, high: float, context: str) -> float:
    # Validate range before conversion, including huge integers, NaN and infinity.
    if type(value) not in (int, float) or not low <= value <= high:
        raise ValueError(f"{context}: expected a finite number in [{low}, {high}]")
    return float(value)


def _rows(value: Any, context: str) -> list:
    if not isinstance(value, list) or len(value) > MAX_ROWS:
        raise ValueError(f"{context}: expected a list of at most {MAX_ROWS} rows")
    return value


@dataclass(frozen=True)
class Settings:
    confidence: float = 0.25
    iou_threshold: float = 0.85
    overlap_mode: str = "same-product"

    def __post_init__(self) -> None:
        _number(self.confidence, 0, 1, "confidence threshold")
        _number(self.iou_threshold, 0, 1, "IoU threshold")
        if self.iou_threshold == 0:
            raise ValueError("IoU threshold must be positive")
        if self.overlap_mode not in MODES:
            raise ValueError("invalid overlap mode")


@dataclass(frozen=True)
class Detection:
    detection_id: str
    product: str
    category: str
    confidence: float
    box: Box


@dataclass(frozen=True)
class Target:
    product: str
    category: str
    expected: int
    minimum: int


def _detection(row: Any, width: int, height: int, context: str) -> Detection:
    row = _object(row, {"detection_id", "product", "category", "confidence", "box"}, context)
    coords = row["box"]
    if not isinstance(coords, list) or len(coords) != 4:
        raise ValueError(f"{context}.box: expected four xyxy coordinates")
    x1, y1, x2, y2 = (
        _number(value, 0, limit, f"{context}.box")
        for value, limit in zip(coords, (width, height, width, height))
    )
    if x2 - x1 < 1 or y2 - y1 < 1:
        raise ValueError(f"{context}.box: width and height must be at least one pixel")
    return Detection(
        _identifier(row["detection_id"], f"{context}.detection_id"),
        _identifier(row["product"], f"{context}.product"),
        _identifier(row["category"], f"{context}.category"),
        _number(row["confidence"], 0, 1, f"{context}.confidence"),
        (x1, y1, x2, y2),
    )


def _target(row: Any, context: str) -> Target:
    row = _object(row, {"product", "category", "expected", "minimum"}, context)
    expected = _integer(row["expected"], 0, MAX_QUANTITY, f"{context}.expected")
    return Target(
        _identifier(row["product"], f"{context}.product"),
        _identifier(row["category"], f"{context}.category"),
        expected,
        _integer(row["minimum"], 0, expected, f"{context}.minimum"),
    )


def intersection_over_union(a: Box, b: Box) -> float:
    """IoU for validated, nondegenerate pixel boxes."""
    overlap_width = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    overlap_height = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    overlap = overlap_width * overlap_height
    area_a = (a[2] - a[0]) * (a[3] - a[1])
    area_b = (b[2] - b[0]) * (b[3] - b[1])
    return overlap / (area_a + area_b - overlap)


def _audit_row(d: Detection, decision: str, duplicate_of: str | None = None) -> dict:
    return {
        "detection_id": d.detection_id,
        "product": d.product,
        "category": d.category,
        "confidence": d.confidence,
        "box": list(d.box),
        "decision": decision,
        "duplicate_of": duplicate_of,
    }


def _review(product: str, category: str, count: int, target: Target | None) -> dict:
    if target is None:
        status, required = "unlisted_observed", True
    elif count == 0:
        status, required = "not_observed", target.expected > 0
    elif count < target.minimum:
        status, required = "below_minimum_observed", True
    elif count > target.expected:
        status, required = "above_reference_observed", True
    else:
        status, required = "within_reference_observed", False
    return {
        "product": product,
        "category": category,
        "observed_count": count,
        "expected": target.expected if target else None,
        "minimum": target.minimum if target else None,
        "status": status,
        "review_required": required,
    }


def analyze(payload: Any, settings: Settings = Settings()) -> dict:
    """Return a deterministic audit and review queue for one validated observation.

    Inputs are never mutated. An invalid row rejects the entire observation.
    """
    payload = _object(
        payload, {"schema_version", "observation_id", "frame", "detections", "inventory"},
        "observation",
    )
    _integer(payload["schema_version"], 1, 1, "schema_version")
    observation_id = _identifier(payload["observation_id"], "observation_id")
    frame = _object(payload["frame"], {"width", "height"}, "frame")
    width = _integer(frame["width"], 1, MAX_DIMENSION, "frame.width")
    height = _integer(frame["height"], 1, MAX_DIMENSION, "frame.height")
    targets: dict[str, Target] = {}
    categories: dict[str, str] = {}
    for i, row in enumerate(_rows(payload["inventory"], "inventory")):
        target = _target(row, f"inventory[{i}]")
        if target.product in targets:
            raise ValueError("duplicate inventory product")
        targets[target.product] = target
        categories[target.product] = target.category

    detections = []
    ids = set()
    for i, row in enumerate(_rows(payload["detections"], "detections")):
        d = _detection(row, width, height, f"detections[{i}]")
        if d.detection_id in ids:
            raise ValueError("duplicate detection identifier")
        ids.add(d.detection_id)
        if categories.setdefault(d.product, d.category) != d.category:
            raise ValueError("inconsistent product category")
        detections.append(d)

    # Higher confidence wins; stable ID breaks ties, independent of input order.
    kept: list[Detection] = []
    audit = []
    for d in sorted(detections, key=lambda item: (-item.confidence, item.detection_id)):
        if d.confidence < settings.confidence:
            audit.append(_audit_row(d, "below_confidence"))
            continue
        duplicate = None
        if settings.overlap_mode != "off":
            for previous in kept:
                if settings.overlap_mode == "same-product" and previous.product != d.product:
                    continue
                if intersection_over_union(previous.box, d.box) >= settings.iou_threshold:
                    duplicate = previous.detection_id
                    break
        if duplicate is not None:
            audit.append(_audit_row(d, "overlap_suppressed", duplicate))
        else:
            kept.append(d)
            audit.append(_audit_row(d, "retained"))

    product_counts = Counter(d.product for d in kept)
    category_counts = Counter(d.category for d in kept)
    decisions = Counter(row["decision"] for row in audit)
    review = [
        _review(p, categories[p], product_counts[p], targets.get(p))
        for p in sorted(targets.keys() | product_counts.keys())
    ]
    return {
        "schema_version": 1,
        "observation_id": observation_id,
        "frame": {"width": width, "height": height},
        "settings": {
            "confidence": float(settings.confidence),
            "iou_threshold": float(settings.iou_threshold),
            "overlap_mode": settings.overlap_mode,
        },
        "summary": {
            "input_detections": len(detections),
            "below_confidence": decisions["below_confidence"],
            "overlap_suppressed": decisions["overlap_suppressed"],
            "retained_detections": len(kept),
            "review_required_products": sum(row["review_required"] for row in review),
        },
        "product_counts": dict(sorted(product_counts.items())),
        "category_counts": dict(sorted(category_counts.items())),
        "inventory_review": review,
        "detection_audit": sorted(audit, key=lambda row: row["detection_id"]),
        "evidence_scope": "Image observations only; confirm physical inventory independently.",
    }
