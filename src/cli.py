"""Command line entry point for the archive pruner."""

from __future__ import annotations

import argparse
import json
import sys

from .pruner import (
    DEFAULT_PATTERNS,
    AgeFormatError,
    collect,
    parse_age,
    remove,
    select,
    summarize,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="prune",
        description="Delete old archives but keep the newest N files.",
    )
    parser.add_argument("root", help="directory holding the archives")
    parser.add_argument(
        "--older-than",
        default="30d",
        metavar="AGE",
        help="delete files at least this old (default: 30d)",
    )
    parser.add_argument(
        "--keep",
        type=int,
        default=3,
        metavar="N",
        help="newest files kept regardless of age (default: 3)",
    )
    parser.add_argument(
        "--pattern",
        action="append",
        dest="patterns",
        metavar="GLOB",
        help="archive glob, repeatable, replaces the default list",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="report the plan without unlinking anything",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="print a JSON summary instead of plain text",
    )
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.keep < 0:
        print("error: --keep must be zero or greater", file=sys.stderr)
        return 2
    try:
        max_age = parse_age(args.older_than)
    except AgeFormatError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    patterns = tuple(args.patterns) if args.patterns else DEFAULT_PATTERNS
    try:
        candidates = collect(args.root, patterns)
    except NotADirectoryError:
        print(f"error: {args.root} is not a directory", file=sys.stderr)
        return 2
    stale, kept = select(candidates, args.keep, max_age)
    remove(stale, dry_run=args.dry_run)
    if args.json:
        print(json.dumps(summarize(stale, kept, args.dry_run), indent=2))
        return 0
    verb = "would delete" if args.dry_run else "deleted"
    for item in stale:
        print(f"{verb} {item.path}")
    print(f"{verb} {len(stale)} file(s), kept {len(kept)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
