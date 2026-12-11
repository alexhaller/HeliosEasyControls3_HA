from __future__ import annotations

DOMAIN = "helios_easycontrols3"
# Earlier domains of this integration; entries under them are migrated on setup.
# - HeliosEasyControls3_HA: v2 of this repository, before the domain was made valid.
# - EasyControls3_homeassistant: frawe/EasyControls3_homeassistant, the project
#   this one was forked from. Its maintainer archived it in favour of this one.
LEGACY_DOMAINS = ("HeliosEasyControls3_HA", "EasyControls3_homeassistant")

# Unique id suffixes that changed since a legacy version (old -> new). The
# entity keeps its entity ID and history, it only gets the current unique id.
LEGACY_UNIQUE_ID_SUFFIXES = {"CO2Value": "co2Value"}
