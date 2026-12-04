# Matériel

## Sur le shield

| Élément | Quantité | Usage |
|---|---|---|
| Barrette femelle 2,54 mm, 1 rangée, 4 broches | 2 | J1 (LED), J2 (écran) |
| Barrette femelle 2,54 mm, 2 rangées, 2 × 2 broches | 2 | J3 (I2C), J4 (GND) ; à défaut 4 barrettes de 1 × 2 côte à côte |
| Support DIP-16 (recommandé) | 1 | U1 : le 74HC595 ne chauffe pas au soudage et reste remplaçable |
| 74HC595 | 1 | déjà acheté |
| Résistance 270 Ω | 4 | déjà achetées (R1 à R4) |
| Fil rigide monobrin isolé, 0,5 à 0,6 mm (AWG 22 à 24) | voir ci-dessous | T1, B1 à B9 |
| Fil nu | 6 × 5 mm | ponts P1 à P6 (chutes de pattes des résistances) |

À tailler dans une barrette femelle sécable de 40 : 4 + 4 + 2 + 2 + 2 + 2 = 16 broches, et on perd une broche à chaque coupe.

Fil rigide, longueur par couleur (au plus juste, prévoir le double) :

| Couleur | Fils | Longueur |
|---|---|---|
| noir | T1, B1 | 32 mm |
| orange | B4 | 65 mm |
| vert | B2 | 15 mm |
| violet | B3 | 16 mm |
| blanc | B5 | 30 mm |
| gris | B6 | 38 mm |
| marron | B7 | 43 mm |
| bleu | B8 | 30 mm |
| jaune | B9 | 30 mm |
| Total | | environ 30 cm |

## Câbles vers les modules

| Câble | Quantité | Pour |
|---|---|---|
| Dupont M-F 30 cm | 21 | caméra 8, BME680 5, MQ-2 3, buzzer 3, LED orange 2 |
| Dupont M-F 20 cm | 20 | écran 8, boutons 6, LED rouge, bleue, jaune et cathode commune 4, Step-Up 2 |
| Gaine thermorétractable Ø 2 à 3 mm | 8 morceaux de 15 mm | soudures sur les pattes des LED (6) et sur le Step-Up (2) |
| Barrette mâle coudée 2,54 mm, 1 × 6 | 1 | carte perforée des boutons |
| Câble STEMMA QT / Qwiic (JST-SH 4 broches), 10 cm | 1 | MAX17048 → Qwiic de l'UNO ; non fourni avec la carte (Adafruit) |
| Câble JST PH 2 broches | 1 | MAX17048 → SunFlower, s'il n'est pas dans le sachet du MAX17048 |

Prévoir 2 ou 3 Dupont de chaque longueur en plus, pour les essais.

## Outils

Fer à souder (320 à 350 °C), soudure 0,6 à 0,8 mm avec flux, pince coupante, pince à dénuder, multimètre (continuité et volts), loupe, ruban de masquage ou étiquettes pour marquer J1 à J4 et les barrettes 5V et GND.
