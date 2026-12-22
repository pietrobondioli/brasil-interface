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

    def __init__(
        self,
        kind: ErrorKind,
        function: str,
        message: str,
        *,
        rule: str,
        field: str | None = None,
    ) -> None:
        """Build the error. `message` is English text; `rule` is the rule that failed (C-ERR-3)."""
        super().__init__(message)
        self.message = message
        self.kind = kind
        self.function = function
        self.rule = rule
        self.field = field


def bad_argument(fn: str, field: str, rule: str, message: str) -> BrasilInterfaceError:
    """Return the invalid_argument error for an argument, option or record field that is wrong."""
    return BrasilInterfaceError(
        ErrorKind.INVALID_ARGUMENT,
        fn,
        f"{fn}: {message}",
        rule=rule,
        field=field,
    )
