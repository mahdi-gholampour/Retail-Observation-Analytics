"""Deterministic analysis of object-detection records; no neural model is loaded."""
import argparse
from collections import Counter
from dataclasses import dataclass
import json
from math import isfinite
from pathlib import Path


@dataclass(frozen=True)
class Detection:
    product: str
    category: str
    confidence: float
    box: tuple

    @classmethod
    def parse(cls, row):
        if not isinstance(row, dict):
            raise ValueError('Detection must be an object')
        product, category = row.get('product'), row.get('category')
        score, box = row.get('confidence'), row.get('box')
        if any(not isinstance(s, str) or not s.strip() for s in (product, category)):
            raise ValueError('Product and category must be nonempty strings')
        if type(score) not in (int, float) or not isfinite(score) or not 0 <= score <= 1:
            raise ValueError('Invalid confidence')
        if not isinstance(box, (list, tuple)) or len(box) != 4 or any(
            type(x) not in (int, float) or not isfinite(x) for x in box
        ) or not (0 <= box[0] < box[2] and 0 <= box[1] < box[3]):
            raise ValueError('Invalid xyxy box')
        return cls(product.strip(), category.strip(), float(score), tuple(box))


def iou(a, b):
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    overlap = max(0, x2-x1) * max(0, y2-y1)
    union = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - overlap
    return overlap / union if union else 0.0


RULES = {
    'snacks': 'Consider a complementary beverage.',
    'drinks': 'Consider a complementary snack.',
    'food': 'Consider a complementary condiment.',
    'hygiene': 'Consider complementary personal-care accessories.',
    'stationery': 'Consider a complementary notebook or pen.',
}


def analyze(records, inventory, min_confidence=0.25, overlap_threshold=0.85, *,
            cross_product_suppression=False):
    """Reports observations; cross-product suppression is explicit and opt-in."""
    if type(cross_product_suppression) is not bool:
        raise ValueError('cross_product_suppression must be boolean')
    if type(min_confidence) not in (float, int) or not 0 <= min_confidence <= 1:
        raise ValueError('Invalid minimum confidence')
    if overlap_threshold is not None and (type(overlap_threshold) not in (float, int)
                                            or not 0 < overlap_threshold <= 1):
        raise ValueError('Invalid overlap threshold')
    if not isinstance(records, list) or not isinstance(inventory, list):
        raise ValueError('Detections and inventory must be lists')
    parsed = [Detection.parse(row) for row in records]
    candidates = sorted((d for d in parsed if d.confidence >= min_confidence),
                        key=lambda d: (-d.confidence, d.product, d.category, d.box))
    kept, suppressed = [], []
    ambiguous_pairs = set()
    for d in candidates:
        overlapping = [k for k in kept if overlap_threshold is not None
                       and iou(d.box, k.box) >= overlap_threshold]
        # Different labels can be distinct occluded products or a detector error.
        # Do not silently turn this ambiguity into a stock-count decision.
        ambiguous_pairs.update(tuple(sorted((d.product, k.product)))
                               for k in overlapping if d.product != k.product)
        if any(d.product == k.product or cross_product_suppression for k in overlapping):
            suppressed.append(d)
        else:
            kept.append(d)
    ambiguous_products = {p for pair in ambiguous_pairs for p in pair}
    counts = Counter(d.product for d in kept)
    categories = Counter(d.category for d in kept)
    shelf = []
    seen = set()
    for row in inventory:
        if not isinstance(row, dict):
            raise ValueError('Inventory row must be an object')
        name, expected, minimum = row.get('product'), row.get('expected'), row.get('minimum')
        if not isinstance(name, str) or not name.strip() or name.strip() in seen:
            raise ValueError('Invalid or duplicate inventory product')
        if type(expected) is not int or type(minimum) is not int or not 0 <= minimum <= expected:
            raise ValueError('Invalid stock thresholds')
        name = name.strip()
        seen.add(name)
        observed = counts[name]
        # A missing detection is not proof of an empty shelf.
        status = 'not_observed' if observed == 0 else ('below_minimum_observed' if observed < minimum else 'minimum_met_observed')
        shelf.append({'product': name, 'detected_count': observed, 'expected': expected,
                      'minimum': minimum, 'status': status,
                      'overlap_review_required': name in ambiguous_products,
                      'review_required': observed < minimum or observed == 0 or name in ambiguous_products})
    return {'input_detections': len(parsed), 'below_confidence': len(parsed)-len(candidates),
            'overlap_suppressed': len(suppressed), 'retained_detections': len(kept),
            'overlap_mode': ('disabled' if overlap_threshold is None else
                             'cross-product' if cross_product_suppression else 'same-product'),
            'ambiguous_product_pairs': [list(pair) for pair in sorted(ambiguous_pairs)],
            'product_counts': dict(sorted(counts.items())),
            'category_counts': dict(sorted(categories.items())), 'shelf': shelf,
            'recommendations': [{'category': c, 'message': RULES[c]} for c in sorted(categories) if c in RULES],
            'evidence_scope': 'Detection-derived observations; confirm against physical inventory.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--min-confidence', type=float, default=0.25)
    parser.add_argument('--overlap-threshold', type=float, default=0.85)
    overlap_mode = parser.add_mutually_exclusive_group()
    overlap_mode.add_argument('--no-overlap-suppression', action='store_true')
    overlap_mode.add_argument('--cross-product-suppression', action='store_true',
                              help='Use legacy cross-product suppression; still report ambiguity')
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding='utf-8'))
    result = analyze(data['detections'], data['inventory'], args.min_confidence,
                     None if args.no_overlap_suppression else args.overlap_threshold,
                     cross_product_suppression=args.cross_product_suppression)
    print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))


if __name__ == '__main__':
    main()
