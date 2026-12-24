#!/usr/bin/env -S uv run --script
# /// script
# dependencies = ["pyyaml", "pypdf"]
# ///
"""
Test both vaults.

  uv run test.py           # test
  uv run test.py --sync    # first copy the shared parts of blank-vault into example-vault, and keep sample-sheets.pdf current

It breaks temporary copies on purpose to prove the checks catch it. It never edits your notes.
"""

import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent
BLANK, EXAMPLE = ROOT / "blank-vault", ROOT / "example-vault"
SHARED = ["_Tools", "_Templates", ".obsidian/app.json", ".obsidian/core-plugins.json", ".obsidian/templates.json",
          ".obsidian/types.json", ".gitignore", "CLAUDE.md", "How This Vault Works.md", "Start Here.md", "Print Session.command",
          "Characters/Characters.base", "Threads/Threads.base", "Sessions/Sessions.base"]
RUN, PREP = "Sessions/001 Run Sheet - The Toll.md", "Sessions/002 Prep - Supper with the Reeve.md"
CAST = "Sessions/001 Cast Sheet - The Toll.md"
STATUS, RECORD = "Sessions/001 Status.md", "Sessions/001 Record - The Toll.md"
PIM, ODA, HOBB = "Characters/Pim Harrable.md", "Characters/Sister Oda.md", "People/Hobb the Ferryman.md"
SAMPLE = ROOT / "sample-sheets.pdf"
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


def safely(job):
    """Turn a crash into a failed test, so one stale test doesn't hide the rest."""
    def attempt(*case):
        try:
            return job(*case)
        except Exception as error:
            return f"{job.__name__} {case[0][0] if case else ''}".strip(), False, f"{type(error).__name__}: {error}"
    return attempt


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
    ("run sheet over its limit", append(RUN, "\n" + "word " * 400), "too long"),
    ("status over its limit", append(STATUS, "\n" + "word " * 450), "limit 500"),
    ("prep over its limit", append(PREP, "\n" + "word " * 700), "too long"),
    ("fourth live threat", lambda v: [write(f"Threads/Extra {i}.md", THREAD)(v) for i in (1, 2)], "4 live threats, limit 3"),
    ("fourth threat typed into a prep", swap(PREP, "## Ways to End", "- **A:** b\n- **C:** d\n\n## Ways to End"), "lists 4 threats, limit 3"),
    ("fourth threat typed into a status", swap(STATUS, "\n## Loose Ends", "| A | b | c |\n| D | e | f |\n\n## Loose Ends"), "lists 4 threats, limit 3"),
    ("second current status", write("Sessions/002 Status.md", '---\ntype: status\nsession: "002"\nstatus: current\n---\n'), "2 current statuses"),
    ("broken link", append(PREP, "\n[[Nobody At All]]\n"), "link to a missing note"),
    ("broken heading", append(PREP, "\n[[Underbell#Nope]]\n"), "link to a missing heading"),
    ("link to an alias, which Obsidian won't open", append(PREP, "\n[[Maud]]\n"), "use [[Maud Ferrin|Maud]]"),
    ("link to the wrong folder", append(PREP, "\n[[Places/Maud Ferrin]]\n"), "link to a missing note"),
    ("link to a missing block", append(PREP, "\n[[Underbell#^nope]]\n"), "link to a missing block"),
    ("link to a missing view", swap("Threads/Threads.base", "name: Threats", "name: Dangers"), "link to a missing view: [[Threads.base#Threats]]"),
    ("two sessions marked next", swap(RUN, "status: played", "status: next"), "more than one session is marked `next`"),
    ("two notes with one name", write("Places/Maud.md", "Hello\n"), "is also used by"),
    ("session number without quotes", swap(PREP, 'session: "002"', "session: 002"), "three digits in quotes"),
    ("value that isn't allowed", swap(PREP, "status: next", "status: soon"), "use one of: next, played"),
    ("empty property", swap("Places/Underbell.md", "about: River town at the foot of a bridge that charges in memories", "about:"), "`about` is missing or empty"),
    ("misspelled property", swap(PIM, "wants:", "wnats:"), "`wnats` looks like a misspelling of `wants`"),
    ("wants_served that isn't a session", swap(ODA, 'wants_served: "001"', "wants_served: yes"), "three digits in quotes"),
    ("date that isn't one", swap(RECORD, "date: 2026-01-08", "date: yesterday"), "use a date"),
    ("date that doesn't exist", swap(RECORD, "date: 2026-01-08", "date: 2026-02-31"), "properties don't parse"),
    ("aliases that aren't a list", swap(PIM, "aliases: [Pim]", "aliases: Pim"), "should be a list"),
    ("link without quotes in a property", swap(HOBB, '"[[The Ferry Steps]]"', "[[The Ferry Steps]]"), "has a link without quotes"),
    ("note with no properties", write("People/Bob.md", "# Bob\n"), "no properties"),
    ("blank line above the properties", lambda v: write(PIM, "\n" + (v / PIM).read_text(encoding="utf-8"))(v), "blank line above"),
    ("file name with another session's number", swap(PREP, 'session: "002"', 'session: "003"'), "but the file name says 002"),
    ("heading with another session's number", swap(PREP, "# 002 Prep", "# 000 Prep"), "but the heading says 000"),
    ("sheet that points at another session's prep", swap(RUN, "[[001 Prep - The Toll]]", "[[002 Prep - Supper with the Reeve]]"), "but the prep it points to says 002"),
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


