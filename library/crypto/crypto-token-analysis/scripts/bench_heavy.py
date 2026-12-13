#!/usr/bin/env python3
"""Heavy-task benchmark: measure THIS machine so cross-machine claims are grounded.

Design rules that make it fair (learned the hard way):
  - every phase runs ALONE, serially; never benchmark two machines or two phases at once
    on a 2-core box, they contend and inflate every number
  - N rounds, report median AND min/max (spread tells you if the box is noisy)
  - all artifacts go to ./_bench and are cleaned up, so nothing skews the next phase
  - no network, so the result is about the machine only

Usage:
    python3 bench_heavy.py [rounds]        # default 3 rounds

Phases: cpu1, cpuN, mem, disk write/read, many-small-files write/read.
Runs unchanged on any Linux host — copy it over and run the identical file (verify md5)
rather than re-deriving the workload, otherwise the comparison is invalid.
"""
import hashlib
import json
import multiprocessing as mp
import os
import shutil
import statistics
import sys
import time

WORK = os.path.join(os.getcwd(), "_bench")


def sieve_plus_hash(n: int) -> int:
    """Pure CPU: sieve to n, then hash the flags. Sized to run ~0.1-0.2s on a modern core."""
    flags = bytearray([1]) * (n + 1)
    flags[0:2] = b"\x00\x00"
    i = 2
    while i * i <= n:
        if flags[i]:
            flags[i * i :: i] = bytearray(len(flags[i * i :: i]))
        i += 1
    return int(hashlib.sha256(bytes(flags)).hexdigest()[:8], 16)


def mem_work(size_mb: int = 256):
    """Memory bandwidth: allocate, strided writes, strided reads."""
    t0 = time.perf_counter()
    buf = bytearray(size_mb * 1024 * 1024)
    for i in range(0, len(buf), 4096):
        buf[i] = i & 0xFF
    total = sum(buf[i] for i in range(0, len(buf), 1021))
    return time.perf_counter() - t0, total


def disk_work(size_mb: int = 512) -> dict:
    """Sequential write then read, fsync included so the page cache cannot flatter it."""
    os.makedirs(WORK, exist_ok=True)
    path = os.path.join(WORK, "disk.bin")
    chunk = os.urandom(1024 * 1024)

    t0 = time.perf_counter()
    with open(path, "wb") as f:
        for _ in range(size_mb):
            f.write(chunk)
        f.flush()
        os.fsync(f.fileno())
    write_s = time.perf_counter() - t0

    t0 = time.perf_counter()
    got = 0
    with open(path, "rb") as f:
        while True:
            b = f.read(1024 * 1024)
            if not b:
                break
            got += len(b)
    read_s = time.perf_counter() - t0
    os.remove(path)
    return {"write_s": write_s, "read_s": read_s, "bytes": got}


def build_work(files: int = 6000) -> dict:
    """Many small files: the syscall-heavy shape of a real compile or node_modules copy."""
    root = os.path.join(WORK, "many")
    shutil.rmtree(root, ignore_errors=True)
    os.makedirs(root, exist_ok=True)
    payload = (b"export const x = " + b"1" * 900 + b";\n") * 2

    t0 = time.perf_counter()
    for i in range(files):
        d = os.path.join(root, f"d{i % 40}")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, f"f{i}.js"), "wb") as f:
            f.write(payload)
    write_s = time.perf_counter() - t0

    t0 = time.perf_counter()
    total = 0
    for dirpath, _, names in os.walk(root):
        for n in names:
            with open(os.path.join(dirpath, n), "rb") as f:
                total += len(f.read())
    read_s = time.perf_counter() - t0

    shutil.rmtree(root, ignore_errors=True)
    return {"write_s": write_s, "read_s": read_s, "bytes": total}


def run_phase_cpu(workers: int, n: int = 12_000_000):
    t0 = time.perf_counter()
    if workers == 1:
        sieve_plus_hash(n)
    else:
        with mp.Pool(workers) as p:
            p.map(sieve_plus_hash, [n] * workers)
    return time.perf_counter() - t0


def main():
    rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    cpu = os.cpu_count() or 1
    out = {"host": os.uname().nodename, "cpu_count": cpu, "rounds": rounds, "phases": {}}

    print(f"machine: {out['host']} | cpus: {cpu} | rounds: {rounds}", flush=True)

    samples = {k: [] for k in ("cpu1", "cpuN", "mem", "disk_w", "disk_r", "many_w", "many_r")}

    for r in range(rounds):
        print(f"  round {r + 1}/{rounds}", flush=True)
        samples["cpu1"].append(run_phase_cpu(1))
        samples["cpuN"].append(run_phase_cpu(cpu))
        samples["mem"].append(mem_work(256)[0])
        d = disk_work(512)
        samples["disk_w"].append(d["write_s"])
        samples["disk_r"].append(d["read_s"])
        b = build_work(6000)
        samples["many_w"].append(b["write_s"])
        samples["many_r"].append(b["read_s"])

    for k, v in samples.items():
        out["phases"][k] = {
            "median": round(statistics.median(v), 4),
            "min": round(min(v), 4),
            "max": round(max(v), 4),
        }

    # cpuN runs the same work on every core, so perfect scaling is ~1.0, NOT N
    out["scaling"] = round(out["phases"]["cpu1"]["median"] / max(out["phases"]["cpuN"]["median"], 1e-9), 2)
    out["scaling_note"] = "1.0 = perfect; ideal is ~1.0, not N"

    shutil.rmtree(WORK, ignore_errors=True)
    print(json.dumps(out, indent=2))
    with open(os.path.join(os.path.expanduser("~"), "bench_result.json"), "w") as f:
        json.dump(out, f, indent=2)


if __name__ == "__main__":
    main()
