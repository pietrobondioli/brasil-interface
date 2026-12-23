# Copyright 2023-2026 Pietro Bondioli
"""The one error type of the package, and its closed set of kinds (C-ERR-2, C-ERR-4)."""

import enum


class ApiErrorKind(enum.StrEnum):
    """Closed set of error kinds. Each value is the spec name."""

    NETWORK = "network"
    TIMEOUT = "timeout"
    NOT_FOUND = "not_found"
    RATE_LIMITED = "rate_limited"
    AUTH = "auth"
    UPSTREAM = "upstream"
    INVALID_ARGUMENT = "invalid_argument"
    INVALID_INPUT = "invalid_input"


class BrasilInterfaceApiError(ValueError):
    """A failed call. `function` is the spec id, e.g. `ibge.listStates`."""

    def __init__(
        self,
        kind: ApiErrorKind,
        function: str,
        message: str,
        *,
        rule: str,
        retry_after: int | None = None,
        field: str | None = None,
    ) -> None:
        """Build the error. `retry_after` is in seconds, set on `rate_limited` only."""
        super().__init__(message)
        self.message = message
        self.kind = kind
        self.function = function
        self.rule = rule
        self.field = field
        self.retry_after = retry_after


def bad_argument(fn: str, field: str, rule: str, message: str) -> BrasilInterfaceApiError:
    """Return the invalid_argument error for a bad argument or option, found before any request."""
    return BrasilInterfaceApiError(
        ApiErrorKind.INVALID_ARGUMENT,
        fn,
        f"{fn}: {message}",
        rule=rule,
        field=field,
    )


def bad_input(fn: str, field: str, rule: str, message: str) -> BrasilInterfaceApiError:
    """Return the invalid_input error for a value the service would refuse, found up front."""
    return BrasilInterfaceApiError(
        ApiErrorKind.INVALID_INPUT,
        fn,
        f"{fn}: {message}",
        rule=rule,
        field=field,
    )
