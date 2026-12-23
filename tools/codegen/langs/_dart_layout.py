"""Layout helpers of the Dart backend: the page width, the line fitter and the Dart literal.

Shared by dart.py and _dart_tables.py. A helper, not a backend: the name starts with `_`, so main skips it.
"""

WIDTH = 80  # dart format's default page width


def fit(head: str, items: list[str], tail: str, width: int = WIDTH) -> list[str]:
    """Return `head items tail` on one line, or one item per line with trailing commas when it is too wide."""
    one = f"{head}{', '.join(items)}{tail}"
    if len(one) <= width:
        return [one]
    indent = " " * (len(head) - len(head.lstrip()))
    return [head, *(f"{indent}  {x}," for x in items), f"{indent}{tail}"]


def literal(v: str | list[str] | None) -> str:
    """Return a table value as a Dart const: a string, a list of strings, or null."""
    if isinstance(v, list):
        return "[" + ", ".join(literal(x) for x in v) + "]"
    if v is None:
        return "null"
    text = str(v)
    quote = '"' if "'" in text else "'"
    return f"{'r' if '$' in text else ''}{quote}{text}{quote}"  # a raw string keeps a bare $ literal
