# Pièce 1 du boîtier (P9.2) : face avant 150 x 140 x 2. Cotes des modules et du boîtier : params.py.
# Cotes en mm vues de l'extérieur : origine en haut à gauche, x vers la droite, y vers le bas.
# Modèle : face extérieure en Z = 0 (posée sur le plateau), plots et rebords vers +Z ; miroir appliqué par mirror().
# Lancement depuis cad/ : .venv/Scripts/python front_panel.py ; fichiers écrits dans cad/export/.
from pathlib import Path

import cadquery as cq
from cadquery.occ_impl.exporters.svg import getSVG

from params import *  # noqa: F403 (cotes validées communes)

# Disposition : coin haut-gauche des PCB, centres. Ce qui est visible en façade est centré sur l'axe de sa colonne.
AXES = (37.0, 113.0)
# Groupe du haut : PCB espacées de 3, haut des PCB au niveau du haut du rebord de la cellule, 9,6 entre les ouvertures
# du buzzer, de l'objectif et de la LED orange ; PCB du buzzer à 0,5 du plot de coin haut-gauche
BUZZER_AT = (12.5, 8.3)
CAM_AT = (30.5, 8.3)
# Écran : fenêtre centrée sur x = 37, centre vertical sur celui de la croix des boutons ; LED orange, puis T, H, Air
# au-dessus de la fenêtre (collerette à 2 mm du haut de la PCB de l'écran)
SCREEN_AT = (11.5, 82.0)
LEDS = ((62.4, 16.3), (22.0, 77.0), (37.0, 77.0), (52.0, 77.0))
# Boutons : centre du bouton du milieu ; plots de tourniquet depuis ce centre, en biais, au-dessus et au-dessous de la carte
BTN_CENTER = (113.0, 100.0)
TURN_BOSSES = ((-22.0, -31.5), (22.0, 31.5))

# Cellule solaire : centre du logement, lèvre de la fenêtre qui retient la cellule posée par l'intérieur
SOLAR_CENTER = (113.0, 35.0)
SOLAR_LIP = 2.0

# Logo gravé : maison (largeur, hauteur des murs, hauteur totale), centrée sur x = 37 à mi-distance entre le bas des
# ouvertures du haut (y = 23,5) et le haut des LED (y = 74,4) ; cercle au centre ; traits latéraux (x depuis l'axe)
LOGO_DEPTH, STROKE = 0.6, 2.0
LOGO_X, LOGO_BASE_Y = 37.0, 56.2
HOUSE_W, HOUSE_WALL_H, HOUSE_H = 14.0, 8.5, 14.5
LOGO_CIRCLE_D = 4.8
LOGO_LINE_Y = LOGO_BASE_Y - 7.0
LOGO_LINES = ((-30.0, -11.0), (11.0, 30.0))


def mirror(x, y):
    return BOX_W - x, BOX_H - y


# Plan horizontal à la hauteur z, portant les points convertis
def at(points, z=0.0):
    return cq.Workplane().workplane(offset=z).pushPoints([mirror(*p) for p in points])


# Carré de côté size, coins arrondis, de z0 à z0 + height
def rounded(center, size, r, z0, height):
    return at([center], z0).rect(size, size).extrude(height).edges("|Z").fillet(r)


# Plots (points, Ø plot, Ø avant-trou, hauteur), trous ronds (x, y, Ø), ouvertures (x, y du centre, largeur, hauteur)
bx, by = BTN_CENTER
p = BUTTON_PITCH
buttons = [(bx, by - p), (bx - p, by), (bx, by), (bx + p, by), (bx, by + p)]
x, y = SCREEN_AT
w, h = SCREEN_PCB
gx0, gx1 = SCREEN_GLASS_X
wx0, wy0, wx1, wy1 = SCREEN_WINDOW
bosses = [
    (top_pair(*BUZZER_AT, BUZZER_W, BUZZER_PITCH, BUZZER_HOLE_TOP), M2_BOSS, M2_PILOT, BUZZER_H),
    (top_pair(*CAM_AT, CAM_W, CAM_PITCH, CAM_HOLE_TOP), M3_BOSS, M3_PILOT, CAM_H),
    (grid(x + w / 2, y + h / 2, SCREEN_PITCH), M2_BOSS, M2_PILOT, GLASS),
    ([(bx + dx, by + dy) for dx, dy in TURN_BOSSES], M2_BOSS, M2_PILOT, PERFBOARD + TURN_GAP),
]
holes = [(BUZZER_AT[0] + BUZZER_HOLE[0], BUZZER_AT[1] + BUZZER_HOLE[1], BUZZER_HOLE[2]),
         (CAM_AT[0] + CAM_LENS[0], CAM_AT[1] + CAM_LENS[1], CAM_LENS[2])] + [(lx, ly, LED_D) for lx, ly in LEDS]
windows = [(x + (wx0 + wx1) / 2, y + (wy0 + wy1) / 2, wx1 - wx0, wy1 - wy0)]
windows += [(cx, cy, BUTTON_SIZE, BUTTON_SIZE) for cx, cy in buttons]
corners = CORNERS

