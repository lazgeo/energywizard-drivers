"""#660 (energywizard): en Thermia-skrivning som inte når pumpen (nätverk, inget svar) är drift (⚠️), inte ett
programfel (❌). Bara pumpens eget felsvar blir ❌, och då med Modbus-felkoden så att orsaken syns i telemetrin."""
from unittest.mock import MagicMock

import pytest

from drivers import host


class _NoShadow:
    active = staticmethod(lambda: False)
    record = staticmethod(lambda what, detail="": None)


@pytest.fixture
def pump(monkeypatch):
    host.bind(shadow=_NoShadow)
    from drivers import thermia_pump
    monkeypatch.setattr(thermia_pump, "PUMP_IPS", ["192.0.2.10"])
    monkeypatch.setattr(thermia_pump, "_write_value_ok", lambda reg, value: True)
    monkeypatch.setattr(thermia_pump.time, "sleep", lambda s: None)
    yield thermia_pump
    host.unbind()


def _client(result=None, exc=None):
    c = MagicMock()
    if exc is not None:
        c.write_register.side_effect = exc
    else:
        c.write_register.return_value = result
    return c


def test_ingen_anslutning_ar_drift(pump, monkeypatch, capsys):
    monkeypatch.setattr(pump, "_get_client", lambda: None)
    assert pump._write_holding(13, 600) is False
    out = capsys.readouterr().out
    assert "❌" not in out and "svarade inte" in out


def test_natverksfel_ar_drift(pump, monkeypatch, capsys):
    monkeypatch.setattr(pump, "_get_client", lambda: _client(exc=OSError("Connection reset")))
    assert pump._write_holding(13, 600) is False
    out = capsys.readouterr().out
    assert "❌" not in out and "Nätverksfel" in out


def test_inget_svar_ar_drift(pump, monkeypatch, capsys):
    monkeypatch.setattr(pump, "_get_client", lambda: _client(result=None))
    assert pump._write_holding(13, 600) is False
    assert "❌" not in capsys.readouterr().out


def test_pumpens_felsvar_ar_fel_med_felkod(pump, monkeypatch, capsys):
    res = MagicMock()
    res.isError.return_value = True
    res.exception_code = 3
    monkeypatch.setattr(pump, "_get_client", lambda: _client(result=res))
    assert pump._write_holding(13, 600) is False
    out = capsys.readouterr().out
    assert "❌ Husdata: Värmepumpen avvisade skrivningen av 600 till register 13" in out
    assert "Modbus-undantag 3: otillåtet värde" in out


def test_lyckad_skrivning(pump, monkeypatch):
    ok = MagicMock()
    ok.isError.return_value = False
    monkeypatch.setattr(pump, "_get_client", lambda: _client(result=ok))
    assert pump._write_holding(13, 600) is True
