# Tuiles de mesure et ligne fumée / gaz (P7.1). L'état vient de states (calculé par la carte) :
# aucun calcul de conformité dans le dashboard.
from nicegui import ui
from dashboard.style import PARAMS, fmt, led_create, led_set

# État reçu (none = sans consigne) : icône et texte de la bande, mode du voyant (même règle que la LED, P6.1).
BANDS = {"ok": ("sym_o_check", "Conforme"), "out": ("sym_o_warning", "Hors tolérance"),
         "critical": ("sym_o_error", "Critique"), "none": (None, "Sans consigne")}
LEDS = {"ok": "off", "none": "off", "out": "on", "critical": "blink"}
MQ2_STATES = {"ok": ("sym_o_check", "Normal"), "bad": ("sym_o_warning", "Alerte"),
              "muted": ("sym_o_hourglass_top", "Préchauffage")}


# on_setpoint(param) : ouvre la fenêtre de réglage (pastille de consigne).
def tile_create(param, on_setpoint):
    p = PARAMS[param]
    tile = {}
    with ui.element("div").classes("tile tile-none").style(f"--accent:{p['accent']};--tint:{p['tint']}") as tile["box"]:
        with ui.element("div").classes("tile-body"):
            with ui.element("div").classes("tile-top"):
                with ui.element("span").classes("tile-icon"):
                    ui.icon(p["icon"])
                ui.label(p["name"]).classes("tile-name")
                with ui.element("span").classes("tile-led"):
                    tile["led"] = p["led"] and led_create(p["led"])
            with ui.element("div").classes("tile-value"):
                tile["value"] = ui.label("—")
                ui.label(p["unit"]).classes("tile-unit")
            with ui.element("button").classes("setpoint").props(f'aria-label="Régler : {p["name"]}"').on(
                    "click", lambda: on_setpoint(param)) as tile["setpoint"]:
                tile["target"] = ui.icon("sym_o_adjust").classes("target")
                tile["setpoint_text"] = ui.label()
                ui.icon("sym_o_edit").classes("edit")
        with ui.element("div").classes("band"):
            tile["band_icon"] = ui.icon("sym_o_check")
            tile["band_text"] = ui.label()
    return tile


def tile_update(tile, param, measure, config):
    p = PARAMS[param]
    value = (measure or {}).get(p["key"])
    tile["value"].set_text("—" if value is None else fmt(value, p["digits"]))
    state = (measure or {}).get("states", {}).get(param, "none")
    tile["box"].classes(replace=f"tile tile-{state}")
    icon, text = BANDS[state]
    tile["band_icon"].set_visibility(icon is not None)
    if icon:
        tile["band_icon"].set_name(icon)
    tile["band_text"].set_text(text + (" · aérez la pièce" if param == "gas" and state in ("out", "critical") else ""))
    if tile["led"]:
        led_set(tile["led"], p["led"], LEDS[state])
    setpoint = config["params"][param]
    empty = setpoint["setpoint"] is None
    tile["setpoint"].classes(replace="setpoint empty" if empty else "setpoint")
    tile["target"].set_name("sym_o_add" if empty else "sym_o_adjust")
    tile["setpoint_text"].set_text("Consigne" if empty else f"{fmt(setpoint['setpoint'])} {p['unit']} ± {fmt(setpoint['tolerance'])}")


# Jauge de 0 au double du seuil d'alerte (seuil au milieu, trait rouge) ; la pastille du seuil ouvre le réglage.
def mq2_create(on_setpoint):
    mq2 = {}
    with ui.element("div").classes("card mq2") as mq2["box"]:
        with ui.element("span").classes("mq2-title"):
            with ui.element("span").classes("mq2-icon"):
                ui.icon("sym_o_local_fire_department")
            ui.label("Fumée / gaz")
        with ui.element("div").classes("mq2-measure"):
            with ui.element("div").classes("mq2-gauge").props("role=img") as mq2["gauge"]:
                mq2["fill"] = ui.element("span").classes("gauge-fill")
                ui.element("span").classes("gauge-mark")
            mq2["raw"] = ui.label().classes("mq2-raw")
            with ui.element("button").classes("setpoint").props('aria-label="Régler les seuils du MQ-2"').on(
                    "click", lambda: on_setpoint("mq2")):
                ui.element("span").classes("mark")
                mq2["threshold"] = ui.label()
                ui.icon("sym_o_edit").classes("edit")
        with ui.element("span").classes("pill mq2-status") as mq2["status"]:
            mq2["status_icon"] = ui.icon("sym_o_check")
            mq2["status_text"] = ui.label()
    return mq2


# Alerte : dernier événement smoke_gas sans smoke_gas_end après lui ; préchauffage : mq2_raw absent.
def mq2_update(mq2, measure, config, smoke_alert):
    raw = (measure or {}).get("mq2_raw")
    alert = config["mq2_alert"]
    state = "bad" if smoke_alert else "muted" if raw is None else "ok"
    mq2["box"].classes(replace=f"card mq2 mq2-{state}")
    mq2["fill"].style(f"width:{0 if raw is None else min(100, 50 * raw / alert)}%")
    mq2["raw"].set_text("—" if raw is None else fmt(raw, 0))
    mq2["gauge"].props(f'aria-label="Valeur du MQ-2 : {mq2["raw"].text}, seuil d\'alerte : {fmt(alert, 0)}"')
    mq2["threshold"].set_text(fmt(alert, 0))
    icon, text = MQ2_STATES[state]
    mq2["status"].classes(replace=f"pill mq2-status pill-{state}")
    mq2["status_icon"].set_name(icon)
    mq2["status_text"].set_text(text)
