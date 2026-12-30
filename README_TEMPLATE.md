# README template

The canonical section order and contents for `README.md` and the user guides in `docs/`.
Keep both in this shape so releases and feature additions land in predictable places.

`README.md` is the getting-started page: what the integration is, what's new, what you
need, how to install it and what the setup wizard asks. Everything a user looks up later
(field-by-field configuration, sensors, actions, examples, troubleshooting, tools, the
release history) lives in a user guide under `docs/`, linked from the README's
**Documentation** section.

Sections are listed top-to-bottom in the order they must appear. **Required** sections
always exist; **Optional** sections appear only when relevant (and keep their slot in the
order when they do). Separate every top-level README section with a `---` horizontal rule.

---

## README section order at a glance

| # | Section | Heading | Required? |
|---|---|---|---|
| 1 | Title, badges & elevator pitch | `# <Name>` | Required |
| 2 | Contents | `## Contents` | Required |
| 3 | Why this exists | `## Why this exists` | Required |
| 4 | What's new | `## 🆕 What's new in vX.Y.Z` | Required |
| 5 | Prerequisites | `## Prerequisites` | Required |
| 6 | Installation | `## Installation` | Required |
| 7 | Configuration | `## Configuration` | Required |
| 8 | How it works | `## How it works` | Required |
| 9 | Documentation | `## Documentation` | Required |
| 10 | Roadmap | `## Roadmap` | Optional |
| 11 | Compatibility | `## Compatibility` | Required |
| 12 | License | `## License` | Required |

---

## 1. Title, badges & elevator pitch — *Required*

- `# <Integration name>` as the H1.
- **Badge block**, two rows, in this order:
  1. Status/meta shields (`style=for-the-badge`): HACS, GitHub Release, installs,
     license, commit activity, maintenance year, quality scale.
  2. Workflow status badges: Tests, Validate, hassfest, Security.
- One-sentence **value proposition** linking the base integration.
- An **`It adds:`** bulleted feature list — each bullet **bold lead-in** + plain-English
  benefit (History storage, Automatic panel tuning, Adaptive dampening, Multi-site,
  Flexible inputs, Curtailment-aware…).
- A closing **call-out** for the headline differentiator (e.g. "No extra Solcast API calls").

## 2. Contents — *Required*

A nested list of the README's `##` and `###` headings, linked by anchor. It lists the
README only; the guides are listed in the Documentation section.

## 3. Why this exists — *Required*

The motivation / problem statement. Two or three short paragraphs: what changed in the
world (e.g. Solcast discontinued free PV Tuning), what this restores, and why the result
can beat the thing it replaces. No tables, no config detail.

## 4. What's new in vX.Y.Z — *Required*

- Preceded by `<a id="whats-new"></a>`, since the emoji makes GitHub's own anchor awkward.
- Heading carries the **current release version** and the 🆕 emoji.
- 1–2 paragraphs in plain language describing the headline change for **this** release only,
  then a short bulleted list.
- Include an **"Upgrading?"** note when behaviour or migration affects existing users.
- Close with links: `[CHANGELOG](CHANGELOG.md#…)` · `[release notes](…/releases/tag/vX.Y.Z)`
  · `[earlier releases](…/docs/release-history.md)`.
- **Update this every release** (see the release-doc-sync rule) — version in the heading,
  body, and the release-notes link must all match the new tag. The text it replaces moves to
  the top of `docs/release-history.md` as a `What landed in vX.Y.Z` block (see below).

## 5. Prerequisites — *Required*

Numbered `### N. <topic>` subsections covering everything needed before install, in
dependency order. For this project:

1. **Base integration** — the hard dependency and any one-property/one-DB limits.
2. **Generation / export sensors** — accepted input kinds (energy counter preferred,
   power helper fallback), the "don't use a raw instantaneous sensor" ⚠️ warning, and a
   collapsible `<details>` block with the `mean_linear` helper YAML.
