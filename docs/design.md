# Design decisions and verification boundaries

## Problem and lineage

The original undergraduate Smart Retail project explored product detection, counts and inventory comparisons. Its source notebook, dataset, detector weights and original images are not distributed. This independently runnable public sample is an AI-assisted engineering extension of the portfolio analytics concept, not a reproduction of the historical detector. It deliberately works on supplied observations, so a reviewer can run and inspect the whole application without private assets, GPU or paid APIs.

## Decisions

| Decision | Rationale | Tradeoff |
|---|---|---|
| One observation per input | Keeps frame bounds and count semantics explicit | Does not merge video frames or count across cameras |
| Strict versioned data contract | Rejects inconsistent identifiers, categories and malformed geometry before aggregation | Upstream systems must normalize their output |
| Same-product overlap suppression by default | Avoids deleting different products solely because boxes overlap | Different-class duplicates can remain; class-agnostic mode is opt-in |
| Stable confidence/ID order | Deterministic output and traceable suppression | Score ordering is a heuristic, not calibrated probability |
| Review states rather than stock mutation | Missing detection is not proof of missing physical stock | Requires operator or inventory-system reconciliation |
| JSON audit plus review-only CSV | Supports inspection, reproducibility and downstream consumption | No database, ERP/POS connector or automatic order |
| Standard-library runtime | Minimal installation and dependency surface | No image inference, UI or third-party visualization |

## Complexity and safeguards

For n supplied detections, sorting is O(n log n); greedy overlap comparison is O(n²) worst-case and O(n) auxiliary memory. The single-observation contract caps both detection and inventory arrays at 1,000 rows, input files at 2 MiB, frame dimensions at 100,000 pixels, and reference quantities at 1,000,000. Pixel boxes must have at least one pixel of width and height. These are engineering guards, not throughput guarantees. Identifiers are case-sensitive, ASCII-only and start with an alphanumeric character, reducing CSV formula interpretation risk; free-text display names belong in a separate catalog. Duplicate JSON object keys are rejected at the CLI boundary.

## Validation

Automated tests cover input contracts, invalid values, overlap decisions, deterministic ordering, review-state rules, randomized accounting invariants and actual subprocess CLI behavior. The exact JSON and CSV fixtures are regression targets. The randomized fixtures are seeded software checks, not samples of a real shelf or a detector benchmark.

## What remains outside scope

A real rollout needs permission-cleared labeled images, held-out detector evaluation, camera coverage and calibration, reconciliation with the inventory source of truth, load measurements, authentication, deployment monitoring and integration contracts. The original YOLO experiment was exploratory; no improvement in its model accuracy is asserted. Do not equate observed count with physical stock or use this example to trigger purchases automatically.
