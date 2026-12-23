# Copyright 2023-2026 Pietro Bondioli
"""Service list subitem, `N.NN`: 200 subitems with a wording (serviceItem.R1 to serviceItem.R3)."""

import re
from dataclasses import dataclass
from typing import Final

from brasil_interface._data_service_item_subitems import SERVICE_ITEM_SUBITEMS
from brasil_interface._normalise import Shape, canonical

__all__ = ["ServiceItemInfo", "get", "is_valid"]


@dataclass(frozen=True, slots=True)
class ServiceItemInfo:
    """The record of a subitem (serviceItem.R3): the code and the wording in force."""

    code: str
    description: str


# C-NORM-3: the space is removed; the dot is part of the code. Item 1 to 40, no leading zero (R1).
_SHAPE: Final = Shape(
    separators=" ",
    pattern=re.compile(r"(?:[1-9]|[1-3][0-9]|40)\.[0-9]{2}"),
    rule="serviceItem.R1",
)
_BY_CODE: Final = {row.code: row for row in SERVICE_ITEM_SUBITEMS}


def is_valid(value: str) -> bool:
    """Return whether `value` is one of the 200 subitems with a wording (R2)."""
    return get(value) is not None


def get(value: str) -> ServiceItemInfo | None:
    """Return the record of a subitem, or None if it is not one of the 200 (R3, C-NULL-1)."""
    s = canonical(value, _SHAPE)
    row = None if s is None else _BY_CODE.get(s)
    if row is None:
        return None
    return ServiceItemInfo(row.code, row.description)
