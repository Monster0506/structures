import itertools
import json
import socket
from http import HTTPStatus
from urllib.parse import parse_qsl, urlsplit

from file_io import json_value

MAX_HEAD = 65536
MAX_BODY = 1048576
HANDLES = {}
NEXT_HANDLE = itertools.count(1)


def register(kind, sock):
    handle = next(NEXT_HANDLE)
    HANDLES[handle] = (kind, sock)
    return handle


def require_handle(handle, kind=None):
    if type(handle) is not int or handle not in HANDLES:
        raise ValueError(f"Unknown socket handle: {handle!r}")
    found, sock = HANDLES[handle]
    if kind is not None and found != kind:
        raise TypeError(f"Socket handle is not a {kind}: {handle!r}")
    return sock


def listen(port):
    if type(port) is not int or not 1 <= port <= 65535:
        raise TypeError("Port must be an integer from 1 to 65535")
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            server.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        else:
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(("127.0.0.1", port))
        server.listen()
    except OSError:
        server.close()
        raise ValueError(f"Cannot listen on port: {port}") from None
    return register("listener", server)


def read_request(conn):
    data = b""
    while b"\r\n\r\n" not in data:
        chunk = conn.recv(4096)
        data += chunk
        if not chunk or len(data) > MAX_HEAD:
            return None
    head, _, rest = data.partition(b"\r\n\r\n")
    lines = head.decode("latin-1").split("\r\n")
    parts = lines[0].split(" ")
    if len(parts) != 3 or not parts[2].startswith("HTTP/1.") or not parts[1].startswith("/"):
        return None
    headers = {}
    for line in lines[1:]:
        name, colon, value = line.partition(":")
        if not colon or not name or name != name.strip():
            return None
        headers[name.lower()] = value.strip()
    if "transfer-encoding" in headers:
        return None
    try:
        length = int(headers.get("content-length", "0"))
    except ValueError:
        return None
    if not 0 <= length <= MAX_BODY:
        return None
    while len(rest) < length:
        chunk = conn.recv(min(65536, length - len(rest)))
        if not chunk:
            return None
        rest += chunk
    target = urlsplit(parts[1])
    return {"method": parts[0], "path": target.path,
            "query": dict(parse_qsl(target.query, keep_blank_values=True)),
            "headers": headers,
            "body": rest[:length].decode("utf-8", errors="replace")}


def accept(listener):
    server = require_handle(listener, "listener")
    try:
        conn, _ = server.accept()
    except OSError:
        raise ValueError(f"Cannot accept on listener: {listener}") from None
    conn.settimeout(5)
    handle = register("connection", conn)
    try:
        request = read_request(conn)
    except OSError:
        request = None
    if request is None:
        respond(handle, 400, "text/plain; charset=utf-8", "Bad Request")
        return None
    request["conn"] = handle
    return request


def respond(conn, status, content_type, body):
    sock = require_handle(conn, "connection")
    if type(status) is float and status.is_integer():
        status = int(status)
    if type(status) is not int or not 100 <= status <= 599:
        raise ValueError(f"Invalid HTTP status: {status!r}")
    if type(content_type) is not str or not content_type.isascii() or not content_type.isprintable():
        raise ValueError("Content type must be printable ASCII text")
    if type(body) is not str:
        raise TypeError("Response body must be a string")
    try:
        phrase = HTTPStatus(status).phrase
    except ValueError:
        phrase = "Unknown"
    data = body.encode("utf-8")
    head = (f"HTTP/1.1 {status} {phrase}\r\nContent-Type: {content_type}\r\n"
            f"Content-Length: {len(data)}\r\nConnection: close\r\n\r\n")
    try:
        sock.sendall(head.encode("ascii") + data)
    except OSError:
        pass
    close(conn)
    return None


def close(handle):
    sock = require_handle(handle)
    del HANDLES[handle]
    sock.close()
    return None


def split(text, separator):
    if type(text) is not str or type(separator) is not str:
        raise TypeError("split arguments must be strings")
    if not separator:
        raise ValueError("split separator must not be empty")
    return text.split(separator)


def has(value, key):
    from evaluator import is_function, is_object
    if is_function(value) or not is_object(value):
        raise TypeError("has requires an object")
    if type(key) is not str:
        raise TypeError("Object key must be a string")
    return key in value


def stringify(value):
    return json.dumps(json_value(value), ensure_ascii=False, allow_nan=False,
                      sort_keys=True, separators=(",", ":"))
