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

## Known problems

- **Printing works only on a Mac** with Google Chrome and uv. Without Chrome it stops with a Python error.
- **The checker misses some mistakes,** such as misspelled optional properties. It also rejects a few good notes: a person's `where` has to be a link, for example.
- **The example contradicts itself in places,** such as whether the Reeve knows his ledger is gone.
- **The steps above don't mention threads.** To track a danger, make a note in `Threads`, insert the *Thread* template and set `state` to `threat`.
- **The word limits are first guesses,** and will move once the sheets have been used in play.

## How it was made

An AI coding assistant, Claude, wrote much of this vault, its tools and its invented example, under my direction.

*Not affiliated with or endorsed by the publishers of any game named here.*

## License

[MIT](LICENSE). Use it, change it and share it, as long as you keep the license notice.

## Changing the vault itself

Change `blank-vault`, then run `uv run test.py --sync`. It copies the shared parts to the example and tests both.
