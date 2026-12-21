# Copyright 2023-2026 Pietro Bondioli
"""Pix code: the argument of build that is not its fields (pixCode.R34)."""

from typing import cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, pix_code


def test_build_refuses_an_argument_that_is_not_its_fields() -> None:
    """A text where the fields belong is invalid_argument, never a crash."""
    with pytest.raises(BrasilInterfaceError) as caught:
        pix_code.build(cast("pix_code.PixCodeInput", "not fields"))
    assert caught.value.kind is ErrorKind.INVALID_ARGUMENT