3. **History storage** — what it powers and that it's zero-config / on by default.
4. **Weather & irradiance** — the keyless default source (Open-Meteo), what it supplies,
   the optional legacy alternative (OWM), and how to verify it's working.

Use `<details><summary>…</summary>` for long optional snippets so the section stays scannable.

## 6. Installation — *Required*

- Dashboard screenshot up top (`images/dashboard.png`).
- `### HACS or Marketplace (recommended)`: numbered steps for both (the Marketplace from
  Home Assistant 2026.11, HACS before it), plus how to get beta versions.
- `### Manual` numbered steps, and a closing note on runtime deps (stdlib storage, numpy
  ships with HA).
- `### Removing the integration`: the steps, and what is deliberately left behind.

## 7. Configuration — *Required*

- Entry-point sentence (Settings → Devices & Services → Add Integration → …), and how many
  wizard steps there are and which are conditional.
- A numbered list with **one line per wizard step**: its name in bold and what it is for.
- A link to the configuration reference (`docs/configuration.md`), which holds every field.
  No field tables or screenshots here.

## 8. How it works — *Required*

- Bulleted explanation of each core behaviour (PV tuning, adaptive dampening,
  curtailment handling), in plain language with the *why*, not code detail.
- Link out to `DESIGN_DOCUMENT.md` for the deep maths/model.
- `### Solcast PV Forecast's own automatic dampening`: the one conflict a user must resolve
  before dampening works, so it stays in the README. Release notes link to its anchor.

## 9. Documentation — *Required*

- One line saying the README covers getting started and the guides cover the rest, linking
  `docs/README.md`.
- A line of `<a id="…"></a>` anchors for every heading that used to live in the README
  (`sensors`, `services`, `examples`, `troubleshooting`, `known-limitations`,
  `standalone-tools`, `going-back-to-an-older-version`, `backfill-irradiance`,
  `home-assistant-quality-scale`), so old links to `README.md#…` land here. Never remove one.
- A `| Guide | What's in it |` table with one row per user guide, in the order listed under
  *User guides* below. `docs/README.md` carries the same table.

## 10. Roadmap — *Optional*

Short bulleted list of planned/in-progress work with status, linking
`DESIGN_DOCUMENT.md#roadmap` for the full plan. Drop the section if there's nothing public to promise.

## 11. Compatibility — *Required*

`| Component | Version |` table: Home Assistant min version, Python, storage, any key
runtime dep (numpy) and the checked Solcast PV Forecast range. Keep versions aligned with
`manifest.json` / `hacs.json`. **Keep it in the README:** `tools/check_base_contract.py`
reads the `4.5.2 to 4.7.0 checked` range from this table.

## 12. License — *Required*

One line naming the license and linking `LICENSE`.

---

## User guides (`docs/`)

Every guide opens with `# <Title>`, then the line
`← [Back to the README](../README.md) · [All guides](README.md)`, then (where useful) one
sentence on what it covers. Its sections are `##`, their subsections `###`.

| File | Title | Holds |
|---|---|---|
| `docs/README.md` | Documentation | The index: the user guides table, then the design notes (specs and write-ups from development, for contributors) |
| `docs/configuration.md` | Configuration reference | `## Step N — <name>` per wizard step, then `## Multi-site` (the three metering topologies) |
| `docs/entities-and-actions.md` | Entities and actions | `## Sensors`, `### Per-site sensors (multi-site only)`, `## Services`, `## Where entities read *unavailable* vs *unknown*` |
| `docs/examples.md` | Examples | One `##` per example (automations, checks, debug logging) |
| `docs/troubleshooting.md` | Troubleshooting and known limitations | `## Troubleshooting`, the base integration's granular dampening setting, `## Known limitations` |
| `docs/sharing-data.md` | Sharing data in an issue | What each file reveals, `## Clean the files`, `## Get the files`, what to send for curtailment, `## Issue template` |
| `docs/tools.md` | Standalone tools | The tools in `tools/`, `## Going back to an older version`, `## Backfill irradiance` |
| `docs/release-history.md` | Release history | One collapsed `What landed in vX.Y.Z` block per earlier release, newest first |
| `docs/quality-scale.md` | Home Assistant quality scale | The self-assessment against Home Assistant's quality checklist |

