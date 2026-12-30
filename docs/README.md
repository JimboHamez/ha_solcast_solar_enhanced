# Documentation

← [Back to the README](../README.md)

## User guides

| Guide | What's in it |
|---|---|
| [Configuration reference](configuration.md) | Every field of the setup wizard with its default, and how multi-array systems are metered |
| [Entities and actions](entities-and-actions.md) | Every sensor and per-array sensor, the actions, and when a sensor reads *unavailable* or *unknown* |
| [Examples](examples.md) | Automations and checks: run a heavy load when the forecast is trusted, re-tune after a change, see the dampening in effect, debug logging |
| [Troubleshooting and known limitations](troubleshooting.md) | The diagnostics download, common problems, the base integration's granular dampening setting, and what this integration can't do |
| [Sharing data in an issue](sharing-data.md) | What to send with a problem report, how to anonymise it, and an issue template |
| [Standalone tools](tools.md) | Tuning outside Home Assistant, backfilling irradiance, and going back to an older version |
| [Release history](release-history.md) | What each earlier release brought |
| [Home Assistant quality scale](quality-scale.md) | How the integration measures up against Home Assistant's quality checklist |

## Design notes

Specs and investigation write-ups from development, for contributors. The current design is in the [design document](../DESIGN_DOCUMENT.md).

- [v1.10.0b10 — live verification checklist](b10-live-verification.md)
- [Community reply — discussion #65, multi-site setup never reached the sites step](community-reply-discussion-65-multisite-fix.md)
- [Bug: shading dampening measures actual against its own dampened forecast](issue-50-dampening-feedback-loop.md)
- [Spec: Topology-aware per-site sensor mapping](multisite-topology-spec.md)
- [Spec: Per-site array config (page-per-site) — orientation, capacity, measurement](per-site-orientation-spec.md)
- [Spec: Per-site shading-aware dampening (item 2)](per-site-shading-dampening-spec.md)
- [Spec: Short-horizon local PV decision support for load scheduling (item 3)](short-horizon-nowcast-spec.md)
