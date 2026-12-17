"""Small urllib client used by the free and cloud backends.

No requests dependency: the Cardputer image stays lighter, and tests can
exercise the multipart body without a network.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
import uuid


class ApiError(RuntimeError):
    pass


def encode_multipart(
    fields: dict[str, str],
    *,
    file_field: str,
    filename: str,
    content: bytes,
    mime: str,
) -> tuple[bytes, str]:
    boundary = "----MochiTalk" + uuid.uuid4().hex
    body = bytearray()
    for key, value in fields.items():
        body += f"--{boundary}\r\n".encode()
        body += f'Content-Disposition: form-data; name="{key}"\r\n\r\n'.encode()
        body += str(value).encode("utf-8") + b"\r\n"
    body += f"--{boundary}\r\n".encode()
    body += (
        f'Content-Disposition: form-data; name="{file_field}"; filename="{filename}"\r\n'
    ).encode()
    body += f"Content-Type: {mime}\r\n\r\n".encode()
    body += content + b"\r\n"
    body += f"--{boundary}--\r\n".encode()
    return bytes(body), f"multipart/form-data; boundary={boundary}"


def request(
    url: str,
    *,
    data: bytes | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 25,
    method: str | None = None,
) -> tuple[int, bytes]:
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("User-Agent", "MochiTalk/1.0 (CardputerZero)")
    for key, value in (headers or {}).items():
        req.add_header(key, value)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        message = _brief_http(exc.code, detail)
        raise ApiError(message) from None
    except urllib.error.URLError as exc:
        raise ApiError("Network unreachable") from exc


def request_json(url: str, payload: dict, headers: dict[str, str], timeout: float = 25) -> dict:
    data = json.dumps(payload).encode("utf-8")
    merged = {"Content-Type": "application/json", **headers}
    status, body = request(url, data=data, headers=merged, timeout=timeout, method="POST")
    if status >= 400:
        raise ApiError(f"HTTP {status}")
    try:
        parsed = json.loads(body.decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise ApiError("Unexpected response") from exc
    if not isinstance(parsed, dict):
        raise ApiError("Unexpected response")
    return parsed


def request_bytes(
    url: str,
    *,
    data: bytes,
    headers: dict[str, str],
    timeout: float = 30,
) -> bytes:
    status, body = request(url, data=data, headers=headers, timeout=timeout, method="POST")
    if status >= 400:
        raise ApiError(f"HTTP {status}")
    return body


def _brief_http(code: int, detail: str) -> str:
    try:
        parsed = json.loads(detail)
        message = parsed.get("error", {}).get("message") if isinstance(parsed.get("error"), dict) else None
        if not message and isinstance(parsed.get("error"), str):
            message = parsed["error"]
        if message:
            return f"HTTP {code}: {message}"
    except json.JSONDecodeError:
        pass
    text = " ".join(detail.split())
    if text:
        return f"HTTP {code}: {text[:120]}"
    return f"HTTP {code}"
