"""python -m mochitalk"""

from __future__ import annotations

import os
import sys


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if "--render-previews" in args:
        # Force a headless driver before pygame is imported.
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"
    from mochitalk.app import main as run

    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
