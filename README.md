# Edge Impulse Workshop Hub

This repository is the central hub for all Edge Impulse workshops — past,
present, and upcoming. Whether you are looking for materials from a
previous session, planning to deliver a workshop yourself, enabling an
expert or ambassador, or just exploring what has been built with the
community, everything lives here.

Edge Impulse workshops are hands-on sessions that help developers,
engineers, and makers build real-world Edge AI applications with embedded
devices using the Edge Impulse platform.

## Repository layout

```
workshop-hub-cli/
├── README.md            ← this file (auto-updated catalog tables below)
├── workshop_init.py     ← scaffolder / catalog refresher
└── workshops/           ← every workshop lives here
    └── workshop-<slug>/
        ├── workshop.yaml
        ├── README.md
        ├── docs/
        ├── slides/
        └── src/
```

## Workshop Philosophy

Two principles drive every workshop:

1. **Hands-on.** Every session puts participants in front of real
   hardware and real data — even if it is only their mobile phone.
   Attendees leave with a working ML model deployed on a device, not
   just slides.
2. **Open and reproducible.** All materials, code samples, and datasets
   are open. Every session has a companion Edge Impulse public project
   and, where useful, a companion folder in this repo so anyone can run
   the workshop independently.

## Workshop Discovery

Before picking a template, answer three questions:

- **Who is your audience?** Brand new to ML or already familiar with
  Edge Impulse?
- **How much time do you have?** A quick 30-60 min session or a longer
  hands-on afternoon?
- **What hardware will be used?** Their own devices (phone / laptop) or
  boards you provide (Arduino UNO Q, ESP32, Nicla Vision, …)?

## Success Metrics & Feedback Loop

Measure what matters. Headcount and photos are fine for the event
report, but the useful signal is product feedback — Studio, hardware,
DX friction.

To measure how many attendees created an Edge Impulse account, request a
unique campaign URL and attach it to an `edgeimp.com/...` short link.
Ask **@Marc Pous** to generate it.

Engagement:

- Invite attendees to the **Edge Impulse Discord** (tracked invite at
  the start/end of the deck).
- Invite them to the **Edge Impulse Forum**.
- Offer the **Edge AI book** via the campaign short link.

## Workshop Catalog

New workshop? Run `python workshop_init.py` and the tables below will
regenerate themselves. To rebuild the tables after manual edits, run
`python workshop_init.py --refresh-hub`.

### Under 60 minutes

<!-- workshops:under-60:start -->
| Workshop | Type | Event | Audience | Hardware | GitHub Repo |
|---|---|---|---|---|---|
| _(no workshops in this bucket yet)_ |  |  |  |  |  |
<!-- workshops:under-60:end -->

### Over 60 minutes

<!-- workshops:over-60:start -->
| Workshop | Type | Event | Audience | Hardware | GitHub Repo |
|---|---|---|---|---|---|
| [Rock Paper Scissors with AI Agents](./workshops/workshop-rock-paper-scissors-with-ai-agents-uno-q/) | • Computer Vision<br>• AI Agents / Skills<br>• Vibecoding | Imagine Innovators 2026 | Beginners | Arduino UNO Q | [Folder](./workshops/workshop-rock-paper-scissors-with-ai-agents-uno-q/) |
<!-- workshops:over-60:end -->

## Logistics

**Room setup**

- Tables with power (≥ 1 outlet per 2 attendees)
- Projector / large screen visible from every seat
- Reliable WiFi — minimum 5–10 Mbps down per attendee
- Quiet-ish room — the Keyword Spotting lab records audio; a loud expo
  floor is workable but noise becomes part of the training data

**Staffing**

At least **1 facilitator per 20 attendees**.

**T-30 days**

- [ ] Edge Impulse ships the physical content
- [ ] Edge Impulse and partners promote the workshop on social

**T-7 days**

- [ ] Event-specific signup short link (e.g. `edgeimp.com/your-event`)
- [ ] Edge Impulse "Organization" created so facilitators can monitor
      attendee projects
- [ ] Full 60-min dry run with a DevRel

**Day-of**

- [ ] Arrive 60 min early
- [ ] Confirm venue SSID / password; test bandwidth
- [ ] Put WiFi credentials + tool-install bitly links on the first slide
- [ ] Test projector, audio, WiFi speed from the back of the room
- [ ] Lay out stickers and swag

## FAQ

**Is Edge Impulse free?** The Developer tier is free forever under the
resource limits. Enterprise is for teams shipping production devices.

**Can attendees bring their own hardware?** Yes — Edge Impulse supports
50+ boards (Nordic, Raspberry Pi, ESP32, STM32, Sony Spresense, Himax,
Arduino, NVIDIA Jetson, any Linux SBC via CLI or Docker). Arduino UNO Q
is the recommended "first touch" board, but anything works.

**What happens to attendee data?** During training, data lives in Edge
Impulse's cloud. Once deployed, inference happens 100% on-device — the
whole point of Edge AI.

**Can this be used commercially?** Yes, subject to the terms of the
selected tier. Many commercial products ship on the Developer tier.

**How is this different from TensorFlow Lite Micro?** TFLM is a runtime.
Edge Impulse is an end-to-end platform: data collection, labeling, DSP
feature engineering, training, optimization (quantization, EON
Compiler), and deployment. You can export to TFLM from Edge Impulse.

**What is FOMO actually doing?** It is a fully convolutional
architecture that outputs a heatmap of object centroids. It trades
bounding-box precision for a ~30× reduction in model size — the
difference between "won't run on this MCU" and "runs at 30 FPS on this
MCU".

## Contributing

This hub is a living document.

**Adding a workshop.** From this repo root:

```bash
pip install pyyaml questionary   # first time only
git pull                         # bring the hub up to date first
python workshop_init.py
```

The tool refuses to run if your local hub is behind `origin` — otherwise
you would silently overwrite catalog rows someone else just added.
Answer the prompts (arrow keys, mostly). The tool creates a new
`workshops/workshop-<slug>/` subdirectory with `workshop.yaml`, a
scaffolded `README.md` (with your learning goals and materials
pre-filled), `docs/notion-page.md`, `slides/README.md`, and `src/`. It
then rebuilds the two catalog tables above from every
`workshops/workshop-*/workshop.yaml` in the repo.

Commit from the hub root:

```bash
git add workshops/workshop-<slug> README.md
git commit -m "Add workshop: <title>"
```

**Editing an existing workshop.** Edit
`workshops/workshop-<slug>/workshop.yaml`, then from inside that folder
run:

```bash
python ../../workshop_init.py --regenerate
```

This rewrites the metadata block of the workshop README (between
`<!-- workshop-init:start -->` and `<!-- workshop-init:end -->`) and
refreshes the hub catalog. Content outside that marker block is left
alone.

**Rebuilding only the hub tables.** From anywhere in the repo:

```bash
python workshop_init.py --refresh-hub
```

**Delivered a workshop using Edge Impulse?** Add an entry with the tool
and share the folder with the DevRel team. Missing slides / video
links / photos? Open a PR against the corresponding workshop folder.