PERSON = "---\ntype: person\nstatus: alive\nabout: x\n%s---\n"
SPLIT = unicodedata.normalize("NFD", "Zoë Müller")  # accents stored as separate characters

# Good notes the checker should leave alone.
GOOD = [
    ("a place in plain words", write("People/Bob.md", PERSON % "where: with the party\n")),
    ("a place in words and a link", write("People/Bob.md", PERSON % 'where: "near [[Underbell]]"\n')),
    ("a run sheet of 650 words", append(RUN, "\n" + "word " * 300)),
    ("accents stored either way", lambda v: [write(f"People/{SPLIT}.md", PERSON % "")(v), append(PREP, "\n[[Zoë Müller]]\n")(v)]),
    ("a link in a comment", append(PREP, "\n%% maybe [[Someone New]] %%\n")),
    ("a property the GM added", swap(PIM, "player: Ana\n", "player: Ana\npronouns: they\nplayed: often\n")),
    ("a link to a real block", lambda v: [append("Places/Underbell.md", "\nA line. ^found\n")(v), append(PREP, "\n[[Underbell#^found]]\n")(v)]),
]


def try_good(case):
    name, edit = case
    with tempfile.TemporaryDirectory() as folder:
        vault = Path(folder) / "vault"
        shutil.copytree(EXAMPLE, vault)
        edit(vault)
        code, output = check(vault)
    return f"accepts: {name}", code == 0, output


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


def properties(path):
    return yaml.safe_load(path.read_text(encoding="utf-8").split("---\n")[1])


def templates_match_schema():
    """Each template offers exactly the properties its type can have, so none gets lost when you trim."""
    types, wrong = yaml.safe_load((BLANK / "_Tools/schema.yaml").read_text(encoding="utf-8"))["types"], []
    for path in [*(BLANK / "_Templates").glob("*.md"), BLANK / "Campaign.md"]:
        has = set(properties(path))
        spec = types.pop(properties(path)["type"])
        wants = {"type", *(spec.get("required") or {}), *(spec.get("optional") or {})}
        if has != wants:
            wrong.append(f"{path.name}: {', '.join(sorted(has ^ wants))}")
    wrong += [f"no template for {kind}" for kind in types]
    return "templates offer every property in schema.yaml", not wrong, "\n".join(wrong)


