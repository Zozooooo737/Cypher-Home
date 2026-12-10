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
LED_NAMES = {"red": "rouge", "blue": "bleue", "yellow": "jaune", "orange": "orange"}
LED_MODES = {"off": ("", "éteinte"), "on": ("on", "allumée"), "blink": ("on blink", "clignotante")}
BUZZER_MODES = {"off": "silencieux", "beep": "bips", "alarm": "alarme continue"}

# Titres des événements (notifications, puis journal) ; {param} = nom du paramètre.
EVENT_TITLES = {
    "out_of_tolerance": "{param} hors tolérance", "back_in_tolerance": "{param} redevenue conforme",
    "critical": "{param} critique", "smoke_gas": "Alerte fumée / gaz", "smoke_gas_end": "Fin de l'alerte fumée / gaz",
    "surveillance_on": "Surveillance activée", "surveillance_off": "Surveillance désactivée",
    "neutralized": "Neutralisée par PIN", "presence_detected": "Présence détectée", "intrusion": "Intrusion",
    "pin_rejected": "Code PIN refusé", "connection_lost": "Connexion perdue",
    "connection_restored": "Connexion rétablie", "config_changed": "Consigne modifiée",
}
SENSES = {"high": "trop élevée", "low": "trop basse"}
# Veille de l'écran (P6.6) : fenêtre « Écran » et journal.
SLEEP_MODE_NAMES = {"off": "éteindre", "dim": "baisser la luminosité"}

LOGO_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
            'stroke="#388bfd" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            '<path d="M4 11l8-7 8 7v9H4z"/><circle cx="12" cy="13" r="2"/><path d="M12 15v2.5"/></svg>')
