"""Loopback HTTP interface for the manual case workflow."""

import json
import re
import secrets
import threading
import time
from http import HTTPStatus
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

from .case import LANGUAGES, RevisionConflict
from .evidence import MAX_UPLOAD_BYTES


_UI = Path(__file__).with_name("ui")
_ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/app.css": ("app.css", "text/css; charset=utf-8"),
}
_CASE_ROUTE = re.compile(r"/api/cases/([0-9a-f-]{36})(?:/(review|preview))?")
_REQUEST_BYTES = 32 * 1024
_JOB_SECONDS = 180
_COOKIE = "amtlotse_session"


class RequestError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def _unique_pairs(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("JSON object fields must be unique.")
    return fields


class AmtLotseServer(ThreadingHTTPServer):
    """Own ephemeral browser sessions and admit one upload with two queued."""

    daemon_threads = False

    def __init__(self, port, cases):
        self.cases = cases
        self.sessions = {}
        self.session_lock = threading.Lock()
        self.upload_slots = threading.BoundedSemaphore(3)
        self.active_upload = threading.Lock()
        super().__init__(("127.0.0.1", port), Handler)
        port = self.server_address[1]
        self.host = "127.0.0.1" if port == 80 else f"127.0.0.1:{port}"
        self.origin = f"http://{self.host}"


class Handler(BaseHTTPRequestHandler):
    timeout = 15
    server_version = "AmtLotse"
    sys_version = ""

    def log_message(self, _format, *args):
        # Requests and errors can contain private information.
        return

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; script-src 'self'; style-src 'self'; "
            "img-src blob:; connect-src 'self'; base-uri 'none'; "
            "form-action 'self'; frame-ancestors 'none'",
        )
        super().end_headers()

    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    def do_DELETE(self):
        self._dispatch("DELETE")

    def _dispatch(self, method):
        try:
            self._check_origin(method)
            self._route(method)
        except RequestError as error:
            self._json(error.status, {"error": str(error)})
        except RevisionConflict as error:
            self._json(HTTPStatus.CONFLICT, {"error": str(error)})
        except FileNotFoundError:
            self._json(HTTPStatus.NOT_FOUND, {"error": "Not found."})
        except TimeoutError:
            self._json(HTTPStatus.REQUEST_TIMEOUT, {"error": "The local request timed out."})
        except (ValueError, RecursionError) as error:
            self._json(HTTPStatus.BAD_REQUEST, {"error": str(error)})

    def _check_origin(self, method):
        if self.headers.get_all("Host") != [self.server.host]:
            raise RequestError(HTTPStatus.FORBIDDEN, "Use the local AmtLotse address.")
        origins = self.headers.get_all("Origin")
        if (origins is not None or method != "GET") and origins != [self.server.origin]:
            raise RequestError(HTTPStatus.FORBIDDEN, "Request origin was rejected.")
        if self.headers.get("Sec-Fetch-Site") == "cross-site":
            raise RequestError(HTTPStatus.FORBIDDEN, "Request origin was rejected.")

    def _existing_session(self):
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie", ""))
        except CookieError:
            return None, None
        value = cookie.get(_COOKIE)
        session_id = value.value if value else None
        with self.server.session_lock:
            return session_id, self.server.sessions.get(session_id)

    def _session(self):
        session_id, token = self._existing_session()
        if token is None:
            session_id = secrets.token_urlsafe(24)
            token = secrets.token_urlsafe(32)
            with self.server.session_lock:
                self.server.sessions[session_id] = token
        self._json(HTTPStatus.OK, {
            "csrf_token": token,
            "mode": "OFFLINE_LOCAL",
            "runtime": self.server.cases.runtime,
            "languages": LANGUAGES,
        }, cookie=f"{_COOKIE}={session_id}; Path=/; HttpOnly; SameSite=Strict")

    def _route(self, method):
        if method == "GET" and self.path in _ASSETS:
            filename, content_type = _ASSETS[self.path]
            self._send(HTTPStatus.OK, (_UI / filename).read_bytes(), content_type)
            return
        if method == "GET" and self.path == "/api/session":
            self._session()
            return
        session_id, token = self._existing_session()
        if token is None:
            raise RequestError(HTTPStatus.FORBIDDEN, "Open a local browser session first.")
        if method != "GET":
            supplied = self.headers.get_all("X-CSRF-Token") or []
            if len(supplied) != 1 or not supplied[0].isascii() or not secrets.compare_digest(
                supplied[0], token,
            ):
                raise RequestError(HTTPStatus.FORBIDDEN, "Action token was rejected.")
        if method == "POST" and self.path == "/api/cases":
            self._upload(session_id)
            return
        route = _CASE_ROUTE.fullmatch(self.path)
        if route is None:
            raise FileNotFoundError
        case_id, action = route.groups()
        cases = self.server.cases
        if method == "GET" and action is None:
            self._json(HTTPStatus.OK, cases.get(session_id, case_id))
        elif method == "POST" and action == "review":
            self._json(HTTPStatus.OK, cases.review(session_id, case_id, self._json_body()))
        elif method == "POST" and action == "preview":
            self._json(HTTPStatus.OK, cases.preview(session_id, case_id, self._json_body()))
        elif method == "DELETE" and action is None:
            cases.delete(session_id, case_id)
            self._send(HTTPStatus.NO_CONTENT, b"", "application/json")
        else:
            raise FileNotFoundError

    def _upload(self, session_id):
        length = self._length(MAX_UPLOAD_BYTES)
        if not self.server.upload_slots.acquire(blocking=False):
            raise RequestError(HTTPStatus.SERVICE_UNAVAILABLE, "The local upload queue is full.")
        deadline = time.monotonic() + _JOB_SECONDS
        try:
            if not self.server.active_upload.acquire(timeout=_JOB_SECONDS):
                raise TimeoutError
            try:
                data = self._read_body(length, deadline)
                filename = unquote(self.headers.get("X-Document-Name", ""), errors="strict")
                mime = self.headers.get_content_type()
                record = self.server.cases.create(session_id, filename, mime, data)
            finally:
                self.server.active_upload.release()
        finally:
            self.server.upload_slots.release()
        self._json(HTTPStatus.CREATED, record)

    def _length(self, maximum):
        lengths = self.headers.get_all("Content-Length") or []
        if self.headers.get("Transfer-Encoding") is not None or len(lengths) != 1:
            raise ValueError("Provide one Content-Length and a fixed-length request body.")
        if not re.fullmatch(r"[0-9]{1,12}", lengths[0]):
            raise ValueError("Invalid Content-Length.")
        length = int(lengths[0])
        if length == 0:
            raise ValueError("The request body is empty.")
        if length > maximum:
            raise RequestError(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "The request exceeds the size limit.")
        return length

    def _read_body(self, length, deadline):
        data = bytearray()
        while len(data) < length:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError
            self.connection.settimeout(min(self.timeout, remaining))
            block = self.rfile.read1(min(65536, length - len(data)))
            if not block:
                raise ValueError("The request body is incomplete.")
            data.extend(block)
        return bytes(data)

    def _json_body(self):
        if self.headers.get_content_type() != "application/json":
            raise RequestError(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, "Use application/json.")
        raw = self._read_body(self._length(_REQUEST_BYTES), time.monotonic() + self.timeout)
        body = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_pairs)
        if not isinstance(body, dict):
            raise ValueError("The request body must be an object.")
        return body

    def _json(self, status, body, cookie=None):
        self._send(
            status, json.dumps(body, ensure_ascii=False, allow_nan=False).encode("utf-8"),
            "application/json; charset=utf-8", cookie=cookie,
        )

    def _send(self, status, body, content_type, cookie=None):
        try:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            if cookie is not None:
                self.send_header("Set-Cookie", cookie)
            self.end_headers()
            self.wfile.write(body)
        except (ConnectionError, TimeoutError):
            return
