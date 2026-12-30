# Changelog

All notable changes to this project are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- **Shadow mode** (Step 5, off by default): calculates dampening every 6 hours and keeps the sensors updated, but
  sends nothing to Solcast PV Forecast. Use it to compare this integration's factors with another correction, such
  as Solcast PV Forecast's automatic dampening, which can stay on without raising a repair issue. Until now, turning
  **Auto dampening** off stopped the calculation as well. The dampening sensors carry a `shadow_mode` attribute, and
  so does the diagnostics download. Factors already sent stay in use until you clear them: see the README.

### Changed

- The notice about Solcast PV Forecast's automatic dampening now offers shadow mode as a third choice, and the tilt
  notice no longer says dampening is being pushed when it may not be.

## [1.16.1] - 2026-12-30

> Patch. A restart, or an input pointed at a different energy counter, no longer spoils a half-hour of history.
> Tuning and dampening are otherwise unchanged, and nothing in the database changes.

### Fixed

- **A restart no longer spoils the half-hour it lands in.** Restarting or reloading in the second half of a slot
  stored that slot early, from an incomplete reading, and the complete one was then ignored. The slot is now left
  for its own update. A restart anywhere in a slot also no longer cuts short the energy-counter reading that
  covers it. Slots already stored are not changed.
- **Pointing an input at a different energy counter no longer books the difference between the two totals as one
  slot's output.** The stored starting point now remembers which entity it came from, and starts again when that
  changes. This covers generation, export, per-array, DC and battery-charge counters. The slot in which you swap
  may be stored as 0 or cover only the time since the swap. Changing the source inside the same template sensor
  keeps its entity ID, so that is not detected: use a new entity.

### Changed

- **The README is a quarter of its old length.** It now covers getting started: what the integration does,
  what's new, what you need, installing it and a one-line summary of each setup step. The rest moved, unchanged,
  into guides under `docs/`: the configuration reference, entities and actions, examples, troubleshooting and
  known limitations, standalone tools, the release history and the quality scale. The README's new
  **Documentation** section lists them, and links to the sections that moved still land there.
- **A guide to sharing data in an issue** (`docs/sharing-data.md`): what to send, what each file reveals, how to
  anonymise it, a database extract without your location, and an issue template. The troubleshooting guide called
  the diagnostics download safe to attach as it is and the database's location "approximate"; both are corrected.
- **The README and the repair notice now say that turning Auto dampening off stops the dampening calculation
  too**, not only the push, so the sensors that depend on it stop updating. The notice is corrected in every language.

## [1.16.0] - 2026-12-11

> Stable. Promotes `1.16.0b3` unchanged. A failed Open-Meteo request no longer stores the last reading as
> the current weather, and the half-hours an outage missed are filled back in; a first-time setup pre-fills
> inputs Home Assistant already knows; the export limit set here applies again when the base integration
> holds 0; and more record-only groundwork starts telling an inverter holding back apart from shading.
> **Tuning and dampening work as before**, except that the filled half-hours can count again.

Everything below shipped in `1.16.0b1` to `1.16.0b3`; those entries are kept intact underneath and have the
full detail. This entry is the summary for anyone upgrading from **1.15.0**.

- **Weather that can't go stale** (b1). Without an OpenWeatherMap key, a failed Open-Meteo request now reads
  as unknown instead of leaving the last reading in place. The next request that succeeds fills every
  daylight half-hour of the last 48 hours stored without irradiance, and a timeout, connection error or
  server error is retried once.
- **A first-time setup pre-fills inputs Home Assistant already knows** (b1): the Energy dashboard's solar
  and grid sensors, and a Fronius inverter's MPPT sensors. Options and Reconfigure never pre-fill.
- **The export limit set here applies again when the base integration holds 0** (b2), its default until a
  limit is set there. A limit above 0 in the base still takes precedence.
- **A repair issue when the base's automatic dampening blocks the push** (b2), and the push goes out on the
  first update after it is turned off. The README lists the Solcast PV Forecast versions this integration
  is checked against (4.5.2 to 4.7.0).
- **Export-hold step counts, record-only** (b1): `gen_steps`, `held_steps`, `regulated_steps` and
  `cut_steps` each half-hour, from two optional Step 1 inputs (grid power and generation power), with a
  toggle for a grid sensor that reads export as positive. Nothing reads them yet.
