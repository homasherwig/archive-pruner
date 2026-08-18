# archive-pruner

Delete archive files past an age threshold while always keeping the newest N.
Nothing is unlinked until you drop `--dry-run`.

## Quick start

```
python -m src.cli old/ --older-than 30d --keep 3 --dry-run
```

Sample output:

```
would delete old/build-2024-01.tar.gz
would delete old/build-2024-02.tar.gz
would delete 2 file(s), kept 3
```

Drop `--dry-run` to unlink the same set.

## Flags

| Flag | Default | Meaning |
| --- | --- | --- |
| `root` | required | directory to scan, not recursive |
| `--older-than` | `30d` | age threshold, units `s m h d w` |
| `--keep` | `3` | newest files preserved regardless of age |
| `--pattern` | archive globs | repeatable glob, replaces the default list |
| `--dry-run` | off | report only, touch nothing |
| `--json` | off | machine readable summary on stdout |

Default patterns: `*.tar`, `*.tar.gz`, `*.tgz`, `*.zip`, `*.7z`.

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | run finished, with or without deletions |
| `2` | bad `--older-than` value or negative `--keep` |

## How selection works

Files are sorted by mtime, newest first. The first `--keep` entries survive no
matter how old they are. Everything after that is deleted only when its mtime
is at least `--older-than` seconds in the past. Symlinks are skipped.

## Tests

```
python -m unittest discover -s tests -v
```
