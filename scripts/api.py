"""One server-side API check. Never serialize credentials, bodies, exception text or headers."""
from datetime import datetime, timezone
import gzip
import http.client
import json
import os
from pathlib import Path
import socket
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener
from sample import KEY, HOST, collect

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 12_000_000


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def read(url, token):
    host = urlsplit(url)
    if host.scheme != 'https' or host.netloc != HOST or host.fragment:
        raise ValueError
    request = Request(url, headers={'Accept': 'application/vnd.api+json',
                                    'Accept-Encoding': 'gzip', 'x-api-key': token,
                                    'User-Agent': 'CoolCode.ca research collector/1.0'})
    with build_opener(NoRedirect()).open(request, timeout=35) as response:
        if response.status != 200:
            raise ValueError
        if response.headers.get('Content-Encoding') == 'gzip':
            body = gzip.GzipFile(fileobj=response).read(LIMIT + 1)
        else:
            body = response.read(LIMIT + 1)
        if len(body) > LIMIT or token.encode() in body:
            raise ValueError
        return json.loads(body)


def save(path, value):
    body = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',', ':')) + '\n'
    part = path.with_suffix('.tmp')
    part.write_text(body, encoding='utf-8')
    part.replace(path)


def run(token, root=ROOT, collector=collect):
    base = root / 'web'
    health = base / 'api-health.json'
    sample = base / 'api-sample.json'
    last = json.loads(health.read_text())[0]['lastSuccessAt'] if health.is_file() else None
    now = datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')
    status = 'missing'
    if token:
        try:
            data = collector(lambda url: read(url, token), root)
            if not data['count'] or token in json.dumps(data, ensure_ascii=False):
                raise ValueError
            save(sample, dict(data, checkedAt=now))
            status = 'ok'
            last = now
        except HTTPError as exc:
            print('Service response HTTP', int(exc.code))
            status = {401:'rejected', 403:'rejected', 429:'quota'}.get(
                exc.code, 'upstream' if exc.code >= 500 or exc.code == 408 else 'invalid')
        except (OSError, socket.timeout, http.client.HTTPException):
            status = 'upstream'
        except Exception:
            status = 'invalid'
    save(health, [dict(key=KEY, status=status, checkedAt=now, lastSuccessAt=last)])
    if status == 'ok':
        print('Validated records:', data['count'])
    else:
        print(f'::error::{KEY} check failed ({status}). Last successful data kept if available.')
    return status


if __name__ == '__main__':
    run(os.environ.get(KEY, '').strip())
