#!/usr/bin/env -S uv run --script
# /// script
# dependencies = ["markdown", "pyyaml", "pypdf"]
# ///
"""
Turn a session's run sheet and cast sheet into one PDF: run sheet on the front, cast sheet on the back.

Edit the notes in Obsidian, then run this again. The PDF is always rebuilt from the notes, so never edit it.
The easy way is to double-click "Print Session.command" in the vault folder. By hand:

  uv run _Tools/print_session.py          # the next session. Stops if two are marked next
  uv run _Tools/print_session.py 002      # a given session
  ... --no-open                           # build it without opening it

It writes _Tools/Print/Session NNN.pdf and:
  - links every [[note]] back to Obsidian, so clicking a name in the PDF opens it there
  - prints what each character wants under their name, from `wants` in their note, or a line to ask on if it's blank
  - shrinks the type a little if a sheet runs long, and stops with an error if it still won't fit one page
  - leaves a line to write on wherever a note has an empty pencil mark
  - warns if a name in the cast sheet's "Spare Names" is already used somewhere in the vault

Needs Google Chrome, on a Mac. Without them, use Export to PDF in Obsidian, one sheet at a time. That works on any
computer, but it doesn't add the wants or fit a sheet to one page.
"""

import argparse
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

import markdown
import yaml
from pypdf import PdfReader, PdfWriter

VAULT = Path(__file__).resolve().parent.parent
OUT = VAULT / "_Tools" / "Print"
CHROMES = [folder / "Google Chrome.app/Contents/MacOS/Google Chrome" for folder in (Path("/Applications"), Path.home() / "Applications")]
CHROME = next((path for path in CHROMES if path.exists()), None)
SIDES = ("run_sheet", "cast_sheet")  # front, then back
SIZES = (10.5, 10, 9.5, 9)  # points; below 9 it's hard to read at a table
PENCIL = "✎"

CSS = """
@page { size: letter; margin: 0.45in 0.5in; }
* { box-sizing: border-box; }
body { font: %(size)spt/1.27 Georgia, serif; color: #111; margin: 0; columns: 2; column-gap: 0.3in; }
h1 { font-size: 1.5em; margin: 0 0 5px; column-span: all; }
h2 { font-size: 1.1em; margin: 9px 0 3px; border-bottom: 1px solid #999; break-after: avoid; }
h2.fight { break-before: column; }  /* keep a fight card in one column */
p { margin: 3px 0; }
ul, ol { margin: 2px 0; padding-left: 1.15em; }
li { margin: 1.5px 0; break-inside: avoid; }
li ul { padding-left: 0.2em; list-style: none; }
ul.boxes { list-style: none; padding-left: 0; }
ul.boxes > li { padding-left: 1.35em; text-indent: -1.35em; }
a { color: #1c3f73; text-decoration: none; }
table { border-collapse: collapse; width: 100%%; margin: 3px 0; }
th, td { border-bottom: 1px solid #ccc; padding: 2px 5px 2px 0; text-align: left; vertical-align: top; }
tr { break-inside: avoid; }
.pencil { display: flex; gap: 5px; margin-top: 2px; }
.pencil .line { flex: 1; border-bottom: 1px solid #999; min-height: 1.35em; }
"""


def read_note(path):
    text = path.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    return (yaml.safe_load(match.group(1)) or {}, text[match.end():]) if match else ({}, text)


def find_sheets(session):
    """Return {type: path} for one session: the one asked for, or the only one marked next."""
    sheets, waiting = {}, {}
    for path in (VAULT / "Sessions").rglob("*.md"):
        meta, _ = read_note(path)
        if meta.get("type") in ("prep", *SIDES) and meta.get("status") == "next":
            waiting.setdefault(str(meta.get("session")), []).append(path.stem)
        if meta.get("type") in SIDES:
            sheets.setdefault(str(meta.get("session")), {})[meta["type"]] = (path, meta.get("status"))
    if not session:
        if len(waiting) > 1:
            notes = "\n".join(f"  {name}" for _, names in sorted(waiting.items()) for name in sorted(names))
            sys.exit(f"Nothing printed: more than one session is marked `status: next`.\n{notes}\n"
                     "Set the ones you've played to `played`, then print again.")
        ready = [s for s in waiting if sheets.get(s, {}).get("run_sheet", (0, 0))[1] == "next"]
        if not ready:
            played = max((s for s in sheets if "run_sheet" in sheets[s]), default=None)
            sys.exit("Nothing printed: no run sheet is marked `status: next`."
                     + (f"\nTo print one you've played, run this in the vault folder: \"./Print Session.command\" {played}" if played else ""))
        session = ready[0]
    if "run_sheet" not in sheets.get(session, {}):
        sys.exit(f"No run sheet found for session {session}.")
    return session, {kind: path for kind, (path, _) in sheets[session].items()}


def obsidian_link(match):
    target, _, label = match.group(1).replace("\\|", "|").partition("|")
    link = f"obsidian://open?vault={quote(VAULT.name)}&file={quote(target, safe='')}"
    return f'<a href="{link}">{label or target}</a>'


