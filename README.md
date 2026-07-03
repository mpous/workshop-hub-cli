# workshop-init

CLI tool for Edge Impulse DevRel: turn a finished workshop into a complete,
consistent repo in under 2 minutes.

## What it does

Run one command, answer ~8 questions (arrow keys, not typing), and get:

```
workshop-my-topic-uno-q/
├── workshop.yaml          ← single source of truth (edit this, regenerate the rest)
├── README.md              ← metadata table + prerequisites + steps skeleton
├── docs/notion-page.md    ← ready to paste into the Notion Workshops Hub
│                            (includes a pre-formatted catalog table row)
├── slides/README.md       ← link to the Google Slides deck
└── src/                   ← your workshop code goes here
```

Optionally creates the GitHub repo and pushes (if `gh` CLI is installed).

## Install

```bash
pip install pyyaml questionary   # questionary is optional but nicer
```

## Usage

```bash
# New workshop (interactive)
python workshop_init.py

# Fix metadata later: edit workshop.yaml, then from inside the repo:
python ../workshop_init.py --regenerate

# Preview without writing anything
python workshop_init.py --dry-run
```

## Design decisions (why it's low-friction)

1. **Controlled vocabularies.** Duration, hardware, and topics are pickers,
   not free text. Every repo gets identical metadata values, which makes the
   Notion catalog table and any future dashboard trivially aggregatable.

2. **Single source of truth.** All generated files derive from
   `workshop.yaml`. Fix a typo once, regenerate everything.

3. **Safe regeneration.** The README metadata lives between
   `<!-- workshop-init:start/end -->` markers. Regeneration only touches
   that block — your hand-written workshop steps are never overwritten.

4. **Graceful degradation.** Works without `questionary` (falls back to
   numbered menus) and without `gh` (skips repo creation). Zero required
   setup beyond PyYAML.

5. **Convention enforcement.** Repo names auto-follow the
   `workshop-[topic]-[hardware]` pattern used across
   github.com/edgeimpulse.

## Extending it

Ideas for v2:
- `--from-slides <gdocs-url>`: use the Google Slides API to pre-fill title
  and topics from the deck itself
- Auto-append the catalog row to the Notion Hub via the Notion API
- A `workshop-init report` command that aggregates all workshop.yaml files
  into the QBR metrics table
