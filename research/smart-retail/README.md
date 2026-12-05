# Smart Retail Inventory research source

From Smart-Retail-Inventory-Intelligence at source SHA 7684437b39af51e0457b2d58c78e6cff4c7e10bd. This is the original project's independent processing and inventory-review code, related historical source and its documented research record. The separate retail CLI at the root of this repository keeps its existing interface and behavior.

## Run the maintained processing and review

Python 3.10+ and the standard library are sufficient.

```sh
python src/retail.py examples/synthetic_basket.json
python -m unittest discover -s tests -v
```

The sample detections are fictional. The notebook is a historical source excerpt, with non-detector preparation, COCO conversion, counting and reporting cells retained. The model dependency install, its import, training/validation/inference cells, and Colab credential upload, media upload and directory deletion were omitted. The original model and its dataset are separate. See the [RPC project page](https://rpc-dataset.github.io/) for the independently obtained research dataset and applicable terms. No data, private report, historical images, outputs, credentials, or weights are distributed.

[Historical detector and model evaluation](docs/research-evidence.md) preserves the recorded research metrics. These have not been reproduced by the analytics software tests. No new open-source license is granted.
