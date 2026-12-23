## Domain rules

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-40 | `legalProcess.isValid` checks the mod-97 check digits only, not J, TR or OOOO | Also check segment and court codes | The sources state only the mod-97 test; the court table in `dr-a19` has an SE/SP swap. The literal test also accepts DD `00`, `01`, `99`, which generation never produces |
