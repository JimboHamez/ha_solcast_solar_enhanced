# Release history

← [Back to the README](../README.md) · [All guides](README.md)

What each earlier release brought, newest first. The current release is described under [What's new](../README.md#whats-new) in the README, and the [CHANGELOG](../CHANGELOG.md) has the full detail of every release.

<details>
<summary><b>What landed in v1.16.0</b></summary>

**Stable: weather that can't go stale, inputs suggested on first setup, the export limit set here honoured again, and more record-only groundwork for telling an inverter holding back apart from shading.** Tuning and dampening work as before; the one difference is that half-hours stored without irradiance during an Open-Meteo outage get it back, so they can count again. The code is v1.16.0b3 unchanged, so if you've been running the beta there's nothing new. Thanks to @guiguan for two voltage-model bugs found on a three-string inverter.

- **Weather that can't go stale.** Without an OpenWeatherMap key, a failed Open-Meteo request used to leave the last reading in place for every half-hour of the outage. It now reads as unknown, the next request that succeeds fills in any daylight half-hour of the last 48 hours stored without irradiance, and a timeout is retried once.
- **The grid export limit on [Step 5](configuration.md#step-5--pv-tuning--dampening) is no longer ignored after a fresh Solcast PV Forecast install.** Solcast PV Forecast stores a site export limit of 0 until you set one there, and that 0 used to win, so tuning and dampening could no longer tell an export cap from shading. A 0 there now counts as not set. A limit above 0 there still takes precedence.
- **A repair issue when Solcast PV Forecast's automatic dampening blocks ours.** While it's on, Solcast PV Forecast refuses dampening from any other integration. The repair issue explains how to choose, and once you turn it off there this integration sends its factors at its next half-hourly update. The README also [lists the Solcast PV Forecast versions this integration is checked against](../README.md#compatibility).
- **Inputs suggested on first setup.** The Energy dashboard's solar and grid sensors, and a Fronius inverter's MPPT sensors, pre-fill [Step 1](configuration.md#step-1--site--system) when you add the integration. Tariff and daily meters are traced back to the sensor they meter, or left empty. Options and Reconfigure never pre-fill.
- **Export-hold step counts (record-only).** Two optional inputs on Step 1, grid power and generation power, let each half-hour count generation steps and how many the grid absorbed, which is how an inverter following the house under an export limit looks, plus cuts, where generation fell and the grid made up the difference. Nothing reads them yet.
- **Fixed for three or more trackers and for unequal strings** ([issue #109](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/109)). The voltage model now judges every tracker, per inverter, and trains when the strings have different lengths. It used to stop at two trackers and never train on unequal strings.
- **Less work on Home Assistant's event loop.** Each half-hour's sample processing now runs in the background.
- **No deprecation warning about this integration's device on Home Assistant 2026.12.** The main device is now registered the way 2026.12 expects; the old way stops working in 2027.12. Your devices, entities and history are unchanged.
- **Docs:** [reading the history store yourself](configuration.md#step-2--storage), and why off-MPP minutes show at dawn and dusk ([known limitations](troubleshooting.md#known-limitations)).

**Upgrading from 1.15.0?** Drop-in on Home Assistant 2026.8.0 or later; no Solcast base update is needed. Your settings, history and entities carry over. The new columns are added at start-up without a migration, and going back to 1.15.0 leaves them in place, unread. From any 1.16.0 beta nothing in the database changes.

[CHANGELOG](../CHANGELOG.md#1160---2026-12-11) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.16.0)

</details>

<details>
<summary><b>What landed in v1.16.0b3</b></summary>

**Beta: no more `DeviceInfo` deprecation warning on Home Assistant 2026.12.** One fix on top of v1.16.0b2, which is otherwise unchanged.

- **Home Assistant 2026.12 no longer logs a deprecation warning about this integration's device.** 2026.12 changed how a device's details are passed in, and warns when an integration uses the old way, as this one did when it registered its main device at start-up. The old way stops working in Home Assistant 2027.12. The device is now registered the new way, which works the same on every supported version from 2026.8. Your devices, entities and history are unchanged.

**Upgrading?** Drop-in over 1.16.0b2, 1.16.0b1 or 1.15.0 on Home Assistant 2026.8.0 or later; no Solcast base update is needed. From 1.16.0b2 or 1.16.0b1 nothing in the database changes. This is a pre-release, so HACS or the Marketplace only offers it once you turn on the integration's **Pre-release** switch.

[CHANGELOG](../CHANGELOG.md#1160b3---2026-12-11) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.16.0b3)

</details>

<details>
<summary><b>What landed in v1.16.0b2</b></summary>

**Beta: the export limit set here applies again when the base integration holds 0, and a repair issue tells you when Solcast PV Forecast's own automatic dampening is blocking ours.** Two changes on top of v1.16.0b1, which is otherwise unchanged.

- **The grid export limit on [Step 5](configuration.md#step-5--pv-tuning--dampening) is no longer ignored after a fresh Solcast PV Forecast install.** Solcast PV Forecast stores a site export limit of 0 until you set one there, and it accepts one only together with an export sensor. That 0 used to win, so every half-hour was stored with the limit unknown, and tuning and dampening could no longer tell an export cap from shading. A 0 there now counts as not set. A limit above 0 there still takes precedence.
- **A repair issue when Solcast PV Forecast's automatic dampening blocks ours.** While it's on, Solcast PV Forecast refuses dampening from any other integration, and until now that showed only as one line in the log. A repair issue now explains it and how to choose. Turn it off there and this integration sends its factors at its next half-hourly update, not up to six hours later. Translated into all 11 languages. The README also [lists the Solcast PV Forecast versions this integration is checked against](../README.md#compatibility).

**Upgrading?** Drop-in over 1.16.0b1 or 1.15.0 on Home Assistant 2026.8.0 or later; no Solcast base update is needed. From 1.16.0b1 nothing in the database changes. From 1.15.0 the new columns are added at start-up without a migration, and going back to 1.15.0 leaves them in place, unread. This is a pre-release, so HACS or the Marketplace only offers it once you turn on the integration's **Pre-release** switch.

[CHANGELOG](../CHANGELOG.md#1160b2---2026-12-05) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.16.0b2)

</details>

<details>
<summary><b>What landed in v1.16.0b1</b></summary>

**Beta: missed weather filled back in, inputs suggested on first setup, and more record-only groundwork for telling an inverter holding back apart from shading.** Tuning and dampening work as before; the one difference is that half-hours stored without irradiance during an Open-Meteo outage get it back, so they can count again. Thanks to @guiguan for two voltage-model bugs found on a three-string inverter.

- **Weather that can't go stale.** Without an OpenWeatherMap key, a failed Open-Meteo request used to leave the last reading in place for every half-hour of the outage. It now reads as unknown, the next request that succeeds fills in any daylight half-hour of the last 48 hours stored without irradiance, and a timeout is retried once.
- **Inputs suggested on first setup.** The Energy dashboard's solar and grid sensors, and a Fronius inverter's MPPT sensors, pre-fill [Step 1](configuration.md#step-1--site--system) when you add the integration. Tariff and daily meters are traced back to the sensor they meter, or left empty. Options and Reconfigure never pre-fill.
- **Export-hold step counts (record-only).** Two optional inputs on Step 1, grid power and generation power, let each half-hour count generation steps and how many the grid absorbed, which is how an inverter following the house under an export limit looks, plus cuts, where generation fell and the grid made up the difference. Nothing reads them yet.
- **Fixed for three or more trackers and for unequal strings** ([issue #109](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/109)). The voltage model now judges every tracker, per inverter, and trains when the strings have different lengths. It used to stop at two trackers and never train on unequal strings.
- **Less work on Home Assistant's event loop.** Each half-hour's sample processing now runs in the background.
- **Docs:** [reading the history store yourself](configuration.md#step-2--storage), and why off-MPP minutes show at dawn and dusk ([known limitations](troubleshooting.md#known-limitations)).

**Upgrading?** Drop-in over 1.15.0 on Home Assistant 2026.8.0 or later; no Solcast base update is needed. The new columns are added at start-up without a migration, and going back to 1.15.0 leaves them in place, unread. This is a pre-release, so HACS or the Marketplace only offers it once you turn on the integration's **Pre-release** switch.

[CHANGELOG](../CHANGELOG.md#1160b1---2026-12-03) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.16.0b1)

</details>

<details>
<summary><b>What landed in v1.15.0</b></summary>

**Stable: a history database about a quarter of the size, a tidier Battery Storage step that reads your sensor correctly, and record-only groundwork for telling inverter curtailment apart from shading.** Tuning and dampening read the same values as before, so **their results don't change**. The code is `v1.15.0b3` plus one fix; if you have been running the beta, that fix is all that's new. Thanks to @BJReplay and @guiguan for testing and traces.

- **A much smaller database.** Whole-property values are stored once per half-hour, every value as a compact integer, and empty night half-hours aren't written. Once compacted, the reference store went from 4.25 MB to 0.59 MB, about 1.6 MB a year.
- **The upgrade is automatic and checked.** It backs your database up first (`solcast_solar_enhanced.db.pre-v2.bak`), copies everything in one transaction, checks the copy and rolls back on any mismatch. Until you run [`compact_database`](entities-and-actions.md#services), both formats are written, so 1.14.0 can be reinstalled with its full history. See [going back to an older version](tools.md#going-back-to-an-older-version).
- **Battery Storage step:** all battery input in one place with help text, W sensors converted to kW (they were stored 1000 times too large), discharge never recorded as charge, a toggle for batteries that report charging as negative, and charge energy counters accepted.
- **Record-only curtailment groundwork:** optional grid voltage, inverter temperature and "inverter limited" sensors on [Step 1](configuration.md#step-1--site--system), plus per-half-hour measures (off-MPP minutes, the export limit in force, time at the limit, cloud vs shade dips, and a learned tracker-voltage model). Nothing reads them yet.
- **Installing an older version over a newer database no longer touches it.** It is opened read-only, and a repair issue explains what happened.
- **Fixed:** clearing an optional sensor in the options or Reconfigure now sticks; and going back to 1.14.0 from a compact database, then upgrading again, no longer stops recording.

**Upgrading from 1.14.0?** Drop-in on Home Assistant 2026.8.0 or later; no Solcast base update is needed. Your settings, history and entities carry over, and the migration runs once at the first start (under half a second on the largest database tested).

[CHANGELOG](../CHANGELOG.md#1150---2026-11-09) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.15.0)

</details>

<details>
<summary><b>What landed in v1.15.0b3</b></summary>

**Beta: a history database about a quarter of the size, plus more record-only groundwork for telling inverter curtailment apart from shading.** Tuning and dampening read the same values as before, so **their results don't change**. Thanks to @BJReplay for testing the upgrade on a battery system before release.

- **A much smaller database.** History moves to a new format that stores whole-property values once per half-hour and every value as a compact integer. Once compacted, the reference store went from 4.25 MB to 0.59 MB, about 1.6 MB a year. Empty night half-hours are no longer written at all.
- **The upgrade is automatic and checked.** It backs up your database first (`solcast_solar_enhanced.db.pre-v2.bak`), copies everything in one transaction, checks the copy against the original, and rolls back on any mismatch. Until you compact, both formats are written, so 1.15.0b2 can be reinstalled with its full history.
- **[`compact_database`](entities-and-actions.md#services) reclaims the space** once you're happy, after the last seven days agree in both formats. It never runs by itself. See [going back to an older version](tools.md#going-back-to-an-older-version).
- **Installing an older version over a newer database no longer touches it.** The database is opened read-only and a repair issue explains what happened.
- **More record-only measures each half-hour:** how long all arrays dipped together (cloud) or one dipped alone (shade), how long export sat at the limit, and how far each MPPT tracker's voltage sat above what it learned is normal, the signature of an inverter holding back. Nothing reads them yet.
- **Fixed:** clearing an optional sensor in the integration's options, or in Reconfigure, now sticks. It used to keep reading the sensor you'd removed.

**Upgrading?** Drop-in on Home Assistant 2026.8.0 or later; no Solcast base update is needed. Your settings, history and entities carry over, and the migration runs once at the first start. This is a pre-release, so HACS or the Marketplace only offers it once you turn on the integration's **Pre-release** switch.

[CHANGELOG](../CHANGELOG.md#1150b3---2026-11-06) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.15.0b3)

</details>

<details>
<summary><b>What landed in v1.15.0b2</b></summary>

**Beta: groundwork for telling inverter curtailment apart from shading.** When your inverter holds its output down, whether from an export limit, a network command (DOE) or derating, the lost output can be booked as shading. This beta starts recording what each half-hour looked like at the inverter, so a later release can keep those slots out of dampening and tuning. It only records: **nothing here changes tuning or dampening yet.** Thanks to @guiguan for the 5-second trace of a real event in [issue #109](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/109) that this is built and tested on.

- **Three optional sensors on [Step 1](configuration.md#step-1--site--system):** grid voltage, inverter temperature and an "inverter limited" binary sensor. Each half-hour stores the voltage maximum and median, the peak temperature, and the share of the slot the inverter reported holding back.
- **Off-MPP minutes from the MPPT sensors you already map.** Each half-hour counts the time every tracker on an inverter sat near open-circuit voltage while drawing little current, at the same moment. That's how an inverter holding back looks. Cloud, clipping and the few-second MPPT scans don't count.
- **The export limit in force** is stamped on every row.

**Upgrading?** Drop-in on Home Assistant 2026.8.0 or later. Your settings, history and entities are unchanged, and no Solcast base update is needed. The new sensors are optional. This is a pre-release, so HACS or the Marketplace only offers it once you turn on the integration's **Pre-release** switch.

[CHANGELOG](../CHANGELOG.md#1150b2---2026-10-30) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.15.0b2)

</details>

<details>
<summary><b>What landed in v1.15.0b1</b></summary>

**Beta: a tidier Battery Storage step that reads your battery sensor correctly.** Thanks to @BJReplay for the write-up in [discussion #104](https://github.com/JimboHamez/ha_solcast_solar_enhanced/discussions/104). Battery charge is only stored and shown on the **Battery Charge 30min Average** sensor, so nothing here changes tuning or dampening.

- **All battery input is in one place.** The battery sensor moved from Step 1 to the [Battery Storage](configuration.md#step-4--battery-storage) step. It keeps its value, so there is nothing to re-enter.
- **Every field explains itself**, and the raw-sensor type is labelled, in all 11 languages.
- **The pickers list only power sensors** (and energy counters for the charge-only sensor) instead of every entity.
- **Watts are converted to kW.** A W sensor was stored 1000 times too large.
- **Sensor reports charging as negative**: a new toggle for batteries with the opposite sign convention. Discharge is no longer ever recorded as charge.
- **A charge energy counter** (Wh/kWh) is accepted for the charge-only sensor.

**Upgrading?** Drop-in on Home Assistant 2026.8.0 or later. Your settings, history and entities are unchanged, and no Solcast base update is needed. This is a pre-release, so HACS or the Marketplace only offers it once you turn on the integration's **Pre-release** switch.

[CHANGELOG](../CHANGELOG.md#1150b1---2026-10-29) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.15.0b1)

</details>

<details>
<summary><b>What landed in v1.14.0</b></summary>

**Stable: your Solcast PV Forecast hourly dampening values are no longer reset, and an opt-in sun-position dampening mode is added for arrays behind a hard horizon.** The code is identical to `v1.14.0b2`; if you have been running the beta there is nothing new here.

- **Hourly dampening you set by hand is kept.** From 1.13.0, the first cycle reset Solcast PV Forecast's hourly dampening values to 1.0 whenever its granular dampening file was still empty, overwriting values you had tuned yourself. The reset is gone. Values already reset by 1.13.0 to 1.14.0b1 can't be brought back by this release. See [granular dampening](troubleshooting.md#about-the-base-integrations-granular-dampening-setting) for how the two sets of values interact.
- **Sun-position dampening, for a sharp horizon** (*PV Tuning & Dampening → Sun-position dampening (sharp horizon, beta)*), off by default. It builds each half-hour's factor from records taken with the sun in nearly the same place, so a shading edge that clears within a few degrees of sun is followed instead of smoothed out. Turn it on only if an array has a sharp obstruction such as a building, a roofline or a tree line: on an unshaded array it is slightly worse than the standard mode. The option keeps "beta" in its name while results from real installs come in ([#91](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/91)).
- **Auto dampening says what it takes over**, translated into all 11 languages.
- **Now in the HACS default catalog.** The [install steps](../README.md#hacs-or-marketplace-recommended) cover HACS and the Marketplace that replaces it from Home Assistant 2026.11. If you installed from the custom repository, you don't need to do anything.

**Upgrading from 1.13.x?** Drop-in on Home Assistant 2026.8.0 or later. Your settings, history and entities are unchanged, and no Solcast base update is needed.

[CHANGELOG](../CHANGELOG.md#1140---2026-10-29) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.14.0)

</details>

<details>
<summary><b>What landed in v1.14.0b2</b></summary>

**Beta: your Solcast PV Forecast hourly dampening values are no longer reset, and the integration is now in the HACS default catalog.** The opt-in sun-position dampening from v1.14.0b1 is unchanged.

- **Hourly dampening you set by hand is kept.** From 1.13.0, the first cycle reset Solcast PV Forecast's hourly dampening values to 1.0 whenever its granular dampening file was still empty. That was meant to clear the curve older releases had pushed there, but it could not tell that curve from values you had tuned yourself, so it overwrote those too, without saying so. The reset is gone. Values already reset by 1.13.0 to 1.14.0b1 can't be brought back by this release. See [granular dampening](troubleshooting.md#about-the-base-integrations-granular-dampening-setting) for how the two sets of values interact.
- **Auto dampening says what it takes over.** Its field description now explains that it turns on Solcast PV Forecast's granular dampening and replaces each site's factors, so dampening set by hand there stops applying while it is on. Translated into all 11 languages.
- **Install from HACS without adding a repository.** The [install steps](../README.md#hacs-or-marketplace-recommended) cover HACS on Home Assistant 2026.10 and earlier, and the **Marketplace** that replaces HACS from 2026.11. If you installed from the custom repository, you don't need to do anything.
- **README corrected, with a table of contents.** It now says tuning fits tilt only, and how many records each stage needs before you see a result. It also fixes several sensor and attribute names.

**Upgrading?** Drop-in on Home Assistant 2026.8.0 or later. Your settings, history and entities are unchanged, and no Solcast base update is needed. This is a beta, so HACS only offers it if you have turned on the integration's **Pre-release** switch.

[CHANGELOG](../CHANGELOG.md#1140b2---2026-10-21) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.14.0b2)

</details>

<details>
<summary><b>What landed in v1.14.0b1</b></summary>

**Beta: an opt-in sun-position dampening mode for arrays behind a hard horizon.** It is off by default, and nothing changes until you switch it on. It was built for one install in particular ([#91](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/91)): a single array whose morning sun is cut off by buildings and trees, where output goes from almost nothing to almost everything as the sun climbs 3–4°.

The standard dampening can't follow an edge that sharp. It matches each half hour against records taken with the sun up to about 10° higher or lower. Records from after the sun has cleared the obstruction therefore dilute the ones from behind it. It also holds the factor near 1.0, and no lower than 0.85, until it has seen enough clear-sky records. On that install it pushed 0.85 for half hours that really produce close to nothing.

- **Sun-position dampening** (*PV Tuning & Dampening → Sun-position dampening (sharp horizon, beta)*) builds each half-hour's factor from past records taken with the sun within a few degrees of the same place, in all weather, without the confidence hold-back.
- **Where history doesn't cover the sun's position yet, the standard factor is used.** At high latitudes in winter the sun drops below anything recorded so far, so the mode is never worse than the standard one there. The `sun_position_slots` attribute on the **Dampening Hours with DB Data** sensor, and on each array's **Shading** sensor, shows how many half hours the new mode is actually driving.
- **Checked against real history.** Each day's factors were rebuilt from earlier days only and compared with what the panels actually produced:
  - On the hard-horizon install, the daily total was 36% closer than with standard dampening, better on 32 of 38 days.
  - On an array with soft morning shading it was 9% closer.
  - On an unshaded array it was about 2% worse, because it chases noise the standard mode smooths out. That's why it is opt-in.

**Turn it on only if an array has a sharp obstruction**, such as a building, a roofline or a tree line that blocks the low sun. This is a beta, so HACS only offers it if you have enabled beta versions for this integration. Your settings, history and entities are unchanged.

[CHANGELOG](../CHANGELOG.md#1140b1---2026-10-18) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.14.0b1)

</details>

<details>
<summary><b>What landed in v1.13.1</b></summary>

**Patch: tested against Home Assistant 2026.10.0.** Nothing changes in how the integration behaves, and the minimum stays Home Assistant 2026.8.0.

- **Ready for Home Assistant's new form validation.** Home Assistant 2026.9 replaced the library that checks setup and options forms (voluptuous) with a compatible one called probatio, and 2026.10 is the first release whose type checks require it. This integration's forms already run on probatio, because Home Assistant redirects the old library to the new one, so the only change is a type-checking note in the code. The full test suite, strict type checking and Home Assistant's own integration checks all pass on 2026.10.0.

**Upgrading from 1.13.0?** Drop-in on Home Assistant 2026.8.0 or later. Your settings, history and entities are unchanged, and no Solcast base update is needed. If you are staying on an older Home Assistant for now, 1.13.0 keeps working just as well.

[CHANGELOG](../CHANGELOG.md#1131---2026-10-09) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.13.1)

</details>

<details>
<summary><b>What landed in v1.13.0</b></summary>

**Stable: dampening is sent to Solcast half-hourly instead of hourly.** The code is identical to `v1.13.0b1`; if you have been running the beta there is nothing new here.

- **Half-hourly, not hourly.** The shading correction has always been worked out for each half hour, then averaged into hourly values before being sent to Solcast. All 48 half-hourly values are now sent, so a morning that is shaded until 8:30 and in full sun after it no longer gets one in-between value for the whole hour.
- **Single-site installs are handled the same way as multi-site**: the correction goes to your Solcast site directly, and the Solcast integration's old hourly dampening settings are reset to 1.0 once on upgrade.
- **Current Hour Dampening** (diagnostic, off by default) shows the current half hour. Its `hour`, `factor_first_half` and `factor_second_half` attributes are replaced by `period_start` and `period_minutes`, so update any template that reads them.
- **Checked on a live install.** Six days on a two-array system confirmed that Solcast applied all 48 values per array, exactly as sent, including across the daylight-saving change. Expect a modest effect for now: most of the benefit arrives with sharper shading estimates in later releases.

**Upgrading from 1.12.0?** Drop-in. Your settings, history and entities are unchanged, and no Solcast base update is needed: base 4.5.2 through 4.6.1 all accept half-hourly factors.

[CHANGELOG](../CHANGELOG.md#1130---2026-10-08) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.13.0)

</details>

<details>
<summary><b>What landed in v1.13.0b1</b></summary>

**Beta: dampening is sent to Solcast half-hourly instead of hourly.** The shading correction has always been worked out for each half hour, but it was then averaged into hourly values before being sent to Solcast. When shading starts or clears partway through an hour, that averaging blurred the change: a morning that is shaded until 8:30 and in full sun after it got one in-between value for the whole hour. All 48 half-hourly values are now sent, which Solcast's own forecast periods match exactly.

- **Single-site installs are now handled the same way as multi-site.** Previously a single-site install's correction went into the Solcast integration's own hourly dampening settings. It now goes to your Solcast site directly, so it gets the half-hourly resolution too. On the first run after upgrading, the old hourly settings are reset to 1.0 so they can't come back with a stale curve later. You don't need to change anything in either integration.
- **Current Hour Dampening** (diagnostic, off by default) now shows the value for the current half hour. Its name is unchanged. Its `hour`, `factor_first_half` and `factor_second_half` attributes are replaced by `period_start` and `period_minutes`, so update any template that reads them.
- **Expect a modest effect for now.** A replay of 74 days of real data found half-hourly never worse than hourly, and about 6% better in the hours where the two halves genuinely differ. The measured shading curve is still fairly smooth from one half hour to the next, so most of the benefit arrives with sharper shading estimates in later releases.

**Upgrading?** Drop-in. Your settings, history and entities are unchanged, and no Solcast base update is needed: base 4.5.2 through 4.6.1 all accept half-hourly factors. This is a beta, so HACS only offers it if you have enabled beta versions for this integration.

[CHANGELOG](../CHANGELOG.md#1130b1---2026-10-02) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.13.0b1)

</details>

<details>
<summary><b>What landed in v1.12.0</b></summary>

**Requires Home Assistant 2026.8.0 or later** (was 2026.5.4). If you are on an older Home Assistant, HACS will not offer this update until you upgrade, and v1.11.1 keeps working in the meantime. This release keeps the integration current with Home Assistant's own APIs. It adds no features and changes no behaviour.

- **Array devices now link to the main integration device by device id.** Home Assistant deprecated the old identifier-based link in 2026.8, and it stops working in 2027.8. The id-based link only exists from 2026.8.0, which is what sets the new minimum.
- **Fixed ahead of Home Assistant 2026.12.** From 2026.12, Home Assistant rejects an integration that keeps a separate listener to reload itself after an options change on top of the flow's own reload. The options flow now handles its reload itself.
- **Other deprecated calls replaced**, before Home Assistant stops accepting them: leftover array devices are removed the current way, and the coordinator is given its config entry directly.

**Upgrading?** Drop-in on Home Assistant 2026.8.0 or later. Your devices, entities, history and settings are unchanged. Your Solcast base integration does not need updating: base 4.5.2 through 4.6.1 all work with this release.

[CHANGELOG](../CHANGELOG.md#1120---2026-09-23) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.12.0)

</details>

<details>
<summary><b>What landed in v1.11.1</b></summary>

**Patch: multi-array systems whose Solcast integration was installed before Home Assistant 2026.4 can now reach the sites step.** If you have two or more arrays and the setup wizard has always treated your property as a single array — never showing you the per-array sites step — this is why ([discussion #65](https://github.com/JimboHamez/ha_solcast_solar_enhanced/discussions/65)).

Site discovery only recognised rooftop sensors whose entity id contained `solcast`. The base integration has never asked Home Assistant to prefix its rooftop ids with the device name, so the id is whatever the core in use at the time derived: `sensor.<site>` on cores before 2026.4, and `sensor.solcast_pv_forecast_<site>` only on 2026.4 and later. Entity ids persist, so a base added on an older core keeps the unprefixed form forever — every rooftop was dropped, discovery returned no sites, and the wizard skipped the sites step without a word. Rooftops are now identified by the integration that owns them in the entity registry, independent of what they are called.

**Who is affected:** only installs where the base Solcast integration was first set up on a core before 2026.4 *and* the property has more than one array. Everyone else was already reaching the sites step and sees no change.

**Upgrading?** Drop-in. Nothing else moves — the code is otherwise identical to v1.11.0. After updating, open **Configure** on a multi-array property and you will be offered the sites step.

</details>

<details>
<summary><b>What landed in v1.11.0</b></summary>

**Stable release of the 1.11.0 line.** The code is identical to `v1.11.0b7`; if you have been running the betas there is nothing new here. If you are upgrading from **v1.10.3**, this is what changed.

- **If you have an export limit, partial curtailment is no longer mistaken for shading** ([#86](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/86)). The curtailment check compared the limit against the *average* export over each half hour, but a limit only ever bites *instantaneously* — a slot capped for ten of its thirty minutes looked uncapped while its output had been held down, and the shortfall was pushed to Solcast as shading. Each half hour now also records the **peak** export; where it reaches the limit the record is scored neutral instead. Verified on a live 8 kW system behind a 5 kW limit. Builds forward from the day you upgrade, and the **Dampening Hours with DB Data** sensor gains an `hour_NN_export_capped` attribute so a neutral hour can be told from an unshaded one. Sites with no export limit are unaffected.
- **Your roof gets a shading map.** The new **Shading Loss (Measured)** sensor — one for the property, one per array — works out how much direct sun each array loses and from which part of the sky, reporting a compass bearing and sun elevation, and whether the shadow is the kind a simple factor can describe. **Read-only**: nothing is sent to Solcast and your dampening factors are unchanged. Below about 15° of sun it flags its result as uncertain rather than hiding it.
- **One-meter systems can complete setup.** A third topology, **"one combined meter, no per-array data"**, for systems that report everything through a single sensor and expose nothing per array — a Tesla Powerwall 3 being the clearest case ([#77](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/77)).
- **The wizard refuses the mapping that quietly turned dampening off.** Putting the same whole-system sensor on every array — previously pre-filled, one click away — doubled each array's ratio, which the "nothing above 1" clamp turned into **no dampening at all** with no warning. It is now an error naming the fix. **If you have a multi-array system, reopen Configure once and check each array points at its own sensor.**
- **An array wired across several MPPTs can select all of them** on the sites step; they are summed before apportionment.
- Per-tracker **median DC current** is now recorded alongside the median voltage (the interval minimum was useless for shading — one cloud pinned it near zero), and the whole-property DC row is no longer empty on multi-array systems.

**Upgrading from 1.10.x?** Drop-in. Existing entities keep their IDs; the database gains its columns additively on first run. The curtailment peak and the median current are forward-only, so the correction and the shading map build from the day you upgrade.

</details>

<details>
<summary><b>How the 1.11.0 line got here — the seven betas, newest first</b></summary>

<details>
<summary><b>What landed in v1.11.0b7</b></summary>

**Beta: if you have an export limit, partial curtailment is no longer mistaken for shading.** Sites with no export limit are unaffected. (`v1.11.0b6` was an unreleased test build of this same change — there is no b6 release.)

The integration checks whether your inverter was being held at the export limit, so that a half hour of curtailment isn't scored as a half hour of shade. But that check compared the limit against the **average** export over the half hour, and an export limit only ever bites **instantaneously**. A slot capped for ten of its thirty minutes averages out well under the limit and looked uncapped — while its output had been held down the whole time it was capped. The shortfall was then booked as shading and pushed to Solcast as a lower forecast, and the usual "nothing above 1" safety clamp offers no protection in that direction. Every curtailment episode has two such shoulder half-hours by construction, so a curtailing site was mis-measured at least twice a day.

Each half hour now also records the **peak** export. Where the peak reaches the limit, the interval was capped and the record contributes a neutral factor rather than a penalty it didn't earn; where it stays below, nothing changes. Tilt tuning excludes capped records on the same test. Verified on a live 8 kW system behind a 5 kW limit: the peak reads 5.00–5.03 kW on every capped half hour while the mean sat at 3.7–4.9 kW, and fifteen midday slots on an unshaded north-facing array that the old test had scored as 0.78–0.91 shading now read as the neutral 1.0 they should.

**This only accumulates going forward** — the recorder history the peak comes from is kept for about ten days, so existing rows can't be backfilled. They keep the old behaviour exactly, and the correction phases in as new data arrives. On the **Dampening Hours with DB Data** sensor, an `hour_NN_export_capped` attribute now tells you when an hour is neutral because it was capped rather than unshaded.

</details>

<details>
<summary><b>What landed in v1.11.0b5</b></summary>

**Beta: nothing changes.** This release fixes documentation and adds a test so those mistakes stop happening. The integration behaves exactly as v1.11.0b4 did — if you are already on b4, there is nothing here you need.

Two sensors were named inexactly in this README. The troubleshooting section referred to `MPPT DC Voltage` when the entity is **MPPT DC Voltage (max)**, and to `Dampening` when the entity is **Dampening Hours with DB Data**. Searching Home Assistant for either short name finds nothing, so anyone following those sections was hunting an entity that does not exist under that name. Both are corrected, and the sensor tables below are now checked against the shipped entity names by a test — a documented name no sensor answers to, or a sensor missing from the tables, fails the build.

There is also a new offline analysis tool, `tools/differential_shading_fit.py`, for anyone with **two arrays at the same tilt and azimuth**. It measures shading by comparing the two arrays against *each other* rather than against the Solcast forecast, which takes the forecast's own error out of the measurement entirely. It reads your database, prints a report, and changes nothing — no factors are affected and nothing is sent to Solcast.

</details>

<details>
<summary><b>What landed in v1.11.0b4</b></summary>

**Beta: if one meter reports your whole system, the setup wizard now has an option that fits — and it no longer lets you pick the one that quietly turned your dampening off.**

Some systems report all their solar through a single sensor and expose nothing per array. A **Tesla Powerwall 3** is the clearest case: Tesla removed per-string data from every consumer API, local and cloud. The wizard offered two ways to describe a multi-array property and that was neither of them, so those setups simply could not get past the per-array page ([#77](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/77)).

There is now a third option — **"one combined meter, no per-array data"** — which asks for nothing else and tracks your property as a single system.

**You lose less than that sounds like.** Dampening is worked out *per hour*, so if you have an east-facing array and a west-facing one, the east array is most of your morning total and the west array is most of your afternoon. A morning shading loss still lands in the morning hours of the correction. What a single meter genuinely can't give you is the per-array sensors and per-array tilt tuning — per-array output cannot be recovered from one summed reading, and splitting it by forecast share only relabels the property-wide figure without adding anything.

**The more important half of this release is what it stops you doing.** Faced with no fitting option, the natural move was to pick "each array has its own generation sensor" and put the same whole-system sensor on every array — and that field came *pre-filled* with it, so it took one click. Every array then recorded the whole property's output. Each array's measured-vs-forecast ratio came out roughly double, and because a factor above 1 is clamped back to 1, the result was **no dampening at all** — on a Solcast install that the per-array push had already switched into per-site mode. Nothing warned you.

That is now a clear error explaining the fix, and the field is no longer pre-filled where the suggestion was the mistake. If you have a multi-array system, it is worth reopening **Configure** to check that each array points at its own sensor.

</details>

<details>
<summary><b>What landed in v1.11.0b3</b></summary>

**Beta: your roof now gets a shading map — which direction the sun has to come from, and how low it has to be, before something gets in the way.**

Until now the integration measured shading by asking "how much less than forecast does this hour usually produce?". That question is asked in the wrong units. Shading depends on **where the sun is**, but an hour of the clock means a different sun position in July than it does in December, so a real morning shadow gets averaged away across the season. On the reference system the measured morning loss was 30–59% while the correction actually applied was 0–3%.

The new **Shading Loss (Measured)** sensor asks the right question instead. Using the irradiance and output already in your database, it works out how much of the direct sun each array is losing, and from which part of the sky — reporting a compass bearing and a sun elevation. You get one for the property and one for each array.

It also reports **what kind of shadow it is**, using the per-tracker DC figures collected since b2. A shadow lying evenly across the panels drops the current while the voltage holds steady, and loses power in proportion to the area covered. One that triggers the panels' bypass diodes drops the voltage too, and does not behave proportionally at all. Only the first kind can be described by a simple correction factor, so the sensor tells you which you have.

**This is read-only.** Nothing here is sent to Solcast, and your dampening factors are exactly as they were. It is a diagnostic — the aim is that you can see what your roof is doing before anything acts on it.

Two honest limits, both reported rather than hidden. Below about 15° of sun elevation the method cannot cleanly separate "the sun is blocked" from "the sky is blocked", so results down there are flagged as uncertain. And shading that dims *every* array on the property equally is invisible to it — there is nothing left to compare against.

</details>

<details>
<summary><b>What landed in v1.11.0b2</b></summary>

**Beta: the integration now records the DC current your trackers actually held, not just their worst instant.** This is a data-collection release. Nothing reads the new figures yet, and your tuning, dampening and the factors pushed to Solcast are unchanged.

Each half hour, the per-MPPT capture already stored the *lowest* current seen in the slot — deliberately, because the lowest point is what reveals an inverter being throttled. That same number is useless for measuring shade: a single cloud crossing the sun for ten seconds drags the whole half hour down to near zero, and it does that worst at low sun, which is exactly when shading matters. On a live 74-day database it left **56 of 67 mornings with no usable 8am reading**.

Alongside it there is now a **median** current — the value the tracker held for most of the slot — matching the median voltage already recorded. The pair is what tells the two kinds of shade apart: current down with the voltage steady is a shadow lying evenly across the panels, while a voltage that drops with it means the panel's bypass diodes have kicked in. That distinction decides whether shading can be modelled at all, so it is worth collecting properly.

**This only accumulates going forward** — a lowest reading can't be turned back into a typical one after the event — so the sooner it is running, the more of this spring it captures.

**Also fixed: the whole-property DC row was empty on multi-array systems.** If you have more than one array and mapped each one's trackers on the sites step, the property-wide DC figures had been recorded once at setup and then stayed at zero, while the per-array rows filled up normally. The **MPPT DC Voltage (max)** sensor hid this — the headline number it shows was already drawn from the per-array trackers, so it looked fine. Its per-tracker attributes will go from zero to real values.

</details>

<details>
<summary><b>What landed in v1.11.0b1</b></summary>

**Beta: an array's DC share can now be measured across several MPPTs.** On the multi-site step, the per-array **DC/MPPT sensor(s)** field is a multi-entity picker — if one Solcast site is wired across more than one tracker, select all of that array's trackers and they are summed before the shared inverter's AC output is split between arrays.

This is for the common grouping where the number of MPPTs doesn't match the number of Solcast sites: four trackers at two pairs of similar angles, entered in Solcast as two sites. Previously each array's DC share accepted a single entity, so that layout needed a template sensor per array to sum the pair first. Reported from the community by a Sigenergy owner in exactly that position.

Summing is **exact, not an approximation** — only the *ratio* between arrays is ever used, so the units and scale cancel.

**Nothing to reconfigure.** Existing setups keep working untouched; re-saving the sites step migrates them to the new form.

</details>

</details>

<details>
<summary><b>What landed in v1.10.3</b></summary>

**Patch: adaptive dampening was measuring your shading correctly, then throwing almost all of it away.** If your shading sensor showed a real, consistent morning or evening loss but the factors pushed to Solcast sat within a couple of percent of "no correction at all", this is why.

The correction is blended toward a neutral 1.0 by a confidence weight, α, that grows as usable history accumulates. Two separate defects were holding α down:

- **Confidence fell as history grew.** The "average quality" term that sets the confidence bar divided by a plain record count, so every record far away in *solar position* — a different time of day entirely — dragged it down while contributing nothing. The more data you collected, the higher the bar climbed. It now measures what its name says: how clear the skies were in the records that actually inform each half-hour.
- **The seasonal window was permanently half-empty.** It looked ±14 days either side of today, but "after today" can only be filled by *last* year — so on a first-year install half the window never existed. It now reaches 28 days back and 14 forward, putting the span where data can actually be.

Also fixed, and not previously reported: **the seasonal window couldn't cross New Year.** It scored 29 December as 355 days away from a 5 January target instead of 7, so every install silently lost the immediately preceding week over the turn of the year.

On a live two-array system with genuine morning shading, the shaded array's 08:00 factor moved from `0.974` to `0.644` — against a measured ratio of `0.52`. **The measured ratio did not change at all**; only how much of it reached Solcast. Expect your dampening curve to deepen, and to deepen sooner on a new install.

The window width was chosen on measured accuracy rather than intuition: 28 days minimised the error of the pushed factor against the freshest available truth on both arrays, and the error changes sign by 45 days, so it is a real optimum rather than "more is better".

</details>

<details>
<summary><b>What landed in v1.10.2</b></summary>

**Patch: *Base Integration Status* read `not_detected` on Solcast PV Forecast 4.6.0 and 4.6.1.** The base integration stopped publishing itself to the place we looked, so a perfectly healthy install was reported as missing. ([#64](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/64) — thanks to **@frankie-boy-hgv** for the report and **@chess-m** for tracking down the cause and testing a fix.)

**The sensor was the only thing affected** — history collection, tuning and dampening all read the base integration by other paths and kept working throughout, which is why the database kept growing while the sensor said otherwise.

We now detect the base by its config entry rather than by an internal dictionary it no longer uses, so the check survives that kind of change. It's also honest in the other direction: if the base integration is installed but its entry has genuinely failed to load, the sensor says `not_detected` instead of being fooled by the placeholder actions the base leaves registered when it isn't running.

</details>

<details>
<summary><b>What landed in v1.10.1</b></summary>

**Patch: the inverter-clipping filter never fired.** If your inverter clips at midday — very common on a DC-oversized array — those saturated records were staying in the dataset with both measured output and forecast pinned at the ceiling, which pulls the shading ratio toward 1.0 in the most valuable hours of the day. Exactly what the filter exists to prevent.

Three things were wrong, all one root cause. The **System capacity** field was labelled *"kW DC"* while its only job is an **AC** threshold, so following the label set the ceiling 10–35% out of reach. Solcast's own site data settles it — `capacity` is the inverter nameplate (AC) rating, `capacity_dc` the panel rating — so capacity is now **read from Solcast automatically**, with the field relabelled and kept as a fallback. And per-array dampening was clipping at the *whole property's* capacity, which killed the filter per-array even on systems with no DC oversizing at all.

If your stored value still looks like a DC figure, you'll get a repair notice naming both numbers. **Expect your dampening curve to change around midday** — that's the filter working for the first time. ([#59](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/59))

</details>

<details>
<summary><b>What landed in v1.10.0</b></summary>

**The big one is dampening accuracy: two separate bugs were quietly throwing away the shading this integration had correctly measured.** Both are fixed, and both were confirmed against live generation data rather than argued from theory. If you have an array with real shading, this release is the one where the correction starts landing at its true size.

- **Shading was being measured against the integration's own corrections** ([issue #50](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/50)). The forecast it compared your output against had already been dampened by the factors it pushed last cycle — so each round it marked its own homework and drifted toward "no shading here". The maths settles on the **square root** of the true ratio: an array genuinely making 50% of forecast parks at a 0.71 factor instead of 0.50, while looking perfectly converged. Measured on a live dual-array install on 31 July, the contaminated comparison overstated the shaded array's performance by **7.25%**, and would have left roughly **20 percentage points of real shading permanently unapplied** once confidence matured. The ratio is now anchored to the base integration's pre-dampening forecast.
- **One bad Solcast poll could cancel a whole hour of shading** ([issue #52](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/52)). Your base integration polls Solcast about nine times a day, and now and then a poll re-forecasts a clear afternoon as cloudy — forecast drops to ~1 kW while your array cheerfully makes 3–4 kW. That single record entered the average as a ratio of 4.0 and dragged the hour above 1.0; since dampening can only *reduce* a forecast, the result was clamped to **zero dampening**, discarding what every honest record had measured.
- **Clear-sky days are now identified by measured irradiance**, not the weather model's cloud field — which runs biased high and false-overcasts precisely the clear days a shading measurement depends on.
- **The tuner now says "I don't know" instead of guessing.** Roof tilt turns out to be nearly indistinguishable from a change in fitted capacity, so on real arrays the "best" tilt is often decided by noise — one live install wandered between 7.8° and 30° across ten days against a configured 24.75°. **Tuned Tilt** now reports no value when the fit can't support one, with the reason in its attributes.
- **Every array is its own device**, with its own card carrying PV Power, Shading, Tuned Tilt, Azimuth, Tuning RMSE and a **Current Hour Dampening** sensor showing the exact factor in effect right now.
- **Non-English Home Assistant installs get their forecast data at all** ([issue #41](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/41)) — the English-only lookup used to find nothing and zero every forecast column.

**Upgrading from 1.9.x?** Drop-in. Your existing entities keep their IDs. One caveat: the undampened forecast can't be backfilled (the base integration only keeps ~28 days of it), so your existing history keeps using the old comparison and ages out over a fortnight.

</details>

<details>
<summary><b>Also in the 1.10.0 line — quality-scale housekeeping (Gold)</b></summary>

Nothing here changes how your forecast gets corrected. This brings the integration in line with Home Assistant's [Integration Quality Scale](https://developers.home-assistant.io/docs/core/integration-quality-scale/checklist), clearing every applicable **Bronze, Silver and Gold** rule.

Ten things you'll actually notice:

- **You can download diagnostics.** **⋮ → Download diagnostics** on the integration page now produces one file with the effective configuration, the last collector readings, the full half-hour dampening curve, the tuning fit and the store's coverage. Previously, answering "why is it doing that?" meant screenshotting a dozen entity attributes. Your OpenWeatherMap key and your site coordinates are redacted, so it's safe to attach to an issue.
- **There's now a Reconfigure option.** The full setup wizard can be re-run against your existing entry from the integration's menu, prefilled with what you have configured today. The options flow already covered the same ground; Reconfigure is what Home Assistant's UI now steers people to, and it writes both halves of the config so a value you enter can't be shadowed by an older options value.
- **Devices for arrays you stop measuring are cleaned up.** Removing an array in the sites step used to leave an empty device card behind that you couldn't get rid of. It's now removed on reload, and any array device we no longer own can be deleted by hand from its device page.
- **The README gained Examples, Troubleshooting and Known limitations sections** — ready-to-paste automations, a symptom-to-cause table for the things that actually go wrong (dampening that appears to do nothing, a Tuned Tilt reading *unknown*, per-site sensors sitting at zero), and a plain list of what this integration cannot do and why.

- **Every sensor name is now translated.** Fourteen sensors — Forecast Now/Today, Tuned Panel Tilt/Azimuth, Tuning RMSE, Database Records, MPPT DC Voltage, Dampening Hours with DB Data, Weather Temperature, Cloud Cover, the three 30-min averages and Base Integration Status — were still English-only in all 11 shipped locales, while the rest of the sensors were translated. They now follow your Home Assistant language like everything else.
- **Your OpenWeatherMap key is tested before it's saved.** Enabling OWM in the setup wizard now probes the API with the key you typed. A rejected key, an unreachable service or a blank key each stop you on the step with a specific message, instead of being accepted and then failing quietly on every fetch afterwards. (A brand-new OpenWeatherMap key can take a couple of hours to activate, so it may legitimately be rejected at first.) Open-Meteo is keyless and the database is a local file, so neither needs testing.
- **The three actions now tell you when they can't run — and when they didn't work.** `run_pv_tuning`, `run_dampening_update` and `fetch_weather` previously did nothing at all — silently — if the integration wasn't loaded, and a failure *inside* one was written to the log and otherwise swallowed, so the action reported success. Both now raise an error you can see. They're also registered at Home Assistant startup rather than when the integration loads, so automations that reference them keep validating even while it's disabled.
- **`fetch_weather` now actually refreshes Open-Meteo.** It only ever refreshed OpenWeatherMap — so on a default install, where Open-Meteo is the keyless source and OWM isn't configured, calling it did nothing whatsoever and still reported success. It now refreshes whichever sources you have enabled, and tells you if you've enabled none.
- **Sensors that have lost their data source now read *unavailable* rather than sitting blank.** *Weather Temperature* and *Cloud Cover* when no weather source is enabled or a fetch comes back empty; *MPPT DC Voltage (max)* when no per-string DC sensors are configured. A blank value can't be told apart from a genuine zero at a glance — *unavailable* can. See [the note in the quality-scale section](entities-and-actions.md#where-entities-read-unavailable-vs-unknown) for where this deliberately does *not* apply.
- **The README documents how to remove the integration** — including the two things deliberately left behind, and why: your history database (so reinstalling resumes instead of restarting the multi-week data build) and any dampening factors already pushed to Solcast.

> **One caveat, if you run Home Assistant in a language other than English.** Translated entity names mean Home Assistant builds entity IDs from the *translated* name. That only applies to entities being registered for the first time, so upgrading changes nothing — but a **fresh** install in a non-English language will get localized entity IDs rather than the English ones listed in the Sensors table below. Check the IDs in the UI before writing automations against them. This is the same mechanism behind the issue #41 fix, and it's inherent to naming entities the way Home Assistant asks.

</details>

<details>
<summary><b>How the 1.10.0 line got here — the ten betas, newest first</b></summary>

> **v1.10.0b9 — PV tuning now says "I don't know" instead of guessing your roof tilt.** The tuner searches for the tilt that best explains your clear-sky generation, but on many real roofs that search has no meaningful answer and it was reporting one anyway. Changing tilt turns out to be almost the same as changing the fitted capacity scale (only ~1–2% different across the whole plausible range), which the fit cancels out — so once your data is noisier than that, and real winter arrays are by a long way, the "best" tilt is decided by whichever records happened to arrive rather than by your roof. On one real install the tuned tilt wandered between 7.8° and 30° across ten days against a configured 24.75°, then drifted down to 2°. Not one of those numbers meant anything.

> The tuner now checks whether the answer is actually supported by the data, and the **Tuned Tilt** sensors report no value when it isn't — with the reason and the fit error in the attributes, plus the value it would have reported. (The b9 notes described this as *unavailable*; the state is in fact *unknown*, deliberately, because Home Assistant hides the attributes of an unavailable entity and the attributes are the whole point here.) The **orientation warning** added in b8 is silenced in that case too: it exists to tell you your Solcast tilt looks wrong, and it shouldn't say that on the strength of a number we know is noise. If your fit *is* good, nothing changes. **Honest limitation:** this catches "can't tell", not "confidently wrong" — an array with heavy morning shading can produce a tight fit at a badly wrong tilt, and that still gets through. Treat a reported tilt as a hint and check the Tuning RMSE before acting on it.

> **v1.10.0b8 — you can now watch the dampening factor that's actually in effect right now.** Until now the only way to see what dampening was being applied was to dig through the per-hour attributes on the *Dampening Hours with DB Data* sensor, and per-array there was nothing at all beyond a whole-day average. This beta adds a **Current Hour Dampening** sensor — property-wide, plus one per array — carrying the exact factor pushed to Solcast for the current local hour. Because it's a sensor state rather than an attribute it gets recorder history, so you can graph the dampening curve against your measured output over the day.

> These are **disabled by default**: they're a development and diagnostic aid, not something a normal install needs. Enable them from the integration's entity list if you want them. One thing worth knowing when reading one: a factor near `1.0` only means "no shading measured" when the `alpha` attribute is high. At low alpha it means "not enough records yet", and the state alone can't tell you which.

> **Also in b8: the orientation check no longer switches dampening off.** If PV tuning settled on a tilt that disagreed with your Solcast site by more than 15°, this integration used to hold that array's dampening flat at `1.0` until you fixed it. That turned out to be the wrong trade. The check's trigger is the tuned tilt — and tilt is often barely identifiable from real data, because changing it is only ~1–2% different from changing the fitted capacity scale, which the fit cancels out. On a real winter install the tuned tilt swung between 7.8° and 30° on noise alone, coming within **0.05°** of tripping the threshold and silently disabling a perfectly good shading correction. Suppressing a sound measurement on the strength of an unsound one is backwards, so the check is now **advisory**: you still get the repair-issue warning that your Solcast tilt may be wrong, but your dampening keeps working. The option is renamed accordingly ("Warn when tuning disagrees with Solcast orientation") and still defaults to on.

> **v1.10.0b7 — one bad Solcast forecast can no longer cancel out an hour of shading.** Your base integration polls Solcast about nine times a day, and occasionally a poll re-forecasts the afternoon as cloudy when it stays clear — the forecast drops to ~1 kW while your array happily makes 3–4 kW. That single record used to enter the shading average as a ratio of 4.0, dragging the whole hour above 1.0. Since dampening can only *reduce* a forecast, never boost it, the result got clamped to "no dampening at all" — throwing away the real shading every other record had measured. Nine honest records saying 20% shading, plus one bad poll, produced **zero** dampening.

> The shading ratio is now an **energy-weighted aggregate** rather than an average of per-slot ratios, so each record counts in proportion to how much energy it actually represents. A slot forecast at 0.2 kW can no longer shout as loudly as a slot forecast at 4 kW ([issue #52](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/52)). Nothing to configure. On real data this recovers shading that was previously being discarded — on one array, an hour that had been reading "no shading needed" actually warranted around 25%.

> **v1.10.0b6 — shading dampening no longer measures your output against its own corrections.** The shading factor is the ratio of measured output to forecast — but the forecast it read back from the base integration had *already* been dampened by the factors this companion pushed. So each cycle compared your array against a forecast it had itself lowered, and the ratio drifted toward "no shading". The maths settles at the **square root** of the true ratio: an array genuinely making 50% of forecast would converge to a 0.71 factor instead of 0.50, while looking perfectly converged. The ratio is now anchored to the base's **pre-dampening** forecast, so shading is measured against a figure this integration never touched ([issue #50](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/50)).

> The effect is small today (measured at ~0.5% on a real install) because it scales with dampening confidence — it would have grown to roughly **20 percentage points of shading never applied** as confidence matured. Nothing to configure. The corrected figure is stored per slot going forward; the base only retains ~28 days of pre-dampening history, so existing rows keep using the old denominator and are gradually replaced. The **Shading** sensor gains an `undampened_records` attribute showing how many records have the clean denominator yet.

> **v1.10.0b5 — forecast retrieval now works on non-English Home Assistant installs.** The base `solcast_solar` integration names its sensors via translation, so on a non-English HA the forecast-today entity id is localized — and the companion's hard-coded English lookup found nothing, zeroing every forecast column (so `pv_estimate` read 0 and per-site dampening/tuning was starved). The base sensor is now located by its untranslated `detailedForecast` attribute rather than its name, so it's found in any language ([issue #41](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/41)). English installs are unaffected. This release also hardens the codebase with strict type-checking enforced in CI (no behaviour change).

> **v1.10.0b4 — per-array cards gain Azimuth + Tuning RMSE, and the multi-site main card is de-cluttered.** Each array's own card now also shows its **Azimuth** (the orientation configured in Solcast, held fixed and never tuned) and a diagnostic **Tuning RMSE** (that array's fit error in kW — the trust signal for its tuned tilt). In a multi-site setup the property-wide **Tuned Panel Tilt / Azimuth / Tuning RMSE** sensors are now hidden on the main card by default, since the aggregate blends differently-oriented arrays and the meaningful values live per-array. New sensors also use localized entity names (all 11 shipped locales). Single-site installs are unchanged.

> **v1.10.0b3 — per-site dampening now uses your base integration's real per-site forecast, even across differently-oriented arrays.** The base `solcast_solar` integration publishes each site's forecast under a `detailedForecast_<resource_id>` attribute (with the resource_id's hyphens written as underscores); the companion wasn't matching that exact key, so it silently fell back to splitting the *property* forecast by capacity share — which is only valid when arrays share an orientation. It now reads the true per-site forecast where the base exposes it, so per-site shading dampening engages correctly **regardless of array azimuth**. (Installs where the base genuinely exposes no per-site detail are unaffected and keep the capacity-share fallback.)

> **v1.10.0b2 — multi-site dashboards get tidier: each array is its own Home Assistant device.** Instead of one device piling 20-plus entities onto a single card, every configured array gets **its own device and card** (nested under the main integration). Each array's card now carries these entities:

- **PV Power 30min Average** — that array's measured generation for the period (DC-share apportioned for shared-inverter setups).
- **Shading** — its measured daytime dampening factor (orientation, shading %, confidence and clear-sky basis in attributes).
- **Tuned Tilt** — its optimised tilt, promoted from an attribute to a first-class sensor (fit quality + configured tilt in attributes).
- **Azimuth** *(new in b4)* — its orientation as configured in Solcast (held fixed, never tuned), shown alongside the tuned tilt.
- **Tuning RMSE** *(new in b4, diagnostic)* — that array's tuning fit error (kW); the trust signal for its tuned tilt (lower = tighter fit). In the device's Diagnostic section.

In a multi-site setup the property-wide **Tuned Panel Tilt / Azimuth / Tuning RMSE** sensors are hidden on the main card by default — the aggregate blends differently-oriented arrays, so the meaningful values now live on each array's own card. (Single-site installs are unchanged: there the aggregate *is* the one site, so those stay on the main card.)

So you can see ground vs upper output, shading and tuning side by side, per array. Name each array on the sites step — it defaults to your Solcast site name.

**Upgrading?** Drop-in. On reload, your existing `… Shading` entities keep their IDs but **move** onto each array's new device, and the PV Power / Tuned Tilt sensors appear alongside them. No config change or migration.

> Also in this beta line (**v1.10.0b1**): adaptive dampening now finds clear-sky periods from **measured irradiance** (clearness index `Kt = GHI / clear-sky GHI`, Open-Meteo, on by default) instead of the biased model cloud field — governed by the existing **Clearness index threshold** option, with a new `clear_sky_basis` attribute; the **PV Forecast Confidence** load-scheduling sensor (0–100, high/medium/low — a decision aid, never a forecast); **per-site shading dampening now actually engages** (the property forecast is split across same-orientation arrays by capacity share when no per-site forecast exists); and Open-Meteo irradiance is recorded as a true **half-hour mean**. Earlier (v1.9.x): config-wizard screenshots, the topology selector, and microinverter setups not needing a whole-system sensor.

</details>

Full history in the [CHANGELOG](../CHANGELOG.md) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases).
