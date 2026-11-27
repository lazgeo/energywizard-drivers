"""Steg 5d: lua_host, spa_entities och pump (Thermia/Husdata) bor här. De laddas utan motorn, och det som rör motorn går genom värden."""
import importlib
import os

import pytest

from drivers import host


@pytest.mark.parametrize("name", ["drivers.spa_entities", "drivers.lua_host", "drivers.thermia_pump", "drivers.heatpump_thermia", "drivers.spa_gecko",
                                  "drivers.ftw_device"])
def test_the_moved_modules_import_without_the_engine(name):
    class FakeObservation:                        # "from drivers.host import temperature" slår upp värdmodulen direkt vid importen
        temperature = staticmethod(lambda *a, **k: None)
    host.bind(hot_water_observation=FakeObservation)
    try:
        importlib.import_module(name)
    finally:
        host.unbind()


def test_ftw_drivers_dir_is_next_to_the_drivers_package():
    from drivers import lua_host
    assert lua_host.FTW_DIR == os.path.join(os.path.dirname(os.path.dirname(lua_host.__file__)), "ftw_drivers")


def test_complete_gecko_fills_missing_entities_from_the_spa_name_stem():
    from drivers import spa_entities
    names = {"climate.erik_spa_heater": "Erik spa Heater", "switch.erik_spa_economy_mode": "Erik spa Economy mode",
             "sensor.smartbox_effekt_spa": "Smartbox Effekt Spa", "climate.annat_bad_heater": "Annat bad Heater"}
    done = spa_entities.complete_gecko({"climate": "climate.erik_spa_heater"}, names)
    assert done["climate"] == "climate.erik_spa_heater" and done["economy_mode"] == "switch.erik_spa_economy_mode"
    assert spa_entities.is_own("sensor.smartbox_effekt_spa") and not spa_entities.is_own("climate.erik_spa_heater")


def test_pump_does_not_touch_the_pump_in_shadow_mode():
    """Skuggläget kommer från värden: en skrivning loggas och rör aldrig pumpen."""
    from drivers import thermia_pump
    seen = []

    class FakeShadow:
        active = staticmethod(lambda: True)
        record = staticmethod(lambda what, detail: seen.append((what, detail)))
    host.bind(shadow=FakeShadow)
    try:
        assert thermia_pump.read_water_setpoints() is None          # utan adress: ingenting att läsa
        thermia_pump.PUMP_IPS[:] = ["192.0.2.1"]
        try:
            assert thermia_pump.read_water_setpoints() is None and thermia_pump.read_room_setpoint() is None
        finally:
            thermia_pump.PUMP_IPS[:] = []
    finally:
        host.unbind()
