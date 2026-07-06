#!/usr/bin/env python3
"""
workshop-init — Edge Impulse Workshop Hub scaffolder
====================================================
One command to add a new workshop as a subdirectory of this hub and
refresh the hub's catalog table.

Usage:
    python workshop_init.py                # new workshop (interactive)
    python workshop_init.py --refresh-hub  # rebuild hub README tables only
    python workshop_init.py --regenerate   # re-render one workshop from its workshop.yaml
    python workshop_init.py --dry-run      # preview without writing
    python workshop_init.py --skip-git-check   # bypass the "is hub current?" check

Dependencies:
    Required: pyyaml
    Optional: questionary (arrow-key prompts; falls back to input())
"""

import argparse
import datetime
import os
import re
import subprocess
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("Missing dependency: pip install pyyaml")

try:
    import questionary
    HAS_QUESTIONARY = True
except ImportError:
    HAS_QUESTIONARY = False


# ============================================================
# CONTROLLED VOCABULARIES
# ============================================================

DURATIONS = [
    "Less than 1 hour",
    "1-2 hours",
    "Longer than 2 hours",
]

HARDWARE_OPTIONS = [
    "Arduino UNO Q",
    "Arduino VENTUNO Q",
    "Phone/Laptop only (no hardware)",
    "ESP32",
    "Raspberry Pi",
    "Nicla Vision",
    "Other (type below)",
]

TOPIC_OPTIONS = [
    "Computer Vision",
    "Object Detection (FOMO)",
    "Image Classification",
    "Audio / Keyword Spotting",
    "Sensor Fusion",
    "Anomaly Detection",
    "AI Agents / Skills",
    "Vibecoding",
    "Data Collection",
    "Deployment",
]

AUDIENCE_OPTIONS = [
    "Beginners",
    "Beginners & Intermediate",
    "Intermediate",
    "Advanced",
]

MATERIAL_OPTIONS = [
    "Rubber ducks",
    "USB camera / webcam",
    "USB microphone",
    "USB hub",
    "Accelerometer",
    "Modulino",
    "Breadboard",
    "Jumper wires",
    "MicroSD card",
    "Power bank",
    "Edge Impulse stickers",
    "Edge Impulse socks",
]

# Per-workshop README metadata block
MARKER_START = "<!-- workshop-init:start -->"
MARKER_END = "<!-- workshop-init:end -->"

# Hub README catalog blocks
HUB_MARKER_START_U60 = "<!-- workshops:under-60:start -->"
HUB_MARKER_END_U60 = "<!-- workshops:under-60:end -->"
HUB_MARKER_START_O60 = "<!-- workshops:over-60:start -->"
HUB_MARKER_END_O60 = "<!-- workshops:over-60:end -->"


# ============================================================
# PROMPT HELPERS
# ============================================================

def ask_text(message, default=""):
    if HAS_QUESTIONARY:
        return questionary.text(message, default=default).ask() or default
    raw = input(f"{message} [{default}]: ").strip()
    return raw or default


def ask_select(message, choices, default=None):
    if HAS_QUESTIONARY:
        return questionary.select(message, choices=choices,
                                  default=default).ask()
    print(f"\n{message}")
    for i, c in enumerate(choices, 1):
        print(f"  {i}. {c}")
    while True:
        raw = input(f"Choose 1-{len(choices)}: ").strip()
        if raw.isdigit() and 1 <= int(raw) <= len(choices):
            return choices[int(raw) - 1]
        print("Invalid choice, try again.")


def ask_checkbox(message, choices):
    if HAS_QUESTIONARY:
        return questionary.checkbox(message, choices=choices).ask() or []
    print(f"\n{message} (comma-separated numbers, e.g. 1,3,5)")
    for i, c in enumerate(choices, 1):
        print(f"  {i}. {c}")
    raw = input("Choose: ").strip()
    picked = []
    for part in raw.split(","):
        part = part.strip()
        if part.isdigit() and 1 <= int(part) <= len(choices):
            picked.append(choices[int(part) - 1])
    return picked


# ============================================================
# NAMING / HUB DISCOVERY
# ============================================================

def slugify(text):
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")


def suggest_repo_name(title, hardware):
    topic_slug = slugify(title)[:40].rstrip("-")
    hw_map = {
        "Arduino UNO Q": "uno-q",
        "Arduino VENTUNO Q": "ventuno-q",
        "Phone/Laptop only (no hardware)": "no-hardware",
        "ESP32": "esp32",
        "Raspberry Pi": "raspberry-pi",
        "Nicla Vision": "nicla-vision",
    }
    hw_slug = hw_map.get(hardware, slugify(hardware))
    return f"workshop-{topic_slug}-{hw_slug}"


