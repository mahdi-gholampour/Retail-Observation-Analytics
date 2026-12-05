# Retail Observation Analytics

A review tool for the step after object detection. It converts supplied detections from one shelf image into traceable product observations and a review queue for an inventory analyst. Each discarded detection and review flag can be explained from the same input record.

## From six detections to three reviews

**6 supplied records → 4 retained observations → 3 products flagged for review.** In the fictional `synthetic-shelf-001` fixture, `d05` falls below confidence 0.25, and `d02` overlaps the stronger same-product detection `d01` above the 0.85 IoU threshold.

| Product | Observed | Review decision |
| --- | ---: | --- |
| drink | 1 | No review. Meets its minimum of 1. |
| food | 0 | Review. No detection survived filtering. |
| snack | 2 | Review. Below the minimum of 3. |
| unlisted-item | 1 | Review. Absent from the reference list. |

An observation is a count retained from this image. The queue directs a person to investigate. The fixture cannot establish an empty shelf or actual stock on hand.

[Input detections](examples/observation.json) · [JSON with per-detection decisions](examples/expected-report.json) · [Review CSV](examples/expected-review.csv) · [Case study](docs/case-study.md) · [Design decisions](docs/design.md)

## Engineering highlights

- Explicit, versioned input contract with bounded file/row sizes, unique identifiers, consistent categories and pixel-box validation.
- Configurable confidence filtering and deterministic greedy IoU overlap suppression, with conservative same-product matching by default.
- Per-detection decision history linking suppressed predictions to retained observations.
- Reference inventory review states, including unobserved, below minimum, above reference and unlisted products.
- Machine-readable JSON and review-only CSV, no runtime dependencies beyond Python.
- Automated domain, randomized invariant and end-to-end CLI tests. The synthetic outputs are regression fixtures, not neural-network predictions.

## Architecture

```mermaid
flowchart TD
    A[Synthetic or authorized detection JSON] --> B[Contract validation]
    B --> C[Confidence filter]
    C --> D[Configurable IoU suppression]
    D --> E[Counts and decision audit]
    B --> F[Inventory targets]
    E --> G[Reference comparison]
    F --> G
    G --> H[Review queue CSV]
    E --> I[Traceable JSON report]
    G --> I
```

## Run the sample

Python 3.11 or 3.12. From this directory:

```bash
python -m inventory_analytics examples/observation.json
python -m inventory_analytics examples/observation.json --format review-csv
python -m unittest discover -s tests -v
```

No API key, package installation, network access, model or dataset is needed at runtime. The program writes to standard output; validation errors go to standard error and exit with code 2, without a partial report. On systems with a different Python executable name, use `python3`.

Compare overlap policies using `--overlap-mode off` or `--overlap-mode class-agnostic`; the latter can suppress different overlapping products and is not qualified for real retail images.

## Data contract

The root object has exactly `schema_version` (integer 1), `observation_id`, `frame` (integer width and height), `detections` and `inventory`. Each detection has `detection_id`, `product`, `category`, numeric `confidence` in [0,1] and `box` as [x1,y1,x2,y2] in pixel coordinates. Coordinates must lie inside the image boundary (x2 may equal width; y2 may equal height); box width and height must be at least one pixel. Inventory rows provide `product`, `category`, integer `expected` and `minimum` (0 ≤ minimum ≤ expected). Duplicate IDs, duplicate inventory products, inconsistent categories and invalid values are rejected.

## Source layout

```text
inventory_analytics/    Domain logic and command-line interface
tests/                  Domain and subprocess tests
examples/               Fictional input and expected output
docs/design.md          Design rationale, tradeoffs and qualification scope
```

## Standalone verification — recorded baseline

**29 tests per Python 3.11 / 3.12 environment · 99.21% combined line/branch coverage · exact JSON/CSV fixture checks.** [Successful run](https://github.com/mahdi-gholampour/Retail-Observation-Analytics/actions/runs/47334645622) · [Structured verification](evidence/standalone-verification.json).

Both downloaded artifacts were inspected. The generated JSON matches the committed fixture semantically and the review CSV matches byte-for-byte in both environments. No third-party runtime dependency is required; the installed tooling is only coverage and Ruff. Evidence verification checked 18 local paths and three fixture digests. These are software-contract results on fictional observations, not physical inventory accuracy.

## Historical verification evidence

The initial [public GitHub Actions run](https://github.com/mahdi-gholampour/mahdi-gholampour/actions/runs/47206528360) completed successfully on Python 3.11 and 3.12 (29 tests passed in each environment). Both jobs compiled the source, ran the domain and CLI suites and independently compared the command-line JSON and CSV outputs against the committed fixtures.

These checks establish software behavior in the tested environments; they do not establish detector accuracy or real inventory accuracy. See [design decisions](docs/design.md) for the scope.

## Provenance and scope

The analytics CLI is a separately engineered, AI-assisted portfolio extension of the Smart Retail research. The [published research source slice](research/smart-retail) has its own synthetic input and provenance. The original research notebook and original datasets, weights, images and reports remain private. Work/Codex reproduced the public CLI fixture and checked its outputs. The example concerns downstream software behavior. Detector accuracy, physical stock accuracy, production availability and ERP integration were outside the evaluation.

## Standalone verification

[Case study](docs/case-study.md) · [Verification protocol](docs/verification.md) · [Source snapshot](evidence/source-snapshot.json)

This repository is prepared from the already-public parent snapshot, preserving the application, original test code, fixtures and recorded evidence. Repository-specific documentation and CI are adapted for independent use. Historical measurements apply only to their cited original runs. The first standalone run is now recorded above; future changes require their own verification.

The parent [reviewer guide](https://github.com/mahdi-gholampour/mahdi-gholampour/blob/main/docs/reviewer-guide.md) runs this analytics fixture alongside the connected steel/quality workflow. Retail is a separate business example; it has no runtime dependency on those applications and does not simulate their factory integration.
