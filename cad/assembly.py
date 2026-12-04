# Vue éclatée simple du boîtier (cad/export/assemblage.svg) : 3 pièces, vis, inserts, charnière, sens d'ouverture
import math
from pathlib import Path

from params import (BACK_BOSS_Y, BOX_DEPTH, BOX_W, CORNER_AT, CORNER_BOSS, CORNER_BOSS_H, HINGE_OPEN, HINGE_Z,
                    INSERT_HOLE, INSERT_L, KNUCKLE_D, KNUCKLE_GAP, KNUCKLE_L, M3_CLEAR, TAB_T, WALL)

EXPLODE = 22.0  # écart entre les pièces sur la vue A
DETAIL = 2.0  # agrandissement de la vue C
SCREW_HEAD, SCREW_D = 5.5, 3.0
UNO_X, UNO_H = (68.1, 121.4), 16.0  # [H] UNO + shield sur le fond, pour la vue B

FACE = "fill:#cfe3f5;stroke:#1f4e79;stroke-width:0.3"
FRAME = "fill:#e3e3e3;stroke:#444;stroke-width:0.3"
BACK = "fill:#f8dcc0;stroke:#a0522d;stroke-width:0.3"
INSERT = "fill:#c9a227;stroke:#6b5410;stroke-width:0.2"
SCREW = "fill:#555;stroke:#222;stroke-width:0.2"
HOLE = "fill:#fff;stroke:none"
GHOST = "fill:none;stroke:#a0522d;stroke-width:0.3;stroke-dasharray:1.5,1"
ARROW = "fill:none;stroke:#c00;stroke-width:0.4;stroke-dasharray:1.5,1;marker-end:url(#arrow)"
ARC = "fill:none;stroke:#c00;stroke-width:0.5;marker-end:url(#arrow)"
AXIS = "stroke:#000;stroke-width:0.25;stroke-dasharray:3,1,0.6,1"

svg = []


def poly(points, style):
    svg.append(f'<polygon points="{" ".join(f"{x:.2f},{y:.2f}" for x, y in points)}" style="{style}"/>')


def rect(p0, p1, style):
    (x0, y0), (x1, y1) = p0, p1
    poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], style)


def line(p0, p1, style):
    svg.append(f'<line x1="{p0[0]:.2f}" y1="{p0[1]:.2f}" x2="{p1[0]:.2f}" y2="{p1[1]:.2f}" style="{style}"/>')


def circle(p, r, style):
    svg.append(f'<circle cx="{p[0]:.2f}" cy="{p[1]:.2f}" r="{r:.2f}" style="{style}"/>')


def text(p, txt, size=3.0, anchor="start", weight="normal"):
    svg.append(f'<text x="{p[0]:.2f}" y="{p[1]:.2f}" font-size="{size}" text-anchor="{anchor}" '
               f'font-weight="{weight}" font-family="sans-serif">{txt}</text>')


# A. Vue de dessus éclatée : façade en bas, mur en haut ; chaque pièce décalée de EXPLODE vers l'arrière
def a(x, z, piece):
    return 20 + x, 150 - z - piece * EXPLODE


text((20, 12), "A. Vue de dessus éclatée (schéma, coupe horizontale)", 4, weight="bold")
boss_top = WALL + CORNER_BOSS_H
inner = BOX_DEPTH - WALL
# Pièce 1 : face avant, plots de coin et leurs inserts
rect(a(0, 0, 0), a(BOX_W, WALL, 0), FACE)
for cx in (CORNER_AT, BOX_W - CORNER_AT):
    rect(a(cx - CORNER_BOSS / 2, WALL, 0), a(cx + CORNER_BOSS / 2, boss_top, 0), FACE)
    rect(a(cx - INSERT_HOLE / 2, boss_top - INSERT_L, 0), a(cx + INSERT_HOLE / 2, boss_top, 0), INSERT)
# Pièce 2 : cadre (parois gauche et droite), pattes de coin, plot arrière gauche, charnon ; vis de la face avant
tab = 2 * CORNER_AT - WALL
for x0, x1, cx in ((0, WALL, CORNER_AT), (BOX_W - WALL, BOX_W, BOX_W - CORNER_AT)):
    rect(a(x0, WALL, 1), a(x1, inner, 1), FRAME)
    rect(a(min(x0, BOX_W - tab), boss_top, 1), a(max(x1, tab), boss_top + TAB_T, 1), FRAME)
    rect(a(cx - M3_CLEAR / 2, boss_top, 1), a(cx + M3_CLEAR / 2, boss_top + TAB_T, 1), HOLE)
    head = boss_top + TAB_T
    rect(a(cx - SCREW_HEAD / 2, head, 1), a(cx + SCREW_HEAD / 2, head + 2, 1), SCREW)
    rect(a(cx - SCREW_D / 2, head - 8, 1), a(cx + SCREW_D / 2, head, 1), SCREW)
    line(a(cx, head - 8, 1), a(cx, boss_top + 1, 0), ARROW)
