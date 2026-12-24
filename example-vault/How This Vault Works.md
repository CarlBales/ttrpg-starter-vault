# How This Vault Works

Three jobs, in order: go in with a plan where something happens, have something easy to use at the table, and let what happened shape the next plan. If a note does none of these, don't write it.

## The Cycle

Everything for one session sits together in `Sessions/`, with the same number.

| When | Note | What it's for | Limit |
|---|---|---|---|
| Before | `001 Prep - Title` | The plan | 1,000 words |
| Before | `001 Run Sheet - Title` | The front of the page you run from | One page |
| Before | `001 Cast Sheet - Title` | The back: people, the likely fight, spare names, room for notes | One page |
| After | `001 Record - Title` | What happened. This is what's true | Short |
| After | `001 Status` | Where things stand now | 500 words |

To make a note, create it with the name shown, then run *Insert template* from the command palette. Change every `000` to the session's number: a prep has one, a sheet has two.

### Before: prep

**Before the very first one,** make a thread or two: new note in `Threads`, then the *Thread* template. If something will get worse when nobody deals with it, set `state` to `threat`. Those are the threats the prep asks for.

1. **Read** the latest status, the last record's stars, and what the characters want and wish for, on [[Start Here]].
2. **Start from a want or a wish.** At least one scene serves one, ideally for whoever has waited longest.
3. **Say where the night is going.** *Get them to* names something they can leave with and how it moves the larger story. *If it stalls* brings it to them. It isn't a script for how they get there.
4. **Open with something already happening.**
5. **Write about ten secrets.** A secret can move, but someone is always ready to say it. Carry over the ones that didn't come out and still matter.
6. **Give anything they must learn three ways to come out.**
7. **Every ending says where the next session opens.**

### Before: the two sheets

Make them last. They only repeat the prep; new ideas go in the prep first.

- **Characters:** a choice, a temptation or a question for tonight, never a reminder of who they are. Start each line with a link to their note, and their want prints by itself. If it's blank, the sheet prints a line to ask on.
- **Hooks say why** anyone would bother.
- **A likely fight** gets a card on the back: how it starts, what they want, numbers, when they run.
- **Extras stay nameless** until the party asks. Then give them a spare name.
- **Empty ✎ lines** are the GM's. Type on them before play, or write on paper.

Then double-click `Print Session`. It needs a Mac, Google Chrome and uv. Without them, open each sheet in Obsidian on a computer and run *Export to PDF* from the command palette; that way leaves out the wants. To change anything, edit the note and print again. Never edit the PDF.

### During

1. **Opening, a few minutes:** each player says one true thing about their character. The GM says one about the world.
2. **Play.** Tick secrets as they come out. Scribble on the ✎ lines.
3. **Closing, a few minutes:** each player gives a star (a highlight) and a wish (something they'd like more of).

### After

1. **Write the record** from the sheets and the GM's notes, including what prep was used, ignored or missing.
2. **Update what changed:** people, places, threads. Move each live threat on a step if nobody stopped it.
3. **Update the characters:** add the true thing. If they got some of what they want, set `wants_served` to this session's number, like `001`. Change `wants` only when the player says so. Put their wish in `wish`: clear it once a session serves it, and until then keep it, even if they add another.
4. **Write a new status** and set the old one to `archived`. `about` is where the party is, in one line. It shows on [[Start Here]].
5. **Set the prep and sheets to `played`.**

## What Goes Where

| It's… | It goes in |
|---|---|
| A player's character | `Characters/` |
| Someone the party hasn't met | One line in [[People]] |
| Someone they've met, or the GM's own idea | Their own note in `People/`. Take them off the list |
| Somewhere they'll go back to | `Places/` |
| A hook, a mystery or a danger | `Threads/` |
| True of the whole world | [[Campaign]] |

- **Thread states:** `threat` moves if ignored, three at most. `open` means the party knows. `waiting` means not yet. `resolved` means done.
- **Names say what a thing is:** "Harbour Bar (The Snug)".
- **No two notes share a name.** Link with `[[Note Name]]`.

## Three Rules

1. **Prep isn't true until it happens at the table.** Records are what's true. Mark a suggestion *(option)*.
2. **TK means undecided.** Write it wherever something is still open. Nobody fills one in but the GM.
3. **What a player's character feels, wants or did in the past is the player's to say.** Leave it blank and ask.

## Checking

`uv run _Tools/check.py` looks for missing or misspelled properties, broken links, session numbers that don't match, pages over their limit, a fourth threat, and two sessions marked `next`. It also lists what the next session still needs, such as a character with no line on the run sheet. Add `--tk` to list everything undecided.
