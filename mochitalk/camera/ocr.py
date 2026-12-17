"""OCR routing: one vision call when a key is set, otherwise tesseract.

Vision sends the already-downscaled still. Tesseract is the zero-key path.
A missing language pack falls back to English, then to tesseract's default.
"""

from __future__ import annotations

import base64
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from mochitalk.backends.httpapi import ApiError, request_json
from mochitalk.languages import language
from mochitalk.util import clean_translation

TESSERACT = {
    "en": "eng",
    "ja": "jpn",
    "es": "spa",
    "fr": "fra",
    "de": "deu",
    "ko": "kor",
    "zh": "chi_sim",
    "it": "ita",
    "pt": "por",
    "ru": "rus",
    "ar": "ara",
    "hi": "hin",
    "vi": "vie",
    "th": "tha",
    "id": "ind",
    "tr": "tur",
    "pl": "pol",
    "nl": "nld",
    "uk": "ukr",
    "sv": "swe",
}

_OPENAI = "https://api.openai.com/v1/chat/completions"
_GROQ = "https://api.groq.com/openai/v1/chat/completions"
_INSTALL = "Install tesseract-ocr. Japanese signs need tesseract-ocr-jpn."


def choose_route(
    *,
    demo: bool,
    has_sample: bool,
    openai_key: str,
    groq_key: str,
    backend_id: str,
) -> str:
    """Return demo, vision-openai, vision-groq, or tesseract."""
    if demo and has_sample:
        return "demo"
    if demo:
        return "tesseract"
    if backend_id == "groq" and groq_key.strip():
        return "vision-groq"
    if backend_id == "openai" and openai_key.strip():
        return "vision-openai"
    if openai_key.strip():
        return "vision-openai"
    if groq_key.strip():
        return "vision-groq"
    return "tesseract"


def resolve_tess_lang(source: str, installed: set[str]) -> tuple[str, str]:
    """Map a MochiTalk code to a tesseract language, with an eng/auto fallback."""
    wanted = TESSERACT.get(language(source).code, "eng")
    if not installed or wanted in installed:
        return wanted, ""
    if "eng" in installed:
        return "eng", f"No {wanted} pack, using eng. Install tesseract-ocr-{wanted}."
    return "", f"No {wanted} pack. Install tesseract-ocr-{wanted}."


def tesseract_installed() -> bool:
    return shutil.which("tesseract") is not None


def tesseract_languages() -> set[str]:
    if not tesseract_installed():
        return set()
    try:
        proc = subprocess.run(
            ["tesseract", "--list-langs"],
            check=False,
            capture_output=True,
            timeout=8,
        )
    except (OSError, subprocess.TimeoutExpired):
        return set()
    text = (proc.stdout + proc.stderr).decode("utf-8", errors="replace")
    found: set[str] = set()
    for line in text.splitlines():
        token = line.strip()
        if token and " " not in token and not token.lower().startswith("list"):
            found.add(token)
    return found


def tesseract_read(image: bytes, source: str) -> tuple[str, str]:
    if not tesseract_installed():
        raise RuntimeError(_INSTALL)
    installed = tesseract_languages()
    code, note = resolve_tess_lang(source, installed)
    text = _tesseract_once(image, code)
    if not text and code not in ("", "eng"):
        text = _tesseract_once(image, "eng" if "eng" in installed or not installed else "")
        note = note or "No text in that language, tried eng."
    cleaned = " ".join(text.split())
    if not cleaned:
        raise RuntimeError("No text found in the photo.")
    return cleaned, note


def vision_model(api: str) -> str:
    if api == "groq":
        return os.environ.get("MOCHITALK_GROQ_VISION_MODEL", "").strip() or (
            "meta-llama/llama-4-scout-17b-16e-instruct"
        )
    return os.environ.get("MOCHITALK_OPENAI_VISION_MODEL", "").strip() or "gpt-4o-mini"


