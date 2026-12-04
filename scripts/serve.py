"""Serve API and compiled Flutter assets in one origin."""
import argparse
import logging
import os
from pathlib import Path

import uvicorn

from backend.app.config import ROOT, Settings
from backend.app.main import create_app
from scripts.tls import ensure_identity


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--https', action='store_true')
    parser.add_argument('--port', type=int, default=8000)
    parser.add_argument('--tls-dir', type=Path, default=ROOT / '.local' / 'tls')
    args = parser.parse_args()
    if args.https:
        os.environ['ATTENDANCE_ENVIRONMENT'] = 'evaluation'
        os.environ['ATTENDANCE_SECURE_COOKIES'] = 'true'
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    tls = {}
    if args.https:
        ensure_identity(args.tls_dir)
        tls = {'ssl_certfile': str(args.tls_dir / 'localhost.pem'), 'ssl_keyfile': str(args.tls_dir / 'localhost.key')}
    uvicorn.run(create_app(Settings.from_env()), host='127.0.0.1', port=args.port, access_log=False, **tls)


if __name__ == '__main__': main()