def find_hub_root(start: Path) -> Path:
    """Walk up from `start` looking for a README.md with the hub markers.
    Falls back to `start` if nothing is found."""
    start = start.resolve()
    for candidate in [start, *start.parents]:
        readme = candidate / "README.md"
        if readme.exists() and HUB_MARKER_START_U60 in readme.read_text(
                encoding="utf-8"):
            return candidate
    return start


def _git(args, cwd):
    return subprocess.run(["git", *args], cwd=str(cwd),
                          capture_output=True, text=True)


def ensure_hub_is_current(hub_root: Path):
    """Refuse to scaffold when the hub is behind or diverged from origin.

    A DevRel scaffolding on top of a stale hub would clobber catalog rows
    added by teammates. Read-only check: fetch, compare local HEAD to the
    tracking branch, exit if we are not strictly up to date.
    """
    if not (hub_root / ".git").exists():
        print("  (no .git — skipping freshness check)")
        return

    fetch = _git(["fetch", "--quiet"], hub_root)
    if fetch.returncode != 0:
        print("  ! git fetch failed — continuing anyway (offline?)")
        if fetch.stderr.strip():
            print(f"    {fetch.stderr.strip()}")
        return

    upstream = _git(["rev-parse", "--abbrev-ref", "@{u}"], hub_root)
    if upstream.returncode != 0:
        print("  (no upstream configured — skipping freshness check)")
        return

    counts = _git(["rev-list", "--left-right", "--count", "HEAD...@{u}"],
                  hub_root)
    if counts.returncode != 0:
        print("  ! could not compare with upstream — continuing")
        return

    try:
        ahead_str, behind_str = counts.stdout.split()
        behind = int(behind_str)
    except (ValueError, IndexError):
        print("  ! unexpected git output — continuing")
        return

    if behind == 0:
        return

    branch = _git(["rev-parse", "--abbrev-ref", "HEAD"], hub_root
                  ).stdout.strip() or "HEAD"
    remote_branch = upstream.stdout.strip()
    sys.exit(
        f"\n[x] Local hub is {behind} commit(s) behind {remote_branch}.\n"
        f"    Another DevRel likely added workshops since your last pull.\n"
        f"    Refusing to scaffold — you would clobber their catalog rows.\n\n"
        f"    Fix:  git pull --ff-only\n"
        f"    Then re-run this tool.\n"
        f"    Bypass (not recommended):  --skip-git-check\n"
    )


# ============================================================
# COMPOUND PROMPTS
# ============================================================

def ask_int(message, default=1):
    while True:
        raw = ask_text(message, default=str(default))
        raw = (raw or "").strip()
        if not raw:
            return default
        if raw.isdigit() and int(raw) > 0:
            return int(raw)
        print("  Please enter a positive integer.")


def ask_materials():
    """Multi-select preset materials + free-text additions + qty per item.
    Returns a list of {"name": str, "qty": int}."""
    picked = ask_checkbox(
        "Materials needed for the workshop (per 20 attendees):",
        MATERIAL_OPTIONS)

    extra = ask_text(
        "Any other materials? (comma-separated, or blank):")
    if extra:
        picked += [x.strip() for x in extra.split(",") if x.strip()]

    if not picked:
        return []

    print("\n  Quantities (per 20 attendees, Enter for 1):")
    materials = []
    for name in picked:
        qty = ask_int(f"  Qty of '{name}':", default=1)
        materials.append({"name": name, "qty": qty})
    return materials


def ask_learning_goals():
    """Prompt for one goal at a time until the user submits an empty line.
    Returns a list of strings."""
    print("\n  Learning goals — what will attendees be able to do by the end?")
    print("  (Enter one goal per prompt. Leave empty to finish.)")
    goals = []
    while True:
        n = len(goals) + 1
        goal = ask_text(f"  Goal #{n} (empty to finish):").strip()
        if not goal:
            break
        goals.append(goal)
    return goals


# ============================================================
# INTERVIEW
# ============================================================

