## Interface format and testing

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-95 | One client options type per `apis` package (`ClientOptions`; `Option` in Go). A network function with an option of its own gets its own type that includes the client options (C-NET-5) | One options type per function; or one type that holds every function's options | Six identical records in Java and C#, and 18 constructors in Go. One type with every option would let a caller pass one the function does not take |
