## Pending decisions (the docs apply the recommendation until decided)

| # | Recommendation the docs apply | Alternative | Why |
|---|---|---|---|
| DEC-86 | `municipality`: the name fold (`municipality.R3`) does not fold the curly apostrophe (U+2019) or hyphen against space. Two municipalities with the same folded name in one UF fail the `core` build (DTB 2025 has none). `dataVersion` is the DTB data base, 2025-12-31 | Fold them; or date the table by its 2026-03-30 publication | No official name uses those variants; a silent wrong match is worse than none. The data base is what the rows describe |
