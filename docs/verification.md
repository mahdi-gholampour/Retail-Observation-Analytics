# Independent verification protocol

The original public portfolio's recorded results remain historical. This standalone repository has its own workflow and uses clean virtual environments, pinned verification dependencies, Python compilation, a correctness-focused lint baseline, unit/CLI tests and combined line/branch coverage (floor 98%). Both JSON and CSV outputs are compared to committed fixtures. Local Markdown paths, fixed evidence hashes and selected credential patterns in HEAD-reachable UTF-8 Git history are checked. The application has no third-party runtime dependencies; verification tooling is not a runtime dependency.

Installations are recorded by pip; this does not establish a universal hash-locked environment. The historical metrics and images are not replaced with invented standalone results. See [source snapshot](../evidence/source-snapshot.json), [workflow](../.github/workflows/standalone.yml) and [case study](case-study.md). No source material from the restricted research repositories is included. No security certification or actual factory validation is implied.

## Local preparation preflight

[Local preflight record](../evidence/local-preflight.json) reports actual execution before repository creation. The steel preflight used the available Pillow 12.3.0 rather than the pinned standalone Pillow 13.0.0; exact dependency, lint, coverage and independent workflow verification remain separate. The retail sample uses only the Python standard library.

## First independent CI baseline

[Run 47334645622](https://github.com/mahdi-gholampour/Retail-Observation-Analytics/actions/runs/47334645622) on commit `13334409342b4e9ce0d9dcda803d5b024ac40736` completed successfully. [Structured evidence](../evidence/standalone-verification.json) records the verified job and artifact identifiers, coverage and scope.

Both downloaded artifacts were inspected. The generated JSON matches the committed fixture semantically and the review CSV matches byte-for-byte in both environments. No third-party runtime dependency is required; the installed tooling is only coverage and Ruff. Evidence verification checked 18 local paths and three fixture digests. These are software-contract results on fictional observations, not physical inventory accuracy.

The preparation preflight and source snapshot are historical records, not current environment claims. No license grant or industrial qualification is implied.
