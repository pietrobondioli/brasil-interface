# Contract decisions

Every choice the contract makes where a reasonable library could choose otherwise. Each entry gives the decision, the alternative it rejects and the reason. Where it lands: a rule id in `conventions/conventions.md` (C-…), a section of `interface/contract-format.md` (§…) or a behaviour doc.

A change to one is a spec change: update its file in `decisions/`, the convention or doc that applies it, and the affected cases in the same change.

## Where the decisions are

Each decision is one file, `decisions/DEC-<n>.md`, named by its id: the folder is the list. Each file keeps
the section it belongs to and its table row (the decision, the alternative it rejects and the reason).
Source gaps, which block an `official` label, are in `decisions/source-gaps/<area>.md`.

A new decision takes the next free number on main. If another pull request takes the same number first,
both add the same file and git reports a conflict on it: take the next free number and update its
references.
