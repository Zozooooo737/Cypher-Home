# Identité visuelle du dashboard (maquette docs/maquette/) : paramètres affichés, CSS global, logo, voyants, formats.
from zoneinfo import ZoneInfo
from nicegui import ui

PARIS = ZoneInfo("Europe/Paris")

# Ordre des tuiles ; accent = couleur de la LED du prototype ; key = champ de cypherhome/measures.
PARAMS = {
    "temperature": {"name": "Température", "key": "temperature_c", "unit": "°C", "digits": 1, "icon": "sym_o_thermostat",
                    "accent": "#ff7b72", "tint": "rgba(248,81,73,.15)", "led": "red"},
    "humidity": {"name": "Humidité", "key": "humidity_pct", "unit": "%", "digits": 0, "icon": "sym_o_water_drop",
                 "accent": "#58a6ff", "tint": "rgba(68,147,248,.15)", "led": "blue"},
    "gas": {"name": "Qualité de l'air", "key": "air_quality_pct", "unit": "%", "digits": 0, "icon": "sym_o_air",
            "accent": "#e3b341", "tint": "rgba(227,179,65,.16)", "led": "yellow"},
    "pressure": {"name": "Pression", "key": "pressure_hpa", "unit": "hPa", "digits": 1, "icon": "sym_o_speed",
                 "accent": "#bc8cff", "tint": "rgba(163,113,247,.16)", "led": None},
}
LED_NAMES = {"red": "rouge", "blue": "bleue", "yellow": "jaune"}
LED_MODES = {"off": ("", "éteinte"), "on": ("on", "allumée"), "blink": ("on blink", "clignotante")}

LOGO_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
            'stroke="#388bfd" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            '<path d="M4 11l8-7 8 7v9H4z"/><circle cx="12" cy="13" r="2"/><path d="M12 15v2.5"/></svg>')

