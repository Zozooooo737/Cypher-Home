# Fenêtre de réglage (P7.3) : consigne, tolérance et seuils critiques d'un paramètre, ou seuils du MQ-2.
# Les boutons −/+ n'acceptent que des valeurs valides (mêmes règles que le serveur, config.py) ; l'enregistrement
# revérifie la session, puis le serveur revalide, écrit la config, journalise et la republie.
from nicegui import run, ui
from config import FIELDS, RANGES, config_mq2_valid, config_param_valid, config_save
from db.database import DEFAULT_CONFIG
from dashboard.style import PARAMS, fmt

# Échelle de la barre des zones (début, fin) et pas des boutons (consigne, tolérance, seuils critiques).
SCALES = {"temperature": (0, 40, 0.5, 0.5, 1), "humidity": (0, 100, 1, 1, 1), "gas": (0, 100, 5, 5, 5),
          "pressure": (950, 1050, 1, 1, 5)}
# Champ, libellé, icône et couleur de l'icône.
ROWS = [("setpoint", "Consigne", "sym_o_adjust", "var(--accent)"), ("tolerance", "Tolérance", "sym_o_exposure", "#c9d1d9"),
        ("critical_low", "Critique bas", "sym_o_vertical_align_bottom", "#ff7b72"),
        ("critical_high", "Critique haut", "sym_o_vertical_align_top", "#ff7b72")]
MQ2_ROWS = [("mq2_alert", "Seuil d'alerte", "sym_o_notifications_active", "#ff7b72"),
            ("mq2_release", "Fin d'alerte", "sym_o_notifications_off", "#c9d1d9")]
MQ2_STEP = 100
MQ2_HEAD = {"name": "Fumée / gaz", "icon": "sym_o_local_fire_department", "accent": "#c9d1d9", "tint": "rgba(139,148,158,.15)"}
# Zones de la barre : critique, hors tolérance, conforme, hors tolérance, critique.
ZONES = ("#b42d2f", "#9a7a1a", "#2f8f3a", "#9a7a1a", "#b42d2f")
# Tolérance de départ d'une consigne sans valeur par défaut (pression, CC 7.1).
START_TOLERANCE = 5


# Valeurs de départ de « + Consigne » : valeurs initiales de la config, sinon dernière mesure arrondie au pas.
def start_values(param, measure):
    default = DEFAULT_CONFIG["params"][param]
    if default["setpoint"] is not None:
        return dict(default)
    low, high, step = SCALES[param][:3]
    value = (measure or {}).get(PARAMS[param]["key"])
    setpoint = round((value if value is not None else (low + high) / 2) / step) * step
    return {"setpoint": setpoint, "tolerance": START_TOLERANCE, "critical_low": None, "critical_high": None}


