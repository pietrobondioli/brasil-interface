# Copyright 2023-2026 Pietro Bondioli
"""Calendar helpers and connection choice, below the public functions."""

import datetime as dt
import http.client
from urllib.parse import urlsplit

from brasil_interface_apis import http as http_module
from brasil_interface_apis._isodate import LAST, parse_day, ten_years_later


def test_parse_day_refuses_a_date_that_does_not_exist() -> None:
    """A February 30 is no day, so it is None (C-SIG-10)."""
    assert parse_day("2026-02-30") is None
    assert parse_day("2026-02-28") == dt.date(2026, 2, 28).toordinal()


def test_ten_years_later_moves_29_february_to_1_march() -> None:
    """The same day ten years on; 29 February gives 1 March."""
    leap = dt.date(2024, 2, 29).toordinal()
    assert ten_years_later(leap) == dt.date(2034, 3, 1).toordinal()


def test_ten_years_later_from_9989_reaches_the_last_year_without_passing_it() -> None:
    """9989 plus ten years is 9999, a real day; from 9990 the window passes the last day."""
    assert ten_years_later(dt.date(9989, 1, 1).toordinal()) == dt.date(9999, 1, 1).toordinal()
    assert ten_years_later(dt.date(9990, 1, 1).toordinal()) == LAST + 1


def test_ten_years_later_past_year_9999_is_past_the_last_day() -> None:
    """A window that would end after year 9999 ends at the last day."""
    assert ten_years_later(dt.date(9995, 1, 1).toordinal()) == LAST + 1


def test_connections_keep_the_port_and_the_timeout_of_the_url() -> None:
    """The port of the URL (or the scheme's default) and the timeout reach the connection."""
    context = http_module.tls_context()
    https = http_module.connection_for(urlsplit("https://example.test:8443/x"), 1.5, context)
    plain = http_module.connection_for(urlsplit("http://example.test:8080/x"), 1.5, context)
    default = http_module.connection_for(urlsplit("http://example.test/x"), 1.5, context)
    assert (https.port, https.timeout) == (8443, 1.5)
    assert (plain.port, plain.timeout) == (8080, 1.5)
    assert (default.port, default.timeout) == (80, 1.5)
    for connection in (https, plain, default):
        connection.close()


def test_https_urls_get_a_verifying_https_connection_without_connecting() -> None:
    """The HTTPS client is chosen by scheme; building it does not connect."""
    connection = http_module.connection_for(
        urlsplit("https://example.test/x"),
        1.0,
        http_module.tls_context(),
    )
    assert isinstance(connection, http.client.HTTPSConnection)
    connection.close()