def try_first_session():
    """Do what the README says in a blank vault: fill in each template, and nothing else."""
    fill = {"player": "Jo", "about": "A line", "wants": "A thing", "session": '"001"', "state": "threat"}
    made = {"Characters/Ash.md": "Character", "People/Bea.md": "Person", "Places/Cove.md": "Place", "Threads/Dam.md": "Thread",
            "Sessions/001 Prep - X.md": "Prep", "Sessions/001 Run Sheet - X.md": "Run Sheet", "Sessions/001 Cast Sheet - X.md": "Cast Sheet",
            "Sessions/001 Record - X.md": "Record", "Sessions/001 Status.md": "Status"}
    with tempfile.TemporaryDirectory() as folder:
        vault = Path(folder) / "vault"
        shutil.copytree(BLANK, vault)
        for note, template in made.items():
            text = (BLANK / f"_Templates/{template}.md").read_text(encoding="utf-8")
            text = text.replace("{{title}}", Path(note).stem).replace("000 Prep - Title", "001 Prep - X").replace("[[Name]]", "[[Ash]]")
            for name, value in fill.items():
                text = re.sub(rf"^{name}:.*$", f"{name}: {value}", text, count=1, flags=re.MULTILINE)
            write(note, text)(vault)
        code, output = check(vault)
    return "a first session made from the templates has no problems", code == 0 and "000" not in output, output


# What each view embedded in Start Here should show in the example. A view that isn't listed fails.
VIEWS = {
    "Sessions.base#Next": {"002 Prep - Supper with the Reeve"},
    "Sessions.base#Status": {"001 Status"},
    "Sessions.base#Played": {"001 Record - The Toll"},
    "Characters.base#Wants": {"Pim Harrable", "Sister Oda", "Garrick Stoat"},
    "Threads.base#Threats": {"The Bridge Takes More", "The Reeve Sells the Jars"},
    "Threads.base#Other threads": {"The Bell Under the River"},
}
COLUMNS = {"Sessions.base#Status": "about", "Characters.base#Wants": "wants wish wants_served", "Threads.base#Threats": "next_step"}


def view_matches(rule, path, meta):
    """Work out the few kinds of filter these bases use. Anything new raises an error, so teach it here."""
    if match := re.fullmatch(r"(\w+) (==|!=) \"(.*)\"", rule):
        return (meta.get(match[1]) == match[3]) == (match[2] == "==")
    if match := re.fullmatch(r"!file\.inFolder\(\"(.*)\"\)", rule):
        return match[1] not in path.relative_to(EXAMPLE).parts
    raise ValueError(f"test.py can't read this filter: {rule}")


def views_show_what_they_should():
    notes = {p: properties(p) for p in EXAMPLE.rglob("*.md") if p.read_text(encoding="utf-8").startswith("---\n")}
    embedded, wrong = re.findall(r"!\[\[(.+?)\]\]", (EXAMPLE / "Start Here.md").read_text(encoding="utf-8")), []
    for name in sorted({*embedded, *VIEWS}):
        file, _, wanted = name.partition("#")
        base = yaml.safe_load(next(EXAMPLE.rglob(file)).read_text(encoding="utf-8"))
        view = next((v for v in base["views"] if v["name"] == wanted), None)
        if name not in embedded or name not in VIEWS or not view:
            wrong.append(f"{name}: not in {'Start Here' if name not in embedded else 'test.py' if name not in VIEWS else file}")
            continue
        rules = base["filters"]["and"] + view["filters"]["and"]
        shown = {p.stem for p, meta in notes.items() if all(view_matches(rule, p, meta) for rule in rules)}
        if shown != VIEWS[name]:
            wrong.append(f"{name} shows {sorted(shown)}")
        wrong += [f"{name} has no {column} column" for column in COLUMNS.get(name, "").split() if column not in view["order"]]
    return "every view on Start Here shows what it should", not wrong, "\n".join(wrong)


def try_print_nothing_next():
    with tempfile.TemporaryDirectory() as folder:
        vault = Path(folder) / "vault"
        shutil.copytree(EXAMPLE, vault)
        code, output = run(vault, "./Print Session.command", "--no-open")
    return "print says what to do when nothing is next", code != 0 and 'Print Session.command" 001' in output, output


def try_print_without_chrome():
    with tempfile.TemporaryDirectory() as folder:
        vault = Path(folder) / "vault"
        shutil.copytree(EXAMPLE, vault)
        swap("_Tools/print_session.py", "Google Chrome.app", "Not Installed.app")(vault)
        code, output = run(vault, "./Print Session.command", "001", "--no-open")
    return "print explains itself without Chrome", code != 0 and "Export to PDF" in output and "Traceback" not in output, output


