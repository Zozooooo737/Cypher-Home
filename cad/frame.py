# Pièce 2 du boîtier (P9.2) : cadre des 4 parois, imprimé bord avant sur le plateau, sans support.
# Cotes en mm vues de l'extérieur, comme front_panel.py : x vers la droite, y vers le bas, z = profondeur depuis la façade.
# Modèle dans le repère de la face avant (miroir par m()), descendu de WALL à l'export pour poser le bord avant sur le plateau.
# Lancement depuis cad/ : .venv/Scripts/python frame.py ; fichiers écrits dans cad/export/.
import math
from pathlib import Path

import cadquery as cq
from cadquery.occ_impl.exporters.svg import getSVG

from params import *  # noqa: F403 (cotes validées communes)

# Parois de z = WALL (contre la face avant) à BACK_Z (contre le fond)
BACK_Z = BOX_DEPTH - WALL

# Pattes de coin : côtés du triangle depuis le coin intérieur (le triangle couvre la tête de vis de la face avant)
TAB_LEG = 16.5

# MQ-2, paroi du haut, capteur vers l'extérieur : x du centre, z du bord des broches (côté façade) ;
# trou à MQ2_HOLE_Y du bord opposé aux broches
MQ2_X, MQ2_Z = 75.0, 10.0

# BME680, paroi gauche, broches vers le bas : y du bord des trous de fixation, z du centre
BME_Y, BME_Z = 108.0, 32.0

# DS12A, paroi droite : y, z du centre
DS12A_AT = (70.0, 32.0)

# Passe-câbles du BME680, paroi du bas : x des centres, z du centre ; passage (le long de z, depuis la paroi),
# largeur, épaisseur des bras
CLIPS_X, CLIP_Z = (30.0, 60.0), 32.0
CLIP_OPENING, CLIP_W, CLIP_T = (14.0, 3.0), 5.0, 2.0

# USB-C, paroi du bas : x du centre [H : à mesurer sur l'UNO], fente (largeur, hauteur) ;
# épaisseur de la PCB et hauteur du connecteur [H], pour placer la fente en profondeur
USB_X = 83.3
USB_SLOT = (16.0, 10.0)
PCB_T, USB_C_H = 1.6, 3.2


# Point (x, y, z) vu de l'extérieur -> repère du modèle
def m(x, y, z=0.0):
    return cq.Vector(BOX_W - x, BOX_H - y, z)


def block(x0, x1, y0, y1, z0, z1):
    return cq.Workplane().box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((BOX_W - x1, BOX_H - y1, z0))


# Cylindre de Ø d entre deux points
def rod(p0, p1, d):
    a, b = m(*p0), m(*p1)
    return cq.Workplane(obj=cq.Solid.makeCylinder(d / 2, (b - a).Length, a, b - a))


# Prisme : profil (u, v), v vers l'arrière (+z), tracé en p0 perpendiculairement à direction et extrudé de length
def prism(p0, direction, length, points):
    n = cq.Vector(-direction[0], -direction[1], direction[2])
    plane = cq.Plane(origin=m(*p0), xDir=cq.Vector(0, 0, 1).cross(n), normal=n)
    return cq.Workplane(plane).polyline(points).close().extrude(length)


# Parois
part = block(0, BOX_W, 0, BOX_H, WALL, BACK_Z).cut(block(WALL, BOX_W - WALL, WALL, BOX_H - WALL, WALL, BACK_Z))

# Pattes de coin posées sur les plots à insert de la face avant, en pont entre deux parois
tab_z = WALL + CORNER_BOSS_H
for cx, cy in CORNERS:
    ix = WALL if cx < BOX_W / 2 else BOX_W - WALL
    iy = WALL if cy < BOX_H / 2 else BOX_H - WALL
    sx, sy = (1 if ix == WALL else -1), (1 if iy == WALL else -1)
    tri = [(ix, iy), (ix + sx * TAB_LEG, iy), (ix, iy + sy * TAB_LEG)]
    pts = [(BOX_W - x, BOX_H - y) for x, y in tri]
    part = part.union(cq.Workplane().workplane(offset=tab_z).polyline(pts).close().extrude(TAB_T))
    part = part.cut(rod((cx, cy, tab_z - 1), (cx, cy, tab_z + TAB_T + 1), M3_CLEAR))

# Plots du fond, paroi gauche : dessous à 45°, insert par l'arrière
for y in BACK_BOSS_Y:
    reach = CORNER_AT + CORNER_BOSS / 2 - WALL
    profile = [(0, 0), (-reach, 0), (-reach, -CORNER_BOSS_H), (0, -CORNER_BOSS_H - reach)]
    part = part.union(prism((WALL, y - CORNER_BOSS / 2, BACK_Z), (0, 1, 0), CORNER_BOSS, profile))
    part = part.cut(rod((CORNER_AT, y, BACK_Z + 1), (CORNER_AT, y, BACK_Z - CORNER_BOSS_H), INSERT_HOLE))

