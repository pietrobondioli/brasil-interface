## Modes, provenance, versioning, docs

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-14 | Async only where the platform is async (TS, Dart, C#); sync elsewhere, Go takes `context.Context` (C-NET-1) | Async everywhere; or sync everywhere | Each package follows its ecosystem. A Python user does not want `asyncio` for a CEP lookup |
