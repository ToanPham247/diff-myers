"""Runnable demo: diff two versions of a short text and print a unified diff."""

from diff_myers import diff, format_unified

OLD = """\
Roses are red,
violets are blue,
sugar is sweet,
and so are you."""

NEW = """\
Roses are red,
violets are blue,
honey is sweet,
and so are you,
the end."""


def main() -> None:
    print("=== unified diff ===")
    print(format_unified(OLD, NEW), end="")

    print("\n=== raw ops (char-level, 'kitten' -> 'sitting') ===")
    for tag, item in diff(list("kitten"), list("sitting")):
        print(f"  {tag} {item!r}")


if __name__ == "__main__":
    main()
