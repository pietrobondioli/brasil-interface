"""Tests for the Dart table cell splitter: a cell with no space to cut at cannot be split for the lint width."""

import pytest

from tools.codegen.langs import dart


def test_a_long_cell_with_no_space_is_refused_rather_than_split_mid_word() -> None:
    with pytest.raises(ValueError, match="no space to split at"):
        dart.cell_lines("x" * 200, {})
