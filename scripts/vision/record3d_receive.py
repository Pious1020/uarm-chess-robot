#!/usr/bin/env python3
"""
record3d_receive.py — receive iPhone RGB-D (LiDAR) via Record3D and deproject bricks to 3D.

Tier-1 vision: the iPhone 13 Pro runs the Record3D app (USB streaming); this receives RGB + LiDAR
depth + camera intrinsics on the Mac/Pi, runs our classical brick detector on the RGB, and uses the
aligned depth + intrinsics to get each brick's 3D position in the camera frame (metres). This gives
RealSense-class RGB-D for free — the hard part of pick-pose estimation.

Setup: install "Record3D" from the App Store on the iPhone; connect via USB; in the app pick USB
streaming and press record/stream. Then run this.

Usage:
  python record3d_receive.py --list
  python record3d_receive.py --save frame        # grab 1 frame -> rgb/depth/intrinsics
  python record3d_receive.py --detect            # detect bricks + 3D positions, live-ish
"""
import numpy as np, threading, time, argparse, os, json, sys

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(BASE, "scripts", "vision"))

def _cv2():
    import cv2
    return cv2


class R3DReceiver:
    def __init__(self):
        from record3d import Record3DStream
        self._Stream = Record3DStream
        self.session = None
        self.evt = threading.Event()

    def _on_frame(self): self.evt.set()
    def _on_stop(self): print("[record3d] stream stopped")

    @staticmethod
    def list_devices():
        from record3d import Record3DStream
        devs = Record3DStream.get_connected_devices()
        return [(d.product_id, d.udid) for d in devs]

    def connect(self, idx=0):
        devs = self._Stream.get_connected_devices()
        if not devs:
            raise RuntimeError("No iPhone found. Open the Record3D app, choose USB streaming, and "
                               "connect the phone via USB (trust the computer).")
        self.session = self._Stream()
        self.session.on_new_frame = self._on_frame
        self.session.on_stream_stopped = self._on_stop
        self.session.connect(devs[idx])
        return self

    def frame(self, timeout=5.0):
        """Return (rgb HxWx3 uint8, depth HdxWd float32 metres, K 3x3) for the next frame."""
        if not self.evt.wait(timeout):
            raise TimeoutError("no frame (is the app streaming?)")
        self.evt.clear()
        rgb = self.session.get_rgb_frame()
        depth = self.session.get_depth_frame()
        K = self.session.get_intrinsic_mat()
        K = np.array([[K.fx, 0, K.tx], [0, K.fy, K.ty], [0, 0, 1]]) if hasattr(K, "fx") else np.array(K)
        return np.asarray(rgb), np.asarray(depth), K


def deproject(u, v, z, K):
    """Pixel (u,v) + depth z (m) + intrinsics K -> 3D point (X,Y,Z) in camera frame (m)."""
    fx, fy, cx, cy = K[0, 0], K[1, 1], K[0, 2], K[1, 2]
    return np.array([(u - cx) * z / fx, (v - cy) * z / fy, z])


def bricks_3d(rgb, depth, K):
    """Detect bricks in RGB, sample aligned depth at each centroid, deproject to 3D (m)."""
    cv2 = _cv2()
    from detect_bricks import detect
    Hc, Wc = rgb.shape[:2]
    depth_r = cv2.resize(depth, (Wc, Hc), interpolation=cv2.INTER_NEAREST)  # align depth->rgb size
    out = []
    for d in detect(rgb):
        u, v = int(d["cx"]), int(d["cy"])
        z = float(depth_r[max(0, min(Hc - 1, v)), max(0, min(Wc - 1, u))])
        if not np.isfinite(z) or z <= 0:
            d["xyz_m"] = None
        else:
            d["xyz_m"] = [round(float(x), 4) for x in deproject(u, v, z, K)]
        d["depth_m"] = round(z, 4) if np.isfinite(z) else None
        out.append(d)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--save")
    ap.add_argument("--detect", action="store_true")
    ap.add_argument("--frames", type=int, default=1)
    a = ap.parse_args()

    if a.list:
        devs = R3DReceiver.list_devices()
        print("connected iPhones (product_id, udid):", devs or
              "NONE — open Record3D app (USB streaming) + connect USB")
        return

    rx = R3DReceiver().connect()
    print("connected. waiting for frames...")
    try:
        for i in range(a.frames):
            rgb, depth, K = rx.frame()
            print(f"frame {i}: rgb={rgb.shape} depth={depth.shape} "
                  f"fx={K[0,0]:.1f} fy={K[1,1]:.1f} cx={K[0,2]:.1f} cy={K[1,2]:.1f} "
                  f"depth[m] min={np.nanmin(depth):.3f} max={np.nanmax(depth):.3f}")
            if a.save:
                cv2 = _cv2()
                outdir = os.path.join(BASE, "datasets", "record3d")
                os.makedirs(outdir, exist_ok=True)
                cv2.imwrite(os.path.join(outdir, f"{a.save}_rgb.png"), cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
                np.save(os.path.join(outdir, f"{a.save}_depth.npy"), depth)
                dvis = cv2.applyColorMap(cv2.convertScaleAbs(depth, alpha=255.0/max(np.nanmax(depth),0.1)),
                                         cv2.COLORMAP_TURBO)
                cv2.imwrite(os.path.join(outdir, f"{a.save}_depth.png"), dvis)
                json.dump({"K": K.tolist(), "rgb_shape": list(rgb.shape), "depth_shape": list(depth.shape)},
                          open(os.path.join(outdir, f"{a.save}_meta.json"), "w"), indent=2)
                print(f"  saved -> datasets/record3d/{a.save}_*")
            if a.detect:
                for b in bricks_3d(rgb, depth, K):
                    print(f"  {b['color']:6s} px=({b['cx']:.0f},{b['cy']:.0f}) depth={b['depth_m']}m "
                          f"xyz_m={b['xyz_m']}")
    finally:
        if rx.session:
            rx.session.disconnect()


if __name__ == "__main__":
    main()
