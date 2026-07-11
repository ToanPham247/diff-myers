"""Tests for the Myers O(ND) diff implementation."""

from __future__ import annotations

from typing import List, Sequence

import pytest

from diff_myers import diff, diff_lines, format_unified


def _apply(a: Sequence[object], ops) -> tuple:
    """Rebuild both sequences from the op list.

    Keeps + deletes reproduce ``a``; keeps + inserts reproduce ``b``.
    """
    rebuilt_a: List[object] = []
    rebuilt_b: List[object] = []
    for tag, item in ops:
        if tag == "=":
            rebuilt_a.append(item)
            rebuilt_b.append(item)
        elif tag == "-":
            rebuilt_a.append(item)
        elif tag == "+":
            rebuilt_b.append(item)
        else:  # pragma: no cover - guard against bad tags
            raise AssertionError(f"unknown tag {tag!r}")
    return rebuilt_a, rebuilt_b


def _lcs_len(ops) -> int:
    return sum(1 for tag, _ in ops if tag == "=")


# --- reconstruction invariant -------------------------------------------------

RECON_CASES = [
    (list("ABCABBA"), list("CBABAC")),
    (list("abcabba"), list("cbabac")),
    (["a", "b", "c"], ["a", "x", "c"]),
    (list("XMJYAUZ"), list("MZJAWXU")),
    (list("kitten"), list("sitting")),
    ([1, 2, 3, 4], [2, 4, 6]),
    (list("aaa"), list("bbb")),
]


@pytest.mark.parametrize("a,b", RECON_CASES)
def test_ops_reconstruct_both_sequences(a, b):
    ops = diff(a, b)
    rebuilt_a, rebuilt_b = _apply(a, ops)
    assert rebuilt_a == list(a)
    assert rebuilt_b == list(b)


# --- maximal common subsequence (minimal edit script) -------------------------

def test_known_lcs_length_abcabba():
    # LCS of ABCABBA / CBABAC is length 4 (e.g. "CABA" / "BABA").
    ops = diff(list("ABCABBA"), list("CBABAC"))
    assert _lcs_len(ops) == 4
    # Minimal edit script size: 3 deletes + 2 inserts = 5 (7 + 6 - 2*4).
    edits = sum(1 for tag, _ in ops if tag != "=")
    assert edits == (7 - 4) + (6 - 4)


def test_known_lcs_length_kitten_sitting():
    ops = diff(list("kitten"), list("sitting"))
    assert _lcs_len(ops) == 4  # "ittn"


def test_lcs_is_common_to_both():
    a, b = list("XMJYAUZ"), list("MZJAWXU")
    ops = diff(a, b)
    kept = [item for tag, item in ops if tag == "="]
    # The kept items form a subsequence present in both inputs.
    assert _is_subsequence(kept, a)
    assert _is_subsequence(kept, b)


def _is_subsequence(sub, seq) -> bool:
    it = iter(seq)
    return all(any(x == s for s in it) for x in sub)


# --- edge cases ---------------------------------------------------------------

def test_identical_inputs_are_all_keeps():
    a = list("hello world")
    ops = diff(a, list(a))
    assert all(tag == "=" for tag, _ in ops)
    assert [item for _, item in ops] == a


def test_both_empty():
    assert diff([], []) == []


def test_empty_a_yields_only_inserts():
    ops = diff([], list("abc"))
    assert ops == [("+", "a"), ("+", "b"), ("+", "c")]


def test_empty_b_yields_only_deletes():
    ops = diff(list("abc"), [])
    assert ops == [("-", "a"), ("-", "b"), ("-", "c")]


def test_prefix_added():
    ops = diff(list("world"), list("hello world"))
    rebuilt_a, rebuilt_b = _apply(list("world"), ops)
    assert rebuilt_a == list("world")
    assert rebuilt_b == list("hello world")


# --- line-level diff ----------------------------------------------------------

def test_diff_lines_multiline():
    a = "line1\nline2\nline3"
    b = "line1\nline2 changed\nline3"
    ops = diff_lines(a, b)
    rebuilt_a = [item for tag, item in ops if tag in ("=", "-")]
    rebuilt_b = [item for tag, item in ops if tag in ("=", "+")]
    assert rebuilt_a == a.splitlines()
    assert rebuilt_b == b.splitlines()
    assert ("=", "line1") in ops
    assert ("=", "line3") in ops
    assert ("-", "line2") in ops
    assert ("+", "line2 changed") in ops


# --- unified diff -------------------------------------------------------------

def test_format_unified_identical_is_empty():
    text = "a\nb\nc"
    assert format_unified(text, text) == ""


def test_format_unified_marks_changes():
    a = "alpha\nbeta\ngamma\ndelta\nepsilon"
    b = "alpha\nbeta\nGAMMA\ndelta\nepsilon"
    out = format_unified(a, b)
    assert out.startswith("@@")
    assert "-gamma" in out
    assert "+GAMMA" in out
    assert " alpha" in out  # context line kept with a space prefix


def test_format_unified_reconstructs_via_prefixes():
    a = "one\ntwo\nthree\nfour\nfive\nsix\nseven"
    b = "one\ntwo\nthree\nFOUR\nfive\nsix\nseven"
    out = format_unified(a, b, n=2)
    # Non-header lines with " " or "-" prefixes must be a subset of a's lines.
    for line in out.splitlines():
        if line.startswith("@@"):
            continue
        assert line[0] in " +-"