def run_interview():
    print("\n[*] Edge Impulse Workshop Hub — new workshop\n" + "=" * 48)

    title = ask_text("Workshop title:")
    while not title:
        title = ask_text("Workshop title (required):")

    duration = ask_select("How long is the workshop?", DURATIONS,
                          default=DURATIONS[0])
    slides = ask_text("Slide deck URL (Google Slides/Docs, or blank):")
    topics = ask_checkbox("Topics covered (select all that apply):",
                          TOPIC_OPTIONS)
    extra_topics = ask_text("Any other topics? (comma-separated, or blank):")
    if extra_topics:
        topics += [t.strip() for t in extra_topics.split(",") if t.strip()]

    hardware = ask_select("Primary hardware used:", HARDWARE_OPTIONS,
                          default=HARDWARE_OPTIONS[0])
    if hardware.startswith("Other"):
        hardware = ask_text("Hardware name:")

    audience = ask_select("Target audience:", AUDIENCE_OPTIONS,
                          default=AUDIENCE_OPTIONS[0])

    materials = ask_materials()
    learning_goals = ask_learning_goals()

    presenters = ask_text(
        "Presenters (e.g. 'Marc (Edge Impulse), Leo (Arduino)'):")
    ei_project = ask_text("Public Edge Impulse project URL (or blank):")
    description = ask_text("One-sentence description of the workshop:")

    # Event details go last: they are per-delivery, not per-template.
    print("\n  Event details (leave blank if this is a template, not a "
          "specific delivery):")
    event = ask_text("  Event name (e.g. 'MWC 2026 Talent Arena'):")
    date = ask_text("  Date (YYYY-MM-DD):",
                    default=datetime.date.today().isoformat())

    repo_name = suggest_repo_name(title, hardware)
    repo_name = ask_text("Folder name:", default=repo_name)

    return {
        "title": title,
        "event": event,
        "date": date,
        "duration": duration,
        "slides_url": slides,
        "topics": topics,
        "hardware": hardware,
        "audience": audience,
        "materials": materials,
        "learning_goals": learning_goals,
        "presenters": presenters,
        "edge_impulse_project": ei_project,
        "description": description,
        "repo_name": repo_name,
        "generated_by": "workshop-init",
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
    }


# ============================================================
# PER-WORKSHOP RENDERERS
# ============================================================

def _render_learning_goals(goals):
    if not goals:
        return ("1. _...\n2. _...\n3. _...\n")
    return "\n".join(f"{i}. {g}" for i, g in enumerate(goals, 1)) + "\n"


def _render_materials_table(materials):
    header = "| Qty | Item | Notes |\n|---|---|---|"
    if not materials:
        return f"{header}\n|   |   |   |"
    rows = []
    for m in materials:
        name = m.get("name") if isinstance(m, dict) else str(m)
        qty = m.get("qty", "") if isinstance(m, dict) else ""
        rows.append(f"| {qty} | {name} |   |")
    return "\n".join([header, *rows])


def render_readme(meta):
    topics_str = ", ".join(meta["topics"]) if meta["topics"] else "—"
    slides_line = (f"[Slides]({meta['slides_url']})"
                   if meta["slides_url"] else "Slides: _to be added_")
    ei_line = (f"[Edge Impulse Project]({meta['edge_impulse_project']})"
               if meta["edge_impulse_project"]
               else "Edge Impulse Project: _to be added_")
    audience = meta.get("audience", "Beginners")
    goals_block = _render_learning_goals(meta.get("learning_goals") or [])
    materials_table = _render_materials_table(meta.get("materials") or [])

    return f"""# {meta['title']}

{MARKER_START}
> {meta['description'] or 'Workshop description.'}

| Field | Value |
|---|---|
| **Event** | {meta['event'] or '—'} |
| **Date** | {meta['date']} |
| **Duration** | {meta['duration']} |
| **Audience** | {audience} |
| **Hardware** | {meta['hardware']} |
| **Topics** | {topics_str} |
| **Presenters** | {meta['presenters'] or '—'} |

[Slides] {slides_line}
[Project] {ei_line}
{MARKER_END}

## One-liner for organizers

_Describe in one sentence what attendees walk away with. Example:
"Attendees go from zero ML knowledge to a working object detector running
on their own phone in 60 minutes."_

## Objectives & Audience

**Learning Objectives.** By the end of this workshop, attendees will be able to:

{goals_block}
**Prerequisites**

- Free [Edge Impulse](https://studio.edgeimpulse.com) account
- {meta['hardware']}
- _Add browser / OS / other prerequisites here_

## Physical Requirements (per 20 attendees)

{materials_table}

## Playbook (Timeline)

| Time | Activity | Facilitator action | Attendee action |
|---|---|---|---|
| 0:00–0:05 | Welcome + WiFi |   |   |
| 0:05–...  |   |   |   |

## Workshop Deep Dives

### Part 1: _title_

**Goal:** _...

**Steps:**

1. ...

**Common issues:**

- ...

## Resources

- [Edge Impulse Documentation](https://docs.edgeimpulse.com)
- [Edge Impulse Forum](https://forum.edgeimpulse.com)

## License

Apache 2.0 (code) / CC-BY 4.0 (content)
"""


