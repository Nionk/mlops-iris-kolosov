import argparse
import time
from concurrent.futures import ThreadPoolExecutor

import httpx

PAYLOAD = {
    "sepal_length": 5.1,
    "sepal_width": 3.5,
    "petal_length": 1.4,
    "petal_width": 0.2,
}


def send_request(url):
    start = time.perf_counter()
    try:
        r = httpx.post(url, json=PAYLOAD, timeout=10.0)
        ok = r.status_code == 200
    except httpx.HTTPError:
        ok = False
    latency_ms = (time.perf_counter() - start) * 1000
    return ok, latency_ms


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8000/api/v1/predict")
    parser.add_argument("--requests", type=int, default=100)
    parser.add_argument("--concurrency", type=int, default=10)
    args = parser.parse_args()

    with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        results = list(pool.map(lambda _: send_request(args.url), range(args.requests)))

    latencies = sorted(lat for _, lat in results)
    errors = sum(1 for ok, _ in results if not ok)
    error_rate = errors / args.requests * 100
    avg = sum(latencies) / len(latencies)
    p50 = latencies[int(len(latencies) * 0.5)]
    p95 = latencies[int(len(latencies) * 0.95) - 1]

    print(f"Requests: {args.requests}")
    print(f"Concurrency: {args.concurrency}")
    print(f"Errors: {errors} ({error_rate:.2f}%)")
    print(f"Latency avg: {avg:.2f} ms")
    print(f"Latency p50: {p50:.2f} ms")
    print(f"Latency p95: {p95:.2f} ms")
    print(f"Latency max: {latencies[-1]:.2f} ms")


if __name__ == "__main__":
    main()