def vision_payload(image: bytes, source: str, target: str, model: str) -> dict:
    source_name = language(source).name
    target_name = language(target).name
    mime = "image/jpeg" if image[:3] == b"\xff\xd8\xff" else "image/png"
    encoded = base64.b64encode(image).decode("ascii")
    prompt = (
        "Read this sign or menu. Transcribe the visible text in its original language, "
        f"then translate it into {target_name}. The photo is probably {source_name}, "
        "but keep whatever language is actually printed.\n"
        "Reply in exactly this form:\n"
        "SOURCE:\n"
        "<original text>\n"
        "TRANSLATION:\n"
        "<translation>\n"
        "No other commentary."
    )
    return {
        "model": model,
        "temperature": 0.1,
        "max_tokens": 400,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{encoded}"}},
                ],
            }
        ],
    }


def vision_read(image: bytes, *, source: str, target: str, api: str, key: str, model: str) -> tuple[str, str]:
    url = _GROQ if api == "groq" else _OPENAI
    payload = vision_payload(image, source, target, model)
    try:
        parsed = request_json(url, payload, {"Authorization": f"Bearer {key}"}, timeout=40)
        content = parsed["choices"][0]["message"]["content"]
    except (ApiError, KeyError, IndexError, TypeError) as exc:
        if isinstance(exc, ApiError):
            raise RuntimeError(str(exc)) from None
        raise RuntimeError("Vision reply was empty") from None
    if isinstance(content, list):
        content = "\n".join(str(part.get("text", "")) for part in content if isinstance(part, dict))
    source_text, translated = parse_vision(str(content))
    if not source_text or not translated:
        raise RuntimeError("Could not read the sign.")
    return source_text, translated


def parse_vision(text: str) -> tuple[str, str]:
    cleaned = _strip_fence(text)
    if cleaned.startswith("{") and cleaned.endswith("}"):
        import json

        try:
            payload = json.loads(cleaned)
        except json.JSONDecodeError:
            payload = None
        if isinstance(payload, dict):
            source = str(payload.get("source") or payload.get("original") or "").strip()
            translated = str(payload.get("translation") or payload.get("translated") or "").strip()
            if source or translated:
                return _one_line(source or translated), clean_translation(translated or source)
    match = re.search(r"SOURCE:\s*(.*?)\s*TRANSLATION:\s*(.*)", cleaned, re.IGNORECASE | re.DOTALL)
    if match:
        source = _one_line(match.group(1))
        translated = clean_translation(_one_line(match.group(2)))
        return source, translated or source
    one = _one_line(cleaned)
    return one, clean_translation(one)


def _one_line(text: str) -> str:
    return " ".join(text.replace("\r", "\n").split())


def _strip_fence(text: str) -> str:
    cleaned = text.strip()
    if not cleaned.startswith("```"):
        return cleaned
    lines = cleaned.splitlines()
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip().startswith("```"):
        lines = lines[:-1]
    return "\n".join(lines).strip()


def _tesseract_once(image: bytes, lang_code: str) -> str:
    suffix = ".jpg" if image[:3] == b"\xff\xd8\xff" else ".png"
    with tempfile.TemporaryDirectory(prefix="mochitalk-ocr-") as tmp:
        path = Path(tmp) / f"sign{suffix}"
        path.write_bytes(image)
        cmd = ["tesseract", str(path), "stdout", "--psm", "6"]
        if lang_code:
            cmd.extend(["-l", lang_code])
        try:
            proc = subprocess.run(cmd, check=False, capture_output=True, timeout=20)
        except subprocess.TimeoutExpired:
            raise RuntimeError("tesseract timed out.") from None
        except OSError:
            raise RuntimeError(_INSTALL) from None
    if proc.returncode != 0 and not proc.stdout:
        err = (proc.stderr or b"").decode("utf-8", errors="replace").strip().splitlines()
        tail = err[-1].strip()[:56] if err else "tesseract failed"
        raise RuntimeError(tail)
    return proc.stdout.decode("utf-8", errors="replace").strip()
