# Copyright 2023-2026 Pietro Bondioli
"""The host and port of a base URL: a name or a bracketed IPv6 address, then a port (C-NET-2, DEC-350)."""

import ipaddress
import re
from typing import Final

PORT_TEXT: Final = re.compile(r":(?P<port>[^:\]]*)\Z")  # what follows the last `:` of an authority
PORT: Final = re.compile(r"[1-9][0-9]{0,4}")  # 1 to 5 digits, no leading zero (DEC-350)
MAX_PORT: Final = 65_535
# `.` or `..`, with or without percent-encoding
DOT_SEGMENT: Final = re.compile(r"(?:\.|%2[eE]){1,2}")


def bracketed_host_ok(authority: str) -> bool:
    """Return whether the brackets of an authority hold an IPv6 address, then only a port (DEC-350).

    The check is ours: urllib's bracket checks differ between patch releases.
    """
    if not authority.startswith("["):
        return "[" not in authority and "]" not in authority
    literal, bracket, after = authority[1:].partition("]")
    if not bracket or (after and not after.startswith(":")):
        return False
    try:
        ipaddress.IPv6Address(literal)
    except ValueError:
        return False
    return True


def names_one_host(url: str) -> bool:
    """Return False for user info, a `%` host, a bad port or a dot segment (DEC-348, DEC-350).

    Each is refused before any request, and the error never shows the user info.
    """
    authority, *path = url.split("//", 1)[1].split("/")
    if "@" in authority or "%" in authority:
        return False
    port = PORT_TEXT.search(authority)
    if port is not None and (PORT.fullmatch(port["port"]) is None or int(port["port"]) > MAX_PORT):
        return False
    return not any(DOT_SEGMENT.fullmatch(segment) for segment in path)
