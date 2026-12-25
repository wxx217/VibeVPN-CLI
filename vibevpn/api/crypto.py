"""Small helpers used by account login fields (password MD5)."""

from __future__ import annotations

import hashlib


def md5_hex(text: str) -> str:
    return hashlib.md5(text.encode("utf-8")).hexdigest()
