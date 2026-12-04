# Plaque de test compacte (P9.2) : une éprouvette par élément, reliées par des nervures, pour tester
# jeux, diamètres, entraxes et hauteurs de plots avec le moins de matière possible.
# Cotes en mm vues de l'extérieur : origine en haut à gauche, x vers la droite, y vers le bas.
# Modèle : face extérieure en Z = 0 (posée sur le plateau), plots et rebords vers +Z.
# La vue de dessus montre le côté intérieur : miroir gauche-droite, appliqué par mirror().
# Lancement : cad/.venv/Scripts/python cad/test_plate.py ; fichiers écrits dans cad/export/.
from pathlib import Path

import cadquery as cq

# Encombrement de la plaque, épaisseur ; hauteur des outils de découpe traversants (dépasse toute la pièce)
PLATE_W, PLATE_H, WALL = 130.0, 120.0, 2.0
THROUGH = 20.0

# Plots pour vis autotaraudeuses : Ø du plot, Ø de l'avant-trou ; fond laissé sous l'avant-trou (face avant intacte)
M2_BOSS, M2_PILOT = 5.0, 1.8
M3_BOSS, M3_PILOT = 6.0, 2.5
PILOT_FLOOR = 0.6

# Plots de l'écran (place du verre : 2,0 sur la plaque de test, + 0,5 après essai), épaisseur de la carte perfo
GLASS = 2.5
PERFBOARD = 2.0

# Matière autour des trous, autour des plots en bord d'éprouvette ; gravures (repères, diamètres)
MARGIN, EDGE = 3.0, 0.5
ENGRAVE_DEPTH = 0.4
TAG_SIZE, LABEL_SIZE = 4.0, 3.5

# TROU_HAUT : bord haut de la PCB -> centre des trous du haut (mesuré pour chaque module)
# 1. Buzzer : coin haut-gauche de la PCB (15 x 20) ; trou (x, y, Ø) depuis ce coin
BUZZER_AT, BUZZER_W = (64.0, 80.5), 15.0
BUZZER_HOLE_TOP = 2.0
BUZZER_HOLE = (7.5, 8.5, 12.4)
BUZZER_PITCH, BUZZER_H = 10.05, 2.0

# 2. Caméra : coin haut-gauche de la PCB (25 x 35, le bas dépasse de la plaque : rien sous la PCB)
CAM_AT, CAM_W = (64.5, 101.2), 25.0
CAM_HOLE_TOP = 2.0
CAM_LENS = (12.5, 8.0, 14.4)
CAM_PITCH, CAM_H = 20.0, 7.0

# 3. Écran : coin haut-gauche de la PCB ; verre de x = 5 à 52 sur toute la hauteur ; fenêtre (x0, y0, x1, y1)
# depuis ce coin, limitée à la zone affichée ; plots de hauteur GLASS ; cadre prolongé au-dessus et au-dessous de la PCB
SCREEN_AT, SCREEN_PCB = (64.0, 3.0), (56.0, 36.0)
SCREEN_GLASS_X = (5.0, 52.0)
SCREEN_WINDOW = (6.5, 2.0, 44.5, 34.0)
SCREEN_PITCH = (51.0, 30.0)
SCREEN_FRAME = 3.0

# 4. Cellule : centre du logement, rayon des coins du logement ; rebord seul, bande portant les trous des fils
# (x, y depuis le centre)
SOLAR_CENTER = (26.7, 91.7)
SOLAR_SIZE, SOLAR_CORNER_R = 50.4, 4.5
SOLAR_RIM_T, SOLAR_RIM_H = 1.5, 2.0
SOLAR_BAND = 8.0
SOLAR_WIRES = ((-3.0, 0.0), (3.0, 0.0))
SOLAR_WIRE_D = 3.0

# 5. Boutons : centre du bouton du milieu ; carte perfo 56 x 56 ; plots de tourniquet (depuis ce centre)
# hors de la carte, placés pour que les barrettes, tournées vers la carte, évitent les soudures
BTN_CENTER = (28.0, 35.0)
BUTTON_PITCH, BUTTON_SIZE = 17.78, 12.9
TURN_BOSSES = ((-22.0, -31.5), (31.5, 22.0))
TURN_GAP = -0.2  # hauteur du plot de tourniquet = PERFBOARD + TURN_GAP (négatif : la barrette serre la carte)

# 6. MQ-2 : coin haut-gauche de la PCB ; trou à 12 du bord haut, centré en largeur
MQ2_AT, MQ2_PCB = (67.2, 44.75), (20.0, 32.0)
MQ2_HOLE_Y, MQ2_HOLE_D = 12.0, 20.4
MQ2_PITCH, MQ2_H = (15.0, 27.5), 2.0

