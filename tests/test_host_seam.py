"""Sömmen mot Core (steg 5a av uppdelningen): drivrutinerna når resten av EnergyWizard bara genom drivers/host.py, och det de FÅR använda
(SURFACE) är exakt det de använder. Core har samma test mot motorns riktiga moduler; här körs det utan motorn."""
import ast
import sys
from pathlib import Path

import pytest

from drivers import host

ROOT = Path(__file__).resolve().parents[1]
DRIVERS = ROOT / "drivers"
FILES = sorted(p for p in DRIVERS.glob("*.py") if p.name not in ("__init__.py", "host.py"))
ALLOWED_EXTERNAL = {"requests", "paho", "pymodbus", "lupa", "websocket", "cryptography"}          # beroenden som Core redan installerar åt drivrutinerna
ENGINE_MODULES = set(host.SURFACE)                           # det som Core binder: får bara nås via värden


def _imports(tree):
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                yield a.name.split(".")[0], n
        elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
            yield n.module.split(".")[0], n


def test_drivers_import_only_stdlib_allowed_packages_drivers_and_the_host():
    for f in FILES:
        for top, node in _imports(ast.parse(f.read_text(encoding="utf-8"))):
            ok = top in sys.stdlib_module_names or top in ALLOWED_EXTERNAL or top == "drivers"
            assert ok, f"{f.name} rad {node.lineno}: importerar '{top}' direkt. Motorns moduler nås med: from drivers.host import ..."
            assert top not in ENGINE_MODULES or top in sys.stdlib_module_names, f"{f.name}: '{top}' är en värdmodul, använd drivers.host"


def _usage():
    attrs = {m: set() for m in host.SURFACE}
    names = set()
    for f in FILES:
        tree = ast.parse(f.read_text(encoding="utf-8"))
        local = {}
        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom) and n.module == "drivers.host":
                for a in n.names:
                    if a.name in host.SURFACE:
                        local[a.asname or a.name] = a.name
                    else:
                        names.add(a.name)
        for n in ast.walk(tree):
            if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in local:
                attrs[local[n.value.id]].add(n.attr)
    for n in names:
        if n in host.NAMES:
            attrs[host.NAMES[n][0]].add(host.NAMES[n][1])
    return attrs, names


def test_the_surface_is_exactly_what_the_drivers_use():
    attrs, names = _usage()
    for mod, used in attrs.items():
        assert used == host.SURFACE[mod], f"{mod}: används men inte i SURFACE: {sorted(used - host.SURFACE[mod])}; i SURFACE men oanvänt: {sorted(host.SURFACE[mod] - used)}"
    assert names == set(host.NAMES)


def test_bind_resolves_lazily_and_unbind_restores():
    class FakeShadow:
        active = staticmethod(lambda: "falsk")
    host.bind(shadow=FakeShadow)
    try:
        assert host.shadow.active() == "falsk" and host.resolve("shadow") is FakeShadow
    finally:
        host.unbind()
    with pytest.raises(KeyError):
        host.bind(ingen_modul=object())


def test_check_compat_accepts_the_same_major_and_refuses_others():
    host.check_compat(f"{host.REQUIRES_CONTRACT_MAJOR}.7.3")
    for bad in (f"{host.REQUIRES_CONTRACT_MAJOR + 1}.0.0", "0.9.0", "x"):
        with pytest.raises(RuntimeError):
            host.check_compat(bad)
