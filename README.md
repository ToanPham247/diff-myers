# diff-myers

Myers' **O(ND)** diff algorithm in pure Python — compute the *shortest edit
script* between two sequences.

Given two sequences `a` and `b`, Myers' algorithm finds the minimal set of
insertions and deletions that turns `a` into `b` (equivalently, their longest
common subsequence). It searches the edit graph greedily along diagonals, so it
runs in **O((N+M)·D)** time and **O(N+M)** space, where `D` is the size of the
edit script. This is the same algorithm that powers `git diff` and `diff -u`.

No dependencies — standard library only.

## Usage

```python
from diff_myers import diff, diff_lines, format_unified

# Character-level diff
for op in diff(list("kitten"), list("sitting")):
    print(op)
# ('=', 'i') ('-', 'k') ... ('+', 's') ...  (keeps + deletes = a, keeps + inserts = b)

# Line-level diff of two strings
ops = diff_lines("a\nb\nc", "a\nB\nc")

# Unified-diff-style text with hunk headers
print(format_unified("a\nb\nc\n", "a\nB\nc\n"))
# @@ -1,3 +1,3 @@
#  a
# -b
# +B
#  c
```

Each op is a `(tag, item)` tuple where `tag` is:

| Tag   | Meaning                          |
| ----- | -------------------------------- |
| `"="` | common item (kept in both)       |
| `"-"` | item deleted from `a`            |
| `"+"` | item inserted from `b`           |

Reconstructing: `keeps + deletes` reproduce `a`; `keeps + inserts` reproduce `b`.

## API

| Function | Signature | Description |
| -------- | --------- | ----------- |
| `diff` | `diff(a: list, b: list) -> list[tuple[str, object]]` | Shortest edit script between any two sequences. |
| `diff_lines` | `diff_lines(a: str, b: str) -> list[tuple[str, str]]` | `splitlines()` then `diff` — line-level diff. |
| `format_unified` | `format_unified(a: str, b: str, n: int = 3) -> str` | Unified-diff-style string with `@@` hunk headers and `n` context lines. |

## Example

```bash
python example.py
```

## Tests

```bash
python -m pytest -q
```

## License

MIT — see [LICENSE](LICENSE).
