## Interface format and testing

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-97 | `baseUrl` must be an absolute `http` or `https` URL, else `invalid_argument`. In C# it is a `System.Uri`; `PixCodeInfo.url` stays a string in every language (C-NET-2) | `string` for both in C#; or `Uri` for both; or let the HTTP library reject a bad `baseUrl` | `Uri` is the .NET form for an address that is requested. The Pix `url` is payload text without a scheme, so a `Uri` would be wrong. HTTP libraries each fail in their own way, some only as a `network` error |
