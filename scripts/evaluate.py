"""Measure and rehearse an isolated fictional-data HTTP and HTTPS deployment."""

import argparse
import base64
import hashlib
import json
import os
import secrets
import socket
import sqlite3
import ssl
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx

from backend.app.config import ROOT, Settings
from backend.app.database import Database
from backend.app.domain import enqueue
from scripts.manage import account_password, seed
from scripts.metadata import metadata, write_json
from scripts.tls import ensure_identity


def wait_ready(base, process, verify=True):
    for _ in range(60):
        if process.poll() is not None:
            raise RuntimeError('The owned API process stopped during startup; inspect its local log')
        try:
            response = httpx.get(base+'/api/health/ready', verify=verify, timeout=1, trust_env=False)
            if response.status_code == 200 and response.json().get('ready'):
                return response.status_code
        except (httpx.ConnectError, httpx.ConnectTimeout) as exc:
            if 'CERTIFICATE_VERIFY_FAILED' in str(exc):
                raise
        time.sleep(.25)
    raise RuntimeError('The owned evaluation server did not become ready')


def sign_in(client, role):
    login = client.post('/api/auth/login', json={'username': role, 'password': account_password(role)})
    login.raise_for_status()
    client.headers['X-CSRF-Token'] = login.json()['csrf']
    return login


