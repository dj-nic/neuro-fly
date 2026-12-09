"""Feed live OpenLeap stereo hand depth into the NeuroHex demo with mock output."""

import argparse
from contextlib import nullcontext
from dataclasses import asdict
import json
import os
import math
import select
from pathlib import Path
import subprocess
import sys
import threading
import time
from types import SimpleNamespace

from .brain import DEFAULT_REFERENCE, NeuroHexBrainAdapter
from .interfaces import DistanceSample
from .live_view import LiveView
from .output import MockOutput, PulseController, SafetyConfig
from .pipeline import Pipeline, run_pipeline
from .sensor import ApproachConfig, ApproachEncoder


class StereoDepth:
    """Load the separate OpenLeap checkout and use its calibrated stereo geometry."""

    def __init__(self, repo: Path, calibration_file: Path) -> None:
        sys.path.insert(0, str(repo / "tracking"))
        import calibration
        import numpy as np
        from skeleton import load_models, run, triangulate

        self.np = np
        self.undistort = calibration.undistort
        self.run = run
        self.triangulate = triangulate
        meta, self.cameras = calibration.parse(calibration_file.read_bytes(), rectify=True)
        matrix = meta["K_common"]
        self.geometry = dict(fx=matrix[0, 0], fy=matrix[1, 1],
                             cx=matrix[0, 2], cy=matrix[1, 2],
                             baseline_mm=meta["baseline_mm"])
        self.detector, self.keypoints = load_models(str(repo / "hand-tracking-models"))
        self.args = SimpleNamespace(gain=1.0, crop_scale=1.2)
        self.single_hand_frames = dict(left=0, right=0)

    def measure(self, pixels: bytes) -> float | None:
        raw = self.np.frombuffer(pixels, self.np.uint8).reshape(240, 1280)
        hands = []
        for index, name in enumerate(("left", "right")):
            eye = self.np.ascontiguousarray(raw[:, index::2])
            image = self.undistort(eye, self.cameras[name])
            # Try the original region first, then zoom further into the centre.
            # Coordinates must be restored before stereo triangulation.
            for x, y, width, height in ((200, 35, 235, 160), (240, 65, 160, 115)):
                _, info = self.run(self.detector, self.keypoints,
                                   image[y:y + height, x:x + width], self.args)
                joints = info.get("joints", [])
                if joints:
                    for hand in joints:
                        hand["pts"] = [(point[0] + x, point[1] + y)
                                       for point in hand["pts"]]
                    break
            # Two hands make stereo pairing ambiguous.
            if len(joints) == 1:
                self.single_hand_frames[name] += 1
                hands.append(joints[0])
        if len(hands) != 2:
            return None
        left, right = hands
        xyz, valid = self.triangulate(left["pts"], right["pts"], left["confs"],
                                      right["confs"], self.geometry)
        if self.np.count_nonzero(valid) < 5:
            return None
        return float(self.np.median(xyz[valid, 2]))


class LiveDistanceSensor:
    """Read the newest measured hand depth. Missing/stale input inhibits output."""

    def __init__(self, stream, estimator: StereoDepth, duration_s: float,
                 view: LiveView | None = None) -> None:
        self.stream = stream
        self.view = view
        self.last_view_time = 0.0
        self.estimator = estimator
        self.deadline = time.monotonic() + duration_s if duration_s else float("inf")
        self.latest = DistanceSample(None, time.monotonic(), False)
        self.previous_timestamp = None
        self.frames = 0
        self.depth_frames = 0
        self.error = None
        self.stop = threading.Event()
        self.condition = threading.Condition()

    def capture(self) -> None:
        try:
            while not self.stop.is_set():
                header = self.stream.read(8)
                if not header:
                    raise EOFError("OpenLeap stream ended")
                if len(header) != 8 or header[:4] != b"LFRM":
                    raise ValueError("invalid OpenLeap frame header")
                pixels = self.stream.read(307200)
                if len(pixels) != 307200:
                    raise EOFError("incomplete OpenLeap stereo frame")
                timestamp = time.monotonic()
                if self.view and timestamp - self.last_view_time >= 0.3:
                    import cv2
                    raw = self.estimator.np.frombuffer(pixels, self.estimator.np.uint8).reshape(240, 1280)
                    left = raw[35:195, 400:870:2]
                    right = raw[35:195, 401:871:2]
                    stereo = self.estimator.np.hstack((left, right))
                    ok, jpeg = cv2.imencode(".jpg", stereo, [cv2.IMWRITE_JPEG_QUALITY, 75])
                    if ok:
                        self.view.publish(jpeg.tobytes(), timestamp)
                        self.last_view_time = timestamp
                depth = self.estimator.measure(pixels)
                self.frames += 1
                self.depth_frames += depth is not None
                with self.condition:
                    self.latest = DistanceSample(depth, timestamp, depth is not None)
                    self.condition.notify_all()
        except Exception as exc:
            with self.condition:
                if not self.stop.is_set():
                    self.error = exc
                self.condition.notify_all()

    def read(self) -> DistanceSample | None:
        with self.condition:
            while True:
                now = time.monotonic()
                if self.error:
                    raise RuntimeError("live stereo capture failed") from self.error
                if now >= self.deadline:
                    return None
                sample = self.latest
                if sample.timestamp_s != self.previous_timestamp:
                    self.previous_timestamp = sample.timestamp_s
                    if now - sample.timestamp_s <= 1.0:
                        return sample
                    return DistanceSample(None, now, False)
                remaining = min(1.0, self.deadline - now)
                if not self.condition.wait(timeout=remaining):
                    now = time.monotonic()
                    if now >= self.deadline:
                        return None
                    return DistanceSample(None, now, False)




