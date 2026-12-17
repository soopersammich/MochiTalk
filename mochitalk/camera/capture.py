"""Pick a still-camera command that stays small on a 512 MB Pi.

The Cardputer Zero camera is an IMX219 on CSI. ``rpicam-still`` (or the older
``libcamera-still``) is asked for a 1280×720 JPEG so the decode never holds an
8 megapixel bitmap. macOS uses ffmpeg's avfoundation device, then imagesnap.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

CAPTURE_WIDTH = 1280
CAPTURE_HEIGHT = 720

_TOOLS = ("rpicam-still", "libcamera-still", "fswebcam", "ffmpeg", "imagesnap")

_DARWIN_MISSING = "No camera tool. Install ffmpeg or imagesnap, then allow Camera access."
_LINUX_MISSING = "No camera tool. Install rpicam-apps, or fswebcam / ffmpeg."


@dataclass(frozen=True)
class CapturePlan:
    kind: str
    message: str = ""


def select_capture(
    *,
    platform: str,
    demo: bool,
    image_path: str = "",
    tools: dict[str, str] | None = None,
) -> CapturePlan:
    """Choose a backend. ``tools`` maps a binary name to its path, or "" when absent."""
    if image_path:
        return CapturePlan("file", image_path)
    if demo:
        return CapturePlan("demo", "Painted sample sign")
    found = tools if tools is not None else _which()
    if platform.lower() == "darwin":
        if found.get("ffmpeg"):
            return CapturePlan("ffmpeg_avfoundation", "Mac webcam via ffmpeg")
        if found.get("imagesnap"):
            return CapturePlan("imagesnap", "Mac webcam via imagesnap")
        return CapturePlan("missing", _DARWIN_MISSING)
    if found.get("rpicam-still"):
        return CapturePlan("rpicam", "IMX219 via rpicam-still")
    if found.get("libcamera-still"):
        return CapturePlan("libcamera", "IMX219 via libcamera-still")
    if found.get("fswebcam"):
        return CapturePlan("fswebcam", "V4L2 via fswebcam")
    if found.get("ffmpeg"):
        return CapturePlan("ffmpeg_v4l2", "V4L2 via ffmpeg")
    return CapturePlan("missing", _LINUX_MISSING)


def argv_for(kind: str, dest: str) -> list[str]:
    """Argv for a device backend. ``dest`` is the JPEG path the tool writes."""
    size = f"{CAPTURE_WIDTH}x{CAPTURE_HEIGHT}"
    width = str(CAPTURE_WIDTH)
    height = str(CAPTURE_HEIGHT)
    if kind == "rpicam":
        return [
            "rpicam-still",
            "-n",
            "-o",
            dest,
            "--width",
            width,
            "--height",
            height,
            "--quality",
            "80",
            "-t",
            "300",
        ]
    if kind == "libcamera":
        return [
            "libcamera-still",
            "-n",
            "-o",
            dest,
            "--width",
            width,
            "--height",
            height,
            "-q",
            "80",
            "-t",
            "300",
        ]
    if kind == "fswebcam":
        return [
            "fswebcam",
            "-d",
            "/dev/video0",
            "-r",
            size,
            "--jpeg",
            "80",
            "-S",
            "2",
            "--no-banner",
            dest,
        ]
    if kind == "ffmpeg_v4l2":
        return [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "v4l2",
            "-video_size",
            size,
            "-i",
            "/dev/video0",
            "-frames:v",
            "1",
            "-q:v",
            "5",
            dest,
        ]
    if kind == "ffmpeg_avfoundation":
        return [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "avfoundation",
            "-framerate",
            "15",
            "-video_size",
            size,
            "-i",
            "0:none",
            "-frames:v",
            "1",
            "-q:v",
            "5",
            dest,
        ]
    if kind == "imagesnap":
        return ["imagesnap", "-w", "1.2", dest]
    raise ValueError(f"No command for capture kind {kind}")


def run_capture(plan: CapturePlan, dest: Path, *, timeout: float = 15.0) -> None:
    """Run the device command. Raises RuntimeError with a one-line message."""
    if plan.kind == "missing":
        raise RuntimeError(plan.message)
    argv = argv_for(plan.kind, str(dest))
    try:
        proc = subprocess.run(argv, check=False, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise RuntimeError("Camera timed out. Try again.") from None
    except OSError:
        raise RuntimeError(f"Camera failed to start ({plan.kind}).") from None
    if proc.returncode != 0 or not dest.is_file() or dest.stat().st_size < 32:
        err = (proc.stderr or b"").decode("utf-8", errors="replace").strip().splitlines()
        tail = err[-1].strip()[:48] if err else "no photo"
        raise RuntimeError(f"Camera failed. {tail}") from None


def _which() -> dict[str, str]:
    return {name: shutil.which(name) or "" for name in _TOOLS}


def host_platform() -> str:
    return sys.platform