# Plaque, plots, plots de coin, rebord de la cellule ; place du verre retirée des plots de l'écran du côté de la fenêtre
part = cq.Workplane().box(BOX_W, BOX_H, WALL, centered=False)
for points, boss, _, height in bosses:
    part = part.union(at(points, WALL).circle(boss / 2).extrude(height))
part = part.union(at(corners, WALL).circle(CORNER_BOSS / 2).extrude(CORNER_BOSS_H))
rim = SOLAR_SIZE + 2 * SOLAR_RIM_T
part = part.union(rounded(SOLAR_CENTER, rim, SOLAR_CORNER_R + SOLAR_RIM_T, WALL, SOLAR_RIM_H)
                  .cut(rounded(SOLAR_CENTER, SOLAR_SIZE, SOLAR_CORNER_R, WALL, SOLAR_RIM_H)))
part = part.cut(at([((2 * x + gx0 + gx1) / 2, y + h / 2)], WALL).rect(gx1 - gx0, h).extrude(GLASS))

# Découpes : trous, ouvertures, fenêtre de la cellule, avant-trous borgnes, logements d'insert (face intacte dessous)
for cx, cy, d in holes:
    part = part.cut(at([(cx, cy)]).circle(d / 2).extrude(THROUGH))
for cx, cy, ww, hh in windows:
    part = part.cut(at([(cx, cy)]).rect(ww, hh).extrude(THROUGH))
part = part.cut(rounded(SOLAR_CENTER, SOLAR_SIZE - 2 * SOLAR_LIP, SOLAR_CORNER_R - SOLAR_LIP, 0.0, THROUGH))
for points, _, pilot, _ in bosses:
    part = part.cut(at(points, PILOT_FLOOR).circle(pilot / 2).extrude(THROUGH))
part = part.cut(at(corners, WALL).circle(INSERT_HOLE / 2).extrude(THROUGH))

# Logo : contour de la maison (trait centré sur les cotes), trait vertical vers le cercle, cercle, traits latéraux
house = [
    (LOGO_X - HOUSE_W / 2, LOGO_BASE_Y), (LOGO_X + HOUSE_W / 2, LOGO_BASE_Y),
    (LOGO_X + HOUSE_W / 2, LOGO_BASE_Y - HOUSE_WALL_H), (LOGO_X, LOGO_BASE_Y - HOUSE_H),
    (LOGO_X - HOUSE_W / 2, LOGO_BASE_Y - HOUSE_WALL_H),
]
outline = [cq.Workplane().polyline([mirror(*q) for q in house]).close().offset2D(s * STROKE / 2, "intersection")
           .extrude(LOGO_DEPTH) for s in (1, -1)]
circle_y = LOGO_BASE_Y - HOUSE_H / 2
stem_top = circle_y + (LOGO_CIRCLE_D - STROKE) / 2
engravings = [
    outline[0].cut(outline[1]),
    at([(LOGO_X, circle_y)]).circle(LOGO_CIRCLE_D / 2).circle(LOGO_CIRCLE_D / 2 - STROKE).extrude(LOGO_DEPTH),
    at([(LOGO_X, (LOGO_BASE_Y + stem_top) / 2)]).rect(STROKE, LOGO_BASE_Y - stem_top).extrude(LOGO_DEPTH),
]
engravings += [at([(LOGO_X + (x0 + x1) / 2, LOGO_LINE_Y)]).rect(x1 - x0, STROKE).extrude(LOGO_DEPTH) for x0, x1 in LOGO_LINES]
for engraving in engravings:
    part = part.cut(engraving)

# Export : STL, STEP, SVG des vues intérieure (miroir) et extérieure côte à côte, axes des colonnes en pointillé
# sur la vue extérieure (échelle de getSVG : 0,75 x la plus petite des deux échelles, origine aux marges)
out = Path(__file__).parent / "export"
out.mkdir(exist_ok=True)
cq.exporters.export(part, str(out / "front_panel.stl"))
cq.exporters.export(part, str(out / "front_panel.step"))
opt = {"showAxes": False, "showHidden": False, "width": 600, "height": 560, "marginLeft": 75, "marginTop": 60}
views = [getSVG(part.val(), {**opt, "projectionDir": d}).split("?>", 1)[-1] for d in ((0, 0, 1), (0, 0, -1))]
scale = 0.75 * min(opt["width"] / BOX_W, opt["height"] / BOX_H)
axes = "".join(f'<line x1="{opt["marginLeft"] + scale * ax:.1f}" y1="{opt["marginTop"] - 15}" '
               f'x2="{opt["marginLeft"] + scale * ax:.1f}" y2="{opt["marginTop"] + scale * BOX_H + 15}" '
               f'stroke="#c00" stroke-width="1" stroke-dasharray="6,4"/>' for ax in AXES)
(out / "front_panel.svg").write_text(
    '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="600"><rect width="1200" height="600" fill="#fff"/>'
    '<text x="300" y="30" font-size="18" text-anchor="middle" font-family="sans-serif">Vue intérieure (plots)</text>'
    '<text x="900" y="30" font-size="18" text-anchor="middle" font-family="sans-serif">Vue extérieure (façade)</text>'
    f'<g transform="translate(0,40)">{views[0]}</g><g transform="translate(600,40)">{views[1]}{axes}</g></svg>',
    encoding="utf-8")
