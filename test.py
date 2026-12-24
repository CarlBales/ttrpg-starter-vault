#!/usr/bin/env -S uv run --script
# /// script
# dependencies = ["pyyaml"]
# ///
"""
Test both vaults.

  uv run test.py           # test
  uv run test.py --sync    # first copy the shared parts of blank-vault into example-vault

It breaks temporary copies on purpose to prove the checks catch it. It never edits your notes.
"""

import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BLANK, EXAMPLE = ROOT / "blank-vault", ROOT / "example-vault"
SHARED = ["_Tools", "_Templates", ".obsidian/app.json", ".obsidian/core-plugins.json", ".obsidian/templates.json",
          ".obsidian/types.json", ".gitignore", "CLAUDE.md", "How This Vault Works.md", "Start Here.md", "Print Session.command",
          "Characters/Characters.base", "Threads/Threads.base", "Sessions/Sessions.base"]
RUN, PREP = "Sessions/001 Run Sheet - The Toll.md", "Sessions/002 Prep - Supper with the Reeve.md"
CAST = "Sessions/001 Cast Sheet - The Toll.md"
SHEET = '---\ntype: run_sheet\nsession: "002"\nprep: "[[002 Prep - Supper with the Reeve]]"\nstatus: next\n---\n'
READY = SHEET + """**Get them to:** the road
**If it stalls:** a carriage comes
**Start:** dusk

## Characters

- **[[Pim Harrable|Pim]]:** cooks
- **[[Sister Oda|Oda]]:** prays
- **[[Garrick Stoat|Garrick]]:** opens it
"""
SHEET_002 = "Sessions/002 Run Sheet - Supper with the Reeve.md"
THREAD = "---\ntype: thread\nstate: threat\nabout: One more\n---\n"


def shared_files():
    for item in SHARED:
        path = BLANK / item
        for file in sorted(path.rglob("*")) if path.is_dir() else [path]:
            if file.is_file() and not {"Print", "__pycache__"} & set(file.parts) and file.name != ".DS_Store":
                yield file.relative_to(BLANK)


def run(vault, *command):
    done = subprocess.run(command, cwd=vault, capture_output=True, text=True, timeout=120)
    return done.returncode, done.stdout + done.stderr


def check(vault):
    return run(vault, "uv", "run", "--quiet", "_Tools/check.py")


def append(path, text):
    return lambda v: (v / path).write_text((v / path).read_text(encoding="utf-8") + text, encoding="utf-8")


def swap(path, old, new):
    def edit(v):
        text = (v / path).read_text(encoding="utf-8")
        assert old in text, f"test is out of date: {old!r} isn't in {path}"
        (v / path).write_text(text.replace(old, new, 1), encoding="utf-8")
    return edit


def write(path, text):
    return lambda v: (v / path).write_text(text, encoding="utf-8")


# What we break, how, and what the checker should say about it.
BREAKS = [
    ("run sheet over its limit", append(RUN, "\n" + "word " * 300), "too long"),
    ("prep over its limit", append(PREP, "\n" + "word " * 700), "too long"),
    ("fourth live threat", lambda v: [write(f"Threads/Extra {i}.md", THREAD)(v) for i in (1, 2)], "4 live threats, limit 3"),
    ("second current status", write("Sessions/002 Status.md", '---\ntype: status\nsession: "002"\nstatus: current\n---\n'), "2 current statuses"),
    ("broken link", append(PREP, "\n[[Nobody At All]]\n"), "link to a missing note"),
    ("broken heading", append(PREP, "\n[[Underbell#Nope]]\n"), "link to a missing heading"),
    ("link to an alias, which Obsidian won't open", append(PREP, "\n[[Maud]]\n"), "use [[Maud Ferrin|Maud]]"),
    ("link to the wrong folder", append(PREP, "\n[[Places/Maud Ferrin]]\n"), "link to a missing note"),
    ("two sessions marked next", swap(RUN, "status: played", "status: next"), "more than one session is marked `next`"),
    ("two notes with one name", write("Places/Maud.md", "Hello\n"), "is also used by"),
    ("session number without quotes", swap(PREP, 'session: "002"', "session: 002"), "three digits in quotes"),
    ("value that isn't allowed", swap(PREP, "status: next", "status: soon"), "use one of: next, played"),
    ("empty property", swap("Places/Underbell.md", "about: River town at the foot of a bridge that charges in memories", "about:"), "`about` is missing or empty"),
    ("unknown note type", write("Places/Odd.md", "---\ntype: banana\n---\n"), "unknown type"),
]


