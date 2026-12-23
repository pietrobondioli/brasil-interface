## Interface format and testing

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-36 | Modes live inside the map (`{ "strict": "1", "permissive": ["0","1"] }`); generators use the strict entry | Separate descriptors per mode | One descriptor per rule. `strict ⊆ permissive` is checked by the descriptor lint |