# Haut-parleur et ondes (classe waves : masquées, clignotantes ou fixes selon l'état du buzzer).
BUZZER_SVG = ('<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
              'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 9v6h4l5 4V5L8 9H4z"/>'
              '<path class="waves" d="M16.5 8.5a5 5 0 010 7M19 6a8.5 8.5 0 010 12"/></svg>')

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
.battery{background:rgba(57,197,207,.15);color:#39c5cf;border:1px solid rgba(57,197,207,.45);font-size:14px;cursor:pointer}
.battery:hover{background:rgba(57,197,207,.25)}.battery .q-icon{font-size:18px}.battery .battery-more{font-size:16px;margin:0 -4px}
.battery-value{font-size:40px;font-weight:700;color:var(--accent);line-height:1}
.battery-bar{height:10px;border-radius:999px;background:#0d1117;border:1px solid #30363d;overflow:hidden}
.battery-fill{height:100%;background:var(--accent)}
.battery-row{padding:10px 12px}.battery-detail{font-weight:600}
.battery-section{margin:0}.battery-periods{margin-left:auto}
.battery-chart{width:100%;height:200px}
.dot{width:8px;height:8px;border-radius:50%;background:currentColor}
.led{width:12px;height:12px;border-radius:50%;flex:none}
.led-red{background:#3a1d1b;box-shadow:inset 0 0 0 1.5px rgba(255,123,114,.55)}
.led-red.on{background:#ff6159;box-shadow:0 0 8px 2px rgba(255,97,89,.65)}
.led-blue{background:#1b2a40;box-shadow:inset 0 0 0 1.5px rgba(88,166,255,.55)}
.led-blue.on{background:#4aa3ff;box-shadow:0 0 8px 2px rgba(74,163,255,.65)}
.led-yellow{background:#3a3015;box-shadow:inset 0 0 0 1.5px rgba(227,179,65,.55)}
.led-yellow.on{background:#ffd33d;box-shadow:0 0 8px 2px rgba(255,211,61,.65)}
.led-orange{background:#3a2614;box-shadow:inset 0 0 0 1.5px rgba(240,136,62,.55)}
.led-orange.on{background:#ff9a3c;box-shadow:0 0 8px 2px rgba(255,154,60,.65)}
.buzzer{display:inline-flex;color:#6e7681}
.buzzer svg{display:block}
.buzzer-off .waves{display:none}
.buzzer-beep{color:#f0883e}
.buzzer-alarm{color:#ff6b6b}
@keyframes led{50%{opacity:.15}}
.blink,.buzzer-beep .waves{animation:led 1s steps(1,end) infinite}
@media (prefers-reduced-motion:reduce){.blink,.buzzer-beep .waves{animation:none}}
.signals{position:absolute;top:14px;right:14px;display:inline-flex;align-items:center;gap:10px}
.q-dialog__backdrop{backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);background:rgba(1,4,9,.35)!important}
.btn{min-height:48px;padding:0 22px;border-radius:12px;border:0;font-size:15px;font-weight:700;display:inline-flex;gap:8px;align-items:center;justify-content:center}
.btn .q-icon{font-size:18px}
.btn-blue{background:#1f6feb;color:#fff}
.btn-grey{border:1px solid #3d444d;background:#21262d;color:#e6edf3}
.btn-red{background:#b42d2f;color:#fff}
.btn-ghost{border:1px solid #30363d;background:transparent;color:#e6edf3;font-weight:600}
.btn:disabled{opacity:.4;cursor:default}
.close-btn{width:44px;height:44px;border-radius:12px;border:0;background:transparent;color:#8b949e;display:inline-flex;align-items:center;justify-content:center;font-size:20px}
.header{display:flex;flex-wrap:wrap;gap:12px;align-items:center;padding:12px 24px;border-bottom:1px solid #21262d}
.brand{display:flex;gap:10px;align-items:center;margin-right:auto;font-size:18px;font-weight:700}
.icon-btn{width:44px;height:44px;border-radius:10px;border:1px solid #30363d;background:transparent;color:#8b949e;display:inline-flex;align-items:center;justify-content:center;font-size:18px}
.main{width:100%;max-width:1400px;margin:0 auto;padding:24px;display:flex;flex-wrap:wrap;gap:24px;box-sizing:border-box}
.left{flex:999 1 560px;min-width:0;display:flex;flex-direction:column;gap:18px}
.status{display:flex}
.status .q-icon{font-size:16px}
.lead{display:inline-flex;align-items:center;gap:6px}
.part+.part::before{content:"·";margin-right:6px}
.part:empty,.header.offline .online,.header.offline .battery,.header:not(.offline) .offline-pill{display:none}
.h2{font-size:16px;font-weight:600}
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
.login-btn{height:50px;font-size:16px}
.surv{position:relative;height:150px;box-sizing:border-box;padding:0 24px;display:flex;gap:20px;align-items:center;justify-content:space-between;--c:#c9d1d9;--ib:rgba(139,148,158,.15);--ic:#8b949e}
.surv-armed{border-color:rgba(240,136,62,.45);--c:#f0883e;--ib:rgba(240,136,62,.15);--ic:#f0883e}
.surv-delay{border-color:rgba(240,136,62,.9);background:linear-gradient(90deg,rgba(240,136,62,.10),#161b22 70%);--c:#f0883e;--ib:rgba(240,136,62,.22);--ic:#f0883e}
.surv-intrusion{border-color:#f85149;background:linear-gradient(90deg,rgba(248,81,73,.16),#161b22 75%);--c:#ff7b72;--ib:rgba(248,81,73,.22);--ic:#ff7b72}
.surv-main{display:flex;gap:16px;align-items:center;min-width:0}
.surv-icon{width:60px;height:60px;flex:none;border-radius:16px;background:var(--ib);color:var(--ic);display:flex;align-items:center;justify-content:center;font-size:30px}
.surv-title{font-size:15px;font-weight:600}
.surv-line{display:flex;flex-direction:column;gap:2px}
.surv-state{font-size:30px;font-weight:700;line-height:1.15;color:var(--c)}
.surv-sub{font-size:14px;color:#c9d1d9}
.countdown{display:flex;align-items:center;gap:10px;margin-top:4px;color:#f0883e;font-size:18px;font-weight:700}
.bar{width:180px;height:8px;border-radius:4px;background:#21262d;overflow:hidden}
.bar-fill{display:block;height:100%;background:#f0883e}
.surv-actions{display:flex;gap:14px;align-items:center;align-self:stretch;flex:none}
.surv-actions .btn{margin-top:32px}
.thumb{position:relative;width:120px;height:90px;flex:none;border-radius:10px;border:0;padding:0;overflow:hidden;background:linear-gradient(135deg,#21262d,#2d333b);color:#8b949e;display:flex;align-items:center;justify-content:center;font-size:12px;text-align:center}
.thumb .q-img{width:100%;height:100%}
.thumb-zoom{position:absolute;right:6px;bottom:6px;width:24px;height:24px;border-radius:6px;background:rgba(13,17,23,.75);color:#c9d1d9;display:flex;align-items:center;justify-content:center;font-size:13px}
.thumb.empty .q-img,.thumb.empty .thumb-zoom,.thumb:not(.empty) .thumb-text{display:none}
.pin-card{position:relative;width:358px;max-width:calc(100vw - 32px);box-sizing:border-box;background:#161b22;border:1px solid rgba(240,136,62,.7);border-radius:20px!important;padding:20px;display:flex;flex-direction:column;align-items:center;gap:16px;box-shadow:0 24px 64px rgba(0,0,0,.6)}
.pin-top{display:grid;grid-template-columns:1fr auto 1fr;align-items:center;align-self:stretch}
.pin-top .signals{position:static;justify-self:end}
.pin-head{display:flex;gap:16px;align-items:center}
.countdown-ring .q-circular-progress__track{color:#262d36!important}
.count-num{font-size:32px;font-weight:700;color:#f0883e}
.count-unit{font-size:14px;color:#f0883e;margin:8px 0 0 2px}
.pin-sub{font-size:15px;font-weight:700;color:#f0883e}
.pin-title{font-size:22px;font-weight:700}
.pin-dots{display:flex;gap:14px}
.pin-dot{width:16px;height:16px;border-radius:50%;border:2px solid #6e7681;box-sizing:border-box}
.pin-dot.on{background:#e6edf3;border-color:#e6edf3}
.pin-pad{display:grid;grid-template-columns:repeat(3,68px);grid-template-rows:repeat(3,68px);gap:10px}
.key{border-radius:14px;border:1px solid #30363d;background:#21262d;color:#e6edf3;display:flex;align-items:center;justify-content:center;font-size:24px;font-weight:700;line-height:1}
.key-ok{border-color:#1f6feb;background:#1f6feb;color:#fff;font-size:26px}
.pin-message{font-size:14px;font-weight:600;color:#c9d1d9}
.alert-card{width:560px;max-width:100vw;box-sizing:border-box;background:#0d1117;border-radius:20px!important;padding-bottom:16px;display:flex;flex-direction:column}
.alert-banner{position:relative;background:#b42d2f;color:#fff;padding:18px 16px;display:flex;gap:12px;align-items:center}
.alert-banner .signals{top:12px;padding:5px 8px;border-radius:999px;background:rgba(13,17,23,.35)}
.alert-banner .buzzer{color:#fff}
.alert-icon{font-size:30px}
.alert-title{font-size:24px;font-weight:800;letter-spacing:.02em}
.alert-time{font-size:15px;font-weight:600}
.alert-body{margin:16px;background:#161b22;border:1px solid #262d36;border-radius:20px;padding:14px;display:flex;flex-direction:column;gap:10px}
.alert-body .thumb{width:100%;height:auto;aspect-ratio:4/3;border-radius:12px;font-size:14px}
.alert-presence{display:flex;justify-content:space-between;align-items:center;font-size:14px;font-weight:600;color:#c9d1d9}
.alert-presence .presence{display:inline-flex;align-items:center;gap:8px;color:#fbb315}
.alert-actions{margin:0 16px;display:flex;flex-direction:column;gap:10px}
.alert-actions .btn-red{min-height:56px;border-radius:14px;font-size:17px}
.photo-card{width:848px;max-width:calc(100vw - 32px)!important;box-sizing:border-box;background:#161b22;border:1px solid #30363d;border-radius:20px!important;padding:16px 24px 24px;display:flex;flex-direction:column;gap:12px}
.photo-head{display:flex;align-items:center;justify-content:space-between;font-size:18px;font-weight:700}
.photo-image{width:100%;aspect-ratio:4/3;border-radius:12px}
.retake{align-self:center}
.set-card{width:460px;max-width:calc(100vw - 32px)!important;box-sizing:border-box;background:#161b22;border:1px solid #30363d;border-radius:20px!important;padding:18px 20px 20px;display:flex;flex-direction:column;gap:16px}
.set-head{display:flex;align-items:center;justify-content:space-between}
.set-title{display:flex;align-items:center;gap:10px;font-size:20px;font-weight:700}
.set-title .tile-icon{width:36px;height:36px;font-size:20px}
.zones{display:flex;height:12px;border-radius:6px;overflow:hidden}
.zones span{display:block;height:100%}
.set-range{margin-top:-8px;font-size:15px;font-weight:700;color:#53c556;text-align:center}
.set-raw{margin-top:-8px;font-size:14px;color:#c9d1d9;text-align:center}
.set-rows{display:flex;flex-direction:column;gap:8px}
.set-row{display:flex;align-items:center;justify-content:space-between;gap:10px;background:#0d1117;border:1px solid #30363d;border-radius:14px;padding:6px 6px 6px 12px}
.set-label{display:inline-flex;align-items:center;gap:8px;font-size:15px;font-weight:600}
.set-label .q-icon{font-size:18px}
.set-ctrl{display:inline-flex;align-items:center;gap:6px}
.step-btn{width:44px;height:44px;border-radius:10px;border:1px solid #30363d;background:#21262d;color:#e6edf3;font-size:20px;line-height:1}
.set-value{min-width:72px;text-align:center;font-size:17px;font-weight:700}
.set-foot{display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between}
.set-remove{min-height:44px;padding:0 6px;border:0;background:transparent;color:#ff7b72;font-size:14px;font-weight:600}
.set-buttons{display:inline-flex;gap:10px;margin-left:auto}
.set-buttons .btn{min-height:46px;padding:0 18px}
.chart-card{padding:20px 24px;display:flex;flex-direction:column;gap:14px}
.chart-head{display:flex;flex-wrap:wrap;gap:12px 18px;align-items:center}
.segments{display:flex;flex-wrap:wrap;gap:8px;margin-left:auto}
.segment{display:inline-flex;flex-wrap:wrap;background:#0d1117;border:1px solid #262d36;border-radius:10px;padding:3px}
.seg{min-height:36px;border:0;border-radius:7px;padding:0 12px;font-size:13px;background:transparent;color:#8b949e;display:inline-flex;align-items:center;justify-content:center;gap:6px}
.seg.on{background:#30363d;color:#e6edf3;font-weight:600}
.chart{width:100%;height:260px}
.legend{display:flex;flex-wrap:wrap;gap:6px 18px;margin-left:auto;font-size:13px;color:#8b949e}
.legend>span{display:inline-flex;align-items:center;gap:8px}
.swatch{width:18px;height:10px;background:rgba(83,197,86,.22);border-radius:2px}
.dash{width:18px;border-top:1px dashed #53c556}
.aside{flex:1 1 300px;min-width:0;position:relative}
.journal{position:absolute;inset:0 0 60px;padding:20px;display:flex;flex-direction:column;gap:12px}
.settings-btn{position:absolute;left:0;right:0;bottom:0}
.screen-card .set-label{flex:1;min-width:0}
.set-row.muted{opacity:.45}
.set-section{font-size:13px;font-weight:600;color:#8b949e;margin-bottom:-8px}
.set-select{width:200px}
.set-select .q-field__control{min-height:44px;border-radius:10px;background:#21262d}
.set-select .q-field__native{color:#e6edf3;font-size:15px;font-weight:600}
.set-menu{background:#161b22!important;border:1px solid #30363d;border-radius:12px!important;padding:4px;box-shadow:0 8px 24px rgba(1,4,9,.6)!important}
.set-menu .q-item{min-height:40px;border-radius:8px;color:#c9d1d9;font-size:15px}
.set-menu .q-item--active{background:#30363d;color:#e6edf3;font-weight:600}
.chips{display:flex;flex-wrap:wrap;gap:6px}
.chip{min-height:32px;padding:0 12px;border-radius:999px;border:1px solid #30363d;background:transparent;color:#8b949e;font-size:12px}
.chip.on{background:#30363d;color:#e6edf3;font-weight:600}
.ev-list{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;flex:1;min-height:0;overflow:hidden}
.ev{display:flex;gap:12px;align-items:center;padding:11px 0;border-top:1px solid #21262d}
.ev-alert{box-shadow:inset 3px 0 #f85149;background:linear-gradient(90deg,rgba(248,81,73,.10),transparent 70%);padding-left:10px}
.ev-icon{width:32px;height:32px;flex:none;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:16px}
.ev-red{color:#ff7b72;background:rgba(248,81,73,.15)}
.ev-yellow{color:#fbb315;background:rgba(251,179,21,.14)}
.ev-green{color:#53c556;background:rgba(83,197,86,.14)}
.ev-orange{color:#f0883e;background:rgba(240,136,62,.15)}
.ev-blue{color:#58a6ff;background:rgba(68,147,248,.15)}
.ev-grey{color:#8b949e;background:rgba(139,148,158,.15)}
.ev-text{flex:1;min-width:0}
.ev-title{font-size:14px;font-weight:600}
.ev-sub{font-size:12px;color:#8b949e}
.ev .thumb{width:56px;height:42px;border-radius:6px}
.ev-time{width:64px;flex:none;font-size:13px;color:#c9d1d9;font-variant-numeric:tabular-nums}
.all-card{width:760px;max-width:calc(100vw - 32px)!important;max-height:calc(100dvh - 48px)!important;box-sizing:border-box;background:#161b22;border:1px solid #30363d;border-radius:20px!important;padding:16px 24px 24px;display:flex;flex-direction:column;gap:12px}
.all-list{overflow-y:auto}
.day{padding:14px 0 4px;font-size:13px;font-weight:700;color:#c9d1d9}
@media (max-width:931px){.aside,.journal,.settings-btn{position:static}.settings-btn{width:100%;margin-top:16px}.journal .ev:nth-child(n+9){display:none}}
@media (min-width:932px){
.nicegui-content{min-height:100dvh}
.main{flex:1;display:grid;grid-template-columns:minmax(0,1fr) 300px;grid-template-rows:1fr;gap:24px}
.surv{height:120px}
.chart-card{flex:1}.chart{flex:1;height:auto;min-height:220px}
.ev-list{overflow-y:auto}}
@media (max-width:600px){
.seg-params{display:grid;grid-template-columns:1fr 1fr;width:100%}
.seg-periods{display:grid;grid-template-columns:repeat(3,1fr);width:100%}
.chart-card{padding:16px}.chart{height:300px}
.all-card{padding:12px 16px 16px}
.set-foot{flex-direction:column-reverse;align-items:stretch}
.set-buttons{display:grid;grid-template-columns:1fr 1fr;margin-left:0}
.set-remove{align-self:center}
.set-select{width:132px}.screen-card .set-label{font-size:14px}
.surv{height:174px;padding:16px;flex-direction:column;align-items:stretch;justify-content:flex-start;gap:14px}
.surv .signals{top:12px;right:12px;gap:8px}
.surv-main{gap:12px}.surv-icon{width:44px;height:44px;border-radius:12px;font-size:22px}
.surv-title{font-size:14px}.surv-line{flex-direction:row;flex-wrap:wrap;align-items:baseline;gap:4px 8px}
.surv-state{font-size:22px}.surv-sub{font-size:13px}.bar{width:100px}
.surv-actions{height:66px}.surv-actions .btn{flex:1;margin-top:0}.surv .thumb{width:88px;height:66px}
.surv-actions .photo-btn{flex:none;width:48px;padding:0}.photo-label{display:none}
.intrusion{padding:0!important}
.intrusion>.alert-card{width:100vw;height:100dvh;max-height:100dvh!important;border-radius:0!important}
.photo-card{padding:12px 16px 16px}
.header{padding:12px 16px;gap:8px}.brand{font-size:17px;flex:1 1 0;min-width:0;white-space:nowrap}
.brand .nicegui-label{overflow:hidden;text-overflow:ellipsis}
.alerts{order:1}.logout{order:2}.status{order:3;flex-basis:100%}
.status .pill{flex:1;justify-content:space-between}.part+.part::before{content:none}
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


# Voyant ou buzzer : élément avec info-bulle, renvoyé sous forme (élément, info-bulle) ; svg fixe, aucune donnée.
def indicator_create(css, svg=None):
    with ui.element("span").classes(css).props("role=img") as element:
        if svg:
            ui.html(svg)
        tip = ui.tooltip()
    return element, tip


# L'info-bulle et l'aria-label disent l'état en texte (jamais par la couleur seule).
def indicator_set(indicator, css, label):
    element, tip = indicator
    element.classes(replace=css)
    element.props(f'aria-label="{label}"')
    tip.set_text(label)


def led_create(color):
    return indicator_create(f"led led-{color}")


# mode : off, on (fixe) ou blink (clignotant).
def led_set(led, color, mode):
    css, word = LED_MODES[mode]
    indicator_set(led, f"led led-{color} {css}", f"LED {LED_NAMES[color]} : {word}")


def buzzer_create():
    return indicator_create("buzzer", BUZZER_SVG)


# mode : off (silencieux), beep (bips du délai) ou alarm (son continu).
def buzzer_set(buzzer, mode):
    indicator_set(buzzer, f"buzzer buzzer-{mode}", f"Buzzer : {BUZZER_MODES[mode]}")


# Titre d'un événement ; le type et le paramètre ont été validés par le serveur (listes de D7) ; sens de l'écart
# (details high ou low, P6.8) pour out_of_tolerance et critical.
def event_title(event):
    param = PARAMS.get(event.get("param"), {}).get("name", "")
    details = event.get("details")
    sense = SENSES.get(details) if isinstance(details, str) else None
    if sense and event["type"] == "out_of_tolerance":
        return f"{param} {sense}"
    if sense and event["type"] == "critical":
        return f"{param} critique · {sense}"
    if event["type"] == "config_changed" and event.get("param") == "screen":
        return "Réglage de l'écran modifié"
    if event["type"] == "config_changed" and event.get("param") == "notify_email":
        return "Courriels d'alerte modifiés"
    return EVENT_TITLES[event["type"]].format(param=param)


# Nombre à la française (1 012,8) ; sans digits : entier, ou une décimale s'il en a une.
def fmt(value, digits=None):
    if digits is None:
        digits = 0 if float(value).is_integer() else 1
    return f"{value:,.{digits}f}".replace(",", " ").replace(".", ",")


# Délai de veille de l'écran : « jamais », en s sous une minute, sinon en min.
def sleep_text(seconds):
    if seconds == 0:
        return "jamais"
    return f"{seconds} s" if seconds < 60 else f"{seconds // 60} min"


# Heure de Paris (HH:MM:SS) d'une date UTC.
def clock(moment):
    return moment.astimezone(PARIS).strftime("%H:%M:%S")