def try_break(case):
    name, edit, expected = case
    with tempfile.TemporaryDirectory() as folder:
        vault = Path(folder) / "vault"
        shutil.copytree(EXAMPLE, vault)
        edit(vault)
        code, output = check(vault)
    return f"catches: {name}", code == 1 and expected in output, output


# What the next session still needs. These are reminders, so the checker still exits 0.
REMINDERS = [
    ("a run sheet that's ready", READY, None),
    ("a character left off the run sheet", READY.replace("- **[[Garrick Stoat|Garrick]]:** opens it\n", ""), "no line for Garrick Stoat"),
    ("an opening line left blank", READY.replace(" a carriage comes", ""), 'nothing after "If it stalls"'),
    ("an opening line that's still the template's", READY.replace("dusk", "*(where they are)*"), 'nothing after "Start"'),
]


def try_reminder(case):
    name, sheet, expected = case
    with tempfile.TemporaryDirectory() as folder:
        vault = Path(folder) / "vault"
        shutil.copytree(EXAMPLE, vault)
        write(SHEET_002, sheet)(vault)
        code, output = check(vault)
    if expected is None:
        return f"stays quiet about: {name}", code == 0 and "still needs" not in output, output
    return f"reminds about: {name}", code == 0 and expected in output and "isn't ready yet" in output, output


def try_print_two_next():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        vault = Path(folder) / "vault"
        shutil.copytree(EXAMPLE, vault, ignore=shutil.ignore_patterns("Print"))
        swap(RUN, "status: played", "status: next")(vault)
        swap(CAST, "status: played", "status: next")(vault)
        write(SHEET_002, READY)(vault)
        code, output = run(vault, "./Print Session.command", "--no-open")
        made = list((vault / "_Tools").rglob("*.pdf"))
    return "print stops when two sessions are marked next", code != 0 and not made and "001 Run Sheet" in output, output


def try_print(long):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        vault = Path(folder) / "vault"
        shutil.copytree(EXAMPLE, vault)
        if long:
            append(RUN, "\n- another line that pushes the sheet over the edge of the page" * 120)(vault)
        code, output = run(vault, "./Print Session.command", "001", "--no-open")
        made = (vault / "_Tools/Print/Session 001.pdf").exists()
    if long:
        return "print stops when a sheet is too long", code != 0 and "Too long" in output, output
    return "sheets print, one page a side", code == 0 and made and output.count("one page at") == 2, output


def main():
    if "--sync" in sys.argv:
        for folder in ("_Tools", "_Templates"):
            shutil.rmtree(EXAMPLE / folder, ignore_errors=True)
        for file in shared_files():
            (EXAMPLE / file).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(BLANK / file, EXAMPLE / file)

    different = [str(f) for f in shared_files() if not (EXAMPLE / f).exists() or (EXAMPLE / f).read_bytes() != (BLANK / f).read_bytes()]
    results = [("the example matches the blank vault", not different, "Run with --sync. Different: " + ", ".join(different))]
    for vault in (BLANK, EXAMPLE):
        code, output = check(vault)
        results.append((f"{vault.name} has no problems", code == 0, output))
    with ThreadPoolExecutor(max_workers=4) as pool:
        results += pool.map(try_break, BREAKS)
        results += pool.map(try_reminder, REMINDERS)
    results += [try_print_two_next(), try_print(False), try_print(True)]

    for name, passed, detail in results:
        print(("ok    " if passed else "FAIL  ") + name + ("" if passed else "\n" + detail))
    failed = sum(not passed for _, passed, _ in results)
    print(f"\n{len(results) - failed} of {len(results)} passed.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