def seed_absence_history(base, ca):
    """Prepare two genuine finalized absences through normal API transactions."""
    with httpx.Client(base_url=base, verify=ca, trust_env=False) as admin, httpx.Client(base_url=base, verify=ca, trust_env=False) as teacher:
        sign_in(admin, 'admin')
        sign_in(teacher, 'teacher')
        classroom = admin.get('/api/classes').json()[0]
        timestamp = datetime.now(timezone.utc)
        for days in (2, 1):
            starts = timestamp - timedelta(days=days)
            created = admin.post('/api/sessions', json={
                'class_id': classroom['id'], 'title': f'Prior session {days}',
                'starts_at': starts.isoformat(), 'ends_at': (starts+timedelta(hours=1)).isoformat(),
            })
            created.raise_for_status()
            route = f'/api/sessions/{created.json()["id"]}'
            detail = teacher.get(route)
            detail.raise_for_status()
            items = [{'student_id': row['student_id'], 'status': 'absent' if row['student_code'] == 'STU-001' else 'present'} for row in detail.json()['students']]
            save = teacher.put(route+'/attendance', headers={'Idempotency-Key': secrets.token_hex(16)}, json={'version': detail.json()['version'], 'items': items})
            save.raise_for_status()
            teacher.post(route+'/finalize', headers={'Idempotency-Key': secrets.token_hex(16)}, json={'version': save.json()['version']}).raise_for_status()
        assert admin.get('/api/interventions').json() == []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skip-performance', action='store_true')
    parser.add_argument('--skip-browser', action='store_true', help='Run API/worker checks only and record browser as pending')
    parser.add_argument('--http-port', type=int, default=18080)
    parser.add_argument('--https-port', type=int, default=18443)
    parser.add_argument('--output-dir', type=Path)
    args = parser.parse_args()
    if args.http_port == args.https_port:
        parser.error('HTTP and HTTPS require distinct evaluation ports')
    for port in (args.http_port, args.https_port):
        if not 1024 <= port <= 65535:
            parser.error('Use a loopback port from 1024 to 65535')
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', port))

    run = ROOT / '.local' / 'evaluation' / ('run-'+secrets.token_hex(4))
    run.mkdir(parents=True)
    output = (ROOT / args.output_dir).resolve() if args.output_dir else run / 'evidence'
    if not any(output.is_relative_to(ROOT / name) for name in ('evidence', '.local')):
        parser.error('Output directory must stay in evidence or .local')
    if output.exists():
        parser.error('Use a new output directory so this run preserves earlier evidence')
    output.mkdir(parents=True)
    bundle = ROOT / 'frontend' / 'build' / 'web' / 'main.dart.js'
    if not args.skip_browser and not bundle.is_file():
        parser.error('Build the Flutter release before the browser evaluation')

    http_base = f'http://127.0.0.1:{args.http_port}'
    https_base = f'https://localhost:{args.https_port}'
    os.environ.update({
        'ATTENDANCE_DATABASE': str(run / 'attendance.db'),
        'ATTENDANCE_ENVIRONMENT': 'development',
        'ATTENDANCE_SECURE_COOKIES': 'false',
        'ATTENDANCE_ORIGINS': f'{http_base},{https_base}',
        'ATTENDANCE_REPORT_KEY': base64.b64encode(secrets.token_bytes(32)).decode(),
        'ATTENDANCE_ABSENCE_THRESHOLD': '3',
        'ATTENDANCE_INTERVENTION_WINDOW_DAYS': '30',
        'ATTENDANCE_INTERVENTION_ESCALATION_SECONDS': '3600',
        **{f'ATTENDANCE_{role}_PASSWORD': secrets.token_urlsafe(18) for role in ('ADMIN','TEACHER','SUPERVISOR')},
    })
    settings = Settings.from_env()
    db = Database(settings.database)
    db.migrate()
    seed(db)
    tls_dir = run / 'tls'
    ensure_identity(tls_dir)
    ca_path = tls_dir / 'ca.pem'
    ca = ssl.create_default_context(cafile=str(ca_path))
    command = subprocess.list2cmdline(['python', '-m', 'scripts.evaluate', *sys.argv[1:]])
    run_details = metadata(command, 'Isolated fictional class, 12 learners and independently generated non-production credentials')
    run_details['flutter_build_sha256'] = hashlib.sha256(bundle.read_bytes()).hexdigest() if bundle.is_file() else None
    processes = []

    def start(name, command):
        with (run / (name+'.log')).open('w', encoding='utf-8') as log:
            process = subprocess.Popen([sys.executable, '-m', *command], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        processes.append(process)
        return process

    def stop(process):
        if process.poll() is not None:
            return
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()

    https_command = ['scripts.serve', '--https', '--port', str(args.https_port), '--tls-dir', str(tls_dir)]
    try:
        worker = start('worker', ['backend.app.worker'])
        http = start('http', ['scripts.serve', '--port', str(args.http_port)])
        https = start('https', https_command)
        http_status = wait_ready(http_base, http)
        https_status = wait_ready(https_base, https, ca)
        with httpx.Client(base_url=https_base, verify=ca, trust_env=False) as client:
            login = sign_in(client, 'admin')
            cookie = login.headers['set-cookie']
            envelope = client.post('/api/reports/exchange/send')
            envelope.raise_for_status()
            verified = client.post('/api/reports/exchange/receive', json=envelope.json())
            assert verified.status_code == 200
            assert 'Secure' in cookie and 'HttpOnly' in cookie and login.headers.get('strict-transport-security')
        untrusted_rejected = False
        try:
            httpx.get(https_base+'/api/health/live', trust_env=False)
        except httpx.ConnectError as exc:
            untrusted_rejected = 'CERTIFICATE_VERIFY_FAILED' in str(exc)
        assert untrusted_rejected
        write_json(output / 'tls.json', {
            'metadata': run_details, 'result': 'Passed', 'trusted_local_ca_validation': True,
            'untrusted_certificate_rejected': True, 'secure_httponly_cookie': True,
            'hsts_present': True, 'encrypted_sender_receiver_over_https': verified.status_code,
            'scope': 'Real HTTPS with a per-run CA trusted by the test client',
        })

        if not args.skip_performance:
            for profile, base, process, transport in [('http', http_base, http, []), ('https', https_base, https, ['--ca', str(ca_path)])]:
                subprocess.run([sys.executable, '-m', 'scripts.performance', '--base', base, '--pid', str(process.pid), '--output', str(output/f'performance-{profile}.json'), *transport], cwd=ROOT, check=True)

        browser_result = 'Pending'
        if not args.skip_browser:
            seed_absence_history(https_base, ca)
            browser_env = {
                **os.environ,
                'ATTENDANCE_TEST_URL': https_base,
                'ATTENDANCE_BROWSER_CA': str(ca_path),
                'ATTENDANCE_BROWSER_OUTPUT': str(output/'browser'),
                'ATTENDANCE_TEST_PYTHON': sys.executable,
            }
            browser = subprocess.run(['node', 'scripts/browser.cjs'], cwd=ROOT, env=browser_env)
            browser_result = 'Passed' if browser.returncode == 0 else 'Failed'
            browser_path = output / 'browser' / ('results.json' if browser_result == 'Passed' else 'failure.json')
            if browser_path.exists():
                observation = json.loads(browser_path.read_text(encoding='utf-8'))
                write_json(browser_path, {**observation, 'metadata': run_details})

        with db.connect() as con:
            previous_heartbeat = con.execute('SELECT heartbeat FROM worker_health WHERE id=1').fetchone()[0]
        previous_pid = worker.pid
        stop(worker)
        with db.connect(write=True) as con:
            teacher = con.execute("SELECT id FROM users WHERE role='teacher'").fetchone()[0]
            enqueue(con, 'process-restart-recovery', 1, teacher, 'exercise', 'Controlled restart recovery', time.time())
            con.execute("UPDATE notifications SET attempts=1,lease_until=? WHERE event_id='process-restart-recovery'", (time.time()-1,))
        worker = start('worker-restarted', ['backend.app.worker'])
        advanced, recovered = False, None
        for _ in range(40):
            assert worker.poll() is None
            with db.connect() as con:
                current_heartbeat = con.execute('SELECT heartbeat FROM worker_health WHERE id=1').fetchone()[0]
                recovered = dict(con.execute("SELECT status,attempts FROM notifications WHERE event_id='process-restart-recovery'").fetchone())
            advanced = current_heartbeat > previous_heartbeat
            if advanced and recovered['status'] == 'delivered':
                break
            time.sleep(.25)
        assert advanced and recovered == {'status': 'delivered', 'attempts': 2} and worker.pid != previous_pid
        restarted = wait_ready(http_base, http)
        write_json(output / 'deployment.json', {
            'metadata': run_details, 'result': 'Passed', 'http': {'url': http_base, 'ready_status': http_status},
            'https': {'url': https_base, 'ready_status': https_status}, 'browser_https_result': browser_result,
            'worker_actual_process_restart': True, 'heartbeat_advanced': advanced, 'worker_pid_changed': True,
            'persisted_event_recovered': recovered, 'post_restart_readiness_status': restarted,
            'scope': 'Two local processes with HTTP and HTTPS profiles on one host and one isolated database',
        })

        stop(worker)
        stop(http)
        stop(https)
        started = time.perf_counter()
        restored_path = run / 'restored.db'
        with db.connect() as source, sqlite3.connect(restored_path) as restored:
            source.backup(restored)
            integrity = restored.execute('PRAGMA integrity_check').fetchone()[0]
            counts = {table: source.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0] for table in ('students','attendance','interventions','notifications','audit')}
            assert integrity == 'ok'
            assert all(restored.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0] == count for table, count in counts.items())
        os.environ['ATTENDANCE_DATABASE'] = str(restored_path)
        start('restored-worker', ['backend.app.worker'])
        restored_api = start('restored-https', https_command)
        restored_status = wait_ready(https_base, restored_api, ca)
        with httpx.Client(base_url=https_base, verify=ca, trust_env=False) as client:
            sign_in(client, 'supervisor')
            report = client.get('/api/reports')
            report.raise_for_status()
            cases = client.get('/api/interventions')
            cases.raise_for_status()
            assert sum(report.json()['totals'].values()) == counts['attendance']
            assert len(cases.json()) == counts['interventions']
        write_json(output / 'recovery.json', {
            'metadata': run_details, 'result': 'Passed', 'sqlite_integrity': integrity,
            'restored_counts_before_sign_in': counts, 'restored_readiness_status': restored_status,
            'restored_https_report_status': report.status_code, 'restored_interventions_status': cases.status_code,
            'elapsed_seconds': round(time.perf_counter()-started, 3),
            'scope': 'Consistent backup copied and started on a separate isolated database path with the same release',
        })
        print(json.dumps({'tls': 'Passed', 'browser_https': browser_result, 'worker_restart': 'Passed', 'restoration': 'Passed'}))
        if browser_result == 'Failed':
            raise SystemExit('Browser verification failed. See the recorded evidence and isolated process logs.')
    finally:
        for process in reversed(processes):
            stop(process)


if __name__ == '__main__':
    main()
