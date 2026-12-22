# Copyright 2023-2026 Pietro Bondioli
"""Clients for public Brazilian APIs: Banco Central series (bcb_sgs) and IBGE (ibge)."""

from brasil_interface_apis.errors import ApiErrorKind, BrasilInterfaceApiError

SPEC_VERSION = "0.1.0"  # C-VER-1: the spec version this package implements

__all__ = ["SPEC_VERSION", "ApiErrorKind", "BrasilInterfaceApiError"]
