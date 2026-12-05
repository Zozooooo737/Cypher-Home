# Pièce 3 du boîtier (P9.2) : fond, imprimé face extérieure (côté mur) sur le plateau, sans support.
# Cotes en mm vues de l'extérieur, comme front_panel.py et frame.py : x vers la droite, y vers le bas, z = profondeur.
# Plaque de z = BACK_Z à BOX_DEPTH ; modèle dans le repère de la face avant, retourné à l'export.
# Lancement depuis cad/ : .venv/Scripts/python back_panel.py ; fichiers écrits dans cad/export/.
from pathlib import Path

import cadquery as cq
from cadquery.occ_impl.exporters.svg import getSVG

from params import *  # noqa: F403 (cotes validées communes)
from shapes import block, m, rod

BACK_Z = BOX_DEPTH - WALL

# [H] Vis M3 fraisées du côté gauche : Ø de la tête (fraisure à 90°)
CSK_HEAD = 6.2

# Charnons du fond : renfort vers l'intérieur du boîtier (largeur le long de x)
WEB = 4.0

# Fixation murale : 2 trous de serrure (x des centres, y du trou large), Ø du trou large (tête de vis de 8 au plus),
# largeur et longueur de la fente, vers le haut (le boîtier descend sur les vis)
KEYHOLES_X, KEYHOLE_Y = (25.0, 125.0), 24.0
KEYHOLE_D, KEYHOLE_SLOT, KEYHOLE_LEN = 8.5, 4.2, 8.0

# Batterie : 2 pontets sous la batterie pour des colliers de serrage (tunnel le long de x) : centres ;
# tunnel (largeur, hauteur), longueur du pontet, épaisseur des piliers et du toit
STRAPS = ((39.0, 50.0), (39.0, 100.0))
STRAP_TUNNEL = (6.0, 2.0)
STRAP_L, STRAP_T = 8.0, 1.5

# Plaque, encoches des charnons du cadre
part = block(0, BOX_W, 0, BOX_H, BACK_Z, BOX_DEPTH)
notch_x = BOX_W - KNUCKLE_D / 2 - KNUCKLE_GAP
part = part.cut(block(notch_x, BOX_W + 1, -1, KNUCKLE_L + KNUCKLE_GAP, BACK_Z - 1, BOX_DEPTH + 1))
part = part.cut(block(notch_x, BOX_W + 1, BOX_H - KNUCKLE_L - KNUCKLE_GAP, BOX_H + 1, BACK_Z - 1, BOX_DEPTH + 1))

# Charnons du fond entre ceux du cadre, renfort jusqu'à la paroi droite (jeu KNUCKLE_GAP), passage libre de la vis
web_x = BOX_W - WALL - KNUCKLE_GAP
for y0 in (KNUCKLE_L + KNUCKLE_GAP, BOX_H - 2 * KNUCKLE_L - KNUCKLE_GAP):
    y1 = y0 + KNUCKLE_L
    part = part.union(rod((BOX_W, y0, HINGE_Z), (BOX_W, y1, HINGE_Z), KNUCKLE_D))
    part = part.union(block(web_x - WEB, web_x, y0, y1, HINGE_Z - KNUCKLE_D / 2, BACK_Z))
    part = part.cut(rod((BOX_W, y0 - 1, HINGE_Z), (BOX_W, y1 + 1, HINGE_Z), M3_CLEAR))

# Entretoises de l'UNO (avant-trous borgnes, face extérieure intacte)
holes = [(UNO_RIGHT_X - by, UNO_USB_EDGE_Y - bx) for bx, by in UNO_HOLES]
for x, y in holes:
    part = part.union(rod((x, y, BACK_Z + 1), (x, y, BACK_Z - UNO_STANDOFF), M3_BOSS))
for x, y in holes:
    part = part.cut(rod((x, y, BOX_DEPTH - PILOT_FLOOR), (x, y, BACK_Z - UNO_STANDOFF - 1), M3_PILOT))

# Pontets des colliers de la batterie
tw, th = STRAP_TUNNEL
for x, y in STRAPS:
    part = part.union(block(x - STRAP_L / 2, x + STRAP_L / 2, y - tw / 2 - STRAP_T, y + tw / 2 + STRAP_T,
                            BACK_Z - th - STRAP_T, BACK_Z)
                      .cut(block(x - STRAP_L, x + STRAP_L, y - tw / 2, y + tw / 2, BACK_Z - th, BACK_Z)))

# Vis fraisées dans les plots du cadre (côté gauche)
cone = (CSK_HEAD - M3_CLEAR) / 2
for y in BACK_BOSS_Y:
    part = part.cut(rod((CORNER_AT, y, BACK_Z - 1), (CORNER_AT, y, BOX_DEPTH + 1), M3_CLEAR))
    head = cq.Solid.makeCone(CSK_HEAD / 2, M3_CLEAR / 2, cone, m(CORNER_AT, y, BOX_DEPTH), cq.Vector(0, 0, -1))
    part = part.cut(cq.Workplane(obj=head))

# Trous de serrure
for x in KEYHOLES_X:
    part = part.cut(rod((x, KEYHOLE_Y, BACK_Z - 1), (x, KEYHOLE_Y, BOX_DEPTH + 1), KEYHOLE_D))
    part = part.cut(rod((x, KEYHOLE_Y - KEYHOLE_LEN, BACK_Z - 1), (x, KEYHOLE_Y - KEYHOLE_LEN, BOX_DEPTH + 1), KEYHOLE_SLOT))
    part = part.cut(block(x - KEYHOLE_SLOT / 2, x + KEYHOLE_SLOT / 2, KEYHOLE_Y - KEYHOLE_LEN, KEYHOLE_Y,
                          BACK_Z - 1, BOX_DEPTH + 1))

# Export : face extérieure sur le plateau (retournement autour de x) ; SVG des faces intérieure et extérieure
out = Path(__file__).parent / "export"
out.mkdir(exist_ok=True)
printed = part.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, BOX_H, BOX_DEPTH))
cq.exporters.export(printed, str(out / "back_panel.stl"))
cq.exporters.export(printed, str(out / "back_panel.step"))
opt = {"showAxes": False, "showHidden": False, "width": 600, "height": 560, "marginLeft": 75, "marginTop": 60}
views = [getSVG(part.val(), {**opt, "projectionDir": d}).split("?>", 1)[-1] for d in ((0, 0, -1), (0, 0, 1))]
(out / "back_panel.svg").write_text(
    '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="600"><rect width="1200" height="600" fill="#fff"/>'
    '<text x="300" y="30" font-size="18" text-anchor="middle" font-family="sans-serif">Face intérieure (vue de face)</text>'
    '<text x="900" y="30" font-size="18" text-anchor="middle" font-family="sans-serif">Face extérieure (côté mur)</text>'
    f'<g transform="translate(0,40)">{views[0]}</g><g transform="translate(600,40)">{views[1]}</g></svg>',
    encoding="utf-8")
