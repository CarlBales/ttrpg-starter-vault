# CLAUDE.md

This is an Obsidian vault for running one tabletop campaign. **Read `How This Vault Works.md` first.** It holds the whole method, and this page doesn't repeat it.

## Where to look

1. The status with `status: current` in `Sessions/`: where play stands.
2. `Campaign.md`: the premise and what's true.
3. The latest prep and record.

`_Tools/schema.yaml` is the source of truth for note types and their properties. Start new notes from `_Templates/`.

## Jobs the GM will ask for

| Ask | Do |
|---|---|
| "Prep the next session" | *Before: prep*. Draft it for the GM to change, and list what you need decided |
| "Make the sheets" | *Before: the two sheets*, then `"./Print Session.command" --no-open`. It fails if a side runs past one page |
| "Here are my notes" | *After*, in order. Ask before treating unticked secrets as unused |

## Rules

- Never settle a TK, and never guess a player's answer. Leave it and ask the GM.
- Never contact a player. Offer the GM a question to ask, with no spoilers in it.
- Don't edit the GM's ticks or ✎ notes.
- Mark your own ideas *(option)*. If something isn't in a record, `Campaign.md` or a note, say so.
- After a batch of edits, run `uv run _Tools/check.py`.
