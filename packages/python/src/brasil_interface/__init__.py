# Copyright 2023-2026 Pietro Bondioli
"""Brazilian documents, municipalities, holidays, amounts in words, Pix codes and boletos.

Rules: spec/domains/<domain>/rules.pt-br.md (normative).
"""

from brasil_interface.errors import BrasilInterfaceError, ErrorKind

SPEC_VERSION = "0.1.0"  # C-VER-1: the spec version this package implements

__all__ = ["SPEC_VERSION", "BrasilInterfaceError", "ErrorKind"]
