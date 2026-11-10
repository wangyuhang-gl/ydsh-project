# -*- coding: utf-8 -*-
"""接口压力测试：并发请求 Flask 数据接口，统计响应时间与成功率

用法：
    python scripts/stress_test.py --url http://localhost:5000 --concurrency 20 --rounds 5
结果同时打印并写入 docs/压力测试结果.csv
"""
import argparse
import csv
import json
import os
import statistics
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

ENDPOINTS = [
    ("KPI 总览", "/api/kpi"),
    ("销售趋势", "/api/trend?days=30"),
    ("品类排行", "/api/category"),
    ("渠道分析", "/api/channel"),
    ("区域分布", "/api/region"),
    ("热力分布", "/api/heatmap"),
]


def one_request(url, timeout=180):
    start = time.perf_counter()
    try:
        resp = requests.get(url, timeout=timeout)
        cost = (time.perf_counter() - start) * 1000
        ok = resp.status_code == 200 and resp.json().get("code") == 0
        return ok, cost, None
    except Exception as e:
        cost = (time.perf_counter() - start) * 1000
        return False, cost, str(e)


def percentile(values, p):
    if not values:
        return 0.0
    data = sorted(values)
    k = (len(data) - 1) * p
    lo, hi = int(k), min(int(k) + 1, len(data) - 1)
    return data[lo] + (data[hi] - data[lo]) * (k - lo)


def run_endpoint(base, name, path, concurrency, rounds):
    url = base.rstrip("/") + path
    all_costs, success, errors = [], 0, []
    total = concurrency * rounds

    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        futures = [pool.submit(one_request, url) for _ in range(total)]
        for fut in as_completed(futures):
            ok, cost, err = fut.result()
            all_costs.append(cost)
            if ok:
                success += 1
            elif err:
                errors.append(err)

    wall = max(all_costs) / 1000 if all_costs else 0
    qps = success / wall if wall > 0 else 0
    return {
        "interface": name,
        "path": path,
        "total": total,
        "success": success,
        "success_rate": round(success / total * 100, 2),
        "qps": round(qps, 2),
        "avg_ms": round(statistics.mean(all_costs), 2) if all_costs else 0,
        "p50_ms": round(percentile(all_costs, 0.50), 2),
        "p95_ms": round(percentile(all_costs, 0.95), 2),
        "p99_ms": round(percentile(all_costs, 0.99), 2),
        "max_ms": round(max(all_costs), 2) if all_costs else 0,
        "error_sample": errors[0] if errors else "",
    }


def main():
    ap = argparse.ArgumentParser(description="Flask 数据接口并发压测")
    ap.add_argument("--url", default="http://localhost:5000", help="API 基础地址")
    ap.add_argument("--concurrency", type=int, default=10, help="并发数")
    ap.add_argument("--rounds", type=int, default=3, help="每个接口的轮次")
    ap.add_argument("--out", default="docs/压力测试结果.csv")
    args = ap.parse_args()

    print(f"压测目标: {args.url}  并发={args.concurrency}  轮次={args.rounds}")
    print("-" * 96)
    header = f"{'接口':<12}{'总数':>6}{'成功':>6}{'成功率%':>9}{'QPS':>9}{'平均ms':>10}{'P95ms':>10}{'P99ms':>10}"
    print(header)
    print("-" * 96)

    results = []
    for name, path in ENDPOINTS:
        r = run_endpoint(args.url, name, path, args.concurrency, args.rounds)
        results.append(r)
        print(f"{r['interface']:<12}{r['total']:>6}{r['success']:>6}{r['success_rate']:>9}"
              f"{r['qps']:>9}{r['avg_ms']:>10}{r['p95_ms']:>10}{r['p99_ms']:>10}")

    out_dir = os.path.dirname(args.out)
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir, exist_ok=True)
    with open(args.out, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)

    print("-" * 96)
    print(f"结果已写入 {args.out}")
    print(json.dumps({"concurrency": args.concurrency, "rounds": args.rounds,
                      "total_requests": sum(r["total"] for r in results)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