def render_notion_page(meta):
    topics_str = ", ".join(meta["topics"]) if meta["topics"] else "—"
    audience = meta.get("audience", "Beginners")
    return f"""# {meta['title']}

**Event:** {meta['event'] or '—'}
**Date:** {meta['date']}
**Duration:** {meta['duration']}
**Audience:** {audience}
**Hardware:** {meta['hardware']}
**Topics:** {topics_str}
**Presenters:** {meta['presenters'] or '—'}
**Slides:** {meta['slides_url'] or '—'}
**Edge Impulse Project:** {meta['edge_impulse_project'] or '—'}
**Folder:** ./{meta['repo_name']}/

---

{meta['description'] or ''}
"""


def render_slides_readme(meta):
    if meta["slides_url"]:
        return (f"# Slides\n\nThe slide deck lives here:\n\n"
                f"-> {meta['slides_url']}\n\n"
                f"Export a PDF copy into this folder for offline access.\n")
    return ("# Slides\n\nAdd the slide deck link to `workshop.yaml` "
            "and re-run `python ../workshop_init.py --regenerate`.\n")


# ============================================================
# HUB CATALOG RENDERER
# ============================================================

def load_workshops(hub_root: Path):
    workshops = []
    for yaml_path in sorted(hub_root.glob("workshop-*/workshop.yaml")):
        try:
            meta = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"  ! Skipping {yaml_path}: {e}")
            continue
        if not isinstance(meta, dict):
            continue
        meta.setdefault("repo_name", yaml_path.parent.name)
        workshops.append(meta)
    return workshops


def render_topics_cell(topics):
    if not topics:
        return "—"
    return "<br>".join(f"• {t}" for t in topics)


def render_catalog_row(meta):
    folder = (meta.get("repo_name") or "").strip() or "—"
    title = meta.get("title") or "—"
    workshop_cell = f"[{title}](./{folder}/)" if folder != "—" else title
    return "| {workshop} | {topics} | {event} | {audience} | {hardware} | {repo} |".format(
        workshop=workshop_cell,
        topics=render_topics_cell(meta.get("topics") or []),
        event=meta.get("event") or "—",
        audience=meta.get("audience") or "Beginners",
        hardware=meta.get("hardware") or "—",
        repo=f"[Folder](./{folder}/)" if folder != "—" else "—",
    )


def _catalog_table(rows):
    header = ("| Workshop | Type | Event | Audience | Hardware | GitHub Repo |\n"
              "|---|---|---|---|---|---|")
    if not rows:
        empty = "| _(no workshops in this bucket yet)_ |  |  |  |  |  |"
        return f"{header}\n{empty}"
    return "\n".join([header] + rows)


def render_catalog_tables(workshops):
    under, over = [], []
    for w in workshops:
        row = render_catalog_row(w)
        if (w.get("duration") or "").strip() == "Less than 1 hour":
            under.append(row)
        else:
            over.append(row)
    return _catalog_table(under), _catalog_table(over)


def _replace_block(text, start_marker, end_marker, new_body):
    if start_marker not in text or end_marker not in text:
        return None
    pre, rest = text.split(start_marker, 1)
    _, post = rest.split(end_marker, 1)
    return f"{pre}{start_marker}\n{new_body}\n{end_marker}{post}"


def refresh_hub_readme(hub_root: Path, dry_run=False):
    readme = hub_root / "README.md"
    if not readme.exists():
        print(f"  ! No README.md at {hub_root} — nothing to refresh.")
        return
    text = readme.read_text(encoding="utf-8")
    if HUB_MARKER_START_U60 not in text or HUB_MARKER_START_O60 not in text:
        print("  ! Hub markers not found in README.md — refusing to overwrite.")
        print(f"    Expected: {HUB_MARKER_START_U60} … {HUB_MARKER_END_U60}")
        print(f"          and {HUB_MARKER_START_O60} … {HUB_MARKER_END_O60}")
        return

    workshops = load_workshops(hub_root)
    under_table, over_table = render_catalog_tables(workshops)

    updated = _replace_block(text, HUB_MARKER_START_U60, HUB_MARKER_END_U60,
                             under_table)
    updated = _replace_block(updated, HUB_MARKER_START_O60,
                             HUB_MARKER_END_O60, over_table)

    if dry_run:
        print(f"  [dry-run] would rewrite {readme} "
              f"({len(workshops)} workshops)")
        return

    readme.write_text(updated, encoding="utf-8")
    print(f"  [ok] hub README refreshed ({len(workshops)} workshops)")