### Configuration reference

- One `## Step N — <name>` section per wizard step. **Each step leads with a screenshot of
  that wizard page**, then a **field table** (`| Field | Default | Description |`, drop the
  Default column where it doesn't apply).
- Mark conditional steps in the heading (e.g. "(multi-site only)").
- End a step with any operational ⚠️/heads-up call-outs (e.g. disable the base's auto-dampening).

Keep step numbers and field names in lockstep with `config_flow.py`/`strings.json`.

Screenshots are named `config-stepN-<slug>.png` under `images/` and referenced as
`../images/…` from the guide:

```markdown
## Step 1 — Site & System
![Step 1 — Site & System](../images/config-step1-site.png)

## Step 2 — Storage
![Step 2 — Storage](../images/config-step2-storage.png)

## Step 3 — Weather & Irradiance
![Step 3 — Weather & Irradiance](../images/config-step3-weather.png)

## Step 4 — Battery Storage
![Step 4 — Battery Storage](../images/config-step4-battery.png)

## Step 5 — PV Tuning & Dampening
![Step 5 — PV Tuning & Dampening](../images/config-step5-tuning.png)

## Step 6 — Per-site sensor mapping (multi-site only)
![Step 6 — Per-site sensor mapping](../images/config-step6-sites.png)
```

### Entities and actions

- `## Sensors`: one `| Sensor | Unit | Description |` table of every property-wide entity.
  Note diagnostic-only entities and any that stay unavailable until configured.
- `### Per-site sensors (multi-site only)`: the same for the per-array entities, each row
  starting with the literal `` `<array>` `` placeholder.
- **Keep both headings exactly as written.** `tests/test_sensor.py` reads the first table
  under each and fails unless it matches the sensor names in `strings.json` in both
  directions.
- `## Services`: one `| Service | Description |` table of every registered action
  (`<domain>.<action>`). Keep in sync with `services.yaml` / `__init__.py`.

### Release history

At each release, the README's previous "What's new" text moves to the top of this guide,
unchanged apart from its heading, inside:

```markdown
<details>
<summary><b>What landed in vX.Y.Z</b></summary>

…the previous What's new text…

</details>
```

---

## Conventions

- **Links from the README into `docs/` are full GitHub URLs**
  (`https://github.com/JimboHamez/ha_solcast_solar_enhanced/blob/main/docs/<guide>.md#<anchor>`),
  because HACS and the Marketplace show the README inside Home Assistant, where a relative
  path may have nothing to resolve against. **Links inside `docs/` are relative**:
  `configuration.md#…`, `../README.md#…`, `../CHANGELOG.md`, `../images/…`.
- **Sensor names are written exactly** in prose: `tests/test_sensor.py` flags a bold or
  italic span in the README or any user guide that is a shortened or wrongly cased name.
- **Horizontal rules** (`---`) separate every top-level (`##`) README section.
- **Tables** for any field/sensor/service/version reference list; prose for concepts.
- **Bold lead-ins** on feature and explanation bullets.
- **Call-outs**: `> ⚠️` for warnings, `> **Heads up:**`/`> **Note:**` for advisories.
- **Collapsible `<details>`** for long optional snippets (helper YAML, etc.).
- **Images** live in `images/`: `dashboard.png` for the hero shot and
  `config-stepN-<slug>.png` for each wizard step. Every wizard step carries a screenshot.
- **Plain language first** — defer maths and internals to `DESIGN_DOCUMENT.md`.
- **Release sync**: on every release update the version-bearing bits (badges resolve
  automatically; the "What's new" heading/body/link do not), move the previous "What's new"
  into `docs/release-history.md`, and re-check the sensor, action, configuration and
  Compatibility tables against the code.
