#!/usr/bin/env python3
"""
workshop-init — Edge Impulse Workshop Repo Generator
=====================================================
One command to scaffold a complete workshop repository:
answer a few questions, get a repo with README, Notion page,
and consistent metadata.

Usage:
    python workshop_init.py               # interactive mode
    python workshop_init.py --regenerate  # re-render files from workshop.yaml
    python workshop_init.py --dry-run     # preview without writing

Dependencies:
    Required: pyyaml
    Optional: questionary (nicer arrow-key prompts; falls back to input())
    Optional: gh CLI (to auto-create the GitHub repo)

Install:
    pip install pyyaml questionary
"""

import argparse
import datetime
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("Missing dependency: pip install pyyaml")

# questionary is optional — fall back to plain input() so the tool
# always works, even on a locked-down machine.
try:
    import questionary
    HAS_QUESTIONARY = True
except ImportError:
    HAS_QUESTIONARY = False


# ============================================================
# CONSTANTS — the controlled vocabularies that keep metadata
# consistent across every workshop repo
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

MARKER_START = "<!-- workshop-init:start -->"
MARKER_END = "<!-- workshop-init:end -->"


# ============================================================
# PROMPT HELPERS — questionary if available, plain input if not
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


def ask_confirm(message, default=False):
    if HAS_QUESTIONARY:
        return questionary.confirm(message, default=default).ask()
    raw = input(f"{message} (y/N): ").strip().lower()
    return raw in ("y", "yes")


# ============================================================
# SLUG / NAMING
# ============================================================

def slugify(text):
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")


def suggest_repo_name(title, hardware):
    """Follow the edgeimpulse/workshop-* convention."""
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


# ============================================================
# INTERVIEW
# ============================================================

