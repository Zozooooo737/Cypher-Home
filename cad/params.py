# Paramètres communs du boîtier, en mm. Repère de la face avant vue de l'extérieur : x vers la droite, y vers le bas,
# z = profondeur depuis la façade. [H] = hypothèse à mesurer.

# Boîtier : largeur, hauteur, profondeur hors tout (provisoire : shield non soudé), épaisseur des parois
BOX_W, BOX_H, BOX_DEPTH = 150.0, 140.0, 65.0
WALL = 2.0

# [H] Insert M3 à chaud : diamètre du logement, longueur (valeurs courantes, à mesurer) ; passage d'une vis M3
INSERT_HOLE, INSERT_L = 4.0, 5.0
M3_CLEAR = 3.4

# Face avant et cadre : plots à insert dans les coins de la face avant (centre à CORNER_AT des deux bords),
# patte triangulaire du cadre posée dessus (vis par l'intérieur)
CORNER_AT = 7.0
CORNER_BOSS = INSERT_HOLE + 2 * WALL
CORNER_BOSS_H = INSERT_L + 1.0
TAB_T = 3.0

# Fond et cadre, côté gauche : y des 2 plots à insert du cadre (x = CORNER_AT)
BACK_BOSS_Y = (25.0, 115.0)

# Charnière : axe vertical en x = BOX_W, à KNUCKLE_D / 2 de l'arrière ; charnons (diamètre, longueur, jeu), ouverture
KNUCKLE_D, KNUCKLE_L, KNUCKLE_GAP = 8.0, 10.0, 0.3
HINGE_Z = BOX_DEPTH - KNUCKLE_D / 2
HINGE_OPEN = 100.0