CSS = """
:root{--q-dark-page:#0d1117;--q-primary:#1f6feb}
body{background:#0d1117!important;color:#e6edf3;font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
button{font-family:inherit;cursor:pointer}
.nicegui-content{padding:0;gap:0;align-items:stretch}
.logo svg{display:block}
.card{background:#161b22;border:1px solid #262d36;border-radius:16px}
.pill{display:inline-flex;align-items:center;gap:6px;padding:6px 12px;border-radius:999px;font-size:13px;font-weight:600}
.pill-ok{background:rgba(83,197,86,.14);color:#53c556}
.pill-bad{background:rgba(248,81,73,.14);color:#ff7b72}
.pill-muted{background:rgba(139,148,158,.16);color:#8b949e}
.dot{width:8px;height:8px;border-radius:50%;background:currentColor}
.led{width:12px;height:12px;border-radius:50%;flex:none}
.led-red{background:#3a1d1b;box-shadow:inset 0 0 0 1.5px rgba(255,123,114,.55)}
.led-red.on{background:#ff6159;box-shadow:0 0 8px 2px rgba(255,97,89,.65)}
.led-blue{background:#1b2a40;box-shadow:inset 0 0 0 1.5px rgba(88,166,255,.55)}
.led-blue.on{background:#4aa3ff;box-shadow:0 0 8px 2px rgba(74,163,255,.65)}
.led-yellow{background:#3a3015;box-shadow:inset 0 0 0 1.5px rgba(227,179,65,.55)}
.led-yellow.on{background:#ffd33d;box-shadow:0 0 8px 2px rgba(255,211,61,.65)}
@keyframes led{50%{opacity:.15}}
.blink{animation:led 1s steps(1,end) infinite}
@media (prefers-reduced-motion:reduce){.blink{animation:none}}
.header{display:flex;flex-wrap:wrap;gap:12px;align-items:center;padding:12px 24px;border-bottom:1px solid #21262d}
.brand{display:flex;gap:10px;align-items:center;margin-right:auto;font-size:18px;font-weight:700}
.header-pills{display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:flex-end}
.icon-btn{width:44px;height:44px;border-radius:10px;border:1px solid #30363d;background:transparent;color:#8b949e;display:inline-flex;align-items:center;justify-content:center;font-size:18px}
.main{width:100%;max-width:1400px;margin:0 auto;padding:24px;display:flex;flex-wrap:wrap;gap:24px;box-sizing:border-box}
.left{flex:999 1 560px;min-width:0;display:flex;flex-direction:column;gap:18px}
.banner{flex:1 1 100%;display:flex;gap:10px;align-items:center;padding:12px 14px;border-radius:14px;background:rgba(255,107,107,.10);border:1px solid rgba(255,107,107,.4);color:#ff6b6b;font-size:22px}
.banner-title{font-size:15px;font-weight:700;color:#e6edf3}
.banner-sub{font-size:13px;color:#c9d1d9}
.section-head{display:flex;justify-content:space-between;align-items:baseline;gap:8px}
.h2{font-size:16px;font-weight:600}
.fresh{display:inline-flex;align-items:center;gap:8px;font-size:13px;color:#c9d1d9}
.fresh .dot{background:#53c556}
.fresh.stale{color:#8b949e;font-weight:600}
.fresh.stale .dot,.fresh:not(.stale) .q-icon{display:none}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:16px}
.tiles.stale{opacity:.5}
.tile{background:#161b22;border:1px solid #262d36;border-radius:16px;overflow:hidden;display:flex;flex-direction:column}
.tile-body{padding:16px 14px;display:flex;flex-direction:column;align-items:center;gap:14px;flex:1}
.tile-top{display:grid;grid-template-columns:40px minmax(0,1fr) 40px;align-items:center;gap:6px;align-self:stretch}
.tile-icon{width:40px;height:40px;border-radius:10px;display:flex;align-items:center;justify-content:center;font-size:22px;color:var(--accent);background:var(--tint)}
.tile-name{text-align:center;font-size:17px;font-weight:600;white-space:nowrap}
.tile-led{display:flex;justify-content:center}
.tile-value{display:flex;align-items:baseline;gap:4px;font-size:40px;font-weight:700;line-height:1;letter-spacing:-.01em}
.tile-unit{font-size:18px;font-weight:500;color:#8b949e}
.setpoint{min-height:36px;padding:0 12px 0 10px;border-radius:999px;border:1px solid #30363d;background:#0d1117;color:#e6edf3;font-size:14px;font-weight:600;display:inline-flex;align-items:center;gap:8px}
.setpoint .target{color:var(--accent);font-size:15px}
.setpoint .edit{color:#8b949e;font-size:14px}
.setpoint.empty{padding:0 14px;border:1px dashed #3d444d;background:transparent;color:#c9d1d9;gap:6px}
.setpoint.empty .target{color:inherit}
.setpoint.empty .edit{display:none}
.band{min-height:40px;padding:0 6px;display:flex;align-items:center;justify-content:center;gap:6px;text-align:center;font-size:13px;font-weight:700}
.tile-ok{border-color:rgba(83,197,86,.35)}
.tile-ok .band{color:#53c556;background:linear-gradient(180deg,rgba(83,197,86,.08),rgba(83,197,86,.24))}
.tile-out{border-color:rgba(251,179,21,.55)}
.tile-out .band{color:#fbb315;background:linear-gradient(180deg,rgba(251,179,21,.08),rgba(251,179,21,.24))}
.tile-critical{border-color:rgba(248,81,73,.85);background:linear-gradient(180deg,rgba(248,81,73,.07),#161b22 60%)}
.tile-critical .band{color:#fff;background:linear-gradient(180deg,#a8282a,#c93434)}
.tile-none .band{color:#8b949e;background:linear-gradient(180deg,rgba(139,148,158,.06),rgba(139,148,158,.16))}
.mq2{padding:12px 16px;display:flex;flex-wrap:wrap;gap:12px 18px;align-items:center;border-radius:14px}
.mq2-title{display:inline-flex;align-items:center;gap:8px;font-size:15px;font-weight:600}
.mq2-icon{width:30px;height:30px;border-radius:8px;background:rgba(139,148,158,.15);color:#c9d1d9;display:flex;align-items:center;justify-content:center;font-size:17px}
.mq2-measure{flex:1 1 300px;display:flex;align-items:center;gap:18px}
.mq2-gauge{flex:1 1 160px;position:relative;height:10px;border-radius:5px;background:#21262d}
.mq2-raw{font-size:15px;font-weight:700;font-variant-numeric:tabular-nums}
.gauge-fill{position:absolute;left:0;top:0;bottom:0;border-radius:5px;background:#53c556}
.mq2-bad .gauge-fill{background:#ff7b72}
.gauge-mark{position:absolute;left:50%;top:-4px;bottom:-4px;width:2px;border-radius:1px;background:#ff7b72}
.mark{width:10px;height:2px;background:#ff7b72}
.mq2-status{font-weight:700}
.login{min-height:100vh;display:flex;align-items:center;justify-content:center;padding:16px}
.login-card{width:380px;max-width:100%;box-sizing:border-box;background:#161b22;border:1px solid #30363d;border-radius:20px;padding:32px 28px;display:flex;flex-direction:column;gap:18px}
.login-brand{display:flex;flex-direction:column;align-items:center;gap:12px;margin-bottom:6px;font-size:24px;font-weight:700}
.field{display:flex;flex-direction:column;gap:8px;font-size:14px;font-weight:600}
.field .q-field__control,.field .q-field__marginal{height:48px}
.field .q-field__control{border-radius:12px;background:#0d1117}
.field .q-field__control:before{border-color:#30363d!important}
.field .q-field__native{font-size:16px;color:#e6edf3}
.field .q-icon{color:#8b949e;font-size:18px}
.alert{display:flex;align-items:center;gap:8px;padding:10px 12px;border-radius:10px;background:rgba(248,81,73,.12);color:#ff7b72;font-size:14px;font-weight:600}
.btn-primary{height:50px;border-radius:12px;border:0;background:#1f6feb;color:#fff;font-size:16px;font-weight:700}
@media (max-width:600px){
.header{padding:12px 16px}.brand{font-size:17px}.ago{display:none}
.logout{order:1}.header-pills{order:2;flex-basis:100%}
.main{padding:16px;gap:16px}
.tiles{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
.tile-body{padding:12px 10px;gap:10px}
.tile-top{grid-template-columns:26px minmax(0,1fr) 26px;gap:4px}
.tile-icon{width:26px;height:26px;border-radius:8px;font-size:15px}
.tile-name{font-size:13px}.tile-value{font-size:30px}.tile-unit{font-size:13px}
.band{min-height:34px;font-size:12px}.led{width:10px;height:10px}
.mq2-title{flex-grow:1}.mq2-status{order:1}.mq2-measure{order:2;flex-basis:100%;gap:12px}}
"""


# Logo seul (maison et trou de serrure) : SVG fixe, aucune donnée.
def logo(size):
    ui.html(LOGO_SVG.format(size=size)).classes("logo")


# Voyant : pastille ronde avec info-bulle ; renvoyé sous forme (pastille, info-bulle).
def led_create(color):
    with ui.element("span").classes(f"led led-{color}").props("role=img") as dot:
        tip = ui.tooltip()
    return dot, tip


# mode : off, on (fixe) ou blink (clignotant) ; info-bulle et aria-label disent l'état en texte.
def led_set(led, color, mode):
    dot, tip = led
    css, word = LED_MODES[mode]
    label = f"LED {LED_NAMES[color]} : {word}"
    dot.classes(replace=f"led led-{color} {css}")
    dot.props(f'aria-label="{label}"')
    tip.set_text(label)


# Nombre à la française (1 012,8) ; sans digits : entier, ou une décimale s'il en a une.
def fmt(value, digits=None):
    if digits is None:
        digits = 0 if float(value).is_integer() else 1
    return f"{value:,.{digits}f}".replace(",", " ").replace(".", ",")


# Heure de Paris (HH:MM:SS) d'une date UTC.
def clock(moment):
    return moment.astimezone(PARIS).strftime("%H:%M:%S")
