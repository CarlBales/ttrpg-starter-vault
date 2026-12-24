#!/usr/bin/env -S uv run --script
# /// script
# dependencies = ["pyyaml"]
# ///
"""
Check the vault. Run from anywhere:

  uv run _Tools/check.py         # exits 1 if anything is wrong
  uv run _Tools/check.py --tk    # also list everything still undecided (TK)

It reports:
  - missing or empty properties, values that aren't allowed, and unknown note types (see schema.yaml)
  - prep, sheets and status pages over their word limit
  - more live threats, or more current statuses, than schema.yaml allows
  - more than one session marked next
  - links to notes or headings that don't exist, and two notes with one name or alias

It also lists what the next session still needs: an active character with no line on the run sheet, or an
opening line (get them to, if it stalls, start) that's still blank. Those aren't mistakes, so they don't fail.

It only reads. Templates are skipped, and so are notes with no properties.
"""

import argparse
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

import yaml

VAULT = Path(__file__).resolve().parent.parent
SCHEMA = yaml.safe_load((Path(__file__).parent / "schema.yaml").read_text(encoding="utf-8"))
SKIP = {"_Templates", "_Tools"}
AGENT_PAGES = {"CLAUDE.md", "AGENTS.md"}
GUIDES = AGENT_PAGES | {"How This Vault Works.md"}  # they explain TK, so their TKs aren't open questions


def read_note(path):
    """Return (properties, body). Properties are None if there aren't any, or an error message if they don't parse."""
    text = path.read_text(encoding="utf-8", errors="ignore")
    match = re.match(r"^---\n(.*?)\n?---(?:\n|\Z)", text, re.DOTALL)
    if not match:
        return None, text
    try:
        meta = yaml.safe_load(match.group(1)) or {}
        return (meta if isinstance(meta, dict) else "properties aren't a list of names and values"), text[match.end():]
    except yaml.YAMLError as error:
        return f"properties don't parse: {str(error).splitlines()[0]}", text[match.end():]


def displayed_words(body):
    body = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", body)
    body = re.sub(r"^\s*[-*] \[.\] ", "", body, flags=re.MULTILINE)
    body = re.sub(r"✎.*", "", body)
    return sum(1 for word in body.split() if re.search(r"\w", word))


def check_value(name, value, rule):
    if isinstance(rule, list) and value not in rule:
        return f"`{name}` is `{value}`; use one of: {', '.join(rule)}"
    if rule == "link" and not re.fullmatch(r"\[\[[^\]]+\]\]", str(value)):
        return f"`{name}` should be a link, like \"[[Note Name]]\""
    if name == "session" and not re.fullmatch(r"\d{3}", str(value) if isinstance(value, str) else ""):
        return f"`session` is `{value}`; use three digits in quotes, like \"001\""
    return None


def check_note(meta, body):
    if meta is None:
        return []
    if isinstance(meta, str):
        return [meta]
    spec = SCHEMA["types"].get(meta.get("type"))
    if spec is None:
        return [f"unknown type `{meta.get('type')}`; use one of: {', '.join(SCHEMA['types'])}"]
    problems = []
    for name, rule in (spec.get("required") or {}).items():
        if meta.get(name) in (None, ""):
            problems.append(f"`{name}` is missing or empty")
        else:
            problems.append(check_value(name, meta[name], rule))
    for name, rule in (spec.get("optional") or {}).items():
        if meta.get(name) not in (None, ""):
            problems.append(check_value(name, meta[name], rule))
    limit, words = spec.get("max_words"), displayed_words(body)
    if limit and words > limit:
        problems.append(f"too long: {words} words, limit {limit}")
    return [p for p in problems if p]


def heading_key(text):
    """Compare headings the way Obsidian does: ignore link brackets, punctuation and case."""
    text = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", text)
    return re.sub(r"[\W_]+", " ", text).strip().lower()


def find_note(target, path, names, aliases, files):
    """Find what a link points to, the way Obsidian does. Return (note or None, what's wrong or None)."""
    target = re.sub(r"\.md$", "", target.strip(), flags=re.IGNORECASE)
    if not target:
        return path, None
    if target.startswith(("./", "../")):
        target = os.path.relpath(path.parent / target, VAULT)
    target = target.lstrip("/").lower()
    found = [p for p in names.get(target.split("/")[-1], [])
             if "/" not in target or f"/{p.relative_to(VAULT).with_suffix('')}".lower().endswith(f"/{target}")]
    if found:
        return found[0], None
    if any(f"/{name}".endswith(f"/{target}") for name in files):
        return None, None
    if target in aliases:
        return None, "alias"
    return None, "missing"