# 7. DS12A : x des centres, y du premier, pas vertical, Ø ; diamètre gravé en haut à gauche de son trou
DS12A_X, DS12A_Y, DS12A_PITCH = 116.65, 56.65, 24.5
DS12A_D = (20.3, 20.5, 20.7)
DS12A_LABEL = (-9.8, -11.6)

# 8. BME680 : coin haut-gauche de la PCB ; jupe fermée sous les 4 bords ; fentes centrées
BME_AT, BME_PCB = (81.0, 80.0), (20.0, 18.0)
BME_HOLE_TOP = 2.5
BME_PITCH, BME_H = 12.5, 2.0
BME_SKIRT = 1.2
BME_SLOT = (2.0, 10.0)
BME_SLOT_PITCH, BME_SLOTS = 4.0, 4

# 9. LED, dans le logement de la cellule : bande, y des trous, (x, Ø), diamètre gravé dessous
LED_PAD = (6.0, 99.0, 47.4, 113.0)
LED_Y, LED_LABEL_DY = 103.5, 6.0
LEDS = ((21.0, 5.0), (31.0, 5.1), (41.0, 5.2))

# 10. Avant-trous : bandes, plots d'essai (x, y, Ø du plot, Ø de l'avant-trou, x, y du diamètre gravé), hauteur
TRIAL_PADS = ((12.0, 0.0, 62.0, 6.0), (122.0, 0.0, 130.0, 42.0))
TRIALS = (
    (25.0, 3.0, M2_BOSS, 1.6, 31.5, 3.0),
    (39.0, 3.0, M2_BOSS, 1.7, 45.5, 3.0),
    (53.0, 3.0, M2_BOSS, 1.8, 59.5, 3.0),
    (126.0, 4.0, M3_BOSS, 2.5, 126.0, 10.0),
    (126.0, 17.0, M3_BOSS, 2.6, 126.0, 23.0),
    (126.0, 30.0, M3_BOSS, 2.7, 126.0, 36.0),
)
TRIAL_H = 6.0

# Nervures (x0, y0, x1, y1) entre éprouvettes, largeur 4 à 6
RIBS = (
    (3.0, 3.5, 9.0, 26.0), (7.0, 1.0, 13.0, 5.0),  # plot de tourniquet du haut -> boutons, M2
    (53.0, 44.0, 58.0, 56.0), (37.0, 55.0, 59.5, 59.0),  # plot de tourniquet de droite -> boutons
    (55.0, 30.0, 64.0, 35.0),  # boutons -> écran
    (25.5, 62.0, 30.5, 66.0), (48.0, 58.5, 53.0, 66.0),  # boutons -> cellule
    (61.5, 1.0, 64.0, 5.0), (32.5, 5.0, 36.5, 8.5),  # M2 -> écran, boutons
    (119.0, 11.0, 122.5, 15.0), (119.0, 31.0, 122.5, 35.0),  # écran -> M3
    (75.0, 41.0, 80.0, 44.5), (108.0, 41.0, 113.0, 44.0),  # écran -> MQ-2, DS12A
    (89.9, 60.0, 103.8, 65.0),  # MQ-2 -> DS12A
    (70.0, 77.5, 74.0, 80.0), (84.0, 77.5, 88.0, 80.0),  # MQ-2 -> buzzer, BME680
    (78.5, 92.0, 81.5, 96.0),  # buzzer -> BME680
    (70.0, 97.5, 74.5, 100.2), (82.0, 97.5, 86.0, 100.2),  # buzzer, BME680 -> caméra
    (100.5, 86.0, 104.0, 90.0), (89.5, 110.0, 104.0, 114.0),  # BME680, caméra -> DS12A
    (53.0, 85.0, 64.0, 90.0), (53.0, 108.0, 64.0, 113.0),  # cellule -> buzzer, caméra
    (12.0, 95.0, 16.0, 99.5), (43.0, 95.0, 47.0, 99.5),  # bande de la cellule -> LED
)

# Repères gravés (texte, x, y du centre)
TAGS = (
    ("BTN", 48.0, 57.0), ("LCD", 92.5, 2.0), ("M2", 17.0, 3.0), ("M3", 126.0, 40.3),
    ("MQ2", 96.9, 62.5), ("BUZ", 58.5, 87.5), ("CAM", 58.5, 110.5), ("BME", 91.0, 96.3),
    ("DS", 125.5, 45.3), ("SOL", 10.0, 91.7), ("LED", 10.5, 103.5),
)

# Tourniquet (pièce séparée) : longueur, largeur, épaisseur, rayon des angles, trou à 3 du bout
TURN_L, TURN_W, TURN_T, TURN_R = 20.0, 6.0, 3.0, 1.5
TURN_HOLE_D, TURN_HOLE_X = 2.4, 3.0


def mirror(x, y):
    return PLATE_W - x, PLATE_H - y


