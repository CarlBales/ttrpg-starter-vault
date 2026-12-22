# Starter vault

An [Obsidian](https://obsidian.md) vault for running a tabletop campaign, built around one session's cycle: plan it, run it, learn from it, plan the next.

| Folder | What it is |
|---|---|
| `blank-vault/` | Copy this to start a campaign |
| `example-vault/` | The same vault with one invented session played, and the next one prepped |

## Your first ten minutes

1. **Copy** `blank-vault` somewhere, and rename the copy to your campaign.
2. In Obsidian, choose **Open folder as vault** and pick it. Open `Start Here`.
3. **Fill in `Campaign`:** one sentence, and what would end the larger story.
4. **Add each character:** new note in `Characters`, then *Insert template* → *Character* from the command palette. Ask each player what their character wants.
5. **Prep the first session:** new note in `Sessions` called `001 Prep - Title`, then *Insert template* → *Prep*. Change `000` to `001`.
6. When the prep's done, make the two sheets the same way and double-click `Print Session`.

`How This Vault Works` has the rest. To see it all filled in, read the example's `Sessions` folder in this order: Prep, Run Sheet, Cast Sheet, Record, Status, then `002 Prep`.

## What you need

- Obsidian, with nothing extra installed
- To print: a Mac, Google Chrome and [uv](https://docs.astral.sh/uv/)
- To check for mistakes: uv, then `uv run _Tools/check.py` inside the vault

An AI coding assistant can do the upkeep. `CLAUDE.md` tells it how, and what to leave to you.

## Changing the vault itself

Change `blank-vault`, then run `uv run test.py --sync`. It copies the shared parts to the example and tests both.