# ============================================================
# WRITER
# ============================================================

def update_readme_block(existing, meta):
    """Regenerate only the metadata block, preserving manual edits."""
    fresh = render_readme(meta)
    fresh_block = fresh.split(MARKER_START)[1].split(MARKER_END)[0]
    if MARKER_START in existing and MARKER_END in existing:
        pre = existing.split(MARKER_START)[0]
        post = existing.split(MARKER_END)[1]
        return pre + MARKER_START + fresh_block + MARKER_END + post
    return fresh


def write_repo(meta, base_dir=None, dry_run=False):
    if base_dir is None:
        base_dir = find_hub_root(Path.cwd())
    repo = Path(base_dir) / meta["repo_name"]

    files = {
        repo / "workshop.yaml": yaml.dump(meta, sort_keys=False,
                                          allow_unicode=True),
        repo / "README.md": None,
        repo / "docs" / "notion-page.md": render_notion_page(meta),
        repo / "slides" / "README.md": render_slides_readme(meta),
        repo / "src" / ".gitkeep": "",
    }

    readme_path = repo / "README.md"
    if readme_path.exists():
        existing = readme_path.read_text(encoding="utf-8")
        files[readme_path] = update_readme_block(existing, meta)
        print(f"  ~ README.md exists — updating metadata block only")
    else:
        files[readme_path] = render_readme(meta)

    for path, content in files.items():
        if dry_run:
            print(f"  [dry-run] would write {path}")
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        print(f"  [ok] {path}")

    return repo


# ============================================================
# MAIN
# ============================================================

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--regenerate", action="store_true",
                        help="Re-render files from ./workshop.yaml")
    parser.add_argument("--refresh-hub", action="store_true",
                        help="Rebuild the hub README catalog tables from all "
                             "workshop-*/workshop.yaml files")
    parser.add_argument("--dry-run", action="store_true",
                        help="Preview without writing files")
    parser.add_argument("--skip-git-check", action="store_true",
                        help="Skip the 'is hub up to date with origin?' check")
    args = parser.parse_args()

    hub_root = find_hub_root(Path.cwd())
    if not args.skip_git_check:
        print(f"[i] Checking hub is up to date with origin at {hub_root} …")
        ensure_hub_is_current(hub_root)

    if args.refresh_hub:
        print(f"Refreshing hub catalog at {hub_root} …")
        refresh_hub_readme(hub_root, dry_run=args.dry_run)
        return

    if args.regenerate:
        yaml_path = Path("workshop.yaml")
        if not yaml_path.exists():
            sys.exit("No workshop.yaml in current directory.")
        meta = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
        original_repo_name = meta.get("repo_name", Path.cwd().name)
        meta["repo_name"] = Path.cwd().name
        print("Regenerating from workshop.yaml…")
        hub_root = find_hub_root(Path.cwd().parent)
        write_repo(meta, base_dir=hub_root, dry_run=args.dry_run)
        meta["repo_name"] = original_repo_name
        if not args.dry_run:
            Path("workshop.yaml").write_text(
                yaml.dump(meta, sort_keys=False, allow_unicode=True),
                encoding="utf-8")
            refresh_hub_readme(hub_root)
        return

    meta = run_interview()
    print(f"\nCreating {meta['repo_name']}/ inside {hub_root} …")
    repo_path = write_repo(meta, base_dir=hub_root, dry_run=args.dry_run)

    if not args.dry_run:
        refresh_hub_readme(hub_root)

    rel = repo_path.relative_to(hub_root) if repo_path.is_relative_to(
        hub_root) else repo_path
    print(f"""
[done] Next steps:
   1. Fill in the sections of {rel}/README.md
   2. Drop workshop code into {rel}/src/
   3. Review the updated hub README.md
   4. Commit from the hub root:
        git add {rel} README.md
        git commit -m "Add workshop: {meta['title']}"
""")


if __name__ == "__main__":
    main()