def run_interview():
    print("\n🛠   Edge Impulse Workshop Generator\n" + "=" * 44)

    title = ask_text("Workshop title:")
    while not title:
        title = ask_text("Workshop title (required):")

    event = ask_text("Event name (e.g. 'Imagine Innovators 2026'):")
    date = ask_text("Date (YYYY-MM-DD):",
                    default=datetime.date.today().isoformat())
    duration = ask_select("How long was the workshop?", DURATIONS,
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

    presenters = ask_text(
        "Presenters (e.g. 'Marc (Edge Impulse), Leo (Arduino)'):")
    ei_project = ask_text("Public Edge Impulse project URL (or blank):")
    description = ask_text("One-sentence description of the workshop:")

    repo_name = suggest_repo_name(title, hardware)
    repo_name = ask_text("Repo/folder name:", default=repo_name)

    return {
        "title": title,
        "event": event,
        "date": date,
        "duration": duration,
        "slides_url": slides,
        "topics": topics,
        "hardware": hardware,
        "presenters": presenters,
        "edge_impulse_project": ei_project,
        "description": description,
        "repo_name": repo_name,
        "generated_by": "workshop-init",
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
    }


# ============================================================
# RENDERERS — everything is generated from workshop.yaml
# ============================================================

def render_readme(meta):
    topics_str = ", ".join(meta["topics"]) if meta["topics"] else "—"
    slides_line = (f"[Slides]({meta['slides_url']})"
                   if meta["slides_url"] else "Slides: _to be added_")
    ei_line = (f"[Edge Impulse Project]({meta['edge_impulse_project']})"
               if meta["edge_impulse_project"]
               else "Edge Impulse Project: _to be added_")

    return f"""# {meta['title']}

{MARKER_START}
> {meta['description'] or 'Workshop description.'}

| | |
|---|---|
| **Event** | {meta['event'] or '—'} |
| **Date** | {meta['date']} |
| **Duration** | {meta['duration']} |
| **Hardware** | {meta['hardware']} |
| **Topics** | {topics_str} |
| **Presenters** | {meta['presenters'] or '—'} |

📊 {slides_line}
🧠 {ei_line}
{MARKER_END}

## Prerequisites

- Free [Edge Impulse](https://studio.edgeimpulse.com) account
- {meta['hardware']}
<!-- Add any other prerequisites here -->

## Workshop Steps

<!-- Add the step-by-step guide here -->

1. ...

## Resources

- [Edge Impulse Documentation](https://docs.edgeimpulse.com)
- [Edge Impulse Forum](https://forum.edgeimpulse.com)

## License

Apache 2.0 (code) / CC-BY 4.0 (content)
"""


def render_notion_page(meta):
    topics_str = ", ".join(meta["topics"]) if meta["topics"] else "—"
    return f"""# {meta['title']}

**Event:** {meta['event'] or '—'}
**Date:** {meta['date']}
**Duration:** {meta['duration']}
**Hardware:** {meta['hardware']}
**Topics:** {topics_str}
**Presenters:** {meta['presenters'] or '—'}
**Slides:** {meta['slides_url'] or '—'}
**Edge Impulse Project:** {meta['edge_impulse_project'] or '—'}
**GitHub:** https://github.com/edgeimpulse/{meta['repo_name']}

---

{meta['description'] or ''}

## Catalog table row (paste into the Workshops Hub table)

| **{meta['title']}** | {meta['event'] or '—'} | {meta['presenters'] or '—'} | {meta['hardware']} | {topics_str} | {'[Slides](' + meta['slides_url'] + ')' if meta['slides_url'] else '—'} | — | — | [GitHub](https://github.com/edgeimpulse/{meta['repo_name']}) | {meta['date']} | ✅ Delivered |
"""


def render_slides_readme(meta):
    if meta["slides_url"]:
        return (f"# Slides\n\nThe slide deck lives here:\n\n"
                f"➡️ {meta['slides_url']}\n\n"
                f"Export a PDF copy into this folder for offline access.\n")
    return ("# Slides\n\nAdd the slide deck link to `workshop.yaml` "
            "and re-run `workshop_init.py --regenerate`.\n")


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


def write_repo(meta, base_dir=".", dry_run=False):
    repo = Path(base_dir) / meta["repo_name"]
    files = {
        repo / "workshop.yaml": yaml.dump(meta, sort_keys=False,
                                          allow_unicode=True),
        repo / "README.md": None,  # handled below (may merge)
        repo / "docs" / "notion-page.md": render_notion_page(meta),
        repo / "slides" / "README.md": render_slides_readme(meta),
        repo / "src" / ".gitkeep": "",
    }

    readme_path = repo / "README.md"
    if readme_path.exists():
        existing = readme_path.read_text()
        files[readme_path] = update_readme_block(existing, meta)
        print(f"  ~ README.md exists — updating metadata block only")
    else:
        files[readme_path] = render_readme(meta)

    for path, content in files.items():
        if dry_run:
            print(f"  [dry-run] would write {path}")
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        print(f"  ✓ {path}")

    return repo


# ============================================================
# OPTIONAL: GITHUB REPO CREATION
# ============================================================

def maybe_create_github_repo(repo_path, meta):
    if not shutil.which("gh"):
        print("\n(gh CLI not found — skipping GitHub repo creation. "
              "Push manually when ready.)")
        return
    if not ask_confirm("Create GitHub repo and push? (uses gh CLI)"):
        return
    org = ask_text("GitHub org/user:", default="edgeimpulse")
    try:
        subprocess.run(["git", "init"], cwd=repo_path, check=True,
                       capture_output=True)
        subprocess.run(["git", "add", "."], cwd=repo_path, check=True)
        subprocess.run(["git", "commit", "-m",
                        f"Initial commit: {meta['title']}"],
                       cwd=repo_path, check=True, capture_output=True)
        subprocess.run(["gh", "repo", "create", f"{org}/{meta['repo_name']}",
                        "--public", "--source", ".", "--push"],
                       cwd=repo_path, check=True)
        print(f"  ✓ https://github.com/{org}/{meta['repo_name']}")
    except subprocess.CalledProcessError as e:
        print(f"  ✗ GitHub creation failed: {e}. "
              f"The local repo is ready — push manually.")


# ============================================================
# MAIN
# ============================================================

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--regenerate", action="store_true",
                        help="Re-render files from ./workshop.yaml")
    parser.add_argument("--dry-run", action="store_true",
                        help="Preview without writing files")
    args = parser.parse_args()

    if args.regenerate:
        yaml_path = Path("workshop.yaml")
        if not yaml_path.exists():
            sys.exit("No workshop.yaml in current directory.")
        meta = yaml.safe_load(yaml_path.read_text())
        original_repo_name = meta.get("repo_name", Path.cwd().name)
        meta["repo_name"] = Path.cwd().name  # regenerate in place
        print("Regenerating from workshop.yaml…")
        write_repo(meta, base_dir="..", dry_run=args.dry_run)
        meta["repo_name"] = original_repo_name  # keep yaml stable
        if not args.dry_run:
            Path("workshop.yaml").write_text(
                yaml.dump(meta, sort_keys=False, allow_unicode=True))
        return

    meta = run_interview()
    print(f"\nCreating {meta['repo_name']}/ …")
    repo_path = write_repo(meta, dry_run=args.dry_run)

    if not args.dry_run:
        maybe_create_github_repo(repo_path, meta)

    print(f"""
✅ Done! Next steps:
   1. cd {meta['repo_name']}
   2. Add your code to src/
   3. Fill in the Workshop Steps section of README.md
   4. Paste docs/notion-page.md into the Notion Workshops Hub
""")


if __name__ == "__main__":
    main()