- **The voltage model judges every tracker, per inverter, and trains on strings of different lengths**
  (b1, issue #109).
- **The per-slot sample work runs off Home Assistant's event loop** (b1).
- **No `DeviceInfo` deprecation warning on Home Assistant 2026.12** (b3). The old way stops working in
  2027.12.
- **`tools/backfill_irradiance.py`** reads the same 15-minute data the integration collects by default, and
  `--weather` fills cloud cover and temperature too (b1).

> **Coming in 1.17.0: the database compacts itself.** If your store still writes both formats (you
> upgraded from 1.14.0 or earlier and haven't run `compact_database`), 1.17.0 compacts it at the restart
> that installs it, after the same check `compact_database` makes: the last seven days must agree in both
> formats. If they don't, it stays as it is and logs why. To compact now, run the `compact_database`
> action. After compacting, going back to 1.14.0 needs `tools/downgrade_v2.py`.

Upgrading from 1.15.0 needs no migration: the new columns are added at start-up, and going back to 1.15.0
leaves them in place, unread.

## [1.16.0b3] - 2026-12-11

**Beta: no more `DeviceInfo` deprecation warning on Home Assistant 2026.12.** One fix on top of 1.16.0b2,
which is otherwise unchanged. Drop-in over 1.16.0b2, 1.16.0b1 or 1.15.0, with no database change.

### Fixed

- **No more deprecation warning about `DeviceInfo` on Home Assistant 2026.12.** Home Assistant 2026.12 made
  `DeviceInfo` a dataclass and logs a warning when an integration unpacks one, which the main device's
  registration at start-up did. It would have stopped working in 2027.12. The device is now registered
  with its fields passed one by one, which works the same on every supported version from 2026.8.

### Internal

- **A daily check against the newest Solcast PV Forecast release.** `tools/check_base_contract.py` reads a
  checkout of the base integration's source and checks the parts of it this integration relies on: its
  rooftop sensors' attributes, the detailed forecast's attribute and slot keys, the `query_forecast_data`
  action's fields and data-only response, the `set_dampening` action's fields and the per-site switch it
  flips, the option keys read beside it, the `all` key and the runtime path to the dampening table. It
  then compares the release with the range the README lists as checked. A scheduled workflow runs it
  every morning, so a change to any of those, or a release not yet listed, shows up the day after it
  ships. It parses the source without running it and needs only Python. Against the real releases,
  4.5.2 to 4.7.0 pass and 4.4.x fails, since per-site dampening came later. It is not a merge gate.

## [1.16.0b2] - 2026-12-05

**Beta: the export limit set here applies again when the base integration holds 0, and a repair issue says
when the base's own automatic dampening blocks ours.** Two changes on top of 1.16.0b1, which is otherwise
unchanged. Drop-in over 1.16.0b1 or 1.15.0, with no database change.

### Added

- **A repair issue when the base's automatic dampening blocks the push.** While Solcast PV Forecast's
  automatic dampening is on, it refuses `set_dampening` from any other integration, so nothing this
  integration measures reaches the forecast. That used to show only as one warning in the log. It now raises
  the `base_auto_dampening` repair issue, which explains the two ways out: turn automatic dampening off
  there, or turn **Auto dampening** off here. It clears by itself once either is done. Translated into all
  11 languages.

### Fixed

- **A base integration left at its default export limit no longer hides the limit set here.** The base
  stores a site export limit of 0 until you set one, and it accepts a limit only together with an export
  sensor. Solcast Enhanced took that 0 as the limit in force, so the grid export limit on its own Tuning
  step was ignored. Every half-hour was then stored with the limit unknown, and tuning and dampening
  stopped telling an export cap from shading. A 0 in the base now counts as not set, so the limit set
  here applies. A limit above 0 in the base still takes precedence.

### Changed

- **A push the base's automatic dampening blocked goes out as soon as it can.** Turning it off empties the
  base's dampening table, so the forecast ran with no dampening at all until this integration's next
  six-hourly run. The first half-hourly update after it is turned off now pushes straight away.
- **The README lists the Solcast PV Forecast versions this integration is checked against** (4.5.2 to
  4.7.0) and the four parts of it this integration relies on, and says plainly that the base's automatic
  dampening and this integration's can't run together.

### Internal

- **A test pins how a first-time setup reads the Energy dashboard's grid power when it is set as two
  sensors** (import and export) **or as one inverted sensor.** Home Assistant then builds a grid power sensor
  of its own, positive while importing, and records it as the grid's power sensor. The suggestion has to
  offer that one, never a sensor it is built from. The code already did; the test runs Home Assistant's own
  Energy manager, so a change on its side fails the build.
- `tools/backfill_irradiance.py`: Semgrep's dynamic-URL warning on its two Open-Meteo requests is suppressed
  in the source, with the reason. Both URLs are a fixed https Open-Meteo address with encoded coordinates and
  dates, and the tool never runs inside Home Assistant.

## [1.16.0b1] - 2026-12-03

**Beta: missed weather filled back in, inputs suggested on first setup, and more record-only groundwork for
telling an inverter holding back apart from shading.** Tuning and dampening work as before. The one
difference is that half-hours stored without irradiance during an Open-Meteo outage get it back, so they
can count again. Drop-in over 1.15.0: the new columns are added at start-up without a migration, and going
back to 1.15.0 leaves them in place, unread. Thanks to @guiguan for two voltage-model bugs found on a
three-string inverter (issue #109).

> **Coming in 1.17.0: the database compacts itself.** If your store still writes both formats (you
> upgraded from 1.14.0 or earlier and haven't run `compact_database`), 1.17.0 compacts it at the restart
> that installs it, after the same check `compact_database` makes: the last seven days must agree in both
> formats. If they don't, it stays as it is and logs why. To compact now, run the `compact_database`
> action. After compacting, going back to 1.14.0 needs `tools/downgrade_v2.py`.

### Added

- **Export-hold step counts, from two new optional inputs on Step 1: grid power and generation power.**
  While an export limit holds (a fixed limit, zero export or a network operator's dynamic limit), the
  inverter follows the house: a load step moves generation and leaves net power where it was. Free
  running, a generation step is the sky changing and lands on the grid. Each half-hour now records
  (`slot_property`, record-only):
  - `gen_steps`: generation steps of at least 300 W between 30 s time-weighted means. Windows are compared
    every 5 s, so a step counts the same wherever it falls, at most one per 30 s;
  - `held_steps`: those net power absorbed (moved by at most a quarter of the step). This needs only the
    two power readings, so it works on string inverters and microinverters alike, and never needs to
    know the limit;
  - `regulated_steps`: held steps where every DC tracker's voltage also moved at least 1% against power.
    A battery or a solar-surplus EV charger can hold net power too, but it leaves the trackers on their
    maximum power point;
  - `cut_steps`: drops net power did *not* absorb, with every tracker's voltage up at least 5%: a
    generation cap or trip rather than an export hold. A cut is judged against a window ending 30 s
    before the step, the slowest limiter response any grid code we found allows, so a limiter settling
    back to its limit after a load drop is not counted. A step in a slot's first 90 s or last 60 s can't
    be judged a cut.

  The last two need DC voltage and read `-1` without it. Generation comes from the generation power
  sensor when set, else from the MPPT trackers (V × I). New `gate_flags` bits: 11 `NET_SERIES` (both power
  series were there) and 12 `GEN_SENSOR` (generation came from the sensor). Replayed on the owner's 1 Hz
  history, slots pinned at a 5 kW limit held 53% of their steps, against about 4% free running. An energy
  counter is refused for either input, since it can't resolve a 30 s step, and a repair issue says when
  either updates more slowly than once a minute, judged over six daylight slots.
- **Grid power sensor reports export as positive** (Step 1, off by default). Grid power is taken as
  positive while importing, Home Assistant's and the Energy dashboard's convention. Turn this on for a
  sensor that reads the other way. Only the cut count uses the sign. Translated into all 11 languages.
- **A first-time setup pre-fills inputs Home Assistant already knows.** Two sources, in order of trust:
  - **The Energy dashboard.** Its solar production counter becomes the PV generation sensor and its grid
    export counter the PV export sensor. Its grid and solar *power* sensors fill the two power inputs
    above; Home Assistant has already turned grid power into "positive while importing", whatever the
    sensor's own sign.
  - **The Fronius integration's DC sensors**, matched by unique id: MPPT 1 is `voltage_dc`/`current_dc`
    and MPPT 2 the `_2` pair. On a multi-array system they are offered on the first array in the per-array
    step. Nothing is offered when several Fronius inverters report DC data.

  Tariff and daily meters are never offered as counters, since they count only part of the time. A meter
  created in the UI is traced back to the sensor it meters; one defined in YAML can't be, so that field is
  left empty. Two solar sources with different counters are taken to be two arrays, and no property-wide
  counter is offered. A suggestion only fills an empty field on a first-time setup: the options flow and
  Reconfigure never suggest, clearing a suggested field leaves it empty, and entity names are never used,
  because entity ids follow the install's language and users rename them.

### Fixed

- **A failed Open-Meteo request no longer stores the last reading as the current weather.** With no
  OpenWeatherMap key, Open-Meteo is the cloud and temperature source, and a failed request left the
  previous values in place for every slot of the outage: a live store had 13–18 Nov 2026 at 96% cloud and
  11.5 °C all day, when 18 Nov was mostly clear and reached 19 °C. A failed request now reads as unknown,
  the same as a failed OpenWeatherMap fetch: the Weather Temperature and Cloud Cover sensors go
  unavailable, and the slot is stored as 100% cloud so it can never pass as clear.
- **Half-hours missed while Open-Meteo was unreachable are filled in.** Each request already returns past
  data, so the next one that succeeds fills every daylight half-hour of the last 48 hours that was stored
  without irradiance, at no extra request. Cloud cover and temperature are filled too when Open-Meteo is
  the weather source. A row that already has irradiance is never touched. For older gaps, run
  `tools/backfill_irradiance.py --weather` on a copy of the database.
- **A request that times out is tried once more.** A timeout, a connection error or a server error (5xx)
  is retried after 5 s. A 4xx reply is not, since it would fail the same way again.
- **The per-slot sample work no longer runs on Home Assistant's event loop.** Converting the slot's
  recorder states (about 12,000 a half-hour with 1 Hz inputs), the DC and export reductions and the
  off-MPP walk ran on the loop since 1.15.0: about 21 ms per daylight slot on an Intel i5, an estimated
  100–170 ms on a Raspberry Pi 4, during which automations and the UI waited. All of it now runs in the
  executor beside the slot gate. A failure while preparing the gate's inputs now leaves that slot's gate
  columns unknown rather than abandoning the update.
- **Every tracker on the inverter is now judged** (issue #109). The property's trackers were capped at
  two, so on a three-MPPT inverter the third string never reached the voltage model, the step counts'
  voltage check or their DC fallback for generation. The cap now applies only to the two stored
  `dc_voltage`/`dc_current` column pairs. The voltage model also runs per inverter, as `dc_offmpp_min`
  already did, and the property row takes the worst inverter.
- **The voltage model trains on strings of different lengths** (issue #109). Its bypass-shading test
  rejected any sample where the trackers sat more than 5% apart in raw volts. Strings of different
  lengths sit 20–35% apart, so every sample failed and the model never trained (`n = 0` on the reporter's
  three-string system). Each tracker is now judged against its own reference: the model's prediction
  once it is ready, before that the tracker's usual share of the slot voltage over its last 48 slots. That
  share is kept in memory, so a model that is not yet ready waits three slots after a restart before it
  trains. A string shaded 15% below its own normal is still rejected.

### Changed

- **`tools/backfill_irradiance.py` reads the same 15-minute data the integration collects**
  (`--source forecast`, the new default), averaged over each half-hour exactly as live. Against what a
  live install stored, its GHI error was 54 W/m², against 87 W/m² for the ERA5 hourly archive it used
  before, which is still available as `--source archive`. A new `--weather` flag also replaces cloud
  cover and temperature on the rows it fills, for installs where Open-Meteo is the weather source.
- **Documented how to read the history store yourself and what `dc_offmpp_min` holds** (issue #109). The
  `slot_property` and `slot_site` tables keep scaled integers, so a raw `dc_offmpp_min` of 1752 is 17.52
  minutes; the `slot_rows` view returns every column in its normal units. Off-MPP minutes at dawn and
  dusk, when the strings sit near open circuit, are expected and kept on purpose.

## [1.15.0] - 2026-11-09

> Stable. Promotes `1.15.0b3` with one fix, for a rare way back to 1.14.0 (below). The history database
> moves to a format about a quarter of the size, migrated automatically with a backup; the Battery Storage
> step is tidied and reads W sensors and sign correctly; and new record-only measures start building the
> history a later release needs to tell inverter curtailment apart from shading. **Tuning and dampening
> results are unchanged.**

Everything below shipped in `1.15.0b1` to `1.15.0b3`; those entries are kept intact underneath and have the
full detail. This entry is the summary for anyone upgrading from **1.14.0**.

- **A much smaller history database** (b3). Values that are the same for the whole property are stored
  once per half-hour, every value as a scaled integer, and empty night half-hours are not written. On the
  reference store: 4.25 MB before, 0.59 MB once compacted, about 1.6 MB a year.
- **The upgrade migrates your history automatically, and checks it** (b3). It backs the database up first
  (`solcast_solar_enhanced.db.pre-v2.bak`), copies in one transaction, verifies the copy and rolls back on
  any mismatch. Both formats are written until you run the new **`compact_database`** action, so 1.14.0
  can be reinstalled with its full history until then. A new install starts compact.
- **A database written by a newer version is opened read-only** (b3), with a repair issue, instead of
  being changed by the older code.
- **Battery Storage step** (b1, discussion #104). Battery input is set up in one place, with help text.
  W sensors are converted to kW (they were stored 1000 times too large), discharge is never recorded as
  charge, a toggle handles batteries that report charging as negative, and a charge energy counter is
  accepted. Battery charge is display-only, so this does not change tuning or dampening.
- **Record-only groundwork for inverter curtailment** (b2, b3, issue #109). Optional grid voltage,
  inverter temperature and "inverter limited" sensors on Step 1; off-MPP minutes from the MPPT sensors;
  the export limit in force; how long all arrays dipped together or one alone; how long export sat at the
  limit; and a learned per-tracker voltage model. Nothing reads these yet.
- **Clearing an optional sensor** in the options flow or Reconfigure now sticks (b3).
- **`tools/downgrade_v2.py`** rebuilds the old table after compaction, and the history import and
  irradiance backfill tools work on a compact database (b3).

### Fixed

- **Going back to 1.14.0 from a compact database, then upgrading again, no longer stops recording.** On a
  new install, or after `compact_database`, 1.14.0 creates the old-format table without the columns added
  in 1.15.0b2. On the return, every half-hour then failed to save ("table solcast_data has no column named
  grid_v_max"), in both formats. The missing columns are now added at start-up. Going back to 1.15.0b2 was
  never affected, and the revert tests now run against the released 1.14.0 store as well as 1.15.0b2's.

## [1.15.0b3] - 2026-11-06

**Beta: a history database about a quarter of the size, and more record-only groundwork for telling
inverter curtailment apart from shading.** Tuning and dampening read the same values as before, through a
view, so their results are unchanged to within the stored precision. Thanks to @BJReplay for testing the
upgrade on a battery system before release.

### Changed

- **New storage format, about a quarter of the size.** The history moves into normalised tables. Values that
  are the same for the whole property (sun position, weather, irradiance, export, curtailment inputs) are
  stored once per half-hour instead of on every array's row, and every value is stored as a scaled integer.
  On the reference store: 4.25 MB before, **0.59 MB** once compacted, about 1.6 MB a year.
- **The upgrade migrates your history automatically, and checks it.** It first takes a backup
  (`solcast_solar_enhanced.db.pre-v2.bak`, next to the database), then copies inside one transaction,
  verifies each array's row count and output total against the old table, and rolls back on any mismatch.
  It skips itself, and carries on in the old format, if the database fails an integrity check or there is
  less than twice its size in free disk. It migrated real databases from four installs cleanly, the largest
  in under half a second.
- **Both formats are written until you compact,** so reinstalling 1.15.0b2 keeps working with its full
  history, and anything it records meanwhile is carried over when you come back.
- **Empty night slots are no longer written.** A half-hour is skipped when the sun is down and nothing was
  measured or forecast, on the system or on any array. No calculation reads these rows, and they were over
  half of the file. Twilight output and overnight battery export still keep a slot. The **Database
  Records** sensor now grows about half as fast.
- **A new install starts in the compact format** straight away, since there is no history to protect.

### Added

- **`compact_database` action.** Drops the old-format table once the last seven days agree in both formats,
  and reclaims the space. Your call, never automatic. Afterwards, `tools/downgrade_v2.py` rebuilds the old
  table if you need 1.15.0b2 again, and the backup is deleted 30 days after compaction.
- **A database written by a newer version is opened read-only.** HACS and the Marketplace let you install
  an older release over a newer one. If the database is newer than the installed version understands,
  nothing is changed or recorded, a repair issue says which version wrote it, and no dampening is sent to
  Solcast. Reinstalling the newer version clears it. Translated into all 11 languages.
- **Slot gate measures (record-only).** Each daylight half-hour records how long every array dipped at once
  (cloud), how long each array dipped while another did not (shade), how long export sat at the limit, the
  sample interval, and a `gate_flags` record of what could be measured. They are time-weighted, so any
  sensor sample rate gives the same answer, and a counter that did not tick in a slot reads 0 kW rather than
  "unmeasured". Nothing reads them yet.
- **A learned voltage model for inverter-side limiting (record-only).** It learns each MPPT tracker's normal
  voltage from temperature and irradiance and records how far above it each half-hour sat, the signature of
  an inverter holding back. The fixed off-MPP rule from 1.15.0b2 keeps running alongside for comparison.
- **Diagnostics** show the schema version, whether the old format is still written, the backup, the latest
  gate measures and the voltage model's training state.
- **`tools/downgrade_v2.py`**, and the history import and irradiance backfill work on a compacted store.
  All the `tools/` scripts run on plain Python again, from a checkout of this repository.

### Fixed

- **Clearing an optional sensor in the options flow, or in Reconfigure, now sticks.** An empty field is
  missing from what the form submits, so the old value stayed in the entry and the integration kept
  reading a sensor the user had just removed (for example a grid voltage or battery sensor). Every
  cleared entity field on the Site & System and Battery steps is now stored as empty.

## [1.15.0b2] - 2026-10-30

> Beta. Groundwork for telling inverter-side curtailment apart from shading (issue #109).
> Everything here is recorded only: nothing reads the new columns yet, so tuning and dampening are unchanged.

### Added

- **Optional curtailment inputs on Step 1:** a grid voltage sensor, an inverter temperature sensor and an
  "inverter limited" binary sensor. Each half-hour stores the grid voltage maximum and median, the
  inverter's peak temperature and the share of the slot the inverter reported holding its output down.
  Every row also records the export limit in force.
- **Off-MPP minutes per slot,** from the per-MPPT DC sensors you already map. A slot counts the time
  that every tracker on an inverter sat well above its operating voltage while drawing well below its
  operating current, judged in the same sample. That is how an inverter holding back looks. Cloud
  (current down, voltage held) and clipping (voltage up, current held) don't count, and neither do the
  few-second MPPT scans. The existing max-voltage / min-current columns can't make that distinction,
  because the two extremes can come from different moments. Thanks to @guiguan for the 5-second trace
  of a real event that this is built and tested on.

## [1.15.0b1] - 2026-10-29

> Beta. A tidier, correct Battery Storage step, from @BJReplay's write-up in discussion #104.
> Battery charge is display-only, so nothing here changes tuning or dampening.

### Changed

- **Battery input is set up in one place, with help text.** The averaged battery sensor moved from
  Step 1 to the Battery Storage step, which now explains each field, says what it is for, and labels
  the raw-sensor type in every language. The sensor keeps its value, so existing installs have
  nothing to re-enter. The pickers list only power sensors, plus energy counters for the charge-only
  sensor, instead of every entity. Thanks to @BJReplay for the write-up in discussion #104.
- **Internal: typed data models.** The records, results and site configuration passed between the
  store, the estimators and the coordinator are now `TypedDict`s (`models.py`), and the coordinator
  is `DataUpdateCoordinator[CoordinatorData]`. No behaviour change (#112).

### Added

- **Sensor reports charging as negative.** A toggle for batteries that report charging as negative,
  so nobody needs a template just to flip the sign. It applies to the averaged and net sensors.
- **A charge-only energy counter** (Wh/kWh) is accepted for the raw fallback and read as average
  power over the half hour, like the PV inputs.

### Fixed

- **W battery sensors are converted to kW.** A watts sensor was stored 1000 times too large.
- **Discharge is no longer recorded as charge.** Negative readings were clamped to zero before any
  sign convention applied, so a sensor that reports charging as negative stored its discharge as
  charging. The sign is now applied first. A sensor with an energy unit on a power field is ignored
  rather than read as kW.
- These were display-only: battery charge feeds neither tuning nor dampening.

## [1.14.0] - 2026-10-29

> Stable. Promotes `1.14.0b2` unchanged: the code is the beta with the version string bumped. Your
> Solcast PV Forecast hourly dampening values are no longer reset, and an **opt-in** sun-position
> dampening mode is added for arrays behind a hard horizon. It is **off by default**.

Everything below shipped in `1.14.0b1` and `1.14.0b2`; those entries are kept intact underneath and
have the full detail. This entry is the summary for anyone upgrading from **1.13.1**.

- **Hourly dampening you set by hand is kept** (b2). From 1.13.0, the first cycle reset Solcast PV
  Forecast's hourly values (`damp00…23`) to 1.0 whenever its granular dampening file was still
  empty, overwriting values tuned by hand without saying so. The reset is removed. Values already
  reset by 1.13.0 to 1.14.0b1 cannot be recovered by this release.
- **Sun-position dampening, opt-in** (b1, [#91](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/91)).
  *PV Tuning & Dampening → Sun-position dampening (sharp horizon, beta)* builds each half-hour's
  factor from records taken with the sun within a few degrees of the same place, in all weather,
  without the confidence hold-back. A sun position the history has not covered yet keeps the
  standard estimate. In a walk-forward replay it cut daily-total error by 36.5% on a hard-horizon
  array and 9% on soft morning shading, and was about 2% worse on an unshaded array. Turn it on only
  if an array has a sharp obstruction such as a building, a roofline or a tree line. The option keeps
  "beta" in its name while results from real installs come in.
- **Auto dampening says what it takes over** (b2). Its description now explains that it turns on
  Solcast PV Forecast's granular dampening and replaces each site's factors. Translated into all 11
  languages.
- **Now in the HACS default catalog** (b2). The install steps cover HACS on Home Assistant 2026.10
  and earlier, and the Marketplace that replaces it from 2026.11. Existing installs from the custom
  repository need no change.
- **README corrected, with a table of contents and an Installs badge** (b2 and after).

## [1.14.0b2] - 2026-10-21

> Beta, following the integration's acceptance into the HACS default catalog. Solcast PV Forecast's
> hourly dampening values are no longer reset, and the README covers installing from HACS or from
> Home Assistant's new Marketplace. The opt-in sun-position dampening from 1.14.0b1 is unchanged.

### Changed

- **Your Solcast PV Forecast hourly dampening values are no longer reset.** From 1.13.0, the first
  cycle reset the base's hourly values (`damp00…23`) to 1.0 whenever its granular dampening file was
  still empty. That was meant to clear the curve a single-site install was pushed through before
  1.13.0. But it could not tell that curve from values tuned by hand, so it overwrote those too,
  without saying so. The reset is removed, and this integration now writes the hourly values only in
  the fallback where it finds no Solcast site to push to. Values already reset by 1.13.0 to 1.14.0b1
  cannot be recovered by this release. Thanks to @frenck for spotting it in the HACS review.
- **Auto dampening now explains what it takes over.** The field description says that it turns on
  Solcast PV Forecast's granular dampening and replaces each site's factors. Dampening set by hand
  there, hourly values included, stops applying while it is on. Translated into all 11 languages.
- **Now in the HACS default catalog.** The README's install steps no longer add a custom repository
  first. They cover HACS on Home Assistant 2026.10 and earlier, and the Marketplace that replaces it
  from 2026.11. Existing installs from the custom repository need no change.
- **README corrected and given a table of contents.** It now says tuning fits tilt only, and how
  many records each stage needs: 10 to run, 50 for the orientation warning, and no fixed number to
  report a tilt. Tuned Tilt is described as reading *unknown*, not *unavailable*, and the sensor
  that carries `sun_position_slots` is named correctly. The README also lists the orientation-warning
  option and the third multi-site topology.

## [1.14.0b1] - 2026-10-18

> Beta, published for one install in particular
> ([#91](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/91)): a single array behind a
> hard horizon, where the shading edge is sharp. Adds an **opt-in** sun-position dampening estimator.
> It is **off by default**, and nothing changes until you switch it on.

### Added

- **Sun-position dampening** (*PV Tuning & Dampening → Sun-position dampening (sharp horizon, beta)*,
  off by default). It builds each half-hour's factor from past records taken with the sun in nearly
  the same place: within about 3° of elevation and 12° of azimuth, against the standard estimator's
  10° and 20°. It differs from the standard estimator in three ways:
  - **All weather.** One factor is applied to every day, so it is fitted to every day. It does not
    measure only the clear ones.
  - **No confidence blend.** The standard estimator holds a factor near 1.0, and no lower than 0.85,
    until it has seen enough clear records. In its place, a small prior pulls a thinly covered sun
    position toward neutral.
  - **Same safeguards.** It uses the same energy-weighted ratio against the undampened forecast,
    with the same clipping and export-curtailment exclusions.

  A sun position the history has not covered yet keeps the standard estimate. At high latitudes in
  winter the sun drops below anything recorded so far, and this keeps it at least as good as today.
  The **Dampening Hours with DB Data** sensor and each array's **Shading** sensor gain `estimator`
  and `sun_position_slots` attributes, and diagnostics carry `estimator`.

  Checked with a walk-forward replay. Each day's factors were rebuilt from earlier history only and
  scored against measured output:

  | Array | Half-hourly error vs standard | Daily-total error vs standard |
  |---|---|---|
  | Hard horizon (#91, 38 days, 60°N) | **−18.5%**, 95% CI excludes zero, 31/38 days better | **−36.5%** |
  | Soft morning shading (85 days) | −4.8%, CI excludes zero | −9.0% |
  | Unshaded (85 days) | +0.9%, CI spans zero | +2.1% |

  On an unshaded array it chases noise the confidence blend would smooth out, which is why it is
  opt-in. Turn it on only if an array has a sharp obstruction such as a building or a tree line.

### Changed

- The per-record clipping, clear-sky and export-curtailment logic in `shading_dampening.py` moved
  into shared helpers used by both estimators. The standard estimator's behaviour is unchanged.

## [1.13.1] - 2026-10-09

> Patch. Tested against Home Assistant **2026.10.0**. Nothing changes in how the integration
> behaves, and the minimum stays Home Assistant 2026.8.0.

### Changed

- **Tested against Home Assistant 2026.10.0.** The test harness pin moves to
  `pytest-homeassistant-custom-component` 0.13.371 (HA 2026.10.0) from 0.13.367 (HA 2026.9.4).
  2026.10 types config-flow form schemas as `probatio.Schema`. Our voluptuous schemas are already
  probatio schemas at runtime, because HA aliases `voluptuous` to probatio, so the config-flow
  form calls only needed a type-checker annotation. The minimum stays HA 2026.8.0. Nothing changes
  for users.

## [1.13.0] - 2026-10-08

> Stable. Promotes `1.13.0b1` unchanged: the code is the beta with the version string bumped.
> Dampening factors are pushed to Solcast **half-hourly** (48 a day) instead of hourly (24),
> and every push names a Solcast site, single-site installs included. Nothing needs
> reconfiguring.

Everything below shipped in `1.13.0b1`; that entry is kept intact underneath and has the full
detail. This entry is the summary for anyone upgrading from **1.12.0**.

- **Dampening is pushed half-hourly: 48 factors instead of 24.** The calculation has always run on
  48 half-hour slots; the push no longer averages each pair into one hourly factor, which blurred a
  shading edge that crosses partway through an hour
  ([#91](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/91)).
- **Every push names a Solcast site, single-site installs included.** Single-site installs move off
  the base's global hourly values, which are reset to 1.0 once on upgrade. The global hourly push
  remains only as a fallback when no Solcast site is discovered.
- **Factor-count checks ignore our own entries**, so pre-upgrade 24-factor entries cannot block the
  first 48-factor push. A site we don't manage that holds 24 makes us push 24 to match.
- **Current Hour Dampening reports the current half hour.** Its `hour`, `factor_first_half` and
  `factor_second_half` attributes are replaced by `period_start` and `period_minutes`; update any
  template that reads them. Diagnostics gain `pushed_factor_count`.

**Soak.** Run for six days (2–8 Oct) on a live two-array install, on base 4.5.2 and Home
Assistant 2026.9.4. The base's applied factor — its forecast divided by its undampened forecast,
both stored per half hour — shows identical half-hour pairs up to the upgrade and distinct ones from
the first dampened slot after it, on both arrays. It changed daily with no reversion to 1.0, so
the base never discarded its dampening file. The two arrays always differed, so no `all` entry was
shadowing them. The base's `solcast-dampening.json` held exactly the 48 factors per site that the
diagnostics report as pushed, slot for slot. Across the daylight-saving change on 4 Oct, the
curve moved about an hour later on the clock, as it should. No warnings or errors were logged. The
single-site reset of the base's hourly values was not exercised live (the soak install has two
arrays); it is covered by tests.

**Upgrading from 1.12.0?** Drop-in. Settings, history and entities are unchanged, and base 4.5.2
through 4.6.1 all accept half-hourly factors.

## [1.13.0b1] - 2026-10-02

> Beta. Dampening factors are pushed to Solcast **half-hourly** (48 a day) instead of
> hourly (24), and every push now names a Solcast site, single-site installs included.
> Nothing needs reconfiguring.
>
> Checked before release with a walk-forward replay of 74 days of a live two-array
> store. Each day's factors were rebuilt from earlier history only and scored against
> measured output. Half-hourly is never worse than hourly. The overall gain is small
> (0.4% on the shaded array). In the hours where the two half-hours genuinely differ
> it is about 6%. The measured shading curve is still fairly smooth between
> neighbouring half-hours, so this mainly removes a ceiling that a sharper shading
> estimate would otherwise hit.

### Changed

- **Dampening is pushed half-hourly: 48 factors instead of 24.** The calculation has always run
  on 48 half-hour slots, but the push averaged each pair into one hourly factor. Nothing recorded
  why. Averaging halves the contrast at a sharp shading edge that crosses within half an hour, such
  as a hard morning horizon going from about 10% to 90% of the forecast inside one hour
  ([#91](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/91)). Every supported base
  version accepts 48 factors (since 4.1.9).
- **Every push now names a Solcast site, single-site installs included.** A single-site install
  used to be dampened through the base's global hourly values (`damp00…23`). It is now pushed per
  site, like multi-site, so it gets the half-hourly resolution and never creates an `all` entry.
  An `all` entry would silently override every per-site entry if arrays were configured later.
  Without site groups, the property-wide curve goes to every Solcast site discovered. If none is
  discovered, the old global hourly push is kept as a fallback.
- **The first push after upgrading resets the base's leftover hourly values to 1.0** on a
  single-site install. They are ignored once the per-site factors take over, but would come back
  with a stale curve if granular dampening were ever cleared. The reset is made only while the
  base's granular file is still empty. The base deletes the file from a listener that runs later
  as a separate task, so on a populated file the reset could delete the per-site factors that
  follow it.
- **Factor-count checks ignore our own entries.** The base discards its whole granular file when
  sites disagree on factor count. Our own 24-factor entries from before this change are about to be
  overwritten, so they no longer count as a clash. Counting them would have blocked every 48-factor
  push for good. A site we don't manage that holds 24 (a hand-written entry, say) makes us push 24
  to match. Only other sites that already disagree among themselves still skip the push.
- **Current Hour Dampening now reports the current half hour**, matching what the base applies. If
  a target was pushed hourly (the fallback, or matching another site's entry), it reports the hour
  as before. The name is unchanged. The `hour`, `factor_first_half` and `factor_second_half`
  attributes are replaced by `period_start` and `period_minutes`. The *Dampening Hours with DB
  Data* `hour_NN_*` attributes are unchanged and remain an hourly summary. Diagnostics gain
  `pushed_factor_count`. A target now counts as pushed only when the base accepted it; a failed
  call used to be reported as pushed.
- **Wording to match.** The granular-dampening repair issue now says the factor-count check covers
  only sites this integration does not manage. That text is still English in every locale, as
  before. The *Run Dampening Update* action description now says half-hourly. It also no longer
  claims that without a database the action "falls back to base integration values". It never
  did: without history every factor is a neutral 1.0.
- **The test environment is pinned to a stable Home Assistant.** `requirements_test.txt` allowed
  any 0.13.x of `pytest-homeassistant-custom-component`, and that range resolved to the Home
  Assistant 2026.10.0b0 beta. That beta types config-flow form schemas as `probatio.Schema`, so
  strict mypy failed on this integration's voluptuous schemas even though the tests passed. It is
  now pinned to 0.13.367 (HA 2026.9.4). Nothing changes for users.

### Documentation

- **README Troubleshooting: how to share the database.** Disable the integration before copying
  `solcast_solar_enhanced.db`. The store runs in WAL mode, so a `.db`-only copy taken while it is
  running can be missing days of recent writes that are still in the `-wal` side-file. Disabling
  closes the connection, and SQLite merges the side-file into the `.db` when it does
  ([#91](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/91)).
  Do it just after :00 or :30 and re-enable before :15 or :45: the update that runs on re-enable
  snaps to the nearest half-hour, so a later one writes the next slot early from partial data.

## [1.12.0] - 2026-09-23

### Changed

- **Minimum Home Assistant is now 2026.8.0** (was 2026.5.4). That makes Python 3.14.2 the minimum
  too, because HA 2026.8 requires it. Each array's device now links to the main integration device
  by device id (`via_device_id`), which first exists in 2026.8.0. The old identifier-based
  `via_device` was deprecated in 2026.8, dropped from the `DeviceInfo` type in 2026.9, and stops
  working in 2027.8. The main device is now registered at setup, before the sensors load, so the
  arrays can look up its id. Existing devices and entities are kept, and nothing needs redoing.
- **Home Assistant API currency (checked against the current developer docs).** The config-entry
  update listener is gone. The options flow is now an `OptionsFlowWithReload`, and reconfigure
  already reloads through `async_update_reload_and_abort`. HA 2026.6 deprecated having a listener
  alongside those reload paths because the entry reloads twice, and it becomes an error in 2026.12.
  Stale array devices are now deleted with `async_remove_device`, replacing
  `async_update_device(remove_config_entry_id=…)`, which is deprecated now that a device belongs to
  a single config entry. The coordinator is handed its config entry explicitly instead of picking
  it up from a context variable. The sensor platform is typed with `AddConfigEntryEntitiesCallback`.
  Nothing changes for users.
- **Tests and CI run on Python 3.14 against current Home Assistant (2026.9.3).** HA releases after
  2026.2 require Python 3.14. On 3.13, the test harness quietly resolved to HA 2026.2.3, which is
  older than the 2026.5.4 minimum of the time. mypy now targets 3.14 too, because HA's own source uses 3.14-only
  syntax.

## [1.11.1] - 2026-09-17

### Fixed

- **Multi-site setup skipped the sites step on installs whose base integration predates HA 2026.4**
  ([discussion #65](https://github.com/JimboHamez/ha_solcast_solar_enhanced/discussions/65)).
  Site discovery kept a rooftop sensor only if its entity id contained `solcast`. The base's
  `RooftopSensor` has never set `has_entity_name`, so the id is whatever Home Assistant derived
  when the entity was first created: `sensor.<site>` on cores before 2026.4, and the device-prefixed
  `sensor.solcast_pv_forecast_<site>` only on 2026.4+. Ids persist in the registry, so a base added
  on an older core keeps the unprefixed form forever — every rooftop was dropped, discovery returned
  zero sites, and the wizard treated a two-array property as a single array with no sites step.
  Rooftops are now identified by the entity registry's `platform` (`solcast_solar`), independent of
  naming; the substring test survives only for states with no registry entry. Two tests pin it: an
  unprefixed registry-backed rooftop is discovered, and a foreign-platform sensor with `solcast` in
  its id and a `resource_id` attribute is rejected.

## [1.11.0] - 2026-09-17

> Stable. Promotes the seven-beta 1.11.0 line unchanged — the code is `1.11.0b7` with the
> version string bumped. A curtailment measurement fix for export-limited sites, a read-only
> shading map of your roof, a setup option for one-meter systems, and a guard against the
> mapping that silently turned dampening off.

Everything below already shipped across `1.11.0b1` … `1.11.0b7`; the per-beta entries are
kept intact underneath. This entry is the summary for anyone upgrading from **1.10.3**.

### Dampening accuracy — export curtailment is no longer booked as shading

- **Partial export curtailment was being recorded as shading**
  ([issue #86](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/86), b7). Both
  curtailment gates compared a *half-hour mean* export against a limit that only ever binds
  *instantaneously*: a slot capped for ten of its thirty minutes averages well under the limit
  and read as uncapped, while its output had been held down the whole time it was capped. The
  shortfall was booked as shading and pushed as a lower forecast — the direction the `[0, 1]`
  clamp cannot protect against. Every curtailment episode has two such shoulder half-hours by
  construction. Each half hour now also records the **peak** export (`pv_export_max`); where
  the peak reaches the limit the record contributes a neutral 1.0 instead of a penalty, and
  tuning excludes it on the same test. For an energy counter the peak is differenced over a
  five-minute minimum window, never between adjacent ticks. Forward-only: existing rows carry
  `0` ("unknown") and keep the previous behaviour, so the correction phases in. Validated live
  on an 8 kW / 5 kW-limit system: capped half hours read 5.00–5.03 kW peak against a
  3.7–4.9 kW mean, and midday slots the old code scored as 0.78–0.91 shading now read neutral.
  The Dampening sensor reports `hour_NN_export_capped` so a neutral hour can be told from an
  unshaded one.

### Shading — a sky map, read-only

- **Geometric shading advisory** (b3). The adaptive dampening measures shading by clock hour,
  which scrambles solar elevation across the season. The new **Shading Loss (Measured)**
  sensors — one for the property, one per configured array — read the same database in
  sun-position space: stored irradiance is transposed to the panel plane, split into beam and
  diffuse, and each beam-dominated record is inverted for the shadow transmission that explains
  it, on a 5°×15° elevation/azimuth grid. Reports the beam-attributable loss with the worst
  bearing and elevation, and whether the shadow is uniform (modellable) or bypass-diode
  (not). **Advisory only — never pushed, never changes your dampening factors.** Unreliable
  below ~15° elevation, flagged as `low_sun_uncertain` rather than hidden.
- **Per-tracker median DC current** (`dc_imed1/2`, b2) joins the median voltage, giving the
  advisory its mechanism classifier. The interval-*minimum* current was useless for shading —
  one passing cloud pins the slot near zero (56 of 67 live mornings unusable). Forward-only.
- **The whole-property DC row was permanently empty on multi-array systems** (b2) — the
  aggregate capture read only the flat single-inverter keys, which the sites step clears.
  Fixed; the per-array rows were always fine.

### Setup

- **A third measurement topology: "one combined meter, no per-array data"** (b4,
  [#77](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/77)). Systems that
  expose no per-string DC — a Tesla Powerwall 3 being the clearest case — could not complete
  the sites step at all. The property is tracked as a single aggregate, which is all a summed
  reading supports; hourly dampening still separates an east and a west array in time.
- **The same generation sensor on two arrays is refused** (b4). It used to be accepted — and
  pre-filled — and doubled every per-site ratio, which the `[0, 1]` clamp turned into no
  dampening at all with no warning. Now a form error; the field is no longer pre-filled in
  "each array has its own generation sensor" mode.
- **An array's DC share can span several MPPTs** (b1). The per-array DC field is a
  multi-entity picker, summed before apportionment. Entries with the old single `dc_sensor`
  key are still read.

### Quality

- README sensor tables are enforced by tests in both directions, two inexact sensor names
  corrected (b5); read-only opens of an older database no longer fail their queries (b7);
  `tools/differential_shading_fit.py` committed (b5).

**Upgrading from 1.10.x?** Drop-in. Existing entities keep their IDs; the database gains its
columns additively on first run. `pv_export_max` and `dc_imed*` are forward-only, so the
curtailment correction and the shading advisory build from the day you upgrade. If you run a
multi-array system, reopen **Configure** once to confirm each array points at its own sensor.

## [1.11.0b7] - 2026-09-13

> Beta. Fixes a measurement error that affects any site with an **export limit**
> — partial curtailment was being booked as shading. Sites with no export limit
> are unaffected. `1.11.0b6` was an unreleased soak build of this change; there
> is no b6 tag or release, and nothing that shipped ever wrote the faulty per-tick
> peak described below.
>
> Validated on a live 8 kW / 5 kW-export-limit system over two days before
> release: the recorded peak tops out at 5.03 kW and lands at 5.00–5.03 kW on
> every capped half hour while the mean export sat at 3.7–4.9 kW — exactly the
> shape this release exists to catch. Fifteen midday slots on an unshaded
> north-facing array that the previous code had scored as 0.78–0.91 shading now
> contribute a neutral 1.0.

### Fixed
- **Partial export curtailment was being recorded as shading (issue #86).** Both
  curtailment gates compared a *half-hour mean* export figure against an export
  limit that only ever binds *instantaneously*. A slot that was capped for ten of
  its thirty minutes averages out at well under half the limit and read as
  uncapped — while its measured output was held down by the capped portion. The
  dampening path then booked the shortfall as shading and pushed the forecast
  down, which is the harmful direction: the `[0, 1]` clamp that protects against
  ratios above 1 gives no protection at all here. Every curtailment episode has two
  such shoulder half-hours by construction, so a curtailing site mis-measured at
  least two slots a day.

  The integration now records the **peak** export over each half hour alongside the
  mean. Where the peak reaches the limit the interval was capped, and the forecast
  is clipped to the delivered output so the record contributes a neutral 1.0 rather
  than a penalty it did not earn; where the peak stayed below the limit nothing
  changes. Tuning excludes a capped record on the same test. On synthetic data for
  an unshaded 8 kW array behind a 5 kW limit, the pushed factor for a partly capped
  hour moves from as low as **0.73 to a correct 1.00**.

  The column is forward-only — the recorder keeps around ten days, so existing rows
  cannot be backfilled. They carry `0`, which means "unknown" and preserves the
  previous behaviour exactly, so the correction phases in as new data accumulates.

  For a cumulative energy counter — the recommended export input — the peak is
  derived from `Δenergy/Δt` over a **five-minute minimum window**, not between
  adjacent recorder samples. A counter is a staircase whose steps are its
  resolution, and the time between two adjacent ticks is reporting jitter rather
  than power: the first soak hours of the per-tick form read a 10 Wh tick logged
  0.33 s after the previous one as **108 kW on an 8 kW system**, and flagged 13 of
  the first 15 daylight slots as capped — which would have neutralised the shading
  measurement on nearly every sunny slot and excluded them from tuning. Windowing
  bounds the error to `resolution ÷ window` (0.12 kW for a 10 Wh counter) while a
  capped episode of five minutes or more still registers at the limit exactly.
  No released build ever wrote the per-tick form, so no stored data needs repair.

- **Read-only opens of an older database no longer fail their queries.** A
  read-only open cannot run the additive `ALTER` pass, so an older file genuinely
  lacks newer columns; naming one failed the entire query and returned no records
  rather than the "unknown" sentinel. This affected the `tools/` command-line
  analysers pointed at an archived database.

### Changed
- The Dampening sensor reports an `hour_NN_export_capped` attribute for any hour
  whose records were export-capped. On a curtailing site this is the answer to "why
  is this hour neutral?" — the records were capped, not unshaded.

## [1.11.0b5] - 2026-09-10

> Beta. **No functional change** — the integration behaves exactly as 1.11.0b4.
> Documentation corrections, a test that stops them recurring, and one analysis
> tool. If you are running b4, there is nothing here you need.

### Fixed
- **Two sensors were named inexactly in the documentation.** The troubleshooting and
  quality-scale sections referred to *MPPT DC Voltage* (the entity is **MPPT DC
  Voltage (max)**) and to *Dampening* (the entity is **Dampening Hours with DB
  Data**). Searching Home Assistant for either of the shortened names finds
  nothing, so anyone following those sections was sent looking for an entity that
  does not exist under that name.

### Internal
- **The documented sensor list is now enforced by tests.** Both README sensor tables
  are checked against the shipped translation keys in each direction — a documented
  name no sensor answers to, and a sensor nobody documented, both fail the build. A
  second check catches names written inexactly in prose. This class of error is
  invisible to review, which is why it survived this long.
- **The differential shading fit is now in the repository** as
  `tools/differential_shading_fit.py`. It fits shading by comparing two co-oriented
  arrays against each other rather than against the Solcast forecast, which removes
  the forecast's own error from the measurement. The code has quoted results from
  this method for some time without shipping the means to reproduce them; it now
  does. Advisory and offline — it reads the database and prints a report, and
  changes nothing.
- Documented why the cloud filter in `run_tuning` is inert on a default install: the
  clear-sky selection already happens in SQL via the clearness index, and the caller
  disables the second filter. Read on its own, the line looks like a live
  cloud-cover gate; it is the fallback for installs with Open-Meteo turned off.

## [1.11.0b4] - 2026-09-10

> Beta. Config-flow only. Adds a third measurement topology for systems with
> one combined meter, and refuses a mapping that silently disabled dampening.

### Added
- **A third measurement topology: "one combined meter, no per-array data."** Setups
  that report the whole system through a single sensor and expose no per-string DC —
  a **Tesla Powerwall 3** being the clearest case, since Tesla removed per-MPPT data
  from every consumer API, but also any single revenue meter — could not complete the
  per-site step at all: "one shared inverter" demands a DC sensor per array and
  refuses to continue without one ([#77](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/77)).
  The new option maps nothing and needs no other input; the property is tracked as a
  single aggregate, which is all one summed reading supports. Adaptive dampening is
  unaffected — the curve is per hour, so an east array dominating the morning and a
  west one dominating the afternoon are still separated in time. The per-array sensors
  and per-array tuning are what such a system cannot have.

### Fixed
- **The same generation sensor on two arrays is now refused instead of silently
  wrecking your dampening.** "Each array has its own generation sensor" accepted one
  shared entity mapped to every array — the natural move for a shared-meter install
  with nowhere else to go, and previously *pre-filled* for you. Each array then
  recorded the whole property's output, so every per-site actual/forecast ratio read
  far above 1, and the `[0, 1]` clamp on the pushed factors turned that into **no
  dampening at all** — on a Solcast install the push had already switched into
  granular per-site mode. Nothing warned. This is now a form error naming the fix.
- **The per-array generation field no longer comes pre-filled with the whole-system
  sensor** in "each array has its own generation sensor" mode, where that suggestion
  was the misconfiguration above. It is still pre-filled under "one shared inverter,
  split by DC", where every row is meant to carry that same shared entity.

## [1.11.0b3] - 2026-09-08

> Beta. Adds a read-only shading advisory. Your tuning, dampening and the
> factors pushed to Solcast are unchanged.

### Added
- **Geometric shading advisory — a sky map of where each array loses sun.** The
  adaptive dampening measures shading by clock hour and day-of-year, which scramble
  solar elevation, and then discards the overcast records that establish the
  unshaded baseline. This reads the same database in **sun-position space** instead:
  the stored Open-Meteo irradiance is transposed to the panel plane, split into beam
  and diffuse, and each beam-dominated record is inverted for the shadow
  transmission that explains it, building a map on a 5°×15° elevation/azimuth grid.
  Two new diagnostic sensors — **Shading Loss (Measured)** for the property and one
  per configured array — report the beam-attributable loss with the worst compass
  bearing and elevation. The full sky map goes to diagnostics.
  **This is advisory only: it is never pushed to Solcast and does not change your
  dampening factors.**
- **The per-tracker median DC columns now do something.** `dc_vmed*`/`dc_imed*` have
  been collected since 1.11.0b2 and read by nothing. `async_get_records_for_shading`
  is the first query that returns them, and `classify_mechanism` is the first
  consumer: steady voltage with collapsing current is a shadow lying evenly across
  the panels (a loss that is linear in shaded area, so it can be modelled), while a
  voltage that falls with it means bypass diodes have kicked in and no single factor
  can represent it. The advisory reports which it found, and whether the model is
  valid for your roof at all.

### Changed
- `pv_tuning.cos_incidence` and `extraterrestrial_normal` are now public, shared with
  the new module rather than copied into it.

### Notes
- The single-array fit is **unreliable below ~15° of solar elevation** — an
  obstruction that blocks the sun blocks part of the sky too, which the model does
  not separate. Results down there set a `low_sun_uncertain` flag rather than hiding
  it. Shading that affects *every* array equally is invisible to this method.

## [1.11.0b2] - 2026-09-04

> Beta. Data collection only — two changes to the per-MPPT DC telemetry, both
> forward-only. Nothing consumes the new data yet, and tuning, dampening and the
> pushed factors are unchanged.

### Added
- **Per-tracker median DC current (`dc_imed1`/`dc_imed2`).** The existing
  `dc_current*` columns store the interval *minimum*, chosen to catch the most
  off-MPP instant for curtailment detection. That statistic is unusable as a
  shading measure: one passing cloud inside the half hour pins the slot near zero,
  and the damage is worst at low sun, which is exactly where a shading signal
  matters. On a live 74-day store, 56 of 67 mornings had no usable 08:00 reading
  for this reason. The new columns record the *median* — the value the tracker held
  for most of the slot — as the current companion to `dc_vmed*`. Together the pair
  separates the shading mechanism: a shadow lying evenly across every module drops
  the current while the voltage holds at Vmp, whereas bypass-diode conduction
  collapses the voltage too.

  Added to existing databases by the usual additive `ALTER TABLE`. **Forward-only** —
  a minimum cannot be turned back into a median after the fact, so history starts
  from upgrade. Nothing consumes the columns yet.

### Fixed
- **The `_total` row's DC telemetry was permanently empty on multi-array systems.**
  The property-wide MPPT capture read only the flat single-inverter config keys, but
  the multi-site step deliberately clears those when each array maps its own
  trackers — so `dc_voltage*` / `dc_current*` / `dc_vmed*` on the aggregate row were
  written once and then stayed at zero forever, while the per-site rows filled
  normally. It now falls back to the configured arrays' own trackers. The fault was
  invisible on the **MPPT DC** diagnostic sensor, whose `max_voltage` already spanned
  the per-site trackers and so kept reporting a plausible number.

## [1.11.0b1] - 2026-09-03

> Beta. One new capability in the multi-site setup, no change to tuning,
> dampening or storage behaviour.

### Added
- **An array's DC share can be measured across several MPPTs.** The per-array
  **DC/MPPT sensor(s)** field on the multi-site step is now a multi-entity picker: an
  array wired across more than one tracker selects all of them, and they are summed
  before the shared AC output is apportioned. Reported from the field by a Sigenergy
  owner running 4 MPPTs grouped into 2 Solcast sites, which previously needed a
  template sensor per array to sum the pair. Only the DC *ratio* is used, so summing
  is exact rather than an approximation.

  Stored as `dc_sensors` (a list) on each string in `CONF_SITE_GROUPS`. Entries
  written before this version keep their single `dc_sensor` key and are still read,
  so nothing needs reconfiguring; re-saving the sites step migrates them. The first
  tracker keeps its existing energy-baseline key, so an upgraded entry does not
  orphan a stored baseline.

## [1.10.3] - 2026-08-28

> Patch. The adaptive dampening was measuring your shading correctly and then
> discarding almost all of it before it reached Solcast. Two independent defects in
> the confidence blend; a third, unreported, in the seasonal window.

### Fixed
- **Dampening confidence (α) no longer falls as history is collected.** The blend
  weight `α = x²/(x² + midpoint²)` scales its midpoint by `avg_quality`, which was
  computed as `total_weight / n_records`. `total_weight` carries the geometry weight
  but `n_records` counts every record that survived the filters — so a record hours
  away in solar position contributed ~0 to the numerator and a full 1 to the
  denominator. `avg_quality` therefore measured *geometric spread* as much as sky
  clarity, and it dropped as the seasonal window took in more data. Because
  `midpoint = 30 / avg_quality`, that **raised the confidence bar the more history was
  collected**.

  `avg_quality` is now `Σ(gw·cw) / Σ(gw)` — the geometry-weighted mean clear-sky
  weight, i.e. how clear the skies of the records that actually inform this slot were.
  Threshold-free, and unchanged when every record already sits on the target geometry.

  Measured on a live 67-day two-array store (Melbourne, winter, one array with real
  morning shading):

  | | before | after |
  |---|---|---|
  | `avg_quality` | 0.13 – 0.22 | 0.74 – 0.85 |
  | `midpoint` | 137 – 225 | ~30 – 40 |
  | α (peak) | 0.13 | 0.70 |
  | pushed morning factor, shaded array | 0.972 | 0.824 |
  | measured `db_factor`, same slot | 0.52 | 0.52 |

  The measured ratio was never in doubt — only how much of it reached the base
  integration. A single clear day still moves α only to ~0.03, so the ramp remains
  conservative; a cloudless day now scores `avg_quality = 1.00` where it previously
  scored 0.25.

  Three regression tests were added. The existing dampening tests could not catch
  this: they place every record at the exact target zenith/azimuth, where `gw = 1.0`
  makes the old and new formulas identical.

- **Dampening's seasonal window no longer sits half-empty.** The day-of-year filter
  was centred (`ABS(doy − target) ≤ 14`), but the live target day is always *today*,
  so the forward half could only ever be filled from a previous year — on a
  first-year install it is empty and the window is permanently half-populated. That
  truncated the quality-weighted record count and, with it, α. Measured on the same
  store with only the target day varied, a slot scored α `0.31` as "today" against
  `0.63` once later data had surrounded it: α was not saturating, it was being cut off.

  The window is now asymmetric — **28 days back, 14 forward**
  (`DAMPENING_WINDOW_BACK_DAYS` / `DAMPENING_WINDOW_FORWARD_DAYS`) — putting the extra
  span where data can actually exist. The forward half is retained so a second-year
  install still matches the season on both sides, and so dampening does not turn
  abruptly shallower on the anniversary of the install.

- **The seasonal window can now cross New Year.** The day difference is computed
  signed and wrapped onto the year instead of as an absolute difference. The old form
  scored 29 December as 355 days from a 5 January target rather than 7, silently
  excluding the immediately preceding week — the most seasonally relevant data there
  is — for every install through the turn of the year. Nobody had reported this; it
  surfaced while making the window asymmetric.

  Combined effect of the three fixes above, on the live 67-day two-array store
  (Ground Floor, the shaded array, hourly factors as pushed):

  ```
  before          1, 0.991, 0.974, 0.974, 0.981, 0.987, 0.991, 0.996, 0.999, 0.995, 0.985, 0.994
  avg_quality fix 1, 0.870, 0.824, 0.839, 0.900, 0.928, 0.944, 0.972, 0.993, 0.966, 0.900, 0.917
  + window fix    1, 0.752, 0.644, 0.730, 0.826, 0.876, 0.904, 0.935, 0.952, 0.913, 0.823, 0.841
  ```

  α at the 08:30 slot moves `0.13 → 0.52 → 0.76`; crossing 0.5 also releases the ±15%
  early-stability clamp, which was the binding constraint after the first fix alone.
  The measured `db_factor` is unchanged throughout — only how much of it reaches the
  base integration.

## [1.10.2] - 2026-08-25

> Patch. *Base Integration Status* reported a healthy Solcast PV Forecast 4.6.x install
> as `not_detected`. Cosmetic — nothing else read the base by that path.

### Fixed
- **Base Integration Status no longer reads `not_detected` on base 4.6.0+**
  ([issue #64](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/64)).

  Presence was decided by a single probe, `hass.data.get("solcast_solar") is not None`.
  Base **4.6.0 removed `hass.data[DOMAIN]` entirely**, moving its coordinator to
  `entry.runtime_data`, so the probe returned `None` on every 4.6.x install and the
  sensor sat at `not_detected` while the integration worked normally around it.

  Only the sensor was affected. Site discovery reads rooftop sensor attributes, the
  forecast comes from `detailedForecast`, and the dampening push, the base's
  auto-dampening gate, the granular-conflict check and the export limit all go through
  `hass.config_entries` / `entry.runtime_data` — none of which 4.6.0 changed.

  - New module-level `coordinator.base_integration_available(hass)`: a base config
    entry that is `ConfigEntryState.LOADED` or already carries `runtime_data`, with the
    old `hass.data` lookup kept as the pre-4.6.0 fallback.
  - **`hass.services.has_service()` is deliberately not part of that test.** The base
    registers *stub* actions in `async_setup` that exist purely to raise "integration
    not loaded", so a service probe reports a base that failed to start as connected —
    trading a false negative for a false positive.
  - `_get_base_coordinator` stays a legacy-only lookup and keeps its own name. Pointing
    it at `entry.runtime_data.coordinator` would look like the natural fix and would
    break the forecast sensors: that coordinator's `.data` is the base's raw
    `siteinfo`/`forecasts` payload, so `_read_forecast_from_base` would take its
    "found it" branch, find none of the keys it wants, and return zeros instead of
    falling through to the `detailedForecast` path that actually works on 4.6.x.
  - The `async_setup_entry` guard is unchanged in behaviour, and stays looser on
    purpose: a base entry that is merely mid-retry should not stop local collection.

  Reported by **@frankie-boy-hgv**; root cause found and a fix tested on a live install
  by **@chess-m**.

## [1.10.1] - 2026-07-31

> Patch. The inverter-clipping filter never fired, so saturated midday records were
> diluting measured shading in the best hours of the day.

### Fixed
- **The inverter-clipping filter now actually fires**
  ([issue #59](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/59)). Three
  defects, one root cause — the capacity used as the clipping ceiling was the wrong quantity.

  `capacity × clipping_threshold` is compared against measured generation and Solcast's
  forecast, and **both of those are AC**, so the value has to be the inverter's AC nameplate
  rating. The config field was labelled **"System capacity (kW DC)"** in English and all 11
  translations. Entering the DC figure the label asked for sets the ceiling 10–35% above
  anything the inverter can physically emit on a DC-oversized array, so `total_pv >= clip_kw`
  never becomes true and saturated midday records stay in the dataset. In the dampening
  estimator those are pairs with both sides pinned at the ceiling, which pulls the ratio
  toward 1.0 and dilutes genuine shading in the most valuable hours of the day — precisely
  what the filter exists to prevent. Tuning is biased the same way.

  Solcast's rooftop payload settles the ambiguity: `capacity` is the total **inverter
  nameplate (AC)** rating, `capacity_dc` the module rating. So the per-site tuning path,
  which already preferred the discovered `capacity`, was right all along; the property-wide
  path relying on the hand-entered field was the outlier.

  - The field is relabelled **System capacity (kW AC — inverter rating)** with a
    `data_description` stating what it does, across `strings.json` and all 11 translations.
    The config key is unchanged, so existing entries are untouched.
  - A new `_capacity_kw()` resolves the ceiling **discovery-first** — Solcast's `capacity`
    (per array, or summed for the property) with the manual field as fallback — and every
    consumer now goes through it, so per-site and property-wide agree.
  - **Per-site dampening was clipping at the property-wide total.** `_compute_dampening_slots`
    takes a `site` argument but read the property-wide capacity for every target, so a 4 kW
    array was given a ceiling near the sum of every array on the property. That killed the
    filter for per-site dampening *regardless* of the AC/DC mix-up, and on systems with no DC
    oversizing at all. Each array is now clipped at its own rating.

  **If you followed the old label**, your clipping filter has been inert. Correcting the value
  — or simply letting discovery supply it — will change your dampening curve, most visibly
  around midday.

### Added
- **A repair issue when the stored capacity looks like a DC figure.** Discovery now overrides
  the option, which fixes the behaviour silently — but the stored number stays wrong and would
  take over again if discovery ever lapsed, so a dampening curve that changed shape would have
  no visible cause. When the entered value exceeds the inverter AC rating Solcast reports by
  more than 5% (real DC/AC ratios run 1.10–1.35), a warning issue names **both numbers** and
  says which one is in use. It clears itself on the next dampening cycle once the option is
  corrected, and is raised **only on evidence** — with no discovered AC rating to compare
  against there is nothing to distinguish a DC figure from a legitimately large system, so it
  stays silent rather than guessing.

## [1.10.0] - 2026-07-31

> Stable. Promotes the ten-beta 1.10.0 line unchanged — the code is `1.10.0b10` with the
> version string bumped. Two dampening-accuracy fixes, per-array visibility, an honest
> tuner, and Gold on the quality scale.

Everything below already shipped across `1.10.0b1` … `1.10.0b10`; the per-beta entries are
kept intact underneath. This entry is the summary for anyone upgrading from **1.9.2**.

### Dampening accuracy — two fixes that change the numbers

- **The shading ratio is measured against the base's *undampened* forecast**
  ([issue #50](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/50), b6). The
  denominator used to be the forecast the base had *already* multiplied by the factors this
  integration pushed, closing a feedback loop that settles — stably, so it looks converged —
  on `√R` instead of the true ratio `R`. Confirmed on live data 2026-07-31: the contaminated
  denominator biased the measured ratio by **+7.25%** on a genuinely shaded array, and would
  have left ~20 percentage points of real shading permanently unapplied at mature confidence.
- **The ratio is an energy-weighted aggregate, not a mean of per-record ratios**
  ([issue #52](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/52), b7). One
  bad Solcast poll — the base polls ~9×/day, and a poll can re-issue a clear afternoon as
  cloudy — used to enter the average at 4–5, lift the hour above 1.0, and get clamped to *no
  dampening at all*, discarding the shading every honest record had measured.
- **Clear-sky records are graded by measured irradiance** (b1). The quality weight now uses
  the clearness index `Kt = GHI / clear-sky GHI` from Open-Meteo rather than the model cloud
  field, which is biased high and false-overcasts exactly the clear days a shading ratio
  needs. Surfaced as a `clear_sky_basis` attribute. Falls back to the cloud bands when
  Open-Meteo is off.
- **Per-site dampening actually engages** (b1, b3). Where the base exposes no per-site
  forecast detail, the property forecast is apportioned by capacity share across arrays that
  share an orientation; where it does, the real per-site forecast is read — including across
  differently-oriented arrays, which a key-matching bug had prevented.

### Tuning — it now declines to answer when it cannot

- **Tilt is only reported when the data supports it** (b9). Tilt is nearly degenerate with
  the fitted capacity scale (~1–2% shape residual across the plausible range), so on real
  arrays the "best" tilt is frequently set by noise — one live install wandered 7.8°–30°
  across ten days against a configured 24.75°. Two checks (*railed*, *fit too loose*) now
  gate the result; both tuned-tilt sensors read *unknown* when it fails, keeping the rejected
  value and the reason as attributes.
- **The orientation-divergence check is advisory only** (b8). It used to force that target's
  factors to a neutral 1.0 — gating a well-determined measurement on a poorly-determined one.
  It now warns and still pushes the measured curve.

### Visibility

- **Each array is its own Home Assistant device** (b2, b4), carrying PV Power, Shading, Tuned
  Tilt, Azimuth, Tuning RMSE and Current Hour Dampening. The property-wide tilt/azimuth/RMSE
  sensors are hidden by default on multi-site main cards, where the aggregate blends
  differently-oriented arrays and means little.
- **Current Hour Dampening** (b8) — property-wide and per array, the exact factor in effect
  for the current local hour, as a sensor state so it gets recorder history.
- **PV Forecast Confidence** (b1) — a 0–100 load-scheduling decision aid from recent
  measured-vs-forecast bias. Advisory; never pushed back to the base.
- **Diagnostics download** (b10) — configuration, last readings, the raw 48-slot dampening
  curve, the tuning fit and store coverage in one redacted file.

### Compatibility and quality

- **Non-English installs get their forecast data** ([issue #41](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/41), b5).
  The base's forecast entity is localized; the hard-coded English lookup found nothing and
  zeroed every forecast column. It is now located by its untranslated `detailedForecast`
  attribute.
- **Gold on the Home Assistant quality scale** (b10, self-assessed) — a reconfigure flow,
  stale-device cleanup, `entry.runtime_data`, actions registered at component setup with real
  error reporting, translated entity names and icons in `icons.json`, `PARALLEL_UPDATES`, and
  README examples/troubleshooting/limitations/removal sections. 568 tests, 96% coverage,
  `mypy --strict`.

**Upgrading from 1.9.x?** Drop-in. Existing entities keep their IDs. The database schema
gains columns additively on first run. The undampened denominator is **not** backfillable
(the base keeps only ~28 days), so older rows keep using the dampened figure and age out.

## [1.10.0b10] - 2026-07-27

> Beta. Housekeeping only — no change to tuning, dampening or storage behaviour.

Housekeeping against the Home Assistant [Integration Quality Scale](https://developers.home-assistant.io/docs/core/integration-quality-scale/checklist) — every applicable Bronze, Silver and Gold rule now passes. No behavioural change to tuning, dampening or storage.

### Added
- **Diagnostics download** (`diagnostics`). **⋮ → Download diagnostics** on the integration page returns the effective configuration, the last collector readings (weather, irradiance, discovered and configured arrays), the raw 48-slot dampening curve plus each array's, the tuning fit, the store's record count and coverage, and the confidence state. The OpenWeatherMap key and the site coordinates are redacted; a test asserts the key cannot appear anywhere in the payload, not merely at the field it was read from. The half-hour curve is included rather than the hour-averaged sensor attributes, because the half-hour grid is what gets averaged and pushed — the averaged view would hide a slot-level asymmetry. Gathered by a new `coordinator.diagnostics_snapshot()` so `diagnostics.py` doesn't reach into private attributes.
- **A reconfigure flow** (`reconfiguration-flow`). The whole six-step wizard can be re-run against an existing entry from the integration menu, seeded with its current settings so each step opens on what is configured today. The collected settings are written to **both** `data` and `options`: the coordinator reads `{**data, **options}`, so writing only `data` would leave a value stored by an earlier options-flow run shadowing the one just entered, and the reconfigure would appear to do nothing. Pinned by a test.
- **Stale per-array devices are cleaned up** (`stale-devices`). Dropping an array in the sites step removed its entities but left its device behind as an empty card. Devices whose array is no longer configured are now detached on setup, and `async_remove_config_entry_device` lets you delete one by hand — refused for arrays still configured, so Home Assistant won't offer to delete a live device. The entry is detached from the device rather than the device deleted outright, so a device another integration also claims survives.
- **README sections for examples, troubleshooting and known limitations** (`docs-examples`, `docs-troubleshooting`, `docs-known-limitations`). Copy-paste automations (confidence-gated load scheduling, forced re-tune, a shading-loss template, the orientation advisory, debug logging); a symptom → cause → fix table led by the diagnostics download; and a plain statement of the limits — tilt frequently non-identifiable and azimuth never tuned, the winter α ramp suppressing real shading, the GHI-based clear-sky gate admitting beam-poor days, the undampened denominator not being backfillable past ~28 days, per-site forecasts sometimes being apportioned rather than measured, the coupling between our push and the base's granular dampening, and battery support never having run against real hardware.
- **The OpenWeatherMap key is now tested before it is stored** (`test-before-configure`). Enabling OWM in the Weather & Irradiance step probes the API with the key you entered; a rejected key, an unreachable service, or an empty key each fail the step with a specific message instead of being accepted and failing silently every 30 minutes afterwards. The step redisplays what you typed rather than resetting to defaults. Open-Meteo is keyless and the SQLite store is a local file at a fixed path, so neither has anything to test — leaving OWM off passes straight through.
- **A quality-scale badge and self-assessment section** in the README. The badge reports Gold and links to a section stating plainly that this is our own audit, not an awarded tier — the quality scale is a programme for integrations shipping inside Home Assistant Core, and a custom integration is not eligible for an official rating. The section tables what passes and what doesn't at every tier, so the claim can be checked rather than taken on trust.
- **`icons.json`** (`icon-translations`) — the 22 sensor icons moved out of `_attr_icon` into an icon-translation file, and the three actions gained icons of their own (shown in the action picker). Home Assistant resolves them by translation key, which also means a future release could vary an icon by state without touching Python. Weather Temperature is deliberately absent: it carries a temperature device class and inherits an icon from it.
- **`entity.py`** (`common-modules`) — the base entity classes moved out of `sensor.py` into a dedicated module, and were renamed from private to public in the process: `_EnhancedSensorBase` → `SolcastEnhancedEntity`, `_RestoringSensorBase` → `RestoringSensorEntity`, `_SiteSensorBase` → `SolcastEnhancedSiteEntity`. No behavioural change; the classes are unchanged apart from the move.
- **Removal instructions** in the README (`docs-removal-instructions`), including what is deliberately left behind: the history database (so a reinstall resumes rather than restarting the multi-week data build) and any dampening factors already pushed to the base integration, with how to clear each.

### Changed
- **Every sensor name is now translated** (`entity-translations`). The 14 sensors that still named themselves with a hardcoded `_attr_name` — Forecast Now/Today, Tuned Panel Tilt/Azimuth, Tuning RMSE, Database Records, MPPT DC Voltage, Dampening Hours with DB Data, Weather Temperature, Cloud Cover, and the three 30-min averages plus Base Integration Status — moved to `_attr_translation_key`, with names added to `strings.json` and all 11 translations. Previously those names were English-only in every locale, while the other 9 sensors were translated; the integration now behaves consistently.

  English installs see no change at all. Existing entities everywhere keep their entity IDs, which live in the entity registry keyed by unique ID and are not regenerated. On a **new** install in a non-English language, though, Home Assistant derives each entity ID from the translated name — so the IDs will be localised rather than the English ones in the README. This is the same mechanism that produced issue #41 against the base integration, and it is inherent to the rule; check entity IDs in the UI before writing automations.
- **The three actions register at component setup rather than entry setup** (`action-setup`). `run_pv_tuning`, `run_dampening_update` and `fetch_weather` are now registered in `async_setup`, so an automation referencing one still validates while the config entry is unloaded. Each handler resolves the entry when called and raises a `ServiceValidationError` if none is loaded — previously calling an action with the entry unloaded did nothing at all, silently.
- **The coordinator moved from `hass.data` to `entry.runtime_data`** (`runtime-data`), typed through a new `SolcastEnhancedConfigEntry` alias. Internal only.
- **Actions now report a failure instead of swallowing it** (`action-exceptions`). A failure inside `run_pv_tuning`, `run_dampening_update` or `fetch_weather` — a locked database, a dead network — was written to the log and otherwise discarded, so the action reported success and an automation built on it carried on as if the work had happened. Each now raises a translated `HomeAssistantError` naming what failed, with the original exception kept as the cause. An error the coordinator has already phrased for the user (a `ServiceValidationError`) passes through untouched rather than being re-wrapped in the generic message.
- **Entities that have lost their data source read *unavailable*** (`entity-unavailable`). *Weather Temperature* and *Cloud Cover* go unavailable when no weather source is enabled or a fetch returns nothing; *MPPT DC Voltage* goes unavailable when no per-string DC sensors are configured. Previously each sat at *unknown* indefinitely, which is indistinguishable at a glance from a real reading that hasn't arrived yet.

  Deliberately **not** applied to the per-array sensors or **Tuned Tilt**. A per-array value that hasn't been measured yet is genuinely unknown, not unsourced. And Home Assistant hides the attributes of an unavailable entity — for Tuned Tilt those attributes carry the reason the tilt was rejected and the value the fit produced, which is the entire diagnostic. (The b9 notes and docstring described that state as "unavailable"; it was always *unknown*, and the wording is now corrected rather than the behaviour.)
- **`PARALLEL_UPDATES = 0` is declared** (`parallel-updates`). Every entity is read-only and fed from the single coordinator refresh, so there is nothing to serialise.
- **The Storage, Battery and Tuning step schemas are now built once and shared** by the config, options and reconfigure flows, as the Weather step already was. The config flow previously carried its own copy with plain defaults while the options flow carried a near-identical copy reading current values — three duplicated schemas that had to be kept in step by hand. Each builder now takes a `current` mapping, which is empty on a first-run setup and so yields exactly the previous defaults. Internal; no change to what any step displays on a fresh install.

### Fixed
- **`config_flow.py` now has 100% test coverage** (`config-flow-test-coverage`). Five new tests cover the per-site helper edge cases that were unreached: an array left without a generation sensor in either derive path, the flat-MPPT migration declining to overwrite trackers the user already mapped, duplicate Solcast site names being disambiguated into distinct fields, and the options flow reporting an incomplete DC split. The unreachable `EntitySelector` import guard was removed rather than tested around — `homeassistant.helpers.selector.EntitySelector` has existed since long before the declared 2026.5.4 minimum, so the fallback could never fire.
- **`fetch_weather` now refreshes every configured source, not just OpenWeatherMap.** The action only ever called the OWM client, so on a default install — where Open-Meteo is the keyless source and OWM is not configured — it did nothing at all while still reporting success. It now runs the same fetch the half-hourly cycle does (OWM if configured, Open-Meteo irradiance and its cloud/temperature fallback), and raises a `ServiceValidationError` telling you to enable a source when neither is on. The shared code path also removes the duplicate that let the two drift apart in the first place.
- Test coverage rose to **96%** overall, past the 95% the scale requires (`__init__.py` 92% → 100%, `sensor.py` 93% → 100%, and a new `tests/test_entity.py` takes `entity.py` 77% → 100%). Four tests pin the naming contract: no sensor may carry a raw `_attr_name`, every declared translation key must resolve to a name, `strings.json` may carry no orphaned names, and all 11 locales must define a non-empty name for every key. The new per-array sensor tests assert the **site id each sensor queried with**, not just that a number came back — a sensor that ignored its own `_site_id` and read the property-wide value would have passed the weaker check.

## [1.10.0b9] - 2026-07-19

> Beta. PV tuning now declines to report a tilt it cannot actually determine, and the
> orientation advisory no longer fires on one.

### Added
- **Tilt identifiability check.** `run_tuning` now decides whether the winning tilt is
  supported by the data, and flags it (`tilt_identifiable`, `tilt_unidentifiable_reason`,
  `fit_rel_error`) when it is not. Two cheap checks on values the grid search already
  computes:
  - **railed** — the best tilt sits on a grid bound, so the optimiser ran out of range
    rather than finding a turning point;
  - **fit_too_loose** — relative fit error (MAE ÷ mean output) above `0.15`.

  Tilt is nearly degenerate with the fitted capacity scale: rescaling modelled POA at
  one tilt to best-match another leaves only ~1–2% shape residual across the plausible
  range, and `run_tuning` refits that scale for every candidate. Once the residual noise
  floor is comparable, the argmin is set by noise rather than geometry.

  The `0.15` cut is calibrated on synthetic data at a known 25° tilt: at 10% noise the
  relative error is 0.08 and tilt recovers to 28.5°; at 20% it is 0.16 and recovery is
  32°; at 45% it is 0.33 and recovery is 57.5°. Real north-facing winter arrays measure
  **0.37–0.41** — past the point where even a clean synthetic fit fails.

### Changed
- **The tuned-tilt sensors read unavailable when the tilt is not identifiable**
  (property-wide and per-array). Publishing a number the data does not support invites
  the user to apply it to their Solcast site, which would make the forecast worse. The
  value the fit produced is kept in the attributes as `unidentified_tilt`, alongside
  the reason and the relative fit error, so the diagnosis is still visible.
- **The orientation advisory is silent when the tilt is not identifiable.** The whole
  advisory rests on the tuned tilt, so a divergence computed from a noise-driven value
  would tell the user their Solcast orientation is wrong on no evidence. On live data
  this is not hypothetical: one array's tuned tilt read 2.2° against a configured
  24.75°, a 22.5° "divergence" that would have fired the warning.

### Known limitation
- The check detects **"not determined"**, not **"confidently wrong"**. A systematic
  low-sun deficit (shading, incidence-angle losses) biases tilt downward while the fit
  stays tight: synthetic data with a 40% morning deficit and only 2% noise returns 3.5°
  for a true 25° and passes both checks. Separating that from genuine geometry is not
  something this fit can do. Pinned by a test so the gap stays visible.

## [1.10.0b8] - 2026-07-19

> Beta. The dampening factor currently in effect is now a first-class sensor,
> property-wide and per array. The orientation check that could silently switch
> dampening off is now advisory only.

### Added
- **Current Hour Dampening sensors** (property-wide + one per configured array).
  State is the factor being applied for the current local hour — the mean of that
  hour's two half-hour slots, which is exactly the value `_push_dampening` sends
  (slot index `i` maps to local half-hour `i`, the same indexing the base applies
  `damp_factor` on). Previously this number was only reachable as a `hour_NN_factor`
  attribute on the Dampening sensor, and not at all per-array — per-site visibility
  stopped at the whole-day average on the Shading sensor.

  Exposed as a state rather than an attribute so it gets recorder history and can be
  graphed against measured output across the day. Both are `EntityCategory.DIAGNOSTIC`
  and `entity_registry_enabled_default = False` — a development aid, not something a
  normal install needs.

  The state carries the same `[0, 1]` clamp and rounding as the push, so it matches
  what is on the wire rather than the raw computed value, which remains visible as
  `raw_factor`. Other attributes: `hour`,
  `factor_first_half` / `factor_second_half` (the two halves can differ sharply —
  morning shading clearing mid-hour), `alpha`, `source`, `quality_records`,
  `clear_sky_basis`, `orientation_diverged`, and `pushed` (false when nothing was sent for that
  target — base auto-dampening on, or the deliberately skipped global push in
  multi-site). `alpha` is the one to read alongside the state: a factor near 1.0 means
  "no shading measured" only when alpha is high; at low alpha it means "not enough
  records yet", and the state alone cannot distinguish them.

  Localized entity names across all 11 shipped locales.

- **Guards against a base granular-dampening table that breaks the per-site push.**
  The base keys granular dampening by resource_id, but two states of that table make
  our per-site factors fail *silently*, and this integration now detects both and
  raises a `granular_dampening_conflict` repair issue:
  - An **`all` entry** takes precedence over every per-site entry in the base's
    `dampen.py::get_factor`, so the factors pushed for individual arrays are ignored.
    The push continues (it is harmless, and means the correct factors are already in
    place the moment `all` is removed) but the user is told. The base creates such an
    entry for any 48-factor `set_dampening` call with no `site`.
  - **Mismatched factor counts** make the base discard the *entire* table and fall
    back to its traditional hourly values — disabling dampening for every site,
    including ones this integration doesn't manage. Here the push is **skipped**,
    because pushing our 24 into a table holding 48 is what would cause the loss.

  The table is read from the base's runtime data rather than its JSON file, so there
  is no blocking I/O and no path guessing; every attribute hop is defensive, and an
  unreadable table simply skips the check rather than breaking the push.

### Changed
- **The orientation check no longer suppresses dampening — it is now advisory.**
  When PV tuning settled on a tilt diverging >15° from the configured Solcast site
  (with ≥50 tuning records), that target's dampening factors were forced to a neutral
  `1.0` until the user reconciled them. The repair-issue warning stays; the
  suppression is gone.

  The trigger was the wrong quantity to gate on. Tilt is frequently **non-identifiable**
  from output-vs-irradiance data: rescaling modelled POA at one tilt to best match
  another leaves only ~1–2% shape residual across the entire plausible range, so the
  least-squares capacity scale absorbs almost the whole tilt effect and the argmin is
  set by noise. On a real north-facing Melbourne install the tuned tilt carried a
  **0°–48° bootstrap confidence interval**, swung 7.8°–30° over ten days, and passed
  within **0.05°** of tripping the 15° threshold — which would have silently flattened
  a working shading curve on that array.

  The harm is also asymmetric: a false trigger costs the user *all* shading correction
  with no visible cause, while a missed one only leaves the curve carrying some
  orientation error, which — because `_push_dampening` clamps to `[0, 1]` — can still
  only pull an over-forecast down. Gating a well-determined measurement on a
  poorly-determined one inverts the reliability ordering.

  Renames that follow: the repair issue id `dampening_gated` → `orientation_diverged`
  (the legacy id is deleted on unload so pre-b8 issues do not linger), the sensor
  attribute `gated` → `orientation_diverged` on both the Dampening and Current Hour
  Dampening sensors, and the option label → "Warn when tuning disagrees with Solcast
  orientation" across all 11 locales. The option **key** (`dampening_gate`) and its
  default (on) are unchanged, so existing config entries need no migration.

### Internal
- The coordinator now tracks which dampening targets were actually pushed and which
  have a diverged orientation (`_dampening_pushed` / `_orientation_advisory_targets`)
  rather than only the any-target boolean, so a per-array sensor can report its own
  array's state instead of inheriting a property-wide flag.

### Documentation
- **The base integration's "granular dampening" interaction is now documented** (README
  "How it works", DESIGN_DOCUMENT "How the push lands", CLAUDE.md base-coupling). It was
  undocumented despite being load-bearing: a per-site `set_dampening` call flips the
  base's `site_damp` option on as a side effect, so this integration enables granular
  dampening whether or not the user asked, and un-ticking the box is undone by the next
  6-hourly push (clearing it also deletes `solcast-dampening.json`). Also captured: an
  `all` key in that file silently shadows every per-site factor; a Solcast site absent
  from the file gets a hard `1.0` rather than inheriting the traditional hourly values;
  the base discards the whole file if its sites disagree on factor count; and the global
  push clears granular dampening outright, making the already-skipped global push in
  multi-site mode more load-bearing than its code comment suggests.
- The per-site sensor table in the README was missing the **Azimuth** and
  **Tuning RMSE** rows added in 1.10.0b4 (they were described in the release notes but
  never listed). Both are now in the table.

## [1.10.0b7] - 2026-07-17

> Beta. A single bad Solcast forecast poll could cancel an entire hour's shading
> dampening. The measured ratio is now an energy-weighted aggregate.

### Fixed
- **One bad forecast poll can no longer erase an hour of shading**
  ([issue #52](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/52)).
  `db_factor` was the weighted **mean of each record's `actual/estimate`**, while
  `_push_dampening` clamps the resulting factor to `[0, 1]` (dampening can attenuate,
  never boost). Those don't compose: nine records at `0.8` plus one at `4.1` average to
  `1.13`, which clamps to `1.0` — *no dampening at all*, discarding the 20% shading the
  nine honest records measured.

  The mean of ratios is the wrong estimator here — `E[A/F] ≠ E[A]/E[F]`, and `A/F`
  explodes as `F → 0`, so a slot forecast at 0.2 kW that produced 1.0 kW entered the mean
  at `5.0`. `db_factor` is now the **energy-weighted aggregate** `Σ(w·actual)/Σ(w·estimate)`,
  which bounds each record's influence to its own energy. This matches the estimator
  `load_advisory.compute_confidence` already uses.

  On live data, 41 records in the seasonal window carried `ratio > 1.5`: 31 were clear-sky
  Solcast poll failures at **full quality weight** (the base polls ~9×/day; a poll re-issued
  the afternoon as cloudy and was wrong, while the array made 3–4 kW under a measurably
  clear sky), and 10 were tiny-denominator explosions (max `4.63`). The old estimator read
  `1.050` at hour 17 — clamped to zero dampening — where the aggregate reads `0.749` and an
  independent weighted median agrees at `0.721`.

  Effect on pushed factors is ~0.026 today (suppressed by low confidence α), growing to the
  full 0.06–0.30 as α matures — roughly 5× the magnitude of #50. Capping each ratio at 1.0
  was considered and rejected: capping the upside but not the downside is a biased
  estimator that would over-dampen an unshaded array with merely noisy forecasts.

### Internal
- A slot whose weighted forecast sums to ~0 now reports `no_data` rather than dividing by
  it. The `_total` aggregate was verified sound in the process (its estimate equals the sum
  of the per-site estimates; the 1.8–2.0 ratios were faithfully-recorded upstream forecast
  failures, still present in the base's own undampened data).

## [1.10.0b6] - 2026-07-17

> Beta. Breaks a feedback loop in shading dampening: the actual/forecast ratio was
> measured against a forecast this integration had already dampened.

### Fixed
- **Shading dampening no longer measures output against its own dampened forecast**
  ([issue #50](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/50)). `pv_estimate`
  was read from the base's `detailedForecast`, which the base builds from its *dampened*
  forecast set — already multiplied by the factors this integration pushed. Using it as the
  shading ratio's denominator closed a feedback loop: measured ratio `R/f` rather than `R`,
  which converges (stably, so it looks settled) on `√R` instead of the true ratio `R`. A
  genuinely 50%-shaded array would rest at a 0.71 factor instead of 0.50. The ratio now
  divides by the base's pre-dampening forecast, fetched per slot via the base's
  `query_forecast_data` action and stored in a new `pv_estimate_undampened` column.

  Measured impact on a live dual-array install was ~0.5% (max 0.005 on a factor), because the
  distortion scales with dampening confidence α — at mature α it reaches ~20 percentage points
  of shading never applied. The bug was therefore invisible while α was record-starved and
  would have bitten exactly as the feature started working.

  Not backfillable: the base retains only ~28 days of undampened data, so pre-upgrade rows
  keep the old (biased) denominator and are replaced as new rows accumulate. Rows without a
  clean denominator still contribute — a slightly biased record beats no record. Installs on
  a base too old to answer the action degrade to the previous behaviour rather than failing.

### Added
- **`undampened_records` attribute** on the Shading sensor — how many weighted records carry
  the pre-dampening denominator. Climbs from 0 after upgrading as new rows land.

### Internal
- New `pv_estimate_undampened` column via the additive `_ADDED_COLUMNS` path (idempotent
  `ALTER TABLE`, existing DBs read 0). PV tuning is unaffected (it fits irradiance against
  `pv_actual` and never reads `pv_estimate`); the forecast-confidence advisory deliberately
  continues to use the dampened estimate, since it measures output against the forecast the
  user actually sees.

## [1.10.0b5] - 2026-07-06

> Beta. Fixes forecast retrieval on **non-English** Home Assistant installs, plus
> internal typing hardening (no user-facing behaviour change).

### Fixed
- **Localized base entity no longer breaks forecast retrieval** (issue #41). The base
  `solcast_solar` integration names its sensors via translation, so on a non-English
  Home Assistant the forecast-today entity id is localized and the companion's hard-coded
  English `sensor.solcast_pv_forecast_forecast_today` lookup returned nothing — zeroing
  every forecast column, so `pv_estimate` was always 0 and per-site dampening/tuning was
  starved. The base sensor is now located by its (untranslated) `detailedForecast`
  attribute instead of its name, cached and re-resolved if it changes. Headline forecast
  figures were already language-safe; this restores the per-slot/per-site detail. English
  installs are unaffected.

### Internal
- **Strict `mypy` on the integration package**, enforced by a new gating CI job. Fixed the
  52 typing errors this surfaced (annotations, `Connection | None` narrowing, and two real
  ones: config-flow selectors now pass the `SelectSelectorMode`/`TextSelectorType` enums
  rather than raw strings, and a nearest-sample search can no longer compare `int < None`).
  No runtime behaviour change.
- **`scan.sh`** (local static-analysis helper) scoped to the component; tooling caches and
  virtualenvs added to `.gitignore` explicitly.

## [1.10.0b4] - 2026-06-30

> Beta. Per-array **Azimuth** and **Tuning RMSE** sensors on each site's card, a
> de-cluttered main card for multi-site setups, and localized entity names.

### Added
- **Per-array Azimuth sensor.** Each array's card now also shows its **Azimuth** (the
  orientation configured in Solcast, in the Solcast convention). Azimuth is held fixed and
  never tuned, so it complements the Tuned Tilt sensor with the discovered orientation.
- **Per-array Tuning RMSE sensor (diagnostic).** Each array now exposes its own tuning
  fit error (kW) — the trust signal for that array's tuned tilt (lower = tighter fit). It
  sits in the device's Diagnostic section. Differently-oriented arrays are tuned
  independently, so this per-site RMSE is more meaningful than the blended aggregate.

### Changed
- **Multi-site main card de-cluttered.** In a multi-site setup the property-wide
  Tuned Panel Tilt / Tuned Panel Azimuth / Tuning RMSE sensors are **hidden by default**
  (the aggregate blends arrays of different orientation; the meaningful values live on each
  array's own card). Single-site installs are unchanged — there the aggregate *is* the one
  site, so those sensors stay visible. (Existing entities keep their current visibility;
  this applies to newly-created ones.)
- **New sensors now use translated entity names.** The PV Forecast Confidence sensor and
  the per-array PV Power / Shading / Tuned Tilt sensors moved from hard-coded English names
  to localized translation keys, so they render in your Home Assistant language (all 11
  shipped locales updated). English names are unchanged.

## [1.10.0b3] - 2026-06-29

> Beta. Fixes per-site forecast detection so multi-site dampening uses your base
> integration's **real per-site forecast** — including across differently-oriented arrays.

### Fixed
- **Per-site forecast attribute now matched against the base's actual key format.** The
  base `solcast_solar` integration exposes each site's half-hourly forecast as a
  `detailedForecast_<resource_id>` attribute with the resource_id's **own hyphens replaced
  by underscores** (e.g. `detailedForecast_8be0_533e_baad_4841`). The companion previously
  only tried the hyphenated forms, never matched, and silently fell back to capacity-share
  apportionment — which is valid only for arrays sharing an orientation (within 10°). On
  installs that expose this attribute, **per-site dampening now uses the true per-site
  forecast**, so it engages correctly **even when arrays face different directions** (the
  apportionment fallback and its same-orientation gate are no longer needed there). No
  effect on installs where the base genuinely exposes no per-site detail.

## [1.10.0b2] - 2026-06-29

> Beta. Multi-site UX: each array now appears as its **own Home Assistant device**
> with its own card, and gains a **PV Power** and a **Tuned Tilt** sensor.

### Added
- **Per-site sensors now grouped onto a per-array device, with two new sensors.** Each
  configured array becomes its own Home Assistant device (its own card, nested under the
  main integration), carrying three entities: a new **PV Power 30min Average** (that array's
  measured generation for the period, DC-share apportioned for shared-inverter setups), the
  existing **Shading** sensor (now on the per-array device), and a new **Tuned Tilt** sensor
  (its optimised tilt — promoted from a Shading attribute to a first-class entity, with fit
  RMSE, record count and configured tilt/orientation as attributes). For a multi-array
  system this replaces a single 20-plus-entity device card with one tidy card per array.
- **Design specs published** for the per-site work shipped in this beta line: the per-site
  orientation/config spec, the per-site shading-dampening spec (with the 1-sec DC V/I
  shading-mechanism findings, §8.4/§8.5), and the short-horizon load-scheduling decision-aid
  spec — plus the `tools/analyse_vi_shading.py` analysis tool used for §8.4.

### Fixed
- **README sensor table** no longer omits the **PV Forecast Confidence** sensor or the
  per-array sensors — the reference table had drifted from the shipped entities.

### Upgrading
- Drop-in. On reload, existing per-site `… Shading` entities keep their entity IDs but
  **move** from the main device onto their array's new device; the new PV Power / Tuned Tilt
  entities appear alongside them. No config change or migration.

## [1.10.0b1] - 2026-06-28

> Beta. Adaptive dampening now selects clear-sky records by **measured irradiance
> (clearness index Kt)** instead of model cloud cover, when Open-Meteo is enabled.

### Changed
- **Dampening's clear-sky quality weighting moved from cloud cover to the measured
  clearness index `Kt = ghi / clearsky_ghi(zenith)`.** When Open-Meteo irradiance is
  enabled (the default) each record's quality weight is now graded by Kt rather than
  the OWM/Open-Meteo total-cloud field, which is biased high and false-overcasts clear
  days — so it was over-rejecting exactly the clear records a shading ratio depends on.
  This mirrors the clear-sky gate PV tuning already uses. When Open-Meteo is disabled,
  dampening falls back to the legacy cloud bands unchanged.
- The dampening sensor now exposes a `clear_sky_basis` attribute (`kt` or `cloud`) so
  you can confirm which signal is active.
- **Open-Meteo irradiance is now collected as a true half-hour mean.** Each record
  previously stored a single 15-minute point sample; because Open-Meteo's `minutely_15`
  radiation is a *preceding-15-minute mean*, that point captured only one half of the
  collection period. The value is now the average of the two 15-minute samples tiling
  the half-hour, matching `pv_actual` (itself a half-hour average). No extra API call —
  the samples are already in the existing response. The effect is largest on
  partly-cloudy slots and near sunrise/sunset, which compounds with the Kt weighting
  above (both make the partly-cloudy records dampening relies on more accurate).

### Added
- **New "PV Forecast Confidence" sensor — a load-scheduling decision aid.** Scores 0–100
  how well your array's *recently measured* output is tracking the Solcast forecast
  (energy-weighted bias over the last ~4 h), with a `rating` of high/medium/low. High
  means the next few hours can be trusted — a good time to commit a heavy load (EV, pool
  pump, hot water); low means local conditions are diverging from the forecast, so hold.
  It is **not** a forecast and is never pushed to Solcast — it annotates how much to trust
  the forecast using ground truth the base integration can't see. (The Good/Next Load
  Window entities that build on it are the planned next step.)
- **Per-site visibility sensors.** Each configured array now gets its own sensor showing
  its **shading** (average daytime dampening factor), with that array's discovered
  orientation/capacity, tuning result, confidence and clear-sky basis as attributes — so
  you can see ground vs upper at a glance. Each array's display **name** is set on the
  per-site mapping step, defaulting to the Solcast site name (override it to taste).
- **Per-site shading dampening now engages for multi-site systems.** Per-site dampening
  was already wired but starved of a per-site forecast (most base installs don't expose
  `detailedForecast-<resource_id>`, so per-site `pv_estimate` was 0 and no ratio could
  form). The companion now apportions the property-wide forecast to each array by
  **capacity share** when no per-site detail is available — but only when the arrays
  **share orientation** (azimuths within 10°), since differently-oriented arrays peak at
  different times and a per-slot capacity split would invent phantom timing. A real
  per-site forecast always takes precedence; divergent-azimuth systems are unchanged.
- **Per-tracker median operating voltage captured to the DB (`dc_vmed1/2`).** For string
  inverters with per-MPPT DC voltage sensors, each slot now stores the *median* DC voltage
  over the just-completed 30 minutes — "where the MPP actually sat" — reduced from the same
  per-second recorder history already read for the curtailment capture (no extra reads). It's
  the signal that distinguishes uniform shading (voltage holds) from a hard partial shadow
  (voltage collapses), confirmed for one site by a 30-day 1-sec analysis. **Groundwork only —
  nothing consumes it yet**; optimiser/microinverter sites (no physical string voltage) store 0.

### Notes
- No configuration change: the existing **Clearness index threshold** option (already
  used by tuning) now also governs dampening.
- The push remains gated by the base integration's automatic dampening and by the
  orientation-divergence gate, as before.

## [1.9.2] - 2026-06-26

### Documentation
- **Added the config-wizard and dashboard screenshots to the README.** Each of the six
  wizard steps now shows a (redacted) screenshot — Step 6 captured on 1.9.1 so it reflects
  the corrected topology-selector label — laid out as click-to-enlarge thumbnails with the
  field tables alongside, plus a dashboard hero image. No code changes.

## [1.9.1] - 2026-06-26

### Fixed
- **Topology selector now shows a proper label.** The v1.9.0 per-site step rendered
  the measurement-topology selector with its raw internal key (`__site_topology__`)
  as the field label; it now reads "How are your arrays measured?" (config and
  options steps, across all translations). Dropdown options were already translated.

## [1.9.0] - 2026-06-26

### Changed
- **Per-site mapping now asks how your arrays are measured.** The per-site step
  leads with a topology selector — *each array has its own generation sensor*
  (microinverters / one inverter per array) or *one shared inverter, split by DC*
  (single inverter, multiple MPPTs). The DC/MPPT field is shown only for the
  shared-inverter mode, and the chosen mode is saved (`CONF_SITE_TOPOLOGY`). This
  removes a silent trap where a DC sensor entered on an independently-metered site
  was discarded on save.
- **Pure-microinverter setups no longer need a whole-system generation sensor.**
  When no system-wide PV generation sensor is configured, the property total (the
  `_total` row that drives aggregate tuning and dampening) is now derived by summing
  the per-array generation, instead of being left at zero. A configured whole-system
  sensor still takes precedence.

### Fixed
- **Shared-inverter DC apportionment no longer fails silently.** Choosing the
  shared-inverter mode without a DC sensor on every array, or with non-identical
  AC sensors across arrays, now raises a clear form error
  (`dc_split_missing_dc` / `dc_split_ac_mismatch`) instead of dropping the array.

## [1.8.0] - 2026-06-22

### Changed
- **Setup wizard places sensor fields by topology — no more duplicate entry.**
  The per-inverter **MPPT voltage/current** fields now appear on Step 1 (Site &
  System) only for single-array systems; multi-array systems map MPPT trackers
  per array in the per-site step instead, and Step 1 hides them. Site discovery
  runs at Step 1 so the wizard knows the topology before rendering. The per-site
  **generation sensor** is now pre-filled with the system-wide PV generation
  sensor (correct for a single inverter feeding several arrays — just confirm it;
  pick the array's own sensor when separately metered). Help text and all
  translations updated to match.
- **Clarified the per-site mapping and MPPT help text (config + all
  translations).** Each field now explains its scope and when it is needed, so the
  relationship between the system-wide sensors and the per-array mapping is
  unambiguous.
- **Upgrade note — existing multi-site installs: flat MPPT entities move to
  per-array.** If you previously entered MPPT voltage/current on Step 1, those
  entities are now suggested on the first two arrays in the per-site step for you
  to confirm, and the old per-inverter fields are cleared once the step is saved.
  No action is needed for single-array systems.

### Fixed
- **MPPT diagnostic stays populated on multi-site systems.** The "MPPT DC Voltage
  (max)" diagnostic now spans the property-wide *and* per-site trackers, so it
  reports a real value for multi-array setups (which no longer use the flat
  per-inverter MPPT fields) instead of reading zero.

## [1.7.0] - 2026-06-21

### Changed
- **Clearness-index clear-sky gate for tuning.** When Open-Meteo
  irradiance is enabled (the default), PV tuning now selects clear-sky half-hours
  by a measured clearness index `Kt = GHI ÷ clear-sky GHI` (Haurwitz clear-sky,
  pure Python — no scipy/pvlib) instead of OpenWeatherMap total cloud cover. Total
  cloud % conflates non-attenuating high/mid cloud with thick low cloud and so
  rejects genuinely clear slots — on real winter data the OWM gate selected *zero*
  clear-sky records while the Kt gate recovered a usable set (validated by a
  reference-DB regression test). New `kt_threshold` option (default 0.75); the OWM
  cloud gate remains the fallback when Open-Meteo is off. Translations updated.
- **Open-Meteo is now the default weather + irradiance source; OpenWeatherMap is
  optional/legacy (Phase 3).** Open-Meteo is keyless and on by default, so it now
  supplies cloud cover and temperature (in addition to the irradiance added in
  Phase 1) whenever OWM isn't configured — meaning tuning and dampening work out of
  the box with **no API key**. OWM, when enabled, still takes precedence for
  cloud/temperature for backward compatibility. The setup "OpenWeatherMap" step is
  now a "Weather & Irradiance" step with an Open-Meteo toggle, and the
  weather-source repair issue fires only if *both* sources are disabled (previously
  it nagged whenever OWM was off). Translations updated (new strings land in English
  pending localisation).
- **PV tuning rewritten to transposition-based, tilt-only (Phase 2).** The tuner now
  transposes the collected Open-Meteo GHI/DNI/DHI to the panel plane (Hay-Davies,
  isotropic fallback) for each candidate **tilt**, fits a capacity scale by
  least squares, and minimises MAE against measured generation — replacing the old
  cosine-ratio method, which only re-scaled the single configured-orientation
  forecast and was therefore **seed-degenerate** (it echoed the configured tilt back
  rather than measuring it). Still numpy-only, no scipy; a coarse-to-fine 1-D grid
  runs in ~750 ms on a Pi.
  - **Azimuth is no longer tuned — it is held at the configured value.** Azimuth is
    non-identifiable from this data (degenerate with the irradiance↔power time
    alignment at ~1° per 3 min, and biased westward by morning shading), so tuning
    it did more harm than good. The `Tuned Panel Tilt` sensor reports the fixed
    azimuth with `azimuth_tuned: false`, plus new `mae_kw` and `capacity_scale`
    attributes. The dampening convergence gate now keys on tilt divergence alone.
  - Requires Open-Meteo irradiance: tuning is skipped (rather than falling back to
    the degenerate method) until enough irradiance-bearing records exist. Run
    `tools/backfill_irradiance.py` to make existing history usable immediately.

### Added
- **Open-Meteo irradiance collection (Phase 1 of the transposition-tuning roadmap).**
  A keyless `OpenMeteoClient` now fetches plane-of-array irradiance components
  (GHI/DNI/DHI) at each cycle's period midpoint, stored in three additive
  `ghi`/`dni`/`dhi` columns (`ALTER TABLE`d into existing DBs, legacy rows → 0).
  This is the data the current cosine-ratio PV tuner lacks: it can only re-scale
  the single configured-orientation forecast, so its fit is seed-degenerate (it
  echoes the configured tilt/azimuth back). Transposition from real irradiance
  fixes that. Collection is **additive and inert** for now — nothing consumes the
  columns yet (the new tuner is Phase 2); Open-Meteo does not yet replace OWM as
  the cloud source. Defaults on; no API key required.
- **`tools/backfill_irradiance.py`.** One-pass standalone tool to fill the new
  irradiance columns on existing rows from Open-Meteo's historical archive
  (interpolated to each slot's midpoint), so tuning is useful immediately instead
  of waiting months for fresh data. Stdlib-only; safe to re-run (fills missing
  rows only by default).

## [1.6.9] - 2026-06-07

### Added
- **Diagnostic "MPPT DC Voltage (max)" sensor.** Surfaces the latest captured
  per-MPPT DC telemetry (from the v1.6.8 capture) so you can confirm your string
  sensors are wired and data is landing — without waiting weeks then discovering a
  typo. State is the highest string voltage seen in the cycle (the off-MPP-relevant
  aggregate); attributes break out each tracker's voltage/current and any per-site
  values. Entity category *diagnostic*; **unavailable** (not `0`) when no DC sensors
  are configured, so it cleanly distinguishes "nothing wired" from "wired and
  reading". Brings the sensor count to 15.

## [1.6.8] - 2026-06-07

### Added
- **Per-MPPT DC telemetry capture (Phase 2 of the curtailment-detection roadmap).**
  Optional **per-tracker DC string voltage + current** sensors can now be
  configured — up to two MPPT trackers (`MAX_MPPT_TRACKERS`), with voltage and
  current kept *paired per tracker*. Voltage climbing toward open-circuit while
  current collapses is the **direct off-MPP fingerprint of curtailment**,
  independent of the forecast or the (possibly dynamic) export limit — the ground
  truth a future detector will use to flag curtailed records reliably (the v1.6.7
  export-limit heuristic is the fallback). This release **captures and stores** the
  data only; no detection acts on it yet, and it is **forward-only** (cannot be
  backfilled), so configuring the sensors now begins banking history.
  - **Config:** four optional fields on the site step (MPPT 1/2 voltage/current)
    for the single-inverter / property-wide case, and per-site MPPT fields in the
    multi-site mapping step. Point them at the **raw** per-string sensors (e.g.
    Fronius) — no statistics helper needed.
  - **Reads** are **aggregated over each 30-minute slot from recorder history** —
    **maximum voltage** (most off-MPP) and **minimum current** (most throttled) —
    so a mid-slot curtailment excursion is caught, not just whatever the
    half-hour-boundary sample shows; falls back to the instantaneous reading when
    the recorder is unavailable.
  - **Storage:** new `dc_voltage1` / `dc_current1` / `dc_voltage2` / `dc_current2`
    columns, added to existing databases in place by an additive `ALTER TABLE`
    (legacy rows backfill to 0; verified on a 12k-row database with all rows
    intact). Per-site rows carry that site's trackers; the `_total` row carries the
    property-wide trackers.
  - Translations for the new fields added across all 11 supported languages.

## [1.6.7] - 2026-06-07

### Fixed
- **Export curtailment no longer reads as shading in the dampening calculation.**
  When clear-sky PV output exceeds household load plus the grid export limit, the
  inverter curtails — it holds output below what the panels could make — so
  `pv_actual` falls short of the forecast for a reason that has nothing to do with
  shading. The dampening side previously had only an inverter-clip guard (the
  tuning side already excluded export-limited records), so these curtailed
  clear-sky records pulled the dampening factor spuriously low on exactly the days
  it relies on. `compute_dampening` now clips the forecast to the achievable
  ceiling `total_pv + (export_limit − pv_export)`, floored at the delivered output
  so the ratio can never exceed 1.0: a curtailed record contributes a neutral ≈1.0
  ratio instead of a false penalty, and **no record is discarded** (unlike tuning,
  which excludes them). The export limit is taken from the base integration's
  `site_export_limit` (falling back to the manual `export_limit_kw` option; `0` =
  disabled, in which case this is a no-op, so existing behaviour is unchanged). A
  per-hour `forecast_clipped` count is surfaced on the Dampening sensor
  (`hour_NN_forecast_clipped`). Validated on a 12 k-row reference database: the
  high-sun-slot ratio recovers 0.909 → 0.943.

## [1.6.6] - 2026-06-06

### Changed
- **PV tuning now fits the most recent *clear-sky* records, not the most recent
  records of any weather.** `async_get_records_for_tuning` previously took the
  latest 2000 rows by timestamp and only then applied the clear-sky filter, so in
  a cloudy season the tuner could be left with a tiny, low-quality sample (e.g. 75
  winter records) while thousands of clear-sky rows sat unused in older data. The
  clear-sky filter (`clouds < cloud_threshold`) now runs **in SQL before the
  LIMIT**, so tuning fits up to 2000 clear-sky records spanning all seasons. The
  summer-high-sun / winter-low-sun angular diversity is exactly what constrains
  tilt and azimuth, so this materially stabilises the tuned result.

### Fixed
- **Dampening push rejected when a factor exceeded 1.0.** The base integration's
  `set_dampening` only accepts factors in `[0.0, 1.0]` (dampening attenuates a
  forecast, it cannot boost it), but `compute_dampening` has no upper clamp in the
  confident regime — so once enough history accumulated, an hour where measured
  output exceeds the Solcast forecast (ratio > 1.0) produced a factor > 1.0 and the
  **entire push failed** with *"Dampening factor value present that is not between
  0.0 and 1.0"*. Factors are now clamped to `[0.0, 1.0]` immediately before the
  push (a factor > 1.0 → `1.0`, i.e. no dampening for that hour — the closest the
  base model can represent). The unclamped value is preserved in the dampening
  sensor attributes for diagnostics, and a debug log notes when clamping occurs (a
  persistent > 1.0 hour means the Solcast forecast is under-predicting — often a
  sign the configured orientation/capacity is off).

## [1.6.5] - 2026-06-06

### Fixed
- **Panel azimuth convention mismatch in PV tuning.** The base integration and the
  Solcast API express panel azimuth as degrees from North with **West positive /
  East negative** (0=N, +90=W, −90=E, ±180=S), but the tuner's internal solar
  frame (`solar_position` / `_cos_incidence`) is **East positive** (0=N, 90=E).
  The manual `CONF_AZIMUTH` seed was fed into the optimiser **without** converting
  between the two (mirroring East↔West), the tuned result was **displayed** in the
  internal frame rather than the convention the user entered, and the dampening
  gate compared the two across mismatched frames. Tuning now converts the seed to
  the internal frame at every entry point (aggregate + per-site, incl. the
  manual-seed fallback), reports **Tuned Panel Azimuth** back in the Solcast
  convention so it is directly comparable to your configured value and your Solcast
  site, and the convergence gate compares within one frame. Two pure helpers
  (`panel_azimuth_to_internal` / `panel_azimuth_to_solcast`) make the round-trip
  explicit and tested. (Shading dampening was unaffected — it only ever compares
  solar azimuths to each other.) **Re-read the Tuned Panel Tilt/Azimuth sensors
  after upgrading** — on earlier builds the azimuth was mirrored and the mis-framed
  seed also distorted the tilt estimate.

### Changed
- **`tools/import_history.py` recomputes zenith as well as azimuth.** The importer
  already recomputed `azimuth` from each row's epoch (at the interval midpoint,
  `period_end_epoch − 900`, using the integration's own `solar_position`); it now
  recomputes `zenith` the same way. This normalises history collected with a
  *different* sun-position source — e.g. node-red-contrib-sun-position sampled at
  the period boundary, which is ~15 min and a few degrees off the midpoint the
  tuner and dampening expect — so imported rows are consistent with what the live
  integration writes. The tool also now creates the destination directory if it is
  missing (instead of a cryptic `unable to open database file`).

## [1.6.4] - 2026-06-06

### Changed
- **PV tuning no longer depends on scipy — works on a Raspberry Pi out of the
  box.** The tilt/azimuth optimiser was `scipy.optimize.minimize` (L-BFGS-B);
  scipy has no prebuilt ARM/Pi wheel and its from-source build fails under Home
  Assistant's locked-down environment (the meson permission error that broke the
  base integration in BJReplay/ha-solcast-solar #85). It is replaced by a
  pure-**numpy** coarse-to-fine grid search (`_minimize_grid`: full 5° sweep,
  then ±5° at 1°, then ±1° at 0.25° around the running best) — which is in fact
  the method Solcast notebook 3.4 itself uses. numpy is a core Home Assistant
  dependency with Pi wheels, so tuning now runs everywhere with nothing to
  install. Same geometry, same RMSE objective, ≤0.25° resolution; recovers a
  known synthetic orientation exactly. The grid search is shaped for low-power
  CPUs: it sweeps azimuth-outer so the one expensive transcendental
  (`cos(sun_az − panel_az)` over all records) is computed once per azimuth and
  the tilt sweep is a single vectorised numpy multiply-add, with peak memory
  bounded to one tilts×records block (≈14 MB even at 20k records). On a typical
  per-site dataset this is ~2× faster than a naive per-point loop. The record
  pre-filtering (cloud / clipping / export-limit / geometry exclusions) is also
  vectorised as numpy boolean masks instead of a Python per-record loop. End to
  end, tuning a 2,000-record site dropped from ~143 ms to ~63 ms here.

### Added
- **Optional history retention (cull old SQLite rows).** A new *Keep history for
  (days)* setting on the Storage step (`CONF_DB_RETENTION_DAYS`, default `0` =
  keep everything, so existing installs are unchanged) prunes rows older than the
  window on a daily timer, bounding the database on long-lived / low-power
  (Raspberry Pi) installs. Uses a plain `DELETE` (no `VACUUM`) so freed pages are
  reused without a heavy SD-card rewrite. Runs independently of auto-tuning, so it
  applies to logging-only setups. Seasonal dampening needs a cross-year window, so
  a value below ~400 days (≈13 months) logs a warning but is still honoured. This
  lands the retention half of the roadmap's database-efficiency item.
- **Dampening convergence gate (per-site).** Adaptive dampening is now held neutral
  (`1.0`, nothing pushed) for any array whose tuner has *confidently* converged on
  a tilt/azimuth that diverges materially from the orientation its Solcast site is
  configured with. This enforces the notebook 3.4b "tuned estimate" prerequisite —
  while the Solcast forecast is built on the wrong geometry, its actual/estimate
  ratio mixes orientation error with shading, so dampening would bake that error
  in. Trips when tuning has ≥ 50 clear-sky records **and** `|Δtilt| > 15°` or
  shortest-circle `|Δazimuth| > 25°`. A `dampening_gated` repair issue prompts the
  user to apply the *Tuned Panel Tilt/Azimuth* sensor values in their Solcast
  account; dampening resumes automatically once they agree. The gate is per-site
  aware (one mis-configured array doesn't freeze the others) and on by default —
  toggle *"Gate dampening until tuning agrees with Solcast orientation"* in the
  tuning options to disable.
- **Translations for 10 additional languages.** German, Spanish, French, Italian,
  Japanese, Dutch, Polish, Portuguese, Slovak and Urdu (`translations/<lang>.json`),
  covering the full config/options flow, selector options, entity name and both
  repair issues. Each mirrors `en.json` key-for-key.

### Fixed
- **Multi-site crash when OpenWeatherMap is absent.** The 1.6.3 fail-safe weather
  coercion was applied to the aggregate `_total` DB row but not the per-site rows,
  so a multi-site setup without OWM wrote `round(None, 2)` (crash) / `None` into
  the NOT NULL `clouds` column. Both the aggregate and per-site writes now share a
  single `_weather_for_storage()` helper that coerces unknown weather to the
  excluded `0 °C / 100 %` sentinel.

## [1.6.3] - 2026-06-05

### Fixed
- **Clear-sky (0% cloud) records no longer dropped from adaptive dampening.**
  `compute_dampening` read cloud cover as `int(r.get("clouds", 100) or 100)` (the
  same falsy-`0` bug fixed for tuning in 1.6.2). A genuine 0% reading — the
  clearest sky, the best data for a shading ratio — was scored in `_cloud_weight`'s
  zero band and excluded. Now `None`-aware: real `0` is kept, missing stays
  overcast.

### Changed
- **OpenWeatherMap is now treated as required for tuning & dampening, and the
  no-cloud-data path is fail-safe.** Cloud cover is the only input that lets these
  features isolate clear-sky periods, and it comes solely from OWM. Previously,
  with OWM disabled or a failed fetch, every record was stored as `clouds = 0`
  (perfectly clear) — so the clear-sky filter excluded nothing and could push a
  cloud-contaminated dampening curve to Solcast. Now:
  - missing/failed weather is stored as *unknown* and coerced to the excluded
    `100` sentinel, so such records can never masquerade as clear sky — tuning
    returns no result and dampening stays neutral (nothing pushed);
  - the **Cloud Cover** and **Weather Temperature** sensors report *unavailable*
    instead of a misleading `0 % / 0 °C`;
  - a **repair issue** is raised when a cloud-driven feature is enabled but no OWM
    source is configured, and cleared once a key is added.
- **Docs:** README reframes OWM from "optional" to required (with the free
  Current Weather Data API access requirements); `DESIGN_DOCUMENT.md` adds the
  tuning↔dampening "tuned estimate" prerequisite (notebook 3.4 → 3.4b), the
  fail-safe cloud-sentinel rationale, and a roadmap note on gating dampening by
  tuning convergence.

## [1.6.2] - 2026-06-05

### Fixed
- **Clear-sky (0% cloud) records no longer dropped from PV tuning.** `run_tuning`
  read cloud cover as `int(r.get("clouds", 100) or 100)`; because `0` is falsy, a
  genuine 0% reading — the clearest sky, exactly the data tuning most wants — was
  coerced to `100` and excluded by the cloud-cover filter. Missing/`None` is now
  distinguished from a real `0`, so clear records are kept while a missing value
  still defaults to overcast (excluded).

## [1.6.1] - 2026-06-05

### Changed
- **PV Power / PV Export / Battery Charge 30-min average sensors persist across
  restarts.** They now restore their last value on startup (HA `RestoreSensor`)
  instead of showing *unknown* until the first half-hour update cycle (up to
  ~30 min after a restart). The live value supersedes the restored one as soon as
  it arrives.

## [1.6.0] - 2026-06-05

### Changed
- **`solcast_solar` is now a hard dependency.** The manifest uses `dependencies`
  (was `after_dependencies`), so Home Assistant refuses to set up this
  integration when the base integration is absent — it cannot function without
  it.
- **Single config entry enforced.** Only one instance can be added (one base
  integration, one property, one shared database); a second add aborts.
- **Minimum Home Assistant aligned to 2026.5.4** in `hacs.json` (was 2025.3),
  matching the documented requirement.
- **License standardised on Apache-2.0.** Resolved a contradiction where the
  `LICENSE` file was Apache-2.0 but the README claimed MIT; renamed `LICENSE.md`
  → `LICENSE`, corrected the README, and added a `NOTICE` file.

### Security
- **OpenWeatherMap API key redacted from logs.** A failed fetch logged the
  aiohttp error verbatim, which embeds the request URL — and the key in its
  `appid` query param. The key is now scrubbed before logging.

### Fixed
- **Solar azimuth east↔west flip.** `solar_position()` did not normalise the
  hour angle to [-180, 180], so for sites whose local morning/afternoon falls on
  a different UTC calendar day from solar noon (e.g. UTC+10 mornings) the azimuth
  was mirrored east↔west. Zenith was unaffected (cosine is periodic). Now
  hemisphere- and longitude-agnostic, verified against an independent reference.
- **Existing databases are repaired in place.** A silent, one-time migration
  (gated by `PRAGMA user_version`) recomputes the stored `azimuth` for rows
  written before the wrap fix, reconstructed from each row's `period_end_epoch`
  and the site lat/lon. Only changed rows are rewritten.
- **Forecast columns no longer silently zero-filled.** The base integration
  stores `detailedForecast` `period_start` as `datetime` objects, which the slot
  parser rejected — zeroing `pv_estimate`/`10`/`90`. The parser now accepts
  `datetime`, ISO string and epoch.

### Performance
- **PV tuning objective vectorised** with numpy (≈59× faster on the objective;
  numerically identical) — meaningful on low-power CPUs.
- **Dampening records fetched once per run** instead of once per half-hour slot
  (the day-of-year window is identical across all 48 slots).
- **OpenWeatherMap uses Home Assistant's shared aiohttp session** instead of
  building a new connector every fetch.

### Added
- Debug-level logging at key data-flow checkpoints (per-cycle update summary,
  forecast estimate provenance, base-integration detection, tuning skips).
- CI: GitHub Actions for hassfest + HACS validation and the pytest suite.

## [1.5.2] - 2026-06-05

### Fixed
- Aligned the HACS display name (`hacs.json`) with the integration name —
  *Solcast Solar Enhanced* — so HACS no longer shows the stale *Solcast PV
  Forecast Enhanced* label.

## [1.5.1] - 2026-06-05

### Fixed
- **Wrong unit on the *Forecast Now* fallback.** When the base integration's
  in-memory coordinator data is unavailable, the *Forecast Now* (kW) sensor fell
  back to reading `forecast_remaining_today` — a kWh count-down — and surfaced it
  through a kilowatt-labelled sensor. It now derives the value from the current
  half-hour `detailedForecast` slot's `pv_estimate` (average kW over the slot),
  keeping the declared unit honest, and reads `0` when the attribute is absent.

### Docs
- Added a Home Assistant dashboard screenshot to the README installation section
  (`images/dashboard.png`).

## [1.5.0] - 2026-06-04

### Added
- **Built-in SQLite storage — zero configuration.** History is stored in a single
  file (`config/solcast_solar_enhanced.db`) using the Python standard-library
  `sqlite3` module — no server, no credentials and no extra dependency. It is
  enabled out of the box, so tuning and dampening work on a fresh install with
  nothing to set up. The store uses WAL mode and runs all calls in the executor;
  the schema is created complete on first run, so there are no migrations.
- **Storage diagnostics.** The *Database Records* sensor now exposes
  `latest_period_end`, `distinct_sites` and `sites` attributes, and the store logs
  its file path and row count at startup — handy for verifying that data is
  accumulating and for pointing tools like the sqlite-web add-on at the file.

### Removed
- **MySQL support is removed.** The integration is now SQLite-only: the MySQL
  backend, the `aiomysql` dependency, the `db_host`/`db_port`/`db_user`/
  `db_password`/`db_name`/`db_readonly` options and the storage-backend selector
  are all gone. The storage step in the setup/options flow is now a single
  *Enable history storage* toggle. To carry forward an existing MySQL history,
  export it to CSV (e.g. `mysqldump`/`SELECT ... INTO OUTFILE`) before upgrading;
  otherwise the built-in store starts fresh and rebuilds as data accumulates.

## [1.4.1] - 2026-06-04

### Fixed
- **`pv_estimate` is no longer written as zero.** The property-wide `_total` row
  sourced its forecast estimates from the base coordinator's in-memory
  `pv_estimate` key, which current `solcast_solar` versions don't expose, so the
  `pv_estimate`/`pv_estimate10`/`pv_estimate90` columns were stored as `0`. The
  `_total` row now reads the documented property-wide `detailedForecast`
  attribute off `sensor.solcast_pv_forecast_forecast_today` — the same source the
  per-site rows already use — and selects the slot matching the half-hour
  boundary. The base coordinator key remains a fallback when the attribute is
  unavailable.

### Changed
- **Update cycle now fires on the wall-clock half-hour grid.** The coordinator's
  free-running 30-minute interval (anchored to HA's boot time) is replaced with a
  listener that fires at `:00`/`:30` plus a small offset, so each energy-counter
  measurement window aligns to Solcast's half-hour slots instead of drifting. A
  small post-boundary offset lets boundary counter states post before the delta
  is read; the elapsed-time average-kW math and the 15–60 min acceptance guard
  are unchanged. Forecast slots are now matched on the snapped slot boundary
  rather than the drifting measured start.

## [1.4.0] - 2026-06-03

### Fixed
- **Dampening factors are now aligned to local time.** The 48-slot dampening
  array was built on UTC time-of-day, but the base `solcast_solar` integration
  applies `damp_factor[i]` to the i-th **local** half-hour. For non-UTC sites
  this shifted the whole curve by the UTC offset — e.g. for a UTC+10/+11 site,
  daytime periods received the night factor (~1.0), effectively disabling
  dampening during daylight. The slot grid is now built on local wall-clock time
  (each local slot converted to its UTC instant for the solar-position lookup).
- **Energy counters can no longer be misread as instantaneous power.** PV input
  auto-detection now decides energy vs power by the sensor's **unit**
  (`Wh`/`kWh`/`MWh` → energy counter; `W`/`kW` → averaged power), with
  `state_class` only as a fallback. Previously the decision keyed on
  `state_class`, so a `kWh` counter that omitted it was read as instantaneous
  power — a lifetime total interpreted as a huge `kW` value.

### Changed
- Standardised on **cumulative energy counters** as the recommended PV input.
  The power path remains for a rolling `mean_linear` statistics helper (a
  continuous sliding window with no `:00`/`:30` reset race) and for per-MPPT DC
  ratio sensors; the config-flow mode selector and docs were relabelled
  accordingly, replacing the legacy boundary-resetting Statistics-helper guidance.
- The dampening day-of-year window query now renders timestamps in UTC
  deterministically (DB session pinned to UTC), and solar position for stored
  rows and dampening slots is taken at the interval **midpoint** rather than the
  boundary.

## [1.3.0] - 2026-06-03

### Changed
- **Stored database timestamps now snap to the half-hour grid.** The 30-minute
  poll is free-running (anchored to setup/restart, not the wall clock), so
  `period_end_epoch` previously drifted off the `:00`/`:30` boundaries and the
  `(period_end_epoch, site)` unique key only coalesced exact-second collisions.
  Each stored `period_end` / `period_end_epoch` / derived `period_start` (for
  both the aggregate `_total` row and per-site rows) is now rounded to the
  nearest half-hour, aligning rows to Solcast's 48-slot UTC grid — the same grid
  the dampening calculation walks — so the unique key enforces one row per slot
  per site. The real wall-clock time still drives the energy-counter delta
  averaging and the tuning interval timer, so the average-kW math is unchanged.
  Side effect: two restarts within the same half-hour now collapse to one row
  (the second `INSERT IGNORE` is a no-op) rather than producing a near-duplicate.

### Documentation
- Documented the planned **Short-range Forecast Correction** design (purpose,
  activation conditions, `correction(n) = 1.0 + (recent_ratio − 1.0) × exp(−n/τ)`
  decay, stacking with dampening, planned `correction_tau` config). Still
  not implemented.
- Corrected the README "Adaptive dampening" section, which still described the
  pre-1.2.0 base-factor blend, to match the DB-only neutral-`1.0` calculation.

## [1.2.0] - 2026-06-03

### Changed
- **Shading dampening is now computed purely from database-collected history**
  and no longer consumes any dampening factors from the base `solcast_solar`
  integration. The confidence blend is anchored on a neutral `1.0`
  (`final = (1−α) × 1.0 + α × db_factor`) instead of the base factor, so the
  result ramps from a no-op toward the DB-measured actual/forecast ratio as
  data accumulates. When no usable DB data exists for a slot the factor stays
  at a neutral `1.0` rather than falling back to the base integration's values.
  Slot source labels changed accordingly: `base_fallback` → `no_data`,
  `blended` → `db_blended` (`db_history`, `night` unchanged). The
  `set_dampening` push and its skip-while-base-auto-dampening guard are
  unchanged.

### Fixed
- Corrected an unsatisfiable test dependency pin
  (`pytest-homeassistant-custom-component>=1.3`, which has no 1.x release) to
  `>=0.13,<0.14`.

## [1.1.1] - 2026-06-02

### Fixed
- Skip the dampening push (logging a single clear warning) when the base
  integration's **automatic dampening** (`auto_dampen`) is enabled — it rejects
  every manual `set_dampening` call with a `ServiceValidationError`, which
  previously spammed Home Assistant's core error log every 6 hours. The push is
  now also issued with `blocking=True` so any base-side service error is handled
  by the integration instead of leaking into the core log.

## [1.1.0] - 2026-06-02

### Added
- **Multi-site support** for multiple Solcast rooftop arrays on one property:
  - Auto-discovery of sites from the base integration's RooftopSensors
    (`resource_id`, name, capacity, capacity_dc, tilt, azimuth, compass_degrees).
  - Per-site storage: new `site` column and `(period_end_epoch, site)` unique key,
    with a safe, idempotent migration from the legacy single-column key; one row
    per site is written alongside the property-wide `_total` aggregate.
  - Per-site **PV tuning** (seeded from each array's Solcast orientation; results
    surfaced as a `per_site` attribute on the Tuned Panel Tilt sensor).
  - Per-site **dampening** pushed via `set_dampening` with the site `resource_id`.
  - **DC-ratio apportionment** for string inverters (e.g. Fronius) that share one
    AC output but expose per-MPPT DC: measured AC is split by each string's DC
    share (`ac × dcᵢ / Σ dc`).
  - Config-flow **per-site sensor mapping** step (shown automatically when more
    than one site is detected).
- **Flexible PV input modes** — each generation/export sensor can be read as a
  cumulative energy counter (`Wh`/`kWh`/`MWh`, `total_increasing`) or a power
  sensor (`W`/`kW`), with `Auto-detect`. Energy mode derives average kW from the
  energy delta over the *actual* elapsed interval (robust to polling drift),
  guards counter resets/rollovers and out-of-band gaps, and persists baselines
  across restarts via Home Assistant's `Store`.
- Property-wide export limit read automatically from the base integration's
  `entry.options["site_export_limit"]` (Watts → kW), preferred over the manual
  option.
- **Standalone PV tuning CLI** (`tools/standalone_tuning.py`) — runs the same
  optimisation against MySQL or a CSV export outside Home Assistant, per-site or
  aggregate.
- Expanded `pytest` suite (`tests/test_multisite.py` plus DB site-filter tests);
  117 tests passing.

### Changed
- Documentation (`README.md`, `DESIGN_DOCUMENT.md`, `CLAUDE.md`) now leads with the
  inverter **energy counter** as the recommended PV input; the HA Statistics
  `mean_linear` sensor is documented as an optional legacy approach rather than a
  prerequisite.

### Fixed
- Dampening push now calls the base integration's actual `set_dampening` service
  (comma-separated `damp_factor`, optional `site`) instead of the non-existent
  `set_dampening_factor`, repairing the dampening push for current base versions.

## [1.0.0] - 2026-06-01

### Added
- MySQL-backed historical storage of PV power, forecasts, solar position, weather
  and battery data.
- Automatic rooftop PV tuning — daily tilt/azimuth optimisation via scipy
  (L-BFGS-B).
- Adaptive shading dampening — quality-weighted factors blended with, and
  progressively replacing, the base integration's manual dampening.
- OpenWeatherMap cloud-cover integration for dampening quality weighting.
- Battery handling with Statistics-sensor priority and raw `net`/`separate`
  fallback.
- Grid export limit filter for PV tuning (`CONF_EXPORT_LIMIT_KW`) and the
  `TuningExportExcludedSensor` reporting records excluded by it.

### Fixed
- `total_pv` double-counting in tuning and dampening (`pv_actual` is the inverter
  AC output and already includes export and battery).
- Millisecond-epoch crash in `solar_position`, plus two config-flow bugs.
- `CREATE TABLE` permission error avoided by checking `information_schema` first.
- `NumberSelectorConfig` step rejected by HA 2026.x.

[1.16.1]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.16.0...v1.16.1
[1.16.0]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.16.0b3...v1.16.0
[1.16.0b3]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.16.0b2...v1.16.0b3
[1.16.0b2]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.16.0b1...v1.16.0b2
[1.16.0b1]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.15.0...v1.16.0b1
[1.15.0]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.15.0b3...v1.15.0
[1.15.0b3]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.15.0b2...v1.15.0b3
[1.15.0b2]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.15.0b1...v1.15.0b2
[1.15.0b1]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.14.0...v1.15.0b1
[1.14.0]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.14.0b2...v1.14.0
[1.14.0b2]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.14.0b1...v1.14.0b2
[1.14.0b1]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.13.1...v1.14.0b1
[1.13.1]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.13.0...v1.13.1
[1.13.0]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.13.0b1...v1.13.0
[1.13.0b1]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.12.0...v1.13.0b1
[1.12.0]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.11.1...v1.12.0
[1.11.1]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.11.0...v1.11.1
[1.11.0]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.11.0b7...v1.11.0
[1.11.0b7]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.11.0b5...v1.11.0b7
[1.11.0b5]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.11.0b4...v1.11.0b5
[1.11.0b4]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.11.0b3...v1.11.0b4
[1.11.0b3]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.11.0b2...v1.11.0b3
[1.11.0b2]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.11.0b1...v1.11.0b2
[1.10.3]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.10.2...v1.10.3
[1.10.2]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.10.1...v1.10.2
[1.10.1]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.10.0...v1.10.1
[1.10.0]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.6.6...v1.10.0
[1.6.6]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.6.5...v1.6.6
[1.6.5]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.6.4...v1.6.5
[1.6.4]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.6.3...v1.6.4
[1.6.3]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.6.2...v1.6.3
[1.6.2]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.6.1...v1.6.2
[1.6.1]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.6.0...v1.6.1
[1.6.0]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.5.2...v1.6.0
[1.5.2]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.5.1...v1.5.2
[1.5.1]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.5.0...v1.5.1
[1.5.0]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.4.1...v1.5.0
[1.4.1]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.4.0...v1.4.1
[1.4.0]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.3.0...v1.4.0
[1.3.0]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.1.1...v1.2.0
[1.1.1]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.1.0...v1.1.1
[1.1.0]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.0.0