def add_wants(body):
    """Under each name in Characters, add what they want, or a line to ask on if their note doesn't say."""
    head, found, rest = body.partition("## Characters\n")
    if not found:
        return body
    section, rest = re.split(r"(?=^## )", rest + "\n## ", maxsplit=1, flags=re.MULTILINE)

    def line(match):
        note = VAULT / "Characters" / f"{match.group(1).split('/')[-1].strip()}.md"
        if not note.exists():
            return match.group(0)
        meta, _ = read_note(note)
        wants = f"*Wants:* {meta['wants']}" if meta.get("wants") else f"{PENCIL} Wants? Ask {meta.get('player') or 'them'}:"
        return f"{match.group(0)}\n    - {wants}"

    section = re.sub(r"^[-*] +[*_]*\[\[([^\]|\\#]+).*$", line, section, flags=re.MULTILINE)
    return head + found + section + rest.removesuffix("\n## ")


def to_html(body, size):
    body = re.sub(r"%%.*?%%", "", body, flags=re.DOTALL)  # Obsidian comments don't print
    body = re.sub(r"\[\[([^\]\n]+)\]\]", obsidian_link, body)
    body = re.sub(r"^(\s*)[-*] \[(.)\] ", lambda m: f"{m[1]}- {'☐' if m[2] == ' ' else '☑'} ", body, flags=re.MULTILINE)
    body = re.sub(r"^( +)(?=[-*] )", lambda m: "    " * max(1, len(m[1].expandtabs(4)) // 3), body.expandtabs(4), flags=re.MULTILINE)
    html = markdown.markdown(body, extensions=["tables", "nl2br", "sane_lists"])
    html = re.sub(r"<ul>(?=\s*<li>(?:<p>)?[☐☑])", '<ul class="boxes">', html)
    html = html.replace("<h2>Fight", '<h2 class="fight">Fight')
    html = re.sub(rf"{PENCIL}[ ]?([^\n]*?)(?=</li>|</p>|<br|\n|$)",
                  rf'<span class="pencil">{PENCIL}<span class="line">\1</span></span>', html)
    return f"<!doctype html><meta charset=utf-8><style>{CSS % {'size': size}}</style>{html}"


def print_page(path, folder):
    """Print one sheet at the largest size that fits one page."""
    body = add_wants(read_note(path)[1])
    page, pdf = folder / f"{path.stem}.html", folder / f"{path.stem}.pdf"
    for size in SIZES:
        page.write_text(to_html(body, size), encoding="utf-8")
        pdf.unlink(missing_ok=True)
        subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={folder / ('chrome ' + path.stem)}",
                        f"--print-to-pdf={pdf}", page.as_uri()], capture_output=True, timeout=90)
        if not pdf.exists():
            sys.exit(f"Chrome didn't make a PDF of {path.stem}. Try again; if it keeps failing, open Chrome once and let it finish updating.")
        pages = len(PdfReader(pdf).pages)
        if pages == 1:
            return pdf, size
    sys.exit(f"Too long: {path.stem} runs to {pages} pages even at {size} pt. Cut some lines and try again.")


SPARE = re.compile(r"^## Spare Names\s*$(.*?)(?=^## |\Z)", re.MULTILINE | re.DOTALL)


def check_names(path):
    """Warn about spare names that already belong to someone. Being spare on another sheet doesn't count."""
    _, body = read_note(path)
    section = SPARE.search(body)
    if not section:
        return
    lines = [re.sub(r"\*\*.*?\*\*", "", line) for line in section.group(1).splitlines() if line.lstrip().startswith("- ")]
    names = [n.strip(" -.") for line in lines for n in line.split(",") if n.strip(" -.")]
    text = "\n".join(p.stem + "\n" + SPARE.sub("", p.read_text(encoding="utf-8", errors="ignore")) for p in VAULT.rglob("*.md") if p != path)
    taken = [n for n in names if re.search(rf"\b{re.escape(n)}\b", text)]
    print(f"  spare names: {len(names)}" + (f"; ALREADY USED in the vault: {', '.join(taken)}" if taken else ", none used elsewhere"))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("session", nargs="?", help="session number, e.g. 001 (default: the next one)")
    parser.add_argument("--no-open", action="store_true", help="don't open the PDF afterwards")
    args = parser.parse_args()

    if not CHROME:
        sys.exit("Nothing printed: Google Chrome isn't in Applications. Install it and try again.\n"
                 "Or print from Obsidian: open each sheet and run Export to PDF from the command palette.\n"
                 "That way leaves out what each character wants, so check their notes.")
    session, sheets = find_sheets(args.session)
    OUT.mkdir(exist_ok=True)
    out = OUT / f"Session {session}.pdf"
    writer = PdfWriter()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        kinds = [kind for kind in SIDES if kind in sheets]
        if "cast_sheet" not in kinds:
            print(f"  no cast sheet for {session}; leaving it out")
        with ThreadPoolExecutor() as pool:
            printed = list(pool.map(lambda kind: print_page(sheets[kind], Path(folder)), kinds))
        for kind, (pdf, size) in zip(kinds, printed):
            writer.append(pdf)
            print(f"  {sheets[kind].stem}: one page at {size} pt")
        if "cast_sheet" in sheets:
            check_names(sheets["cast_sheet"])
        writer.write(out)
    print(f"Saved {out.relative_to(VAULT)}")
    if not args.no_open:
        subprocess.run(["open", str(out)])


if __name__ == "__main__":
    main()
