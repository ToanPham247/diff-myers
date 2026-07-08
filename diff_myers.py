"""Myers' O(ND) diff algorithm — the shortest edit script between two sequences.

Myers' algorithm finds the *minimal* set of insertions and deletions that turn
sequence ``a`` into sequence ``b``, which is equivalent to finding their longest
common subsequence. It walks an edit graph greedily along diagonals (the "snakes"
of matching items) so it runs in O((N+M)·D) time and O(N+M) space, where D is the
size of the edit script — this is the algorithm behind ``git diff`` and ``diff -u``.

Public API:
    diff(a, b)             -> list of ("=", item) / ("-", item) / ("+", item) ops
    diff_lines(a, b)       -> diff after splitting two strings into lines
    format_unified(a, b)   -> a unified-diff-style string with hunk headers
"""

from __future__ import annotations

from typing import List, Sequence, Tuple

__all__ = ["diff", "diff_lines", "format_unified"]

Op = Tuple[str, object]

# Op tags.
KEEP = "="
DELETE = "-"
INSERT = "+"


def _shortest_edit(a: Sequence[object], b: Sequence[object]) -> List[List[int]]:
    """Run the greedy forward pass and record a trace of the ``V`` arrays.

    Returns one ``V`` snapshot per edit-distance ``d``; each snapshot maps a
    diagonal ``k`` (offset by ``max_d``) to the furthest ``x`` reached on it.
    """
    n, m = len(a), len(b)
    max_d = n + m
    # V is indexed by k with an offset of max_d so negative diagonals fit.
    # The +2 padding keeps the k+1 lookup in range at the max_d == 0 boundary.
    v = [0] * (2 * max_d + 2)
    trace: List[List[int]] = []

    for d in range(max_d + 1):
        trace.append(v.copy())
        for k in range(-d, d + 1, 2):
            # Choose whether to move down (insert) or right (delete).
            if k == -d or (k != d and v[k - 1 + max_d] < v[k + 1 + max_d]):
                x = v[k + 1 + max_d]  # move down: y advances
            else:
                x = v[k - 1 + max_d] + 1  # move right: x advances
            y = x - k
            # Follow the diagonal snake of matching items.
            while x < n and y < m and a[x] == b[y]:
                x, y = x + 1, y + 1
            v[k + max_d] = x
            if x >= n and y >= m:
                return trace  # reached the bottom-right corner
    return trace  # pragma: no cover - loop always returns above


def diff(a: Sequence[object], b: Sequence[object]) -> List[Op]:
    """Return the shortest edit script turning ``a`` into ``b``.

    Each op is one of ``("=", item)`` (common), ``("-", item)`` (delete from ``a``)
    or ``("+", item)`` (insert from ``b``). Works on any sequences of comparable
    items — lists of lines, strings of characters, tuples, etc.
    """
    trace = _shortest_edit(a, b)
    n, m = len(a), len(b)
    max_d = n + m

    ops: List[Op] = []
    x, y = n, m
    # Walk the trace backwards, reconstructing each move.
    for d in range(len(trace) - 1, -1, -1):
        v = trace[d]
        k = x - y
        if k == -d or (k != d and v[k - 1 + max_d] < v[k + 1 + max_d]):
            prev_k = k + 1  # came from a downward move (insert)
        else:
            prev_k = k - 1  # came from a rightward move (delete)
        prev_x = v[prev_k + max_d]
        prev_y = prev_x - prev_k

        # Unwind the diagonal snake (matching items) first.
        while x > prev_x and y > prev_y:
            ops.append((KEEP, a[x - 1]))
            x, y = x - 1, y - 1

        if d > 0:
            if x == prev_x:  # vertical move -> insertion from b
                ops.append((INSERT, b[prev_y]))
            else:  # horizontal move -> deletion from a
                ops.append((DELETE, a[prev_x]))

        x, y = prev_x, prev_y

    ops.reverse()
    return ops


def diff_lines(a: str, b: str) -> List[Tuple[str, str]]:
    """Diff two strings line by line (via ``str.splitlines``)."""
    return diff(a.splitlines(), b.splitlines())  # type: ignore[return-value]


def _format_range(start: int, count: int) -> str:
    """Format one side of a unified hunk header (``@@ -start,count +... @@``)."""
    if count == 0:
        return f"{start},0"
    if count == 1:
        return f"{start + 1}"
    return f"{start + 1},{count}"


def format_unified(a: str, b: str, n: int = 3) -> str:
    """Return a unified-diff-style string comparing two texts.

    Lines are prefixed with ``" "`` (context), ``"-"`` (removed) or ``"+"``
    (added), grouped into hunks with ``@@ -l,s +l,s @@`` headers and ``n`` lines
    of surrounding context. Returns ``""`` when the inputs are identical.
    """
    a_lines = a.splitlines()
    b_lines = b.splitlines()
    ops = diff(a_lines, b_lines)

    # Annotate each op with its 0-based line index in a and b.
    annotated: List[Tuple[str, object, int, int]] = []
    ai = bi = 0
    for tag, item in ops:
        annotated.append((tag, item, ai, bi))
        if tag == KEEP:
            ai, bi = ai + 1, bi + 1
        elif tag == DELETE:
            ai += 1
        else:  # INSERT
            bi += 1

    changed = [i for i, op in enumerate(annotated) if op[0] != KEEP]
    if not changed:
        return ""

    # Cluster nearby changes into hunks (merge when gap <= 2*n context lines).
    groups: List[Tuple[int, int]] = []
    start = prev = changed[0]
    for idx in changed[1:]:
        if idx - prev > 2 * n:
            groups.append((start, prev))
            start = idx
        prev = idx
    groups.append((start, prev))

    out: List[str] = []
    for lo, hi in groups:
        # Expand by n lines of context, clamped to the op range.
        lo = max(lo - n, 0)
        hi = min(hi + n, len(annotated) - 1)
        hunk = annotated[lo : hi + 1]

        a_count = sum(1 for tag, *_ in hunk if tag in (KEEP, DELETE))
        b_count = sum(1 for tag, *_ in hunk if tag in (KEEP, INSERT))
        a_start = hunk[0][2]
        b_start = hunk[0][3]

        out.append(f"@@ -{_format_range(a_start, a_count)} +{_format_range(b_start, b_count)} @@")
        for tag, item, _, _ in hunk:
            prefix = " " if tag == KEEP else tag
            out.append(f"{prefix}{item}")

    return "\n".join(out) + "\n"


if __name__ == "__main__":  # pragma: no cover
    old = "the quick\nbrown fox\njumps over\nthe lazy dog"
    new = "the quick\nred fox\njumps over\nthe lazy cat"
    print(format_unified(old, new), end="")
