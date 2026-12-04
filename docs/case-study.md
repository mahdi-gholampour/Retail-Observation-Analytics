# Case study — reliable records from detection observations

## Business problem

A vision detector can return duplicate boxes, uncertain labels and missed products. A downstream inventory system must make the provenance of these observations visible rather than treating an image as a verified stock count.

## Design and result

The maintained contract validates frame bounds, identifiers, labels, category consistency and finite confidence. Deterministic same-product overlap suppression records which observation was retained; alternative policies are explicit. The synthetic fixture contains six detections: one below threshold, one same-product duplicate and four retained. Three product rows require human review. The JSON preserves decision history and the CSV is a review queue rather than a stock adjustment.

[Input](../examples/observation.json) · [Actual expected JSON](../examples/expected-report.json) · [CSV](../examples/expected-review.csv) · [Design](design.md) · [Core code](../inventory_analytics/core.py)

## Qualification boundary

The module consumes supplied records and does not run a detector. A real pilot would require authorized observations, independent physical counts, an evaluated detector, calibrated duplicate policies and integration with stock reconciliation and operator procedures. No ERP integration, commercial impact or physical inventory accuracy is claimed. This is an AI-assisted engineering sample, not the original restricted research project.
