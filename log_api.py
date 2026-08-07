#!/usr/bin/env python3
"""
Simple log monitoring API for hisense-ac-bridge.
Tails the container log (stdout/stderr via /proc/1/fd) and serves it over HTTP.

Endpoints:
  GET /logs              - last 100 lines
  GET /logs?lines=N      - last N lines (max 1000)
  GET /logs?follow=true  - SSE stream (real-time tail)
  GET /logs?level=ERROR  - filter by log level (DEBUG/INFO/WARNING/ERROR)
  GET /status            - bridge status summary
  GET /health            - health check
"""

import os
import sys
import time
import threading
import collections
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import json
import subprocess

VERSION = open('/app/VERSION').read().strip() if os.path.exists('/app/VERSION') else 'unknown'
LOG_API_PORT = int(os.environ.get('LOG_API_PORT', 8889))
MAX_LINES = 2000

# Ring buffer for log lines
log_buffer = collections.deque(maxlen=MAX_LINES)
log_lock = threading.Lock()


def tail_logs():
    """Read from container stdout by following /proc/1/fd/1 (the main process)."""
    try:
        # Follow the main process stdout via docker logs equivalent
        proc = subprocess.Popen(
            ['tail', '-F', '-n', '0', '/proc/1/fd/1'],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True
        )
        for line in proc.stdout:
            line = line.rstrip()
            if line:
                with log_lock:
                    log_buffer.append({
                        'ts': time.time(),
                        'line': line
                    })
    except Exception:
        pass


def read_self_logs():
    """Alternative: read our own process output via /dev/stdin pipe trick.
    Actually just capture subprocess output from run.sh by redirecting."""
    pass


class LogHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass  # Suppress access logs

    def send_json(self, data, status=200):
        body = json.dumps(data, indent=2).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', len(body))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(body)

    def send_text(self, text, status=200, content_type='text/plain'):
        body = text.encode()
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', len(body))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)
        path = parsed.path.rstrip('/')

        if path == '/health':
            self.send_json({'status': 'ok', 'version': VERSION})

        elif path == '/status':
            try:
                import urllib.request
                data = json.loads(
                    urllib.request.urlopen('http://localhost:8888/hisense/status', timeout=3).read()
                )
                device = data['devices'][0] if data.get('devices') else {}
                props = device.get('props', {})
                self.send_json({
                    'version': VERSION,
                    'bridge_ip': device.get('ip'),
                    'f_temp_in': props.get('f_temp_in'),
                    't_temp': props.get('t_temp'),
                    't_power': str(props.get('t_power', '')),
                    't_work_mode': str(props.get('t_work_mode', '')),
                    't_fan_speed': str(props.get('t_fan_speed', '')),
                })
            except Exception as e:
                self.send_json({'error': str(e)}, 503)

        elif path == '/logs':
            lines_req = int(params.get('lines', ['100'])[0])
            lines_req = min(lines_req, MAX_LINES)
            level_filter = params.get('level', [None])[0]
            follow = params.get('follow', ['false'])[0].lower() == 'true'

            if follow:
                # SSE stream
                self.send_response(200)
                self.send_header('Content-Type', 'text/event-stream')
                self.send_header('Cache-Control', 'no-cache')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                last_seen = time.time()
                try:
                    while True:
                        with log_lock:
                            new_lines = [
                                e for e in log_buffer
                                if e['ts'] > last_seen
                            ]
                        for entry in new_lines:
                            line = entry['line']
                            if level_filter and level_filter.upper() not in line:
                                continue
                            msg = f"data: {json.dumps({'line': line})}\n\n"
                            self.wfile.write(msg.encode())
                        if new_lines:
                            last_seen = new_lines[-1]['ts']
                        self.wfile.flush()
                        time.sleep(0.5)
                except (BrokenPipeError, ConnectionResetError):
                    pass
            else:
                with log_lock:
                    entries = list(log_buffer)[-lines_req:]
                if level_filter:
                    entries = [e for e in entries if level_filter.upper() in e['line']]
                self.send_json({
                    'version': VERSION,
                    'count': len(entries),
                    'lines': [e['line'] for e in entries]
                })

        else:
            self.send_json({
                'version': VERSION,
                'endpoints': {
                    'GET /health': 'Health check',
                    'GET /status': 'Bridge status and current temps',
                    'GET /logs': 'Last 100 log lines',
                    'GET /logs?lines=N': 'Last N lines (max 2000)',
                    'GET /logs?level=ERROR': 'Filter by level (DEBUG/INFO/WARNING/ERROR)',
                    'GET /logs?follow=true': 'SSE real-time stream',
                }
            }, 404)


def start_log_capture():
    """Capture logs by re-reading /proc/1/fd/2 (stderr where bridge logs go)."""
    def _read(fd_path):
        try:
            proc = subprocess.Popen(
                ['tail', '-f', '-n', str(MAX_LINES), fd_path],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True
            )
            for line in proc.stdout:
                line = line.rstrip()
                if line:
                    with log_lock:
                        log_buffer.append({'ts': time.time(), 'line': line})
        except Exception:
            time.sleep(5)

    # Try both stdout and stderr of PID 1
    for fd in ['1', '2']:
        fd_path = f'/proc/1/fd/{fd}'
        t = threading.Thread(target=_read, args=(fd_path,), daemon=True)
        t.start()


if __name__ == '__main__':
    start_log_capture()
    server = HTTPServer(('0.0.0.0', LOG_API_PORT), LogHandler)
    print(f"Log API v{VERSION} listening on :{LOG_API_PORT}", flush=True)
    server.serve_forever()