# Charnons du cadre (haut et bas du bord droit), goutte vers l'avant ; insert côté extérieur, vis libre au-delà ;
# encoches pour les charnons du fond
r = KNUCKLE_D / 2
s = r / math.sqrt(2)
drop = [(-s, -s), (0, -r * math.sqrt(2)), (s, -s), (0, 0)]
for y_out, k in ((0.0, 1), (BOX_H, -1)):
    y0 = min(y_out, y_out + k * KNUCKLE_L)
    part = part.union(rod((BOX_W, y0, HINGE_Z), (BOX_W, y0 + KNUCKLE_L, HINGE_Z), KNUCKLE_D))
    part = part.union(prism((BOX_W, y0, HINGE_Z), (0, 1, 0), KNUCKLE_L, drop))
    part = part.cut(rod((BOX_W, y_out - k, HINGE_Z), (BOX_W, y_out + k * INSERT_L, HINGE_Z), INSERT_HOLE))
    part = part.cut(rod((BOX_W, y_out - k, HINGE_Z), (BOX_W, y_out + k * (KNUCKLE_L + 1), HINGE_Z), M3_CLEAR))
for y0 in (KNUCKLE_L, BOX_H - 2 * KNUCKLE_L - 2 * KNUCKLE_GAP):
    part = part.cut(rod((BOX_W, y0, HINGE_Z), (BOX_W, y0 + KNUCKLE_L + 2 * KNUCKLE_GAP, HINGE_Z),
                        KNUCKLE_D + 2 * KNUCKLE_GAP))

# MQ-2, paroi du haut : 4 plots, trou du capteur
w, h = MQ2_PCB
points = grid(MQ2_X, MQ2_Z + h / 2, MQ2_PITCH)
for bx, bz in points:
    part = part.union(rod((bx, WALL / 2, bz), (bx, WALL + MQ2_H, bz), M3_BOSS))
part = part.cut(rod((MQ2_X, -1, MQ2_Z + h - MQ2_HOLE_Y), (MQ2_X, WALL + 1, MQ2_Z + h - MQ2_HOLE_Y), MQ2_HOLE_D))
for bx, bz in points:
    part = part.cut(rod((bx, PILOT_FLOOR, bz), (bx, WALL + MQ2_H + 1, bz), M3_PILOT))

# BME680, paroi gauche : 2 plots, jupe fermée, fentes (PCB : largeur le long de z, hauteur le long de y)
w, h = BME_PCB
z0 = BME_Z - w / 2
t = BME_SKIRT
points = top_pair(z0, BME_Y, w, BME_PITCH, BME_HOLE_TOP)
for bz, by in points:
    part = part.union(rod((WALL / 2, by, bz), (WALL + BME_H, by, bz), M2_BOSS))
part = part.union(block(WALL, WALL + BME_H, BME_Y, BME_Y + h, z0, z0 + w)
                  .cut(block(WALL, WALL + BME_H, BME_Y + t, BME_Y + h - t, z0 + t, z0 + w - t)))
for i in range(BME_SLOTS):
    zc = BME_Z + (i - (BME_SLOTS - 1) / 2) * BME_SLOT_PITCH
    sw, sh = BME_SLOT
    part = part.cut(block(-1, WALL + 1, BME_Y + h / 2 - sh / 2, BME_Y + h / 2 + sh / 2, zc - sw / 2, zc + sw / 2))
for bz, by in points:
    part = part.cut(rod((PILOT_FLOOR, by, bz), (WALL + BME_H + 1, by, bz), M2_PILOT))

# DS12A, paroi droite
part = part.cut(rod((BOX_W + 1, *DS12A_AT), (BOX_W - WALL - 1, *DS12A_AT), DS12A_HOLE))

# Passe-câbles du BME680 : arceau en C sur la paroi du bas, ouvert le long de x
cz, cy = CLIP_OPENING
for cx in CLIPS_X:
    y_in = BOX_H - WALL
    part = part.union(block(cx - CLIP_W / 2, cx + CLIP_W / 2, y_in - cy - CLIP_T, y_in, CLIP_Z - cz / 2 - CLIP_T,
                            CLIP_Z + cz / 2 + CLIP_T)
                      .cut(block(cx - CLIP_W, cx + CLIP_W, y_in - cy, y_in, CLIP_Z - cz / 2, CLIP_Z + cz / 2)))

# USB-C, paroi du bas : fente en face du connecteur de l'UNO (UNO sur entretoises, composants vers la façade)
usb_z = BACK_Z - UNO_STANDOFF - PCB_T - USB_C_H / 2
uw, uh = USB_SLOT
part = part.cut(block(USB_X - uw / 2, USB_X + uw / 2, BOX_H - WALL - 1, BOX_H + 1, usb_z - uh / 2, usb_z + uh / 2))

# Export : bord avant sur le plateau ; SVG vu de l'arrière et en perspective
out = Path(__file__).parent / "export"
out.mkdir(exist_ok=True)
printed = part.translate((0, 0, -WALL))
cq.exporters.export(printed, str(out / "frame.stl"))
cq.exporters.export(printed, str(out / "frame.step"))
opt = {"showAxes": False, "showHidden": False, "width": 600, "height": 560, "marginLeft": 75, "marginTop": 60}
views = [getSVG(part.val(), {**opt, "projectionDir": d}).split("?>", 1)[-1] for d in ((0, 0, 1), (-1, -1.2, 1))]
(out / "frame.svg").write_text(
    '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="600"><rect width="1200" height="600" fill="#fff"/>'
    '<text x="300" y="30" font-size="18" text-anchor="middle" font-family="sans-serif">Vue de l\'arrière (fond retiré)</text>'
    '<text x="900" y="30" font-size="18" text-anchor="middle" font-family="sans-serif">Perspective</text>'
    f'<g transform="translate(0,40)">{views[0]}</g><g transform="translate(600,40)">{views[1]}</g></svg>',
    encoding="utf-8")