# Plan horizontal à la hauteur z, portant les points convertis
def at(points, z=0.0):
    return cq.Workplane().workplane(offset=z).pushPoints([mirror(*p) for p in points])


# Pavé de (x0, y0) à (x1, y1), de z0 à z0 + height
def box(x0, y0, x1, y1, z0, height):
    return at([((x0 + x1) / 2, (y0 + y1) / 2)], z0).rect(x1 - x0, y1 - y0).extrude(height)


# 2 trous en haut de la PCB, centrés sur la largeur
def top_pair(x, y, w, pitch, hole_top):
    return [(x + (w - pitch) / 2, y + hole_top), (x + (w + pitch) / 2, y + hole_top)]


# 4 trous centrés en (cx, cy) : haut-gauche, bas-gauche, haut-droit, bas-droit
def grid(cx, cy, pitch):
    return [(cx + sx * pitch[0] / 2, cy + sy * pitch[1] / 2) for sx in (-1, 1) for sy in (-1, 1)]


# Texte gravé sur la face extérieure, lisible de l'extérieur
def text(txt, x, y, size):
    plane = cq.Plane(origin=(*mirror(x, y), 0), xDir=(-1, 0, 0), normal=(0, 0, -1))
    return cq.Workplane(plane).text(txt, size, -ENGRAVE_DEPTH, combine=False)


def label(d):
    return f"{d:.1f}".replace(".", ",")


# Éprouvettes : plaque (rectangles), plots (points, Ø plot, Ø avant-trou, hauteur), trous (x, y, Ø),
# ouvertures (x, y du centre, largeur, hauteur), gravures (texte, x, y, taille), volumes ajoutés au-dessus
pads = list(RIBS) + [LED_PAD, *TRIAL_PADS]
bosses = [([(x, y)], boss, pilot, TRIAL_H) for x, y, boss, pilot, _, _ in TRIALS]
holes = [(x, LED_Y, d) for x, d in LEDS]
windows = []
texts = [(txt, x, y, TAG_SIZE) for txt, x, y in TAGS]
texts += [(label(d), x, LED_Y + LED_LABEL_DY, LABEL_SIZE) for x, d in LEDS]
texts += [(label(pilot), lx, ly, LABEL_SIZE) for _, _, _, pilot, lx, ly in TRIALS]
raised = []

# 1. Buzzer
x, y = BUZZER_AT
hx, hy, hd = BUZZER_HOLE
points = top_pair(x, y, BUZZER_W, BUZZER_PITCH, BUZZER_HOLE_TOP)
r = M2_BOSS / 2 + EDGE
pads.append((points[0][0] - r, points[0][1] - r, points[1][0] + r, y + hy + hd / 2 + MARGIN))
bosses.append((points, M2_BOSS, M2_PILOT, BUZZER_H))
holes.append((x + hx, y + hy, hd))

# 2. Caméra
x, y = CAM_AT
lx, ly, ld = CAM_LENS
points = top_pair(x, y, CAM_W, CAM_PITCH, CAM_HOLE_TOP)
r = M3_BOSS / 2 + EDGE
pads.append((points[0][0] - r, points[0][1] - r, points[1][0] + r, y + ly + ld / 2 + MARGIN))
bosses.append((points, M3_BOSS, M3_PILOT, CAM_H))
holes.append((x + lx, y + ly, ld))

# 3. Écran : cadre autour de la fenêtre
x, y = SCREEN_AT
w, h = SCREEN_PCB
gx0, gx1 = SCREEN_GLASS_X
pads.append((x - EDGE, y - SCREEN_FRAME, x + w + EDGE, y + h + SCREEN_FRAME))
bosses.append((grid(x + w / 2, y + h / 2, SCREEN_PITCH), M2_BOSS, M2_PILOT, GLASS))
wx0, wy0, wx1, wy1 = SCREEN_WINDOW
windows.append((x + (wx0 + wx1) / 2, y + (wy0 + wy1) / 2, wx1 - wx0, wy1 - wy0))
glass = box(x + gx0, y, x + gx1, y + h, WALL, GLASS)

# 4. Cellule : rebord à coins arrondis sur toute la hauteur, bande des fils ancrée dans le rebord
cx, cy = SOLAR_CENTER
rim = SOLAR_SIZE + 2 * SOLAR_RIM_T
outer = at([SOLAR_CENTER]).rect(rim, rim).extrude(WALL + SOLAR_RIM_H).edges("|Z").fillet(SOLAR_CORNER_R + SOLAR_RIM_T)
inner = at([SOLAR_CENTER]).rect(SOLAR_SIZE, SOLAR_SIZE).extrude(WALL + SOLAR_RIM_H).edges("|Z").fillet(SOLAR_CORNER_R)
raised.append(outer.cut(inner))
pads.append((cx - rim / 2, cy - SOLAR_BAND / 2, cx + rim / 2, cy + SOLAR_BAND / 2))
holes += [(cx + dx, cy + dy, SOLAR_WIRE_D) for dx, dy in SOLAR_WIRES]