class TemperatureStatus:
    """Update one terminal line while the live pipeline is running."""

    def __init__(self) -> None:
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)

    def _run(self) -> None:
        while not self.stop.is_set():
            readings = []
            for zone in sorted(Path("/sys/class/thermal").glob("thermal_zone*")):
                try:
                    name = (zone / "type").read_text().strip()
                    temperature = int((zone / "temp").read_text()) / 1000
                    readings.append(f"{name}: {temperature:.1f} °C")
                except (OSError, ValueError):
                    continue
            status = " | ".join(readings) if readings else "Keine Temperatursensoren gefunden"
            print(f"\r\033[2K{status}  |  Strg+C beendet", end="", flush=True)
            self.stop.wait(1.0)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.stop.set()
        self.thread.join()
        print("\r\033[2K", end="", flush=True)

class ServoController:
    """Map the neural output to a bounded servo position in a worker thread."""

    def __init__(self, executable: Path) -> None:
        self.executable = executable.resolve()
        self.config = SafetyConfig()
        self.trigger_count = 0
        self.condition = threading.Condition()
        self.target = 650
        self.current = 650
        self.hold_until = 0.0
        self.stopping = False
        self.ready = False
        self.inhibited = False
        self.failure = None
        self.worker = threading.Thread(target=self._run)
        self.worker.start()

    def update(self, magnitude: float) -> bool:
        if isinstance(magnitude, bool) or not math.isfinite(magnitude) or not 0 <= magnitude <= 1:
            raise ValueError("servo magnitude must be finite and in [0, 1]")
        with self.condition:
            self._check()
            self.inhibited = False
            target = 650 + round(440 * magnitude)
            raised = target > self.target
            if raised:
                self.target = target
                self.hold_until = float("inf")
                self.trigger_count += 1
                self.condition.notify_all()
            return raised

    def inhibit(self) -> None:
        with self.condition:
            self._check()
            if not self.inhibited:
                # Do not continue rising on lost tracking. Hold the last
                # commanded position briefly, then return.
                self.target = self.current
                self.hold_until = time.monotonic() + 0.5 if self.current > 650 else 0.0
                self.inhibited = True
                self.condition.notify_all()

    def _check(self) -> None:
        if self.failure:
            raise RuntimeError("Servo control failed") from self.failure

    def _run(self) -> None:
        env = os.environ.copy()
        env["LD_LIBRARY_PATH"] = str(self.executable.parent / "usr/lib/aarch64-linux-gnu")
        process = None
        try:
            process = subprocess.Popen(
                [str(self.executable)], env=env, stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0,
                start_new_session=True,
            )

            def expect(expected: bytes) -> None:
                ready, _, _ = select.select([process.stdout], [], [], 2.0)
                if not ready:
                    raise TimeoutError("Servo PWM process did not respond")
                line = bytearray()
                while not line.endswith(b"\n") and len(line) < 80:
                    byte = os.read(process.stdout.fileno(), 1)
                    if not byte:
                        break
                    line.extend(byte)
                if bytes(line) != expected:
                    raise RuntimeError(f"Unexpected servo PWM response: {bytes(line)!r}")

            def send(width: int) -> None:
                process.stdin.write(f"{width}\n".encode("ascii"))
                expect(f"ACCEPTED {width}\n".encode("ascii"))

            expect(b"READY\n")
            with self.condition:
                if self.stopping:
                    return
            send(650)
            with self.condition:
                self.ready = True
                self.condition.notify_all()
            while True:
                with self.condition:
                    if self.stopping:
                        break
                    if process.poll() is not None:
                        raise RuntimeError(f"Servo PWM process exited: {process.returncode}")
                    now = time.monotonic()
                    if self.target > 650 and now >= self.hold_until:
                        self.target = 650
                    difference = self.target - self.current
                    if difference == 0:
                        if self.target > 650 and self.hold_until == float("inf"):
                            self.hold_until = now + 0.5
                        self.condition.wait(timeout=0.05)
                        continue
                    width = self.current + max(-25, min(250, difference))
                send(width)
                with self.condition:
                    self.current = width
                    self.condition.notify_all()
                    self.condition.wait(timeout=0.1)
        except Exception as exc:
            with self.condition:
                self.failure = exc
                self.condition.notify_all()
        finally:
            if process:
                if process.stdin:
                    process.stdin.close()
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
                if process.stdout:
                    process.stdout.close()
                if process.stderr:
                    process.stderr.close()
            subprocess.run(["pinctrl", "set", "18", "ip", "pd"], check=False)

    def wait_until_idle(self, timeout_s: float | None = None) -> None:
        deadline = time.monotonic() + (timeout_s if timeout_s is not None else 5.0)
        while time.monotonic() < deadline:
            with self.condition:
                self._check()
                if self.ready and self.current == 650 and self.target == 650:
                    return
            time.sleep(0.05)
        raise TimeoutError("Servo did not return to its lower position")

    def close(self) -> None:
        with self.condition:
            self.stopping = True
            self.condition.notify_all()
        self.worker.join(timeout=3)
        if self.worker.is_alive():
            raise TimeoutError("Servo worker did not stop")
        self._check()

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--openleap", required=True, type=Path)
    parser.add_argument("--calibration", required=True, type=Path)
    parser.add_argument("--reference", type=Path, default=DEFAULT_REFERENCE)
    parser.add_argument("--seconds", type=int, default=20, metavar="SECONDS (0 = unlimited)")
    parser.add_argument("--exposure-us", type=int, default=None,
                        help="fixed exposure in microseconds (default: automatic)")
    parser.add_argument("--full-scale-rate", type=float, default=0.6)
    parser.add_argument("--servo-executable", type=Path)
    parser.add_argument("--temperature-status", action="store_true")
    parser.add_argument("--view-port", type=int, help="serve live IR view on this port")
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()
    if args.view_port is not None and not 1 <= args.view_port <= 65535:
        parser.error("--view-port must be between 1 and 65535")
    if args.seconds < 0:
        parser.error("--seconds must be nonnegative")
    if args.exposure_us is not None and not 100 <= args.exposure_us <= 1000:
        parser.error("--exposure-us must lie between 100 and 1000")

    repo = args.openleap.resolve()
    estimator = StereoDepth(repo, args.calibration)
    brain = NeuroHexBrainAdapter(args.reference)
    # Complete Brian2's first-use compilation before starting the live window.
    brain.step(0.0)
    output = MockOutput()
    driver_log = open(args.report.parent / "openleap-driver.log", "a") if args.temperature_status else None
    view = LiveView(args.view_port) if args.view_port else None
    with view or nullcontext(), subprocess.Popen([repo / "rust-driver/target/release/openleap", "stream",
                           repo / "rust-driver/bringup_seq.txt"],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=driver_log,
                          start_new_session=True) as driver:
        if args.exposure_us is None:
            # exp sets the initial value and disables AE; enable AE afterwards.
            driver.stdin.write(b"exp 500\nae 1\n")
        else:
            driver.stdin.write(f"exp {args.exposure_us}\n".encode("ascii"))
        driver.stdin.close()
        sensor = LiveDistanceSensor(driver.stdout, estimator, args.seconds, view)
        reader = threading.Thread(target=sensor.capture, daemon=True)
        reader.start()
        try:
            controller = ServoController(args.servo_executable) if args.servo_executable else PulseController(output)
            print("Live measurement started", flush=True)
            pipeline = Pipeline(sensor, ApproachEncoder(ApproachConfig(
                max_sample_gap_s=2.0, full_scale_rate_per_s=args.full_scale_rate)), brain, controller)
            if args.temperature_status and sys.stdout.isatty():
                with TemperatureStatus():
                    cycles, overruns = run_pipeline(pipeline)
            else:
                cycles, overruns = run_pipeline(pipeline)
        finally:
            sensor.stop.set()
            reader.join(timeout=1)
            if reader.is_alive():
                driver.terminate()
                reader.join(timeout=2)
            driver.stdout.close()
            try:
                driver.wait(timeout=3)
            except subprocess.TimeoutExpired:
                driver.kill()
                driver.wait()
            if driver_log:
                driver_log.close()
    report = dict(scope="live Leap stereo depth and real NeuroHex with servo" if args.servo_executable else "live Leap stereo depth and real NeuroHex with mock output",
                  reference_commit=brain.reference_commit, frames=sensor.frames,
                  exposure_mode="automatic" if args.exposure_us is None else "fixed",
                  exposure_us=args.exposure_us, full_scale_rate_per_s=args.full_scale_rate, single_hand_frames=estimator.single_hand_frames,
                  depth_frames=sensor.depth_frames, triggers=controller.trigger_count,
                  cycle_overruns=overruns, cycles=[asdict(cycle) for cycle in cycles])
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(f"Stereo frames: {sensor.frames}; valid depth: {sensor.depth_frames}; "
          f"SNN output updates: {controller.trigger_count}")
    if not sensor.depth_frames:
        raise SystemExit("No live stereo hand depth obtained")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Live measurement stopped.", file=sys.stderr)
        raise SystemExit(130)