back_boss = inner - CORNER_BOSS_H
poly([a(WALL, back_boss - CORNER_BOSS, 1), a(CORNER_AT + CORNER_BOSS / 2, back_boss, 1),
      a(CORNER_AT + CORNER_BOSS / 2, inner, 1), a(WALL, inner, 1)], FRAME)
rect(a(CORNER_AT - INSERT_HOLE / 2, inner - INSERT_L, 1), a(CORNER_AT + INSERT_HOLE / 2, inner, 1), INSERT)
circle(a(BOX_W, HINGE_Z, 1), KNUCKLE_D / 2, FRAME)
circle(a(BOX_W, HINGE_Z, 1), INSERT_HOLE / 2, INSERT)
# Pièce 3 : fond, vis fraisée côté gauche, charnon
rect(a(0, inner, 2), a(BOX_W, BOX_DEPTH, 2), BACK)
circle(a(BOX_W, HINGE_Z, 2), KNUCKLE_D / 2, BACK)
circle(a(BOX_W, HINGE_Z, 2), M3_CLEAR / 2, HOLE)
poly([a(CORNER_AT - SCREW_HEAD / 2, BOX_DEPTH, 2), a(CORNER_AT + SCREW_HEAD / 2, BOX_DEPTH, 2),
      a(CORNER_AT + SCREW_D / 2, BOX_DEPTH - 1.7, 2), a(CORNER_AT - SCREW_D / 2, BOX_DEPTH - 1.7, 2)], SCREW)
rect(a(CORNER_AT - SCREW_D / 2, BOX_DEPTH - 8, 2), a(CORNER_AT + SCREW_D / 2, BOX_DEPTH - 1.7, 2), SCREW)
line(a(CORNER_AT, BOX_DEPTH - 8, 2), a(CORNER_AT, inner + 1, 1), ARROW)
# Repères
text(a(BOX_W / 2, -7, 0), "Pièce 1 : face avant (façade en bas)", anchor="middle", weight="bold")
text(a(BOX_W / 2, BOX_DEPTH / 2, 1), "Pièce 2 : cadre (4 parois)", anchor="middle", weight="bold")
text(a(BOX_W / 2, BOX_DEPTH + 4, 2), "Pièce 3 : fond (côté mur)", anchor="middle", weight="bold")
text(a(CORNER_AT + 7, boss_top - 4, 0), "4 plots + inserts M3")
text(a(CORNER_AT + 7, boss_top + 2, 1), "4 vis M3×8 par l'intérieur, à travers les pattes")
text(a(CORNER_AT + 9, inner - 5, 1), f"2 plots + inserts M3 (y = {BACK_BOSS_Y[0]:g} et {BACK_BOSS_Y[1]:g})")
text(a(CORNER_AT + 7, BOX_DEPTH + 9, 2), "2 vis M3×8 fraisées")
text(a(BOX_W, BOX_DEPTH + 7, 2), "charnon (axe vertical)", anchor="middle")

# B. Ouverture du fond, boîtier assemblé, vu de dessus
def b(x, z):
    return 215 + x, 245 - z


def turn(x, z):
    t = math.radians(-HINGE_OPEN)
    dx, dz = x - BOX_W, z - HINGE_Z
    return BOX_W + dx * math.cos(t) - dz * math.sin(t), HINGE_Z + dx * math.sin(t) + dz * math.cos(t)


text((215, 12), "B. Ouverture du fond (vue de dessus)", 4, weight="bold")
rect(b(0, 0), b(BOX_W, WALL), FACE)
rect(b(0, WALL), b(BOX_W, BOX_DEPTH - WALL), FRAME)
rect(b(WALL, WALL), b(BOX_W - WALL, BOX_DEPTH - WALL), "fill:#fff;stroke:none")
rect(b(0, inner), b(BOX_W, BOX_DEPTH), GHOST)
rect(b(UNO_X[0], inner - UNO_H), b(UNO_X[1], inner), GHOST)
plate = [(0, inner), (BOX_W, inner), (BOX_W, BOX_DEPTH), (0, BOX_DEPTH)]
uno = [(UNO_X[0], inner - UNO_H), (UNO_X[1], inner - UNO_H), (UNO_X[1], inner), (UNO_X[0], inner)]
poly([b(*turn(*p)) for p in plate], BACK)
poly([b(*turn(*p)) for p in uno], BACK)
circle(b(BOX_W, HINGE_Z), KNUCKLE_D / 2, BACK)
circle(b(BOX_W, HINGE_Z), 0.8, "fill:#000")
arc = [b(BOX_W + 45 * math.cos(math.radians(180 - i)), HINGE_Z + 45 * math.sin(math.radians(180 - i)))
       for i in range(0, int(HINGE_OPEN) + 1, 5)]
