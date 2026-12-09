#!/usr/bin/env python3
"""Measure dashboard endpoint latency and cache behaviour.

Usage:
  ODF_BASE_URL=http://127.0.0.1:18080 ODF_TOKEN=... \
    python scripts/benchmark_dashboard.py --dashboard 1 --runs 20

The token can also be passed with --token. The script reports p50/p95/min/max
and how many responses came from the query cache.
"""
import argparse
import json
import os
import statistics
import time
import urllib.request


def call(base, token, dashboard, params):
    body = json.dumps({"params": params, "limit": 100}).encode("utf-8")
    request = urllib.request.Request(
        "%s/api/v1/dashboards/%d/data" % (base.rstrip("/"), dashboard),
        data=body, method="POST",
        headers={"Authorization": "Bearer " + token,
                 "Content-Type": "application/json"})
    started = time.perf_counter()
    with urllib.request.urlopen(request, timeout=120) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return (time.perf_counter() - started) * 1000, bool(payload.get("cached"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dashboard", type=int, required=True)
    parser.add_argument("--runs", type=int, default=10)
    parser.add_argument("--params", default="{}")
    parser.add_argument("--base", default=os.environ.get(
        "ODF_BASE_URL", "http://127.0.0.1:18080"))
    parser.add_argument("--token", default=os.environ.get("ODF_TOKEN", ""))
    args = parser.parse_args()
    if not args.token:
        raise SystemExit("set ODF_TOKEN or pass --token")
    params = json.loads(args.params)

    samples, cached = [], 0
    for _ in range(max(1, args.runs)):
        elapsed, hit = call(args.base, args.token, args.dashboard, params)
        samples.append(elapsed)
        cached += 1 if hit else 0

    ordered = sorted(samples)
    p95 = ordered[min(len(ordered) - 1, int(len(ordered) * 0.95))]
    print("runs=%d cached=%d" % (len(samples), cached))
    print("min=%.1fms p50=%.1fms p95=%.1fms max=%.1fms" % (
        min(samples), statistics.median(samples), p95, max(samples)))


if __name__ == "__main__":
    main()
