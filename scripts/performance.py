"""Predefined ordinary/peak read journeys against a live controlled API."""
import argparse
import asyncio
import math
import ssl
import time
from pathlib import Path
from urllib.parse import urlsplit

import httpx
import psutil

from backend.app.config import ROOT, Settings
from scripts.manage import account_password
from scripts.metadata import metadata, write_json


async def model(base, concurrency, think, duration, pid, verify):
    clients = [httpx.AsyncClient(base_url=base, timeout=12, verify=verify, trust_env=False) for _ in range(concurrency)]
    times, errors, samples, requests = [], [], [], []
    process = psutil.Process(pid) if pid else None
    if process: process.cpu_percent()
    async def user(client, index, until, collect):
        counter = index
        while time.monotonic() < until:
            route = '/api/dashboard' if counter % 10 < 5 else '/api/sessions' if counter % 10 < 8 else '/api/reports'
            started = time.perf_counter()
            try:
                result = await client.get(route)
                status = result.status_code
            except httpx.HTTPError:
                status = 0
            if collect:
                latency = (time.perf_counter()-started)*1000
                times.append(latency)
                requests.append({'route': route, 'status': status, 'latency_ms': round(latency, 3)})
                if status != 200: errors.append(status)
            counter += 1
            await asyncio.sleep(think)
    async def resources(until):
        while time.monotonic() < until:
            if process:
                samples.append({'elapsed_seconds': round(duration-(until-time.monotonic()), 3), 'cpu_percent': process.cpu_percent(), 'rss_bytes': process.memory_info().rss})
            await asyncio.sleep(.25)
    try:
        for client in clients:
            response = await client.post('/api/auth/login', json={'username': 'teacher', 'password': account_password('teacher')})
            response.raise_for_status()
        dataset = {}
        for name in ('classes', 'students', 'sessions'):
            response = await clients[0].get('/api/' + name)
            response.raise_for_status()
            dataset[name] = len(response.json())
        warm_until = time.monotonic()+3
        await asyncio.gather(*(user(client, index, warm_until, False) for index, client in enumerate(clients)))
        start = time.monotonic(); until = start+duration
        await asyncio.gather(*(user(client, index, until, True) for index, client in enumerate(clients)), resources(until))
        elapsed = time.monotonic()-start
    finally:
        for client in clients: await client.aclose()
    ordered = sorted(times)
    def percentile(value): return round(ordered[max(0, math.ceil(value*len(ordered))-1)], 3) if ordered else None
    return {'concurrency': concurrency, 'think_seconds': think, 'warmup_seconds': 3, 'measurement_target_seconds': duration, 'elapsed_seconds': round(elapsed, 3), 'requests': len(times), 'p50_ms': percentile(.5), 'p95_ms': percentile(.95), 'p99_ms': percentile(.99), 'throughput_requests_per_second': round(len(times)/elapsed, 3), 'unexpected_errors': len(errors), 'unexpected_error_rate': len(errors)/len(times) if times else 1, 'error_statuses': errors, 'resource_samples': samples, 'request_observations': requests, 'dataset': dataset, 'percentile_method': 'nearest rank'}


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', default='http://127.0.0.1:8000')
    parser.add_argument('--pid', type=int)
    parser.add_argument('--ca', type=Path)
    parser.add_argument('--output', type=Path, default=Path('.local/evaluation/performance.json'))
    args = parser.parse_args()
    if urlsplit(args.base).hostname not in ('localhost', '127.0.0.1'):
        parser.error('Supply the local fictional-data test endpoint')
    output = (ROOT / args.output).resolve()
    if not any(output.is_relative_to(ROOT / name) for name in ('evidence', '.local')):
        parser.error('Output must stay in evidence or .local')
    verify = ssl.create_default_context(cafile=str(args.ca)) if args.ca else True
    Settings.from_env()
    results = []
    for name, users, think in [('ordinary', 3, .20), ('peak', 12, .05)]:
        result = await model(args.base, users, think, 20, args.pid, verify)
        result['name'] = name
        result['candidate_thresholds'] = {'p95_ms_below': 750, 'unexpected_error_rate_below': .01}
        result['threshold_met'] = result['p95_ms'] is not None and result['p95_ms'] < 750 and result['unexpected_error_rate'] < .01
        results.append(result)
        print(f'{name}: {result["requests"]} requests, p95={result["p95_ms"]}ms, errors={result["unexpected_errors"]}')
    write_json(output, {'metadata': metadata('python -m scripts.performance', 'Fictional learner and session records; shared teacher role with independent sessions'), 'base_url': args.base, 'logical_cpus': psutil.cpu_count(), 'machine_ram_bytes': psutil.virtual_memory().total, 'request_mix_target': {'dashboard': .5, 'sessions': .3, 'reports': .2}, 'scope': 'Short local read workloads with sequential test profiles. Transport and process behavior affect results. No write-capacity or endurance measurement.', 'results': results})


if __name__ == '__main__': asyncio.run(main())