def setpoint_create(db, client, session_ok, refresh):
    st = {"target": None, "values": {}}
    labels, zones, parts = {}, [], {}

    def valid(values):
        return config_mq2_valid(values) if st["target"] == "mq2" else config_param_valid(st["target"], values)

    def text(field, value):
        if value is None:
            return "—"
        if st["target"] == "mq2":
            return fmt(value, 0)
        unit = PARAMS[st["target"]]["unit"]
        return f"± {fmt(value)} {unit}" if field == "tolerance" else f"{fmt(value)} {unit}"

    def render():
        values = st["values"]
        for field, label in labels.items():
            label.set_text(text(field, values[field]))
        if st["target"] == "mq2":
            return
        low, high = SCALES[st["target"]][:2]
        setpoint, tolerance = values["setpoint"], values["tolerance"]
        bounds = [low, low if values["critical_low"] is None else values["critical_low"], setpoint - tolerance,
                  setpoint + tolerance, high if values["critical_high"] is None else values["critical_high"], high]
        bounds = [min(max(bound, low), high) for bound in bounds]
        for zone, start, end in zip(zones, bounds, bounds[1:]):
            zone.style(f"width:{100 * (end - start) / (high - low)}%")
        minimum, maximum = RANGES[st["target"]]
        parts["range"].set_text(f"Conforme de {fmt(max(setpoint - tolerance, minimum))} à "
                                f"{fmt(min(setpoint + tolerance, maximum))} {PARAMS[st['target']]['unit']}")

    # Seuil critique absent : le premier clic le place juste au-delà de la plage conforme.
    def step(field, direction):
        values = dict(st["values"])
        size = MQ2_STEP if st["target"] == "mq2" else SCALES[st["target"]][2 + min(FIELDS.index(field), 2)]
        if values[field] is None:
            sign = 1 if field == "critical_high" else -1
            values[field] = round(values["setpoint"] + sign * (values["tolerance"] + size), 1)
        else:
            values[field] = round(values[field] + direction * size, 1)
        if valid(values):
            st["values"] = values
            render()

    async def save(values):
        if not session_ok():
            return
        if await run.io_bound(config_save, client, db, st["target"], values, "dashboard"):
            dialog.close()
            ui.notify("Réglage enregistré", type="positive", position="top")
            await refresh()
        else:
            ui.notify("Réglage refusé", type="negative", position="top")

    def setpoint_open(target, config, measure):
        st["target"] = target
        rows = MQ2_ROWS if target == "mq2" else ROWS
        current = config if target == "mq2" else config["params"][target]
        has_setpoint = target != "mq2" and current["setpoint"] is not None
        st["values"] = {field: current[field] for field, *_ in rows}
        if target != "mq2" and not has_setpoint:
            st["values"] = start_values(target, measure)
        head = MQ2_HEAD if target == "mq2" else PARAMS[target]
        labels.clear()
        zones.clear()
        card.clear()
        card.style(f"--accent:{head['accent']};--tint:{head['tint']}")
        with card:
            with ui.element("div").classes("set-head"):
                with ui.element("div").classes("set-title"):
                    with ui.element("span").classes("tile-icon"):
                        ui.icon(head["icon"])
                    ui.label(head["name"])
                with ui.element("button").classes("close-btn").props('aria-label="Fermer"').on("click", dialog.close):
                    ui.icon("sym_o_close")
            if target != "mq2":
                with ui.element("div").classes("zones"):
                    zones.extend(ui.element("span").style(f"background:{color}") for color in ZONES)
                parts["range"] = ui.label().classes("set-range")
                gas_ohm = (measure or {}).get("gas_ohm")
                if target == "gas" and gas_ohm is not None:
                    ui.label(f"Résistance du gaz : {fmt(gas_ohm / 1000, 1)} kΩ").classes("set-raw")
            with ui.element("div").classes("set-rows"):
                for field, name, icon, color in rows:
                    with ui.element("div").classes("set-row"):
                        with ui.element("span").classes("set-label"):
                            ui.icon(icon).style(f"color:{color}")
                            ui.label(name)
                        with ui.element("span").classes("set-ctrl"):
                            with ui.element("button").classes("step-btn").props(f'aria-label="{name} : moins"').on(
                                    "click", lambda f=field: step(f, -1)):
                                ui.label("−")
                            labels[field] = ui.label().classes("set-value")
                            with ui.element("button").classes("step-btn").props(f'aria-label="{name} : plus"').on(
                                    "click", lambda f=field: step(f, 1)):
                                ui.label("+")
            with ui.element("div").classes("set-foot"):
                if has_setpoint:
                    with ui.element("button").classes("set-remove").on("click", lambda: save(dict.fromkeys(FIELDS))):
                        ui.label("Retirer la consigne")
                with ui.element("div").classes("set-buttons"):
                    with ui.element("button").classes("btn btn-ghost").on("click", dialog.close):
                        ui.label("Annuler")
                    with ui.element("button").classes("btn btn-blue").on("click", lambda: save(st["values"])):
                        ui.label("Enregistrer")
        render()
        dialog.open()

    with ui.dialog() as dialog, ui.element("div").classes("set-card") as card:
        pass
    return setpoint_open
