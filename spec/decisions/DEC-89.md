## Pending decisions (the docs apply the recommendation until decided)

| # | Recommendation the docs apply | Alternative | Why |
|---|---|---|---|
| DEC-89 | `bcbSgs.getSeries`: REST (DEC-67; the OData documentation answered 403). `code` is an `int` from 1 to 2^53 - 1 (an exception to C-NORM-1: a series number has no leading zeros and the path takes a number). Every series is split into 10-year windows, although BCB enforces the limit only on daily series. An empty range (404 with a JSON `erro` body) returns `[]`; an unknown series (404, plain text) raises `not_found` | Code as a string; split daily series only | The client cannot tell a series' periodicity before the call |