svg.append(f'<polyline points="{" ".join(f"{x:.2f},{y:.2f}" for x, y in arc)}" style="{ARC}"/>')
text(b(BOX_W - 85, HINGE_Z + 32), f"ouverture ≈ {HINGE_OPEN:g}°", 3.5)
text(b(BOX_W + 6, HINGE_Z - 4), f"axe vertical x = {BOX_W:g}")
text(b(*turn(UNO_X[0], inner - UNO_H - 4)), "UNO + shield (schéma)", anchor="middle")
text(b(BOX_W / 2, BOX_DEPTH / 2), "fond fermé : pointillés", anchor="middle")
text(b(BOX_W / 2, -7), "façade", anchor="middle")

# C. Détail d'un pivot de la charnière, vu de droite (z vers la droite, y vers le bas), en haut du boîtier
def c(z, y):
    return 20 + (z - 35) * DETAIL, 200 + y * DETAIL


text((20, 188), f"C. Pivot du haut, vu de droite (×{DETAIL:g}) ; idem en bas, vis par le dessous", 4, weight="bold")
fond_y = KNUCKLE_L + KNUCKLE_GAP
knuckle_z = HINGE_Z - KNUCKLE_D / 2
poly([c(35, 0), c(inner, 0), c(inner, fond_y - KNUCKLE_GAP), c(knuckle_z, fond_y - KNUCKLE_GAP),
      c(knuckle_z, fond_y + KNUCKLE_L + KNUCKLE_GAP), c(inner, fond_y + KNUCKLE_L + KNUCKLE_GAP), c(inner, 30), c(35, 30)], FRAME)
rect(c(knuckle_z, 0), c(BOX_DEPTH, KNUCKLE_L), FRAME)
rect(c(inner, fond_y), c(BOX_DEPTH, 30), BACK)
rect(c(knuckle_z, fond_y), c(BOX_DEPTH, fond_y + KNUCKLE_L), BACK)
rect(c(HINGE_Z - INSERT_HOLE / 2, 0), c(HINGE_Z + INSERT_HOLE / 2, INSERT_L), INSERT)
rect(c(HINGE_Z - SCREW_HEAD / 2, -2), c(HINGE_Z + SCREW_HEAD / 2, 0), SCREW)
rect(c(HINGE_Z - SCREW_D / 2, 0), c(HINGE_Z + SCREW_D / 2, 20), SCREW)
line(c(HINGE_Z, -6), c(HINGE_Z, 32), AXIS)
text(c(knuckle_z - 1, 4), "charnon du cadre + insert M3", anchor="end")
text(c(knuckle_z - 1, fond_y + 6), "charnon du fond, trou lisse Ø 3,4", anchor="end")
text(c(HINGE_Z + 4, -3), "vis M3×20 = axe")
text(c(36, 28), "paroi droite du cadre (encoche)")
text(c(BOX_DEPTH + 1, 28), "fond")
text(c(35, 33.5), "← façade", 3)
text(c(BOX_DEPTH, 33.5), "mur →", 3, anchor="end")

# Légende
for i, (style, name) in enumerate(((FACE, "face avant"), (FRAME, "cadre"), (BACK, "fond"), (INSERT, "insert M3"),
                                    (SCREW, "vis"))):
    rect((200 + i * 30, 262), (204 + i * 30, 266), style)
    text((206 + i * 30, 265.5), name)
line((350, 264), (360, 264), ARROW)
text((362, 265.5), "pose des vis")

out = Path(__file__).parent / "export" / "assemblage.svg"
out.parent.mkdir(exist_ok=True)
out.write_text(
    '<svg xmlns="http://www.w3.org/2000/svg" width="1290" height="825" viewBox="0 0 430 275">'
    '<defs><marker id="arrow" viewBox="0 0 6 6" refX="5" refY="3" markerWidth="4" markerHeight="4" orient="auto">'
    '<path d="M0,0 L6,3 L0,6 z" fill="#c00"/></marker></defs>'
    '<rect width="430" height="275" fill="#fff"/>' + "".join(svg) + "</svg>", encoding="utf-8")
