"""Select and remove archive files by age while preserving the newest ones."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from pathlib import Path

AGE_RE = re.compile(r"^(\d+)([smhdw])$")
_UNIT_SECONDS = {"s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}

DEFAULT_PATTERNS = ("*.tar", "*.tar.gz", "*.tgz", "*.zip", "*.7z")


class AgeFormatError(ValueError):
    """Raised when an age string such as ``30d`` cannot be parsed."""


def parse_age(text: str) -> int:
    """Convert an age string into a number of seconds."""
    match = AGE_RE.match(text.strip().lower())
    if match is None:
        raise AgeFormatError(f"unsupported age value: {text!r}")
    amount, unit = match.groups()
    return int(amount) * _UNIT_SECONDS[unit]


@dataclass(frozen=True)
class Candidate:
    """A file that matched one of the archive patterns."""

    path: Path
    size: int
    mtime: float


def collect(root, patterns=DEFAULT_PATTERNS) -> list[Candidate]:
    """Return matching regular files under ``root``, newest first."""
    base = Path(root)
    if not base.is_dir():
        raise NotADirectoryError(str(base))
    found: dict[Path, Candidate] = {}
    for pattern in patterns:
        for path in base.glob(pattern):
            if path.is_symlink() or not path.is_file():
                continue
            stat = path.stat()
            found[path] = Candidate(path, stat.st_size, stat.st_mtime)
    return sorted(
        found.values(),
        key=lambda item: (item.mtime, item.path.name),
        reverse=True,
    )


def select(candidates, keep, max_age, now=None):
    """Split candidates into (stale, kept) without touching the filesystem."""
    if keep < 0:
        raise ValueError("keep must be zero or greater")
    if max_age < 0:
        raise ValueError("max_age must be zero or greater")
    moment = time.time() if now is None else now
    kept = list(candidates[:keep])
    stale = [item for item in candidates[keep:] if moment - item.mtime >= max_age]
    return stale, kept


def remove(stale, dry_run=False):
    """Unlink the stale candidates unless ``dry_run`` is set."""
    removed = []
    for item in stale:
        if not dry_run:
            item.path.unlink(missing_ok=True)
        removed.append(item)
    return removed


def summarize(stale, kept, dry_run=False):
    """Build the JSON-serialisable report for one run."""
    return {
        "dry_run": dry_run,
        "delete": [{"path": str(item.path), "size": item.size} for item in stale],
        "keep": [str(item.path) for item in kept],
        "reclaimed_bytes": sum(item.size for item in stale),
    }
