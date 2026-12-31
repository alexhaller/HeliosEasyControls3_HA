# CLAUDE.md — HeliosEasyControls3_HA

## Project overview

This is a Home Assistant HACS custom integration for the **Helios easyControls 3.0** ventilation unit (KWL). Communication with the device uses WebSocket on port 80. The integration is written in Python and follows the Home Assistant component pattern.

- Github project: https://github.com/alexhaller/HeliosEasyControls3_HA
- Project forked from: https://github.com/frawe/EasyControls3_homeassistant

Key files:
- [easycontrols3_instance.py](custom_components/helios_easycontrols3/easycontrols3_instance.py) — WebSocket client (`EasyControls3Instance`); parses raw binary frames from the device. Do not change the WebSocket binary frame format without also updating the parser `_parse_state`. It builds one frozen `DeviceState` per reply, which `EasyControls3Instance.state` returns; the platforms read every value from there, and the instance swaps it only as a whole.
- [__init__.py](custom_components/helios_easycontrols3/__init__.py) — HA entry point; sets up the `DataUpdateCoordinator` with a 60 s poll interval
- [config_flow.py](custom_components/helios_easycontrols3/config_flow.py) — UI config flow (only needs IP address)
- [const.py](custom_components/helios_easycontrols3/const.py) — shared constants (`DOMAIN`, etc.)
- [kwl_states.py](custom_components/helios_easycontrols3/kwl_states.py) — enums for the KWL operating modes and the cell state. Their member names (`AtHome`, `HeatRecovery`, …) are entity states and select options: never rename them.
- [device_list.py](custom_components/helios_easycontrols3/device_list.py) — model and type names by the codes the unit reports
- Platform modules: `binary_sensor.py`, `date.py`, `fan.py`, `number.py`, `select.py`, `sensor.py`, `switch.py`, `time.py`
- `strings.json` / `translations/en.json` (identical) and `translations/de.json` — config flow, error texts and every entity name; `icons.json` — every entity icon

## Development rules

This file is self-contained: everything that applies to this repository is stated here.

**Scope.** Change only what was asked for, and do not add comments to code you leave unchanged. Report anything else you notice instead of changing it.

**Checks.** Run them after every change and fix every finding before the change counts as done. Fix the cause; `# noqa`, `# type: ignore` and warning filters are the last resort.

```bash
ruff check .
ruff format --check .        # `ruff format .` fixes it
mypy custom_components/
pip-audit -r <file with the requirements from manifest.json>
pytest tests -q -p no:respx -o asyncio_mode=auto -o asyncio_default_fixture_loop_scope=function
```

- **Secret scan.** Before every push, run `betterleaks git . --redact --ignore-file .betterleaksignore` on the committed state (version as in `validate.yml`); push only if it finds nothing. Known harmless values are listed by fingerprint in `.betterleaksignore`. A real secret must be revoked: deleting it from the code is not enough. For a made-up value in a test, put `betterleaks:allow` in a comment on that line.
- `.github/workflows/validate.yml` is the reference for these commands and for the pinned `ruff` and `mypy` versions; bump those deliberately. Install `websockets` and `homeassistant` next to the tools, so that mypy sees the real types.
- pytest needs `requirements.test.txt` and does not run on Windows (`fcntl`); there, CI is the place where tests are verified. `hassfest` and the HACS check run in CI only.
- **Requirements** in `manifest.json` stay empty as long as Home Assistant provides the libraries: a second pin can break the system. Add only a package that neither core nor a declared dependency installs.

**Commits and releases.** Commit messages follow Conventional Commits. Release Please prepares a release PR with the changelog and manifest version. Merge it after the required checks pass to publish its `v` tag and GitHub release. Versioning follows Conventional Commits: `feat` → minor, `fix` / `perf` / `revert` → patch, a breaking change → major; `docs`, `chore`, `refactor`, `style`, `test`, `build` and `ci` release nothing. Never edit `version` in `manifest.json` or `CHANGELOG.md` by hand.

**Home Assistant conventions.**

- Python 3.14+, minimum HA Core 2026.9.0 (`hacs.json`). Build schemas with `probatio`, never `voluptuous`: HA replaced it in 2026.9.
- No blocking I/O in async methods or at module top level; keep `"import_executor": true` in `manifest.json`.
- Per-entry state lives in `entry.runtime_data`, not in `hass.data[DOMAIN]`. Change a config entry only through `hass.config_entries.async_update_entry()`.
- Platform entities read from the coordinator, and all device or API access goes through the client class. Declare `PARALLEL_UPDATES` in every platform module: `0` if it only reads, `1` if it writes.
- Entity unique IDs are stored in every user's registry: never change their format without a migration.
- Entity names and icons live in `strings.json` / `translations/*.json` and `icons.json` by `translation_key`, not in the code (exception: `_attr_name = None` for the entity that carries the device name).
- `strings.json` and `translations/en.json` must be identical; `translations/de.json` has the same keys.
- Services that change credentials or network settings, reset the device, send raw commands or write files are registered with `async_register_admin_service`. Never log tokens, PINs, passwords or raw config entry data.

## Register mapping — never guess, always verify

Every register address must be justified by the unit's own firmware, not by
reverse engineering from behaviour. The device's web UI ships the complete
register table in clear text.