def pdf_text(path):
    return " ".join(" ".join(page.extract_text() for page in PdfReader(path).pages).split())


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


def try_print_long():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        vault = Path(folder) / "vault"
        shutil.copytree(EXAMPLE, vault)
        append(RUN, "\n- another line that pushes the sheet over the edge of the page" * 120)(vault)
        code, output = run(vault, "./Print Session.command", "001", "--no-open")
    return "print stops when a sheet is too long", code != 0 and "Too long" in output, output


def try_print():
    """Print the example's sheets. With --sync, keep them as the sample if what they say has changed."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        vault = Path(folder) / EXAMPLE.name  # links in the PDF use the vault's name
        shutil.copytree(EXAMPLE, vault, ignore=shutil.ignore_patterns("Print"))
        code, output = run(vault, "./Print Session.command", "001", "--no-open")
        pdf = vault / "_Tools/Print/Session 001.pdf"
        if code or not pdf.exists() or output.count("one page at") != 2:
            return [("sheets print, one page a side", False, output)]
        text = pdf_text(pdf)
        if "--sync" in sys.argv and (not SAMPLE.exists() or pdf_text(SAMPLE) != text):
            shutil.copy2(pdf, SAMPLE)
    missing = [p.stem for p in (EXAMPLE / "Characters").glob("*.md") if f"Wants: {properties(p)['wants']}" not in text]
    return [("sheets print, one page a side", True, ""),
            ("every character's want is on the printed sheet", not missing, "Missing: " + ", ".join(missing) + "\n" + text),
            ("sample-sheets.pdf matches the example", SAMPLE.exists() and pdf_text(SAMPLE) == text, "Run with --sync.")]


def try_print_odd_names():
    """A want still prints when the name isn't bold, and a blank one prints as a question for the player."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        vault = Path(folder) / "vault"
        shutil.copytree(EXAMPLE, vault)
        swap(RUN, "**[[Pim Harrable|Pim]]:**", "[[Pim Harrable|Pim]]:")(vault)
        swap(ODA, "wants: To find out whose voice answers when she prays", "wants:")(vault)
        code, output = run(vault, "./Print Session.command", "001", "--no-open")
        text = pdf_text(vault / "_Tools/Print/Session 001.pdf") if code == 0 else output
    return "wants print without bold, and a blank one asks", "Wants: To cook one meal" in text and "Wants? Ask Idris" in text, text


def main():
    if "--sync" in sys.argv:
        for folder in ("_Tools", "_Templates"):
            for old in (EXAMPLE / folder).iterdir():
                if old.is_file():  # leave _Tools/Print alone: it holds PDFs, not shared parts
                    old.unlink()
        for file in shared_files():
            (EXAMPLE / file).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(BLANK / file, EXAMPLE / file)

    different = [str(f) for f in shared_files() if not (EXAMPLE / f).exists() or (EXAMPLE / f).read_bytes() != (BLANK / f).read_bytes()]
    results = [("the example matches the blank vault", not different, "Run with --sync. Different: " + ", ".join(different))]
    for vault in (BLANK, EXAMPLE):
        code, output = check(vault)
        results.append((f"{vault.name} has no problems", code == 0, output))
    results += [safely(templates_match_schema)(), safely(views_show_what_they_should)()]
    with ThreadPoolExecutor(max_workers=4) as pool:
        prints = [pool.submit(safely(job)) for job in (try_print, try_print_long, try_print_odd_names, try_print_two_next,
                                               try_print_nothing_next, try_print_without_chrome, try_first_session)]
        results += pool.map(safely(try_break), BREAKS)
        results += pool.map(safely(try_good), GOOD)
        results += pool.map(safely(try_reminder), REMINDERS)
        for job in prints:
            results += job.result() if isinstance(job.result(), list) else [job.result()]

    for name, passed, detail in results:
        print(("ok    " if passed else "FAIL  ") + name + ("" if passed else "\n" + detail))
    failed = sum(not passed for _, passed, _ in results)
    print(f"\n{len(results) - failed} of {len(results)} passed.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
