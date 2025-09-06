import os
import re
import sys
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

try:
    import requests
except ImportError:
    print("This script requires the 'requests' package. Install with: pip install requests")
    sys.exit(1)

ROOT = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_FILE = os.path.join(ROOT, 'request.txt')  # the raw HTTP request template with %%replacement%%
VALUES_FILE = os.path.join(ROOT, 'modifications.txt')  # lines to substitute into %%replacement%%


def load_request_template(path: str) -> str:
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()


def parse_raw_http(raw: str):
    """
    Parse a raw HTTP request text into method, path, headers (dict), body (str).
    Expects first line like: METHOD <path> HTTP/1.1 or HTTP/2
    Headers until blank line, then body.
    """
    # Normalize line endings
    raw = raw.replace('\r\n', '\n')
    lines = raw.split('\n')

    if not lines:
        raise ValueError('Empty request template')

    request_line = lines[0].strip()
    m = re.match(r'^(\S+)\s+(\S+)\s+HTTP/\d(?:\.\d)?$', request_line)
    if not m:
        raise ValueError(f'Invalid request line: {request_line}')
    method, path = m.group(1), m.group(2)

    headers = {}
    body_lines = []
    in_headers = True
    for line in lines[1:]:
        if in_headers:
            if line.strip() == '':
                in_headers = False
                continue
            # header line
            if ':' not in line:
                # skip malformed header lines
                continue
            name, value = line.split(':', 1)
            headers[name.strip()] = value.strip()
        else:
            body_lines.append(line)

    body = '\n'.join(body_lines)
    return method, path, headers, body


def infer_scheme(headers: dict) -> str:
    # Prefer Origin or Referer to decide https/http
    origin = headers.get('Origin') or headers.get('origin')
    referer = headers.get('Referer') or headers.get('referer')
    for v in (origin, referer):
        if v:
            if v.lower().startswith('https://'):
                return 'https'
            if v.lower().startswith('http://'):
                return 'http'
    # Default to https for HTTP/2 style templates
    return 'https'


def build_url(scheme: str, host: str, path: str) -> str:
    if path.startswith('http://') or path.startswith('https://'):
        return path
    base = f"{scheme}://{host}"
    return urljoin(base + '/', path.lstrip('/'))


def filter_headers_for_requests(headers: dict) -> dict:
    # Some headers should not be sent or should be controlled by requests
    skip = {h.lower() for h in [
        'host', 'content-length', 'te', 'connection', 'accept-encoding'
    ]}
    clean = {}
    for k, v in headers.items():
        if k.lower() in skip:
            continue
        clean[k] = v
    return clean


def send_requests(template_text: str, values_path: str):
    method, path, headers, body = parse_raw_http(template_text)
    host = headers.get('Host') or headers.get('host')
    if not host:
        raise ValueError('Host header is required in the template to build the URL')
    scheme = infer_scheme(headers)

    url = build_url(scheme, host, path)

    # Read values
    with open(values_path, 'r', encoding='utf-8') as f:
        values = [line.strip() for line in f if line.strip() != '']

    if not values:
        print('No values found in modifications.txt; nothing to send.')
        return

    send_headers = headers

    print_lock = threading.Lock()

    def worker(idx: int, val: str):
        session = requests.Session()  # per-thread session
        try:
            payload = body.replace('%%replacement%%', val)
            data_to_send = payload
            response = session.request(method=method.upper(), url=url, data=data_to_send.encode('utf-8'), headers=send_headers)
            status = response.status_code
            try:
                preview = response.text[:200].replace('\n', ' ')
            except Exception:
                preview = ''
            with print_lock:
                print(f'[{idx}/{len(values)}] {method.upper()} {url} -> {status}')
                if preview:
                    print(f'Response preview: {preview}...')
        except Exception as e:
            with print_lock:
                print(f'[{idx}/{len(values)}] {method.upper()} {url} -> ERROR: {e}')
        finally:
            try:
                session.close()
            except Exception:
                pass

    # Run with 5 threads
    max_workers = 5
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(worker, idx, val) for idx, val in enumerate(values, 1)]
        for _ in as_completed(futures):
            pass


def main():
    template = load_request_template(TEMPLATE_FILE)
    send_requests(template, VALUES_FILE)


if __name__ == '__main__':
    main()
