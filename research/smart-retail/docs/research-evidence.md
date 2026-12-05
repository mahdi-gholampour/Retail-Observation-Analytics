# Historical research evidence

Source: uploaded `Store.zip`, containing the original SSP notebook and a 73-page Persian undergraduate project report (Shahrekord University, Shahrivar 1405). The original report is excluded from distribution. The following numbers are transcribed from the saved notebook outputs and cross-checked against the report abstract, not freshly reproduced model training.

## Dataset preparation and training

- RPC retail product checkout dataset, 200 classes; the recorded compressed Kaggle archive size was 25.34 GiB. The saved download output lists CC-BY-NC-SA-4.0; confirm the actual applicable terms before further use or distribution.
- Class-aware selection with seed 42, conversion from COCO to YOLO, 5,000 training images and 1,000 validation images copied with zero skips reported. This does not establish split integrity or class balance.
- Historical training: pretrained YOLOv8n, 416-pixel input, batch 4, planned 20 epochs, patience 2, Tesla T4, Ultralytics 8.4.92. The archived validation contains 12,278 instances in 1,000 images.

## Detector baseline

| Evaluation | Precision | Recall | mAP50 | mAP50–95 |
| --- | ---: | ---: | ---: | ---: |
| Epoch 11, training-time validation | 0.0893 | 0.0682 | 0.0209 | 0.0155 |
| Separate validation, imgsz=320, conf=0.25 | 0.0362 | 0.00703 | 0.00187 | 0.00148 |

The final validation recorded 0.6767 ms preprocessing, 2.7087 ms inference and 2.0994 ms postprocessing per image (about 5.48 ms summed, excluding training loss). This is an archived stage-timing result, not a sustained end-to-end latency benchmark.

These metrics demonstrate a weak exploratory detector, not a reliable 200-class product recognition system. The report attributes the weakness to a possible train/validation domain gap (single-product vs multi-product images), limited training and evaluation settings. The saved example also shows nearly identical boxes assigned to different classes, which can inflate counts. These are historical observations and hypotheses, not a controlled causal ablation.

## Maintained portfolio analytics module

The new Python module intentionally separates business logic from detector quality. Its synthetic fixtures cover class-agnostic overlap suppression, confidence filtering, count aggregation, inventory observation status and deterministic category rules. Missing detections are treated as uncertain observations rather than proof of empty shelves. The overlap threshold is a configurable heuristic; it can suppress adjacent real objects and is not validated on the RPC dataset. No live SMS sending, POS or physical inventory integration is claimed.

Run `python -m unittest discover -s tests -v` and `python src/retail.py examples/synthetic_basket.json`. All 15 software tests passed locally in the review environment; see [test output](offline-tests.txt). Synthetic inputs and example output are in `examples/`. The trained model checkpoint and real images are not available in the archive, so training and live image inference were not repeated.

## Maintained overlap-policy correction

The historical class-agnostic heuristic could remove one product based solely on a higher-scoring overlapping different label. The default now suppresses only same-product overlaps, reports cross-product label ambiguity and marks affected inventory entries for review. The previous behavior is available through the explicit `--cross-product-suppression` switch. Disabling overlap suppression disables overlap assessment as well. The example JSON now represents the new default contract; the historical 15-test record and detector metrics above remain unchanged. This is a conservative software decision, not a validation of actual shelf counts.
