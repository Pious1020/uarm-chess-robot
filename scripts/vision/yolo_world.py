#!/usr/bin/env python3
"""
yolo_world.py — open-vocabulary detection with YOLO-World (run + CoreML export + benchmark).

YOLO-World detects ANY class you name in plain text (no retraining). On the Mac it does this at
RUNTIME. For the iPhone (CoreML), the vocabulary is BAKED IN at export time: set the classes, export,
and the phone runs a normal fast detector for exactly those words. To change the words, re-export.

Usage:
  # run on an image with custom prompts (Mac, runtime open-vocab):
  python yolo_world.py --classes "lego brick,coffee mug,hand" --image path.jpg
  # export the BIG model, int8-quantized weights, vocab baked in, for the iOS app:
  python yolo_world.py --model yolov8x-worldv2.pt --classes "red brick,blue brick" \
      --export-coreml --int8
  # time an exported mlpackage on this Mac's Neural Engine (indicative for the A15):
  python yolo_world.py --classes ignored --benchmark models/yolov8x-worldv2.mlpackage
"""
import argparse, os, time

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="yolov8s-worldv2.pt", help="YOLO-World weights (s/m/l/x-worldv2)")
    ap.add_argument("--classes", required=True, help="comma-separated text prompts")
    ap.add_argument("--image", help="run detection on this image (runtime open-vocab)")
    ap.add_argument("--export-coreml", action="store_true", help="export CoreML with these classes baked in")
    ap.add_argument("--imgsz", type=int, default=640, help="export/run input size")
    ap.add_argument("--half", action="store_true", help="export FP16 weights (2x smaller than FP32)")
    ap.add_argument("--int8", action="store_true", help="export INT8 weights (4x smaller, ~same speed)")
    ap.add_argument("--benchmark", metavar="MLPACKAGE", help="time an exported .mlpackage on CPU+ANE")
    ap.add_argument("--conf", type=float, default=0.25)
    a = ap.parse_args()

    if a.benchmark:
        bench(a.benchmark, a.imgsz); return

    from ultralytics import YOLO
    classes = [c.strip() for c in a.classes.split(",") if c.strip()]
    m = YOLO(a.model)
    m.set_classes(classes)
    print(f"vocabulary set to: {classes}")

    if a.image:
        r = m(a.image, conf=a.conf, imgsz=a.imgsz, verbose=False)
        for res in r:
            hits = [(classes[int(c)], round(float(s), 2)) for c, s in zip(res.boxes.cls, res.boxes.conf)]
            print(f"{a.image}: {len(hits)} detection(s): {hits}")

    if a.export_coreml:
        path = m.export(format="coreml", nms=True, imgsz=a.imgsz, half=a.half, int8=a.int8)
        print("EXPORTED CoreML (vocab baked in):", path)
        print("class order (index -> label):")
        for i, c in enumerate(classes):
            print(f"  {i}: {c}")


def bench(pkg, imgsz, n=30):
    """Median latency of an exported NMS-pipeline mlpackage on CPU_AND_NE (Mac ANE ~ A15 ballpark)."""
    import coremltools as ct
    import numpy as np
    from PIL import Image
    m = ct.models.MLModel(pkg, compute_units=ct.ComputeUnit.CPU_AND_NE)
    img = Image.fromarray((np.random.rand(imgsz, imgsz, 3) * 255).astype("uint8"))
    m.predict({"image": img})                       # warm-up / ANE compile
    ts = []
    for _ in range(n):
        t0 = time.perf_counter(); m.predict({"image": img}); ts.append(time.perf_counter() - t0)
    ts.sort()
    print(f"{os.path.basename(pkg)} @ {imgsz}: median {ts[len(ts)//2]*1000:.1f} ms, "
          f"p90 {ts[int(len(ts)*0.9)]*1000:.1f} ms over {n} runs (CPU+ANE)")

if __name__ == "__main__":
    main()
