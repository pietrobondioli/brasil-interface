## Interface format and testing

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-99 | The limit of 2 retries counts the client's own retries, not a resend made inside the platform's HTTP library (C-NET-3) | Count every connection; or write our own HTTP client for Java | `java.net.http` sends a GET once more when the server closes the connection with no reply, and has no switch for it per client. Our own HTTP client would mean our own TLS checks. A GET has no side effect, so one more is harmless |
