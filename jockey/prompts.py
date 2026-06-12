"""Interactive CLI prompts."""

from __future__ import annotations

import sys


def confirm(message: str, *, default: bool = False) -> bool:
    suffix = " [Y/n]" if default else " [y/N]"
    try:
        answer = input(f"{message}{suffix} ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print(file=sys.stderr)
        return False

    if not answer:
        return default
    return answer in ("y", "yes")
