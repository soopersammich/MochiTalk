"""Sign and menu camera: still capture, OCR, and demo samples."""

from mochitalk.camera.capture import CapturePlan, argv_for, select_capture
from mochitalk.camera.service import Scan, scan_sign

__all__ = ["CapturePlan", "Scan", "argv_for", "scan_sign", "select_capture"]
