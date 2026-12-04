"""Generate BAHS V5.6 jobs and optionally validate with the original Validator."""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.metadata as md
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "scripts" / "bahs"
FLAGS = ("--reuse", "--ls", "0", "--hybrid", "--hybrid-reserve", "--budget", "650000", "--deadline", "260")
MODELS = tuple(f"{i:02d}" for i in range(1, 7))
HEADER = ["robot_id", "time_s", "x_mm", "y_mm", "z_mm", "mode"]
FIELDS = ["model", "makespan_s", "gen_s", "status", "collisions", "iou"]


def check_source():
    expected = json.loads((ROOT / "docs/bahs/solver_sha256.json").read_text(encoding="utf-8"))
    for name, digest in expected.items():
        data = (ENGINE / name).read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha256(data).hexdigest() != digest:
            raise RuntimeError(f"Solver source changed: {name}")
    import waam_validator
    if md.version("waam-validator") != "1.0.2":
        raise RuntimeError("Install the supplied WAAM Validator v1.0.2 using the original setup instructions.")
    if not Path(waam_validator.__file__).resolve().is_relative_to((ROOT / "src/waam_validator").resolve()):
        raise RuntimeError("Validator must be installed from this repository: python -m pip install -e . --no-deps")


def generate(job: Path, out: Path, cpu: int | None):
    import psutil
    job, out = job.resolve(), out.resolve()
    if not all((job / f).is_file() for f in ("target.stl", "config.yaml")):
        raise ValueError(f"Missing target.stl or config.yaml: {job}")
    if out.exists() or out.is_relative_to(job) or job.is_relative_to(out):
        raise ValueError(f"Use a fresh output directory separate from the input: {out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    proc = psutil.Process()
    allowed = proc.cpu_affinity() if hasattr(proc, "cpu_affinity") else None
    if allowed is not None:
        chosen = cpu if cpu is not None else (2 if 2 in allowed else allowed[0])
        if chosen not in allowed:
            raise ValueError(f"CPU {chosen} not in available CPUs {allowed}")
    elif cpu is not None:
        raise ValueError("CPU affinity is unavailable on this platform; omit --cpu")
    else:
        print("CPU affinity unavailable; this is not a matched single-core benchmark.", flush=True)
    row = dict(model=job.name, makespan_s="", gen_s="", status="ERROR", collisions="", iou="")
    if allowed is not None:
        proc.cpu_affinity([chosen])
    start = time.perf_counter()
    try:
        result = subprocess.run([sys.executable, str(ENGINE / "solve.py"), str(job), str(out), *FLAGS],
                                cwd=ENGINE, env=dict(os.environ, PYTHON_CPU_COUNT="1"),
                                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    except subprocess.TimeoutExpired:
        row["status"] = "TIMEOUT"
        result = None
    finally:
        elapsed = time.perf_counter() - start
        if allowed is not None:
            proc.cpu_affinity(allowed)
    row["gen_s"] = f"{elapsed:.3f}"
    if result is not None:
        print(result.stdout, end="", flush=True)
        if result.stderr:
            print(result.stderr, end="", file=sys.stderr, flush=True)
    if elapsed > 300 or result is None:
        row["status"] = "TIMEOUT"
        return row
    if result.returncode != 0 or not all((out / f).is_file() for f in ("target.stl", "config.yaml", "trajectory.csv")):
        return row
    with (out / "trajectory.csv").open(encoding="utf-8-sig", newline="") as f:
        if next(csv.reader(f), []) != HEADER:
            return row
    row["status"] = "GENERATED"
    return row


def validate(out: Path, row: dict):
    result = subprocess.run([sys.executable, "-m", "waam_validator.cli", "run", str(out),
                             "--output", str(out / "output" / "validation"), "--json"], cwd=ROOT,
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        s = json.loads(result.stdout)
        status = s["status"]
        if status not in ("PASS", "FAIL") or result.returncode != (0 if status == "PASS" else 1):
            raise ValueError("Unexpected Validator status/exit code")
        row.update(status=status, makespan_s=f"{float(s['schedule']['makespan_s']):.3f}",
                   collisions=s["collision"]["collision_event_count"], iou=f"{s['shape']['iou']:.4f}")
    except (ValueError, KeyError, TypeError):
        row["status"] = "VALIDATOR_ERROR"
        print(result.stderr or result.stdout, file=sys.stderr)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    single = sub.add_parser("solve", help="Generate one job")
    single.add_argument("scenario", type=Path)
    single.add_argument("output", type=Path)
    single.add_argument("--validate", action="store_true")
    public = sub.add_parser("public", help="Generate and validate public models")
    public.add_argument("--models", nargs="+", choices=MODELS, default=list(MODELS))
    public.add_argument("--output", type=Path, default=None)
    for p in (single, public):
        p.add_argument("--cpu", type=int, help="Optional logical CPU number; defaults to CPU 2 or first available")
    a = parser.parse_args()
    check_source()
    if a.command == "solve":
        row = generate(a.scenario, a.output, a.cpu)
        if a.validate and row["status"] == "GENERATED":
            validate(a.output.resolve(), row)
        print(json.dumps(row, ensure_ascii=False))
        return 0 if row["status"] in ("PASS", "GENERATED") else 1
    if len(a.models) != len(set(a.models)):
        parser.error("Duplicate model IDs")
    work = (a.output or ROOT / "output" / "bahs" / datetime.now().strftime("%Y%m%d_%H%M%S_%f")).resolve()
    if work.is_relative_to((ROOT / "tests").resolve()):
        parser.error("Choose output outside tests/")
    work.mkdir(parents=True, exist_ok=False)
    rows = []
    for m in a.models:
        print(f"Model {m}: generating trajectory", flush=True)
        row = generate(ROOT / "tests" / m, work / m, a.cpu)
        if row["status"] == "GENERATED":
            validate(work / m, row)
        rows.append(row)
        print(json.dumps(row, ensure_ascii=False), flush=True)
        # Save completed rows even if a later model fails or is interrupted.
        with (work / "benchmark.csv").open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)
    print(f"PASS {sum(r['status'] == 'PASS' for r in rows)}/{len(rows)}; results: {work}")
    return 0 if all(r["status"] == "PASS" for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