# 5. Boutons : un cadre par bouton, plots de tourniquet
bx, by = BTN_CENTER
p = BUTTON_PITCH
buttons = [(bx, by - p), (bx - p, by), (bx, by), (bx + p, by), (bx, by + p)]
s = BUTTON_SIZE / 2 + MARGIN
pads += [(x - s, y - s, x + s, y + s) for x, y in buttons]
windows += [(x, y, BUTTON_SIZE, BUTTON_SIZE) for x, y in buttons]
bosses.append(([(bx + dx, by + dy) for dx, dy in TURN_BOSSES], M2_BOSS, M2_PILOT, PERFBOARD + TURN_GAP))

# 6. MQ-2
x, y = MQ2_AT
w, h = MQ2_PCB
points = grid(x + w / 2, y + h / 2, MQ2_PITCH)
r = M3_BOSS / 2 + EDGE
m = MQ2_HOLE_D / 2 + MARGIN
pads.append((x + w / 2 - m, points[0][1] - r, x + w / 2 + m, points[1][1] + r))
bosses.append((points, M3_BOSS, M3_PILOT, MQ2_H))
holes.append((x + w / 2, y + MQ2_HOLE_Y, MQ2_HOLE_D))

# 7. DS12A : 3 trous l'un sous l'autre
ys = [DS12A_Y + i * DS12A_PITCH for i in range(len(DS12A_D))]
m = max(DS12A_D) / 2 + MARGIN
pads.append((DS12A_X - m, ys[0] - DS12A_D[0] / 2 - MARGIN, DS12A_X + m, ys[-1] + DS12A_D[-1] / 2 + MARGIN))
holes += [(DS12A_X, y, d) for y, d in zip(ys, DS12A_D)]
texts += [(label(d), DS12A_X + DS12A_LABEL[0], y + DS12A_LABEL[1], LABEL_SIZE) for y, d in zip(ys, DS12A_D)]

# 8. BME680 : jupe fermée (la PCB s'y appuie, chambre close autour du capteur) ; fentes
x, y = BME_AT
w, h = BME_PCB
t = BME_SKIRT
pads.append((x, y - EDGE, x + w, y + h))
bosses.append((top_pair(x, y, w, BME_PITCH, BME_HOLE_TOP), M2_BOSS, M2_PILOT, BME_H))
raised.append(at([(x + w / 2, y + h / 2)], WALL).rect(w, h).rect(w - 2 * t, h - 2 * t).extrude(BME_H))
windows += [(x + w / 2 + (i - (BME_SLOTS - 1) / 2) * BME_SLOT_PITCH, y + h / 2, *BME_SLOT) for i in range(BME_SLOTS)]

# Assemblage : plaque, plots (depuis le plateau), rebord et jupe ; place du verre retirée des plots de l'écran
part = cq.Workplane()
for pad in pads:
    part = part.union(box(*pad, 0.0, WALL))
for points, boss, _, height in bosses:
    part = part.union(at(points).circle(boss / 2).extrude(WALL + height))
for solid in raised:
    part = part.union(solid)
part = part.cut(glass)

# Découpes : trous et ouvertures traversants, avant-trous borgnes, gravures
for x, y, d in holes:
    part = part.cut(at([(x, y)]).circle(d / 2).extrude(THROUGH))
for x, y, w, h in windows:
    part = part.cut(at([(x, y)]).rect(w, h).extrude(THROUGH))
for points, _, pilot, _ in bosses:
    part = part.cut(at(points, PILOT_FLOOR).circle(pilot / 2).extrude(THROUGH))
for txt, x, y, size in texts:
    part = part.cut(text(txt, x, y, size))

# Tourniquet : barrette à angles arrondis, trou de vis près d'un bout
turn = (
    cq.Workplane().rect(TURN_L, TURN_W).extrude(TURN_T).edges("|Z").fillet(TURN_R)
    .faces(">Z").workplane().pushPoints([(TURN_L / 2 - TURN_HOLE_X, 0)]).hole(TURN_HOLE_D)
)

# Export : plaque (STL, STEP, vue de dessus côté intérieur en SVG) et tourniquet (STL)
out = Path(__file__).parent / "export"
out.mkdir(exist_ok=True)
cq.exporters.export(part, str(out / "test_plate.stl"))
cq.exporters.export(part, str(out / "test_plate.step"))
cq.exporters.export(part, str(out / "test_plate.svg"), opt={"projectionDir": (0, 0, 1), "showAxes": False, "showHidden": False, "width": 650, "height": 600, "marginLeft": 81, "marginTop": 75})
cq.exporters.export(turn, str(out / "tourniquet.stl"))
