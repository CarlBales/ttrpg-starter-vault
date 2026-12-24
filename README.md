# TTRPG starter vault (work in progress)

**An [Obsidian](https://obsidian.md) vault for game masters running a tabletop roleplaying game,** such as Dungeons & Dragons, Pathfinder or Blades in the Dark.

> [!WARNING]
> **This is a work in progress.** It hasn't been used at a real table yet. Notes, properties and tools will change without warning, and there's no upgrade path between versions. Try it on a copy, and don't move a campaign you care about into it yet.

It's built around one session's cycle: plan it, run it, learn from it, plan the next. You get a prep template, a printable two-sided sheet to run the game from, and a way to carry what your players want into the next session.

**Does it fit your game?** It has no rules text, and almost all of it works with any system. The exception is the fight card on the cast sheet, which has columns for AC, HP and hits. That suits D&D and Pathfinder. For a game like Blades in the Dark, change the columns or delete the card. The example is a D&D game.

| Folder | What it is |
|---|---|
| `blank-vault/` | Copy this to start a campaign |
| `example-vault/` | The same vault with one invented session played, and the next one prepped |

## What you need

- **To write and plan:** [Obsidian](https://obsidian.md), with nothing extra installed.
- **To print the sheets with a double-click:** a Mac, Google Chrome and [uv](https://docs.astral.sh/uv/).
- **To print without those:** open each sheet in Obsidian on any computer, and run *Export to PDF* from the command palette. That way leaves out what each character wants, and a long sheet may run past one page.
- **To check for mistakes:** uv, then `uv run _Tools/check.py` inside the vault.

An AI coding assistant can do the upkeep. `CLAUDE.md` tells it how, and what to leave to you.

## Your first ten minutes

1. **Copy** `blank-vault` somewhere, and rename the copy to your campaign.
2. In Obsidian, choose **Open folder as vault** and pick it. Open `Start Here`.
3. **Fill in `Campaign`:** one sentence, and what would end the larger story. The rest can wait.
4. **Add each character:** new note in `Characters`, then *Insert template* → *Character* from the command palette. Ask each player what their character wants. Leave `wants_served` blank until a session gives them some of it.
5. **Make a thread or two:** new note in `Threads`, then *Insert template* → *Thread*. If something will get worse when nobody deals with it, set `state` to `threat`.
6. **Prep the first session:** new note in `Sessions` called `001 Prep - Title`, then *Insert template* → *Prep*. Change `000` to `001`.
7. **Make the two sheets** when the prep's done: `001 Run Sheet - Title` and `001 Cast Sheet - Title`, each from its template. Change `000` in both places. Then double-click `Print Session`.

`How This Vault Works` has the rest. To see it all filled in, read the example's `Sessions` folder in this order: Prep, Run Sheet, Cast Sheet, Record, Status, then `002 Prep`. [The printed sheets](sample-sheets.pdf) show what you'd take to the table.

The example's next session has a prep but no sheets yet, so double-clicking `Print Session` there prints nothing. To print the one that's been played, run `"./Print Session.command" 001` inside `example-vault`.

## Known problems

- **The one-click printing works only on a Mac.** Nobody has tried it on a Mac that's never had uv, or tried any of this on Windows.
- **The checker doesn't look at Markdown-style links,** `[like this](Note.md)`. Use `[[Note Name]]`, which is what Obsidian writes.
- **The word limits are first guesses,** and will move once the sheets have been used in play.

## How it was made

An AI coding assistant, Claude, wrote much of this vault, its tools and its invented example, under my direction.

*Not affiliated with or endorsed by the publishers of any game named here.*

## License

[MIT](LICENSE). Use it, change it and share it, as long as you keep the license notice.

## Changing the vault itself

Change `blank-vault`, then run `uv run test.py --sync`. It copies the shared parts to the example, tests both, and rebuilds `sample-sheets.pdf` if the example's sheets have changed.