- **The table is in the repo**: [docs/registers.json](docs/registers.json), ~870
  `VlxDevConstants` entries. Regenerate with
  `python scripts/extract_registers.py <device-ip>`. Look up any address there
  *before* using it; if the firmware name does not describe the setting you
  want, the address is wrong.
- **The UI bindings are in the same bundle** (`http://<device-ip>/js/bundle.js`,
  gzip-encoded). Searching for `modbus:VlxDevConstants.<NAME>` yields the control
  definition with its value list, its `min`/`max` and any inversion — e.g.
  `A_CYC_COOLRECOVERY_DISABLED` and `A_CYC_BYPASS_LOCKED` are both inverted, and
  `list_helios` / `helioslist` override the generic value list on Helios units.
  A register with no binding has no value list to copy: expose it read-only
  rather than inventing one.
- **The frame layout is in the bundle too**, as `RANGE_START_*` / `RANGE_END_*`
  constants plus `vlxBufferSize`. Never derive a buffer offset by counting from
  a neighbouring value — read it off that table. Two consequences: each range's
  first word is a length marker (so the first real value is at `buf_start + 1`),
  and ranges for absent hardware are dropped from the reply, which shifts
  everything after them. Anything past the weekly schedule must resolve its
  offset by walking those markers. See the frame layout table in the README.
- **Then round-trip it against the device**: write a changed value, confirm the
  mapped read offset picks up exactly that value *and* that the unit's own web UI
  reflects the change, then restore the original. A write that is acknowledged
  proves only that the address exists — not that it is the right setting.

**Firmware updates**: check the release notes at
https://www.heliosventilatoren.de/de/release-notes-easycontrols-3-0 on every
project review. A new firmware version can add,
move or drop registers and change the frame layout: if one has come out since the
last check, regenerate `docs/registers.json` from a unit running it and compare
the bundle's `RANGE_START_*` / `RANGE_END_*` table before changing any mapping.
Last checked 2026-12-05: newest is 1.0.29 (2026-07-14, "Bugfixes" only), the
firmware the mappings are verified against.

Do not record a mapping as verified on the strength of a UI reading alone.
Registers that merely happened to be written at the same time as a UI observation
have produced wrong mappings here before: the Temperature Control Mode was pointed
at `A_CYC_USED_SETTINGS_VARIABLES` (0x5001), and the Bypass, Stepless Bypass,
Cool Recovery and Heat Exchanger switches wrote into defrost parameters and I/O
configuration registers.

A rejected write is silent — the device just omits the `02 00 F5 00 F7 00`
acknowledgement. `_check_write_response` raises `WriteRejected` for this; never
downgrade that back to a log line.

## Project-specific notes

- **Entity names and icons live in the translation files, not in the code.** Each entity
  description has a `translation_key` (lowercase snake_case, hassfest rejects anything else);
  the name is `entity.<platform>.<translation_key>.name` in `strings.json`, `translations/en.json`
  and `translations/de.json`, the icon `entity.<platform>.<translation_key>.default` in
  `icons.json`. A new entity needs the three name entries (and the icon entry, if it has one);
  `tests/test_translations.py` fails otherwise.
  Do not set `name=` or `icon=` on a description. The indexed RH/CO2/VOC sensors share one key each
  and fill `{index}` through `translation_placeholders`.
- **A description's `key` is not its `translation_key`.** The `key` (`OutsideTemperature`,
  `atHomeFanSpeed`, …) is part of the entity's unique id, `<serial>_<key>`, and stored in every
  user's entity registry: never rename one, however un-Pythonic it looks. The English names are
  equally fixed, because the entity IDs of new installations are derived from them.
  On a Home Assistant set to German, entities created from then on get their entity ID from the
  German name (German is one of core's `NATIVE_ENTITY_IDS` languages); existing IDs are kept.
- **The diagnostics dump** lists the fields of `DeviceState` under their own names; `host`, `url`
  and `serial_nr` are redacted. Renaming a field changes that output, nothing else.

- **Minimum HA Core is 2026.9.0** (`hacs.json`), because the config flow imports
  `probatio`, which HA only ships from 2026.9 on. It also covers the older floor
  of 2026.7.0 that `UnitOfRatio.PARTS_PER_MILLION` needs for the ppm units.
  Lowering the minimum below 2026.9 raises `ImportError` on older cores; below
  2026.7 it would additionally require reverting to `CONCENTRATION_PARTS_PER_MILLION`
  (that pair was changed, reverted and changed again in e1687e2, 31226f3).

- **Domain is `helios_easycontrols3`.** It was `HeliosEasyControls3_HA` until v3, which HA rejects as
  an integration domain (only lowercase letters, digits and `_`): the brands API refused the bundled
  icon and the 2026.11 Marketplace refused every update. `__init__.py` migrates entries left under
  `LEGACY_DOMAIN` - devices and entities move to the new entry with their entity IDs intact. Keep that
  migration until no user can still be on a v2 install.
- **pip-audit** domain for this project is `helios_easycontrols3`; `requirements` is empty: `websockets` is bundled by HA core, and the filter due date uses the stdlib `datetime.timedelta`, so `python-dateutil` (once listed for `relativedelta(days=...)`) is no longer needed.
- **Brand assets**: `custom_components/helios_easycontrols3/brand/icon.png` (256×256) and `brand/icon@2x.png` (512×512), Helios red #C62828.
