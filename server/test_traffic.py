# Résumés de la fenêtre Trafic (traffic.py) : PIN jamais affiché, message mal formé réduit à sa taille.
import json
from traffic import traffic_summary


def test_pin_hidden():
    assert "1234" not in traffic_summary("cypherhome/input", json.dumps({"action": "pin", "pin": "1234"}).encode())


def test_malformed_input_hidden():
    assert "1234" not in traffic_summary("cypherhome/input", b"pin 1234")


def test_measures():
    summary = traffic_summary("cypherhome/measures", json.dumps({
        "temperature_c": 22.06, "humidity_pct": 45.2, "pressure_hpa": 1009.4, "air_quality_pct": 87,
        "states": {"temperature": "ok", "humidity": "out"}}).encode())
    assert "T 22.1 °C" in summary and "air 87 %" in summary and "humidité hors tolérance" in summary and "température" not in summary
