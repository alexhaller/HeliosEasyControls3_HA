## [3.6.0](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v3.5.3...v3.6.0) (2026-12-20)

### Features

* add a German translation ([205a141](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/205a141fa8d1bede3b17a45f13fb854784c8b7cd)), closes [#14](https://github.com/alexhaller/HeliosEasyControls3_HA/issues/14)

### Bug Fixes

* make entities of absent optional ranges unavailable ([86a4142](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/86a4142a0b7ebc487a2519bda2ce4a7af182cd4f))
* refuse a single fan speed for the Individual mode ([50a6549](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/50a65494100cec6c548e55122c2896630b14155e))
* reject a short reply before parsing it ([6f9c6db](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/6f9c6dbf885e1ca5ec0fdd3c9aebf9c46abb1acf))
* reject timed function dates the unit cannot store ([189879e](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/189879e54a8e872b99e37f61eb3870d409450e14))
* require the host in the config flow form ([2402ef8](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/2402ef84854b1846161b064617e3e7ab66df02b2))
* skip the extended block when it does not fit into the reply ([56e8f0e](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/56e8f0e6d1c834433d43aa8648427c407de95c23))
* validate the fan speed before turn_on writes anything ([f54c56a](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/f54c56ae4b821e6c81899202bcca6563c8bc1702))

### Documentation

* check the easyControls firmware release notes on every review ([2a63baf](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/2a63baf9abf30294e0a1f3664158e3133bf9ef9c))
* describe the device state, translations and icons in CLAUDE.md ([b338baa](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/b338baacdbbcef9e1bf59cb487e146ef6d6aff88))
* **readme:** give the write frame length in words ([bfe50fb](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/bfe50fb3f41068a576aabf31eb71c8999efc415d))

### Code Refactoring

* describe the binary sensors with entity descriptions ([6356d8d](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/6356d8d234d1ae214b92e30f746d9024d9d06858))
* describe the numbers with entity descriptions ([864397c](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/864397c60fa4f99b3a339ceae40a7083c8abd13d))
* describe the selects with entity descriptions ([5e4326d](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/5e4326d9f50a73e12970628b1e35d4e0177ed0f2))
* describe the sensors with entity descriptions ([38fb7a9](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/38fb7a9478e55595077ab1e242c606c27c7b5f61))
* describe the switches with entity descriptions ([a7270ae](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/a7270aeb855bbd031fe57547e0bfe19678f27d19))
* describe the time and date entities with entity descriptions ([104f3d7](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/104f3d7d572c95458461e41694884c13a9f832f2))
* drop dead code from the device layer ([bcd9267](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/bcd926773679fe8b43ec5b2a0a007865d4623cb8))
* move the entity icons to icons.json ([b95ad4d](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/b95ad4db4a520c13343beaa94fea13c3f5e0ac5f))
* parse each reply into one immutable device state ([d3d87c9](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/d3d87c9bd30f9bd27626a8523a2b282cfe6c1dfe))
* share the connection test of the two config flow steps ([6928d7e](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/6928d7e1743bda55cdcb0243e947ffc2e9f41ebc))
* take the entity names from the translation files ([a5e33e5](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/a5e33e5ed1f02735b6b510fe55f23e8104d0b0fe)), closes [#14](https://github.com/alexhaller/HeliosEasyControls3_HA/issues/14)
* use PEP 8 names in the device layer ([248d381](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/248d381738889e0a7758428c6baaa426a1a12dee))

## [3.5.3](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v3.5.2...v3.5.3) (2026-11-27)

### Bug Fixes

* put brackets around an IPv6 address in the WebSocket URL ([68fecdb](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/68fecdbfebd64d1445628e0cfc8bd736dc071c93))

## [3.5.2](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v3.5.1...v3.5.2) (2026-11-27)

### Bug Fixes

* accept any host that connects in the config flow ([ed9af14](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/ed9af14dd6aff4dda049fd3babf3f7dae61d8769))

## [3.5.1](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v3.5.0...v3.5.1) (2026-11-26)

### Bug Fixes

* ship the brand icon at the sizes hassfest accepts ([0d24588](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/0d24588959cdc0d6fbd3cd9db775ac79614637c0))

## [3.5.0](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v3.4.0...v3.5.0) (2026-11-10)

### Features

* make user-facing exceptions translatable ([598c511](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/598c511d5e5fc3776565162e57f19086d58e5f92))

## [3.4.0](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v3.3.0...v3.4.0) (2026-11-09)

### Features

* add diagnostics and move to runtime_data ([dbadd33](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/dbadd33f776b04b20f19745840d325572b82e833))

## [3.3.0](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v3.2.0...v3.3.0) (2026-11-09)

### Features

* **config_flow:** add reconfigure step to change the unit's host ([05ef3cc](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/05ef3ccd270b79a671388a4d655366fa228e0e76))

### Bug Fixes

* **config_flow:** abort with already_configured for a duplicate host ([a8e04e8](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/a8e04e8c48323ce4b176d8931837ef7a225b28ff))
* **config_flow:** compare hosts case-insensitively and count ignored entries ([a1da980](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/a1da98026fd43c30e9ff094148a28d6233955c57))

### Documentation

* **readme:** install from the Marketplace search ([22b7ae4](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/22b7ae473dcf27b9ec52afc98020ca14c300c5e5)), closes [hacs/default#13645](https://github.com/hacs/default/issues/13645)

## [3.2.0](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v3.1.2...v3.2.0) (2026-11-09)

### Features

* add a fan entity and use the web UI limits for the air temperature targets ([81bcff6](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/81bcff6588884d451407a9fd79aaf67aeca6da08))

## [3.1.2](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v3.1.1...v3.1.2) (2026-11-09)

### Bug Fixes

* display gated device-selected CF airflow units ([68d02ce](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/68d02ce152325e08b14a718fb757b309ed84e521))
* name device type 107 as 40055-005 ([3940bb5](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/3940bb524480c514e94b882ebc84573f71d22ae3)), closes [#3](https://github.com/alexhaller/HeliosEasyControls3_HA/issues/3)

### Documentation

* describe CF units and firmware compatibility assumption ([0b3d107](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/0b3d10796ba71331eeb99d6c06f5cea42d0361cc))

## [3.1.1](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v3.1.0...v3.1.1) (2026-11-07)

### Bug Fixes

* drop python-dateutil, the filter due date needs only timedelta ([615d1a1](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/615d1a1a0a8f54e8297f870ac906ededa12b2762))

## [3.1.0](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v3.0.1...v3.1.0) (2026-11-07)

### Features

* show the firmware version and take over the open contributor fixes ([eddd8e5](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/eddd8e592d23b04cbae103acca589a8c1160d9ea)), closes [#4](https://github.com/alexhaller/HeliosEasyControls3_HA/issues/4) [#5](https://github.com/alexhaller/HeliosEasyControls3_HA/issues/5) [#6](https://github.com/alexhaller/HeliosEasyControls3_HA/issues/6) [#8](https://github.com/alexhaller/HeliosEasyControls3_HA/issues/8) [#7](https://github.com/alexhaller/HeliosEasyControls3_HA/issues/7) [#7](https://github.com/alexhaller/HeliosEasyControls3_HA/issues/7)

## [3.0.1](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v3.0.0...v3.0.1) (2026-11-07)

### Bug Fixes

* find the legacy entry by host and document the step that starts the migration ([c53469c](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/c53469c0a6a3f4a117c3fb4c6eb8a3e9cd523ee3))

## [3.0.0](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v2.0.0...v3.0.0) (2026-11-07)

### ⚠ BREAKING CHANGES

* the integration domain is now helios_easycontrols3. Remove
the integration in HACS or the Marketplace (keep its entry under Devices &
services) and install it again; the entry is migrated on the next start.

### Features

* rename the domain to helios_easycontrols3 and migrate old entries ([31d783e](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/31d783ea1f4eb3e55999bec14b5c8f9fd80a97c2)), closes [#9](https://github.com/alexhaller/HeliosEasyControls3_HA/issues/9)

## [2.0.0](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v1.10.0...v2.0.0) (2026-10-09)

### ⚠ BREAKING CHANGES

* requires Home Assistant 2026.9.0 or later.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>

### Features

* build schemas with probatio and require Home Assistant 2026.9 ([de88034](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/de8803427d79415ff660a3e9b61b3ab8bcf63c7a))

## [1.10.0](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v1.9.0...v1.10.0) (2026-09-20)

### Features

* expose the IO outputs, constant-flow and timed-function registers ([0a03c2c](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/0a03c2c387b67061ffdce8bc42caf6024e473572))

## [1.9.0](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v1.8.15...v1.9.0) (2026-09-19)

### Features

* require HA 2026.7.0 and use UnitOfRatio for the ppm units ([df48b22](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/df48b225092fba6852cf48d1ea62add348b2a301))

### Documentation

* record why CONCENTRATION_PARTS_PER_MILLION must stay ([2820cb7](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/2820cb795ddb3f6b615847355b61a1474ca25070))

## [1.8.15](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v1.8.14...v1.8.15) (2026-09-19)

### Bug Fixes

* restore CONCENTRATION_PARTS_PER_MILLION for the ppm units ([31226f3](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/31226f3fec08c441ceaca85696e72b9ffb72e4d2))

## [1.8.14](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v1.8.13...v1.8.14) (2026-09-19)

### Bug Fixes

* point five settings at the registers the firmware actually defines ([774b11a](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/774b11a830073b252906d3d401abe6eddc0bad23))

### Documentation

* record the firmware register table and how to derive mappings ([2fe0721](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/2fe07211a523db6fab44fd7348da9eb128dad93d))

## [1.8.13](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v1.8.12...v1.8.13) (2026-09-18)

### Bug Fixes

* correct register and value mappings verified against the device ([118323e](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/118323ef1feedde6a57df10a23a3d33dbcacce1f))
* surface writes the device refuses instead of only logging them ([c6a151f](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/c6a151f745e4378b36d3d80a811d39c519499c64))

## [1.8.12](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v1.8.11...v1.8.12) (2026-08-06)

## [1.8.10](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v1.8.9...v1.8.10) (2026-05-23)

### Bug Fixes

* remove websockets from requirements and add import_executor ([be7deba](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/be7debad556fac7d3d7027063ae26a740711479a))

## [1.8.9](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v1.8.8...v1.8.9) (2026-05-18)

### Bug Fixes

* rename fireplace unique IDs to individual ([e66bd38](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/e66bd38501fd62365b7ba62b75fcb834703ac0ad))

### Documentation

* overhaul README — update entities, fix register map, resolve verified items ([e3aa49d](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/e3aa49dfeb3b2734e0fd09d804380d1c7d143cb3))

### Code Refactoring

* rename fireplace -> individual in all internal identifiers ([11aef41](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/11aef41f02c75650beaebae1f782eb2e31ae4aa2))

## [1.8.8](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v1.8.7...v1.8.8) (2026-05-17)

### Bug Fixes

* always show CO2/VOC limit regardless of sensor count ([4ef9688](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/4ef9688d3207a957c133cb9c0e79ee10af4887d2))

## [1.8.7](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v1.8.6...v1.8.7) (2026-05-17)

### Bug Fixes

* correct buffer offsets for CO2 and RH limits ([40fdb64](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/40fdb640c3f4c38dd3ca7eb5eaad71d01e076246))

## [1.8.6](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v1.8.5...v1.8.6) (2026-05-17)

### Bug Fixes

* expand debug log to dump full settings buffer range ([c0fd0c5](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/c0fd0c59e631373e94d1119c7053e69577dc5549))

## [1.8.5](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v1.8.4...v1.8.5) (2026-05-17)

### Bug Fixes

* clean up entities, fix label errors and sensor detection ([a1ee8ba](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/a1ee8bab136774019efe8c2c895a2eea302da593))

## [1.8.4](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v1.8.3...v1.8.4) (2026-05-16)

### Bug Fixes

* add icon.png to component root for HA integrations page ([d94f548](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/d94f548f2a61421fd2cf47bfca192db00a3dc6da))

## [1.8.3](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v1.8.2...v1.8.3) (2026-05-16)

### Bug Fixes

* remove HA suffix from integration display name ([e504df9](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/e504df977062ed12c8a67cb734b362c674f071c9))

## [1.8.2](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v1.8.1...v1.8.2) (2026-05-14)

### Bug Fixes

* enforce already_configured guard and use _attr_icon in binary sensors ([4392685](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/439268563418426a40ae83bc5fa725db9fd4299c))

### Documentation

* move general conventions to global ~/.claude/CLAUDE.md ([6fa61a9](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/6fa61a997fbd100e74c18d862254549f6e7585d1))
* trim project CLAUDE.md removing notes now covered by global config ([603f1e6](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/603f1e6720daa0cb6920107a4c330c2988d6c682))

### Code Refactoring

* **device:** extract protocol constants and split _parseData into focused methods ([5c20375](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/5c2037547a70f625523428863a6c0a117f97c9a0))

## [1.8.1](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v1.8.0...v1.8.1) (2026-05-14)

### Bug Fixes

* restore brand/icon.png inside integration for HACS validation ([c94966e](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/c94966e1ed1db41f5c883feb2377897e9582d222))

### Documentation

* correct brand asset paths in CLAUDE.md ([1534e29](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/1534e29e804aae26e2659a78467a0bff661f847e))

## [1.8.0](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v1.7.0...v1.8.0) (2026-05-14)

### Features

* HA conventions compliance and HACS publishing setup ([3be12d9](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/3be12d9ce808b1594faff828b85da744d0ee3108))

### Documentation

* clarify semantic-release owns manifest.json version ([d21c97e](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/d21c97ebef06d913ae8b6888a0ef7118a4ac5168))
* comprehensive register map with full Vallox API cross-reference ([48f97cd](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/48f97cd9afbd40790516b4992dca639de5b98705))
* rewrite README with current entity list and full register map ([6731561](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/67315612ad659adad4dc8bd5905c8ce0cc5d9c8e))

## [1.7.0](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v1.6.0...v1.7.0) (2026-05-12)

### Features

* categorize entities, rename Individual/Intensive, add new settings ([6c3b42a](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/6c3b42a9f1f8edc512d4c44433b070893fd8cc43))

## [1.6.0](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v1.5.0...v1.6.0) (2026-05-12)

### Features

* replace placeholder with fan ventilation icon ([53e3ec0](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/53e3ec0fdfd4fb43c2330b4ffedf5f0131a78053))

## [1.5.0](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v1.4.2...v1.5.0) (2026-05-12)

### Features

* add brand icon placeholder (256x256) ([d297c97](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/d297c9741a7591ca361d4e7f6ed007b21660375a))

## [1.4.2](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v1.4.1...v1.4.2) (2026-05-12)

### Bug Fixes

* sort manifest.json keys per hassfest requirements ([f26d40c](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/f26d40c89bd6765e3cc4ad8dc73ab8b5daadd778))

## [1.4.1](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v1.4.0...v1.4.1) (2026-05-12)

### Bug Fixes

* resolve CI validation errors ([cf811af](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/cf811afc5511e15afb438b3698237557bb70cb5c))

## [1.4.0](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v1.3.0...v1.4.0) (2026-05-11)

### Features

* add extended sensor data from Vallox register map ([cc156a2](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/cc156a246e247f4bbaf74f87348a3940172dc325))
* add full write control and remaining read values ([7f4b692](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/7f4b6924d7e18c3d6bf9e916a4ed7d1be930964b))
* add remaining timers, cell temp, RH/CO2 control switches ([79e2dea](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/79e2dead0b3651924c096257d05b49bfaee65c67))

### Code Refactoring

* fix duration reads, extract write-response helper, remove duplicate sensors ([b888388](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/b888388c3e25ebe0cc5c009905a7f458bd5eef91))
* improve code quality across integration ([c86daae](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/c86daae82a6adf15b41bcbbdb3e09ad8ea1dab73))

## [1.3.0](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v1.2.0...v1.3.0) (2026-03-28)

### Features

* New sensor "Heat recovery efficiency" ([869da31](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/869da3114853d6787dbd046a0a8eef797ffd6ec0))

## [1.2.0](https://github.com/alexhaller/HeliosEasyControls3_HA/compare/v1.1.0...v1.2.0) (2026-03-28)

### Features

* Added GitHub Action ([4ac482d](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/4ac482d55b6cf0da56b6eb82414bbb6abf2fb9e5))
* rework, GitHub Action, simplification ([59e49ab](https://github.com/alexhaller/HeliosEasyControls3_HA/commit/59e49abe0f4e402e13646f9bd49af0eb2270868b))