def check_links(notes):
    problems, names, aliases, headings = [], defaultdict(list), defaultdict(list), {}
    for path, (meta, body) in notes.items():
        headings[path] = {heading_key(h) for h in re.findall(r"^#+\s+(.+?)\s*$", body, re.MULTILINE)}
        names[path.stem.lower()].append(path)
        for alias in {str(a).lower() for a in (meta.get("aliases") if isinstance(meta, dict) else None) or []}:
            if alias != path.stem.lower():
                aliases[alias].append(path)
    for name in {**names, **aliases}:
        paths = sorted(names.get(name, []) + aliases.get(name, []))
        for path in paths[1:]:
            problems.append((path, f"the name `{name}` is also used by {paths[0].relative_to(VAULT)}"))
    files = {str(p.relative_to(VAULT)).lower() for p in VAULT.rglob("*") if p.is_file() and p.suffix != ".md"}
    for path, (_, body) in notes.items():
        if path.name in AGENT_PAGES:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        text = re.sub(r"^(`{3,}).*?^\1\s*$|`[^`\n]*`", "", text, flags=re.MULTILINE | re.DOTALL)
        for raw in sorted(set(re.findall(r"\[\[([^\]\n]+)\]\]", text))):
            target = re.split(r"\\*\|", raw)[0].strip()
            name, _, heading = target.partition("#")
            found, wrong = find_note(name, path, names, aliases, files)
            if wrong == "alias":
                owner = aliases[name.strip().lower()][0].stem
                problems.append((path, f"link to another name for a note: [[{target}]]. Obsidian won't open it; use [[{owner}|{name.strip()}]]"))
            elif wrong:
                problems.append((path, f"link to a missing note: [[{target}]]"))
            elif found and heading and not heading.startswith("^") and heading_key(heading.split("#")[-1]) not in headings[found]:
                problems.append((path, f"link to a missing heading: [[{target}]]"))
    return problems


OPENING = ("Get them to", "If it stalls", "Start")
CHARACTERS = re.compile(r"^## Characters\s*$(.*?)(?=^## |\Z)", re.MULTILINE | re.DOTALL)


def still_needed(notes):
    """List what the next session's prep and run sheet are still missing. Not mistakes, just not ready."""
    needed = []
    active = [p for p, (m, _) in notes.items() if isinstance(m, dict) and m.get("type") == "character" and m.get("status") == "active"]
    for path, (meta, body) in notes.items():
        if not isinstance(meta, dict) or meta.get("status") != "next" or meta.get("type") not in ("prep", "run_sheet"):
            continue
        for label in OPENING:
            line = re.search(rf"^\*\*{label}:\*\*(.*)$", body, re.MULTILINE)
            if not line or not re.sub(r"\*\([^)]*\)\*", "", line.group(1)).strip():
                needed.append(f"{path.stem}: nothing after \"{label}\"")
        if meta["type"] == "run_sheet":
            section = CHARACTERS.search(body)
            links = {re.split(r"[|#\\]", raw)[0].strip().split("/")[-1].lower()
                     for raw in re.findall(r"\[\[([^\]\n]+)\]\]", section.group(1) if section else "")}
            needed += [f"{path.stem}: no line for {p.stem}, unless they're not playing" for p in active if p.stem.lower() not in links]
    return needed


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tk", action="store_true", help="list every line still marked TK")
    args = parser.parse_args()

    notes = {}
    for path in sorted(VAULT.rglob("*.md")):
        parts = path.relative_to(VAULT).parts
        if not SKIP & set(parts) and not any(part.startswith(".") for part in parts):
            notes[path] = read_note(path)

    problems = [(path, p) for path, (meta, body) in notes.items() for p in check_note(meta, body)]
    problems += check_links(notes)

    def having(kind, field, value):
        return [p for p, (m, _) in notes.items() if isinstance(m, dict) and m.get("type") == kind and m.get(field) == value]

    for found, limit, what in (
        (having("thread", "state", "threat"), SCHEMA["limits"]["threats"], "live threats"),
        (having("status", "status", "current"), SCHEMA["limits"]["current_statuses"], "current statuses"),
    ):
        if len(found) > limit:
            problems.append((VAULT, f"{len(found)} {what}, limit {limit}: {', '.join(p.stem for p in found)}"))

    waiting = defaultdict(list)
    for path, (meta, _) in notes.items():
        if isinstance(meta, dict) and meta.get("type") in ("prep", "run_sheet", "cast_sheet") and meta.get("status") == "next":
            waiting[str(meta.get("session"))].append(path.stem)
    if len(waiting) > 1:
        problems.append((VAULT, "more than one session is marked `next`; set the ones you've played to `played`: "
                         + ", ".join(name for _, names in sorted(waiting.items()) for name in sorted(names))))

    last = None
    for path, problem in sorted(problems, key=lambda item: str(item[0])):
        if path != last:
            print(f"\n{path.relative_to(VAULT) if path != VAULT else 'Whole vault'}")
            last = path
        print(f"  {problem}")

    blank = [p.stem for p in having("character", "status", "active") if not notes[p][0].get("wants")]
    if blank:
        print(f"\nTo ask players: what does their character want? Blank for {', '.join(blank)}.")

    needed = still_needed(notes)
    if needed:
        print("\nBefore you play, the next session still needs:")
        for line in needed:
            print(f"  {line}")

    undecided = [(p, line.strip()) for p, (_, body) in notes.items() if p.name not in GUIDES
                 for line in body.splitlines() if re.search(r"\bTK\b", line) and "what's undecided TK" not in line]
    print(f"\nUndecided (TK): {len(undecided)} lines." + ("" if args.tk or not undecided else " Add --tk to list them."))
    if args.tk:
        for path, line in undecided:
            print(f"  {path.stem}: {line[:140]}")

    print(f"Checked {len(notes)} notes: {len(problems) or 'no'} problem{'' if len(problems) == 1 else 's'}."
          + (" The next session isn't ready yet; see above." if needed else ""))
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
