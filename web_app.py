"""Local browser interface. Run: python3 web_app.py

HTTP connects the browser to our existing Python functions; calculations stay
in Python. Use one running application per CSV, as with the terminal version.
"""
import argparse
import csv
import hashlib
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock
from pathlib import Path
from urllib.parse import urlsplit

from analysis import attendance_status, percentage, summary_counts
from recovery import recovery_plan
from simulator import simulate
from storage import build_report, load_records, save_records
from validation import validate_records

ROOT = Path(__file__).resolve().parent


def describe(subject):
    return dict(subject, percentage=percentage(subject['attended'], subject['held']),
                status=attendance_status(subject), plan=recovery_plan(subject))


def revision(records):
    """A short fingerprint lets us detect edits made in another browser tab."""
    content = json.dumps(records, sort_keys=True).encode('utf-8')
    return hashlib.sha256(content).hexdigest()


def snapshot(records):
    return {'subjects': [describe(row) for row in records],
            'summary': summary_counts(records), 'revision': revision(records)}


def find_subject(records, name):
    for index, subject in enumerate(records):
        if subject['name'] == name:
            return index
    raise ValueError('This subject no longer exists. Refresh and try again.')


def make_handler(data_path):
    data_lock = Lock()  # Keep each read/check/save operation together across browser tabs.

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            # Keep the student terminal readable; errors are shown in the app.
            pass

        def local_request(self):
            port = self.server.server_port
            allowed = [f'127.0.0.1:{port}', f'localhost:{port}']
            return self.headers.get('Host') in allowed

        def send_content(self, status, content, content_type, attachment=None):
            self.send_response(status)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(content)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            if attachment:
                self.send_header('Content-Disposition', f'attachment; filename="{attachment}"')
            self.end_headers()
            self.wfile.write(content)

        def send_json(self, status, value):
            self.send_content(status, json.dumps(value, ensure_ascii=False).encode('utf-8'),
                              'application/json; charset=utf-8')

        def do_GET(self):
            with data_lock:
                self.handle_get()

        def handle_get(self):
            if not self.local_request():
                self.send_json(403, {'error': 'Use the local address printed in your terminal.'})
                return
            path = urlsplit(self.path).path
            assets = {'/': ('index.html', 'text/html'), '/app.js': ('app.js', 'text/javascript'),
                      '/styles.css': ('styles.css', 'text/css'), '/favicon.svg': ('favicon.svg', 'image/svg+xml')}
            try:
                if path in assets:
                    filename, mime = assets[path]
                    self.send_content(200, (ROOT/'web'/filename).read_bytes(), mime+'; charset=utf-8')
                elif path == '/api/subjects':
                    self.send_json(200, snapshot(load_records(data_path)))
                elif path == '/api/report':
                    content = build_report(load_records(data_path)).encode('utf-8')
                    self.send_content(200, content, 'text/plain; charset=utf-8', 'attendance_report.txt')
                else:
                    self.send_json(404, {'error': 'Page not found.'})
            except (OSError, ValueError, csv.Error) as error:
                self.send_json(500, {'error': f'Could not read your data: {error}. Your CSV was not replaced.'})

        def do_POST(self):
            with data_lock:
                self.handle_post()

        def handle_post(self):
            origin = self.headers.get('Origin')
            expected_origin = 'http://' + self.headers.get('Host', '')
            if not self.local_request() or (origin and origin != expected_origin):
                self.send_json(403, {'error': 'This action must come from the local app.'})
                return
            if self.headers.get_content_type() != 'application/json':
                self.send_json(415, {'error': 'Send JSON data.'})
                return
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if not 0 < length <= 65536:
                    raise ValueError('Request is empty or too large.')
                body = json.loads(self.rfile.read(length))
                if not isinstance(body, dict):
                    raise ValueError('Expected a JSON object.')
                records = load_records(data_path)
                # Check the version for previews too, so results match the visible record.
                if body.get('revision') != revision(records):
                    self.send_json(409, {'error': 'Your records changed in another window. The latest data has been loaded; review it and try again.'})
                    return
                path = urlsplit(self.path).path
                if path == '/api/subjects':
                    records.append(body['subject'])
                elif path == '/api/update':
                    records[find_subject(records, body['name'])] = body['subject']
                elif path == '/api/delete':
                    records.pop(find_subject(records, body['name']))
                elif path in ['/api/simulate', '/api/record']:
                    index = find_subject(records, body['name'])
                    result = simulate(records[index], body['upcoming'], body['attend'])
                    if path == '/api/simulate':
                        self.send_json(200, {'before': describe(records[index]), 'after': describe(result)})
                        return
                    records[index] = result
                elif path == '/api/demo':
                    if records:
                        raise ValueError('Sample subjects can only be added to an empty workspace.')
                    records = load_records(ROOT/'examples'/'demo.csv')
                else:
                    self.send_json(404, {'error': 'Action not found.'})
                    return
                validate_records(records)
                save_records(data_path, records)
                self.send_json(200, snapshot(records))
            except (KeyError, TypeError, ValueError, csv.Error) as error:
                self.send_json(400, {'error': f'Check your input: {error}'})
            except OSError:
                self.send_json(500, {'error': 'Could not save your data. Check that the folder is writable, then try again.'})

    return Handler


def main():
    parser = argparse.ArgumentParser(description='Attendance planner browser app')
    parser.add_argument('--port', type=int, default=8000)
    parser.add_argument('--data', type=Path, default=ROOT/'data'/'subjects.csv')
    args = parser.parse_args()
    try:
        server = ThreadingHTTPServer(('127.0.0.1', args.port), make_handler(args.data.resolve()))
    except OSError as error:
        print(f'Cannot start: {error}\nTry another port: python3 web_app.py --port 8001')
        return 1
    print(f'Attendance planner is ready: http://127.0.0.1:{server.server_port}', flush=True)
    print('Keep this terminal open. Press Ctrl+C to stop. Do not run the CLI against the same CSV simultaneously.', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\nPlanner stopped.')
    finally:
        server.server_close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
