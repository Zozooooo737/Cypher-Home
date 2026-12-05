# Paramètres communs du boîtier, en mm. Repère de la face avant vue de l'extérieur : x vers la droite, y vers le bas,
# z = profondeur depuis la façade. [H] = hypothèse à mesurer.

# Boîtier : largeur, hauteur, profondeur hors tout (provisoire : shield non soudé), épaisseur des parois
BOX_W, BOX_H, BOX_DEPTH = 150.0, 140.0, 65.0
WALL = 2.0

# [H] Insert M3 à chaud : diamètre du logement, longueur (valeurs courantes, à mesurer) ; passage d'une vis M3
INSERT_HOLE, INSERT_L = 4.0, 5.0
M3_CLEAR = 3.4

# Face avant et cadre : plots à insert près des coins de la face avant (centre à CORNER_AT des bords : plot à 4 mm
# du bord), patte du cadre posée dessus (vis par l'intérieur)
CORNER_AT = 8.0
CORNERS = tuple((cx, cy) for cx in (CORNER_AT, BOX_W - CORNER_AT) for cy in (CORNER_AT, BOX_H - CORNER_AT))
CORNER_BOSS = INSERT_HOLE + 2 * WALL
CORNER_BOSS_H = INSERT_L + 1.0
TAB_T = 3.0

# Fond et cadre, côté gauche : y des 2 plots à insert du cadre (x = CORNER_AT)
BACK_BOSS_Y = (25.0, 115.0)

# UNO R4 WiFi sur le fond, vue de face (USB-C en bas, connecteurs numériques à gauche) : hauteur des entretoises
# (soudures du dessous hors du fond) ; [H] x du bord long côté alimentation/analogique et y du bord côté USB-C
# (dossier du shield, lus sur photo, ± 2 mm) ; [H] distance de ce bord long au centre de l'USB-C (à mesurer) ;
# [H] trous de fixation du plan mécanique de l'UNO (x depuis le bord USB, y depuis le bord alimentation/analogique)
UNO_STANDOFF = 5.0
UNO_RIGHT_X, UNO_USB_EDGE_Y = 121.4, 135.5
UNO_USB_Y = 38.1
UNO_HOLES = ((13.97, 2.54), (15.24, 50.8), (66.04, 7.62), (66.04, 35.56))

# Charnière : axe vertical en x = BOX_W, à KNUCKLE_D / 2 de l'arrière ; charnons (diamètre, longueur, jeu), ouverture
KNUCKLE_D, KNUCKLE_L, KNUCKLE_GAP = 8.0, 10.0, 0.3
HINGE_Z = BOX_DEPTH - KNUCKLE_D / 2
HINGE_OPEN = 100.0

# Cotes des modules validées par la plaque de test (2026-12-04), partagées par toutes les pièces.
# Hauteur de plot H = face intérieure -> face avant de la PCB. TROU_HAUT = bord haut de la PCB -> centre des trous du haut.
# Hauteur des outils de découpe traversants (dépasse toute la pièce)
THROUGH = 20.0

# Plots pour vis autotaraudeuses : Ø du plot, Ø de l'avant-trou ; fond laissé sous l'avant-trou (façade intacte)
M2_BOSS, M2_PILOT = 5.0, 1.8
M3_BOSS, M3_PILOT = 6.0, 2.5
PILOT_FLOOR = 0.6

# Plots de l'écran (place du verre : 2,0 sur la plaque de test, + 0,5 après essai), épaisseur de la carte perfo
GLASS = 2.5
PERFBOARD = 2.0

# Buzzer : largeur de la PCB, TROU_HAUT, trou (x, y, Ø) depuis le coin haut-gauche de la PCB, entraxe, H
BUZZER_W, BUZZER_HOLE_TOP = 15.0, 2.0
BUZZER_HOLE = (7.5, 8.5, 12.4)
BUZZER_PITCH, BUZZER_H = 10.05, 2.0

# Caméra : largeur de la PCB, TROU_HAUT, objectif (x, y, Ø) depuis le coin haut-gauche de la PCB, entraxe, H
CAM_W, CAM_HOLE_TOP = 25.0, 2.0
CAM_LENS = (12.5, 8.0, 14.4)
CAM_PITCH, CAM_H = 20.0, 7.0

# LED 5 mm
LED_D = 5.2

# DS12A : perçage
DS12A_HOLE = 20.5

# Écran, broches à droite : PCB ; verre de x = 4 à 51 sur toute la hauteur (côté opposé aux broches) ; fenêtre (x0, y0, x1, y1) limitée à la
# zone affichée ; 4 plots de hauteur GLASS centrés sur la PCB (cotes depuis le coin haut-gauche de la PCB)
SCREEN_PCB = (56.0, 36.0)
SCREEN_GLASS_X = (4.0, 51.0)
SCREEN_WINDOW = (6.5, 2.0, 44.5, 34.0)
SCREEN_PITCH = (51.0, 30.0)

# Cellule solaire : logement carré à coins arrondis, rebord (épaisseur, hauteur) côté intérieur
SOLAR_SIZE, SOLAR_CORNER_R = 50.4, 4.5
SOLAR_RIM_T, SOLAR_RIM_H = 1.5, 2.0

# Boutons : pas, côté du trou carré (la position des plots de tourniquet dépend de la disposition)
BUTTON_PITCH, BUTTON_SIZE = 17.78, 12.9
TURN_GAP = -0.2  # hauteur du plot de tourniquet = PERFBOARD + TURN_GAP (négatif : la barrette serre la carte)

# MQ-2 : PCB ; trou à 12 du bord haut, centré en largeur ; 4 plots centrés sur la PCB, H
MQ2_PCB = (20.0, 32.0)
MQ2_HOLE_Y, MQ2_HOLE_D = 12.0, 20.4
MQ2_PITCH, MQ2_H = (15.0, 27.5), 2.0

# BME680 : PCB, TROU_HAUT, entraxe, H ; jupe fermée sous les 4 bords ; fentes centrées
BME_PCB = (20.0, 18.0)
BME_HOLE_TOP = 2.5
BME_PITCH, BME_H = 12.5, 2.0
BME_SKIRT = 1.2
BME_SLOT = (2.0, 10.0)
BME_SLOT_PITCH, BME_SLOTS = 4.0, 4


# 2 trous en haut de la PCB, centrés sur la largeur
def top_pair(x, y, w, pitch, hole_top):
    return [(x + (w - pitch) / 2, y + hole_top), (x + (w + pitch) / 2, y + hole_top)]


# 4 trous centrés en (cx, cy) : haut-gauche, bas-gauche, haut-droit, bas-droit
def grid(cx, cy, pitch):
    return [(cx + sx * pitch[0] / 2, cy + sy * pitch[1] / 2) for sx in (-1, 1) for sy in (-1, 1)]
