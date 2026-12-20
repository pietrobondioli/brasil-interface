# Copyright 2023-2026 Pietro Bondioli
"""The one error type of the package (C-ERR-3, C-ERR-4)."""

import enum


class ErrorKind(enum.StrEnum):
    """Closed set of error kinds (C-ERR-1). Each value is the spec name."""

    INVALID_INPUT = "invalid_input"
    INVALID_CHECK_DIGIT = "invalid_check_digit"
    INVALID_ARGUMENT = "invalid_argument"
    UNSUPPORTED = "unsupported"
    OUT_OF_RANGE = "out_of_range"


class BrasilInterfaceError(ValueError):
    """A bad input or argument. `function` is the spec id, e.g. `cpf.format`."""

    def __init__(self, kind: ErrorKind, function: str, message: str) -> None:
        """Build the error. `message` is English free text."""
        super().__init__(message)
        self.kind = kind
        self.function = function
