# Retail Observation Analytics

[![Standalone verification](https://github.com/mahdi-gholampour/Retail-Observation-Analytics/actions/workflows/standalone.yml/badge.svg?branch=main)](https://github.com/mahdi-gholampour/Retail-Observation-Analytics/actions/workflows/standalone.yml)

**Public engineering sample · Python · Computer vision post-processing · Information systems**

Turn detection records from a single image into traceable product counts and an actionable review queue. This standalone sample illustrates the boundary between an AI model and the business system that consumes its output.

[Design decisions](docs/design.md) · [Input example](examples/observation.json) · [Expected JSON](examples/expected-report.json) · [Review CSV](examples/expected-review.csv)

[Engineering portfolio](https://github.com/mahdi-gholampour) · [Case study](docs/case-study.md)

## Standalone verification — recorded baseline

**29 tests per Python 3.11 / 3.12 environment · 99.21% combined line/branch coverage · exact JSON/CSV fixture checks.** [Successful run](https://github.com/mahdi-gholampour/Retail-Observation-Analytics/actions/runs/47334645622) · [Structured verification](evidence/standalone-verification.json).

Both downloaded artifacts were inspected. The generated JSON matches the committed fixture semantically and the review CSV matches byte-for-byte in both environments. No third-party runtime dependency is required; the installed tooling is only coverage and Ruff. Evidence verification checked 18 local paths and three fixture digests. These are software-contract results on fictional observations, not physical inventory accuracy.

## Engineering highlights

- Explicit, versioned input contract with bounded file/row sizes, unique identifiers, consistent categories and pixel-box validation.
- Configurable confidence filtering and deterministic greedy IoU overlap suppression, with conservative same-product matching by default.
- Per-detection decision history linking suppressed predictions to retained observations.
- Reference inventory review states, including unobserved, below minimum, above reference and unlisted products.
- Machine-readable JSON and review-only CSV, no runtime dependencies beyond Python.
- Automated domain, randomized invariant and end-to-end CLI tests. The synthetic outputs are regression fixtures, not neural-network predictions.

## Architecture

```mermaid
flowchart LR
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

## Example results

| Supplied detection records | Below confidence | Suppressed overlap | Retained |
|---:|---:|---:|---:|
| 6 | 1 | 1 | 4 |

| Product | Observed | Reference status | Review |
|---|---:|---|---|
| drink | 1 | within reference | No |
| food | 0 | not observed | Yes |
| snack | 2 | below minimum | Yes |
| unlisted-item | 1 | unlisted observed | Yes |

The sample uses fictional records only. Review does not mean physical shortage. A missing detection cannot establish an empty shelf. See [the complete expected output](examples/expected-report.json) for the audit trail.

## Historical verification evidence

The initial [public GitHub Actions run](https://github.com/mahdi-gholampour/mahdi-gholampour/actions/runs/47206528360) completed successfully on Python 3.11 and 3.12 (29 tests passed in each environment). Both jobs compiled the source, ran the domain and CLI suites and independently compared the command-line JSON and CSV outputs against the committed fixtures.

These checks establish software behavior in the tested environments; they do not establish detector accuracy or real inventory accuracy. See [design decisions](docs/design.md) for the scope.

## Data contract

The root object has exactly `schema_version` (integer 1), `observation_id`, `frame` (integer width and height), `detections` and `inventory`. Each detection has `detection_id`, `product`, `category`, numeric `confidence` in [0,1] and `box` as [x1,y1,x2,y2] in pixel coordinates. Coordinates must lie inside the image boundary (x2 may equal width; y2 may equal height); box width and height must be at least one pixel. Inventory rows provide `product`, `category`, integer `expected` and `minimum` (0 ≤ minimum ≤ expected). Duplicate IDs, duplicate inventory products, inconsistent categories and invalid values are rejected.

## Source layout

```text
inventory_analytics/    Domain logic and command-line interface
tests/                  Domain and subprocess tests
examples/               Fictional input and expected output
docs/design.md          Design rationale, tradeoffs and qualification scope
```

## Provenance and scope

This public sample is a separately engineered, AI-assisted extension of the original Smart Retail project concepts. The historical research notebook and all original datasets, weights, images and reports remain private. It validates downstream software behavior rather than detector accuracy, real inventory accuracy, production availability or ERP integration. The original restricted project is not distributed with this sample.

## Standalone verification

[Case study](docs/case-study.md) · [Verification protocol](docs/verification.md) · [Source snapshot](evidence/source-snapshot.json)

This repository is prepared from the already-public parent snapshot, preserving the application, original test code, fixtures and recorded evidence. Repository-specific documentation and CI are adapted for independent use. Historical measurements apply only to their cited original runs. The first standalone run is now recorded above; future changes require their own verification.

The parent [reviewer guide](https://github.com/mahdi-gholampour/mahdi-gholampour/blob/main/docs/reviewer-guide.md) runs this analytics fixture alongside the connected steel/quality workflow. Retail is a separate business example; it has no runtime dependency on those applications and does not simulate their factory integration.
