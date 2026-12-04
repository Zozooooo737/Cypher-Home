# Shield de prototypage (P9) : dossier de câblage

Le Proto Shield v5 (HW-086) soudé, empilé sur l'UNO R4 WiFi, remplace la breadboard avant le montage dans le boîtier. Affectation des broches inchangée (table D3, `firmware/include/pins.h`). Rien n'est encore soudé ni testé.

| Fichier | Contenu |
|---|---|
| `plan_dessus.svg` | 1. Plan de placement, vue de dessus, sur la grille réelle (colonnes 1 à 23, lignes A à N), avec l'usage de chaque prise et la position dans le boîtier |
| `plan_dessous.svg` | Vue de dessous (côté soudures, en miroir) : fils B1 à B9, ponts P1 à P6, pattes repliées |
| `fils.md` | 2. Chaque fil : extrémités, couleur, longueur, ordre de pose |
| `liaisons_modules.md` | 3. Liaisons modules ↔ shield : broches, prises, Dupont, longueurs |
| `procedure.md` | 4. Ordre de soudure, contrôles au multimètre, premier essai, `self_test_run()` |
| `materiel.md` | 5. Barrettes, fils, Dupont |
| `schema_alimentation.svg` | Chaîne batterie → MAX17048 → SunFlower → DS12A → Step-Up → VIN, et Qwiic |

## Principe

- Modules en Dupont, mâle côté shield, femelle côté module :
  - directement dans les prises du shield pour un signal qui ne sert qu'à un module : D0 à D13, A0, VIN ;
  - dans les barrettes femelles 5V et GND de droite (déjà soudées) pour l'alimentation de la caméra, du BME680, du MQ-2, du buzzer et des boutons ;
  - dans 4 connecteurs soudés sur la grille quand le signal est partagé ou passe par un composant : J1 (LED), J2 (écran : GND, 3,3 V, SCK, MOSI), J3 (I2C, 2 × 2 : un SDA et un SCL pour la caméra, un SDA et un SCL pour le BME680), J4 (GND, 2 × 2).
- 74HC595 (U1) sur support, à cheval sur les rails du centre (colonnes 10 à 17) : ses broches GND, VCC et SRCLR tombent à côté du rail voulu (ponts P1 à P4), OE va au rail GND du bas (T1).
- Les deux rangées de chaque connecteur du shield sont occupées (broches mâles au bord, prises femelles à l'intérieur) : les 9 liaisons qui partent d'une broche de la carte sont soudées sous le shield, le long de la patte de la prise femelle (B1 à B9).
- Bus : SPI partagé par D11 (MOSI) et D13 (SCK) : la caméra dans les prises D10 à D13, l'écran par J2 ; I2C par A4/A5 (le shield ne reprend pas SDA/SCL) vers J3.

## Orientation dans le boîtier

Vue de face, USB-C en bas, face composants du shield vers l'avant.

| Bord du shield (sur les plans) | Côté du boîtier | Câbles qui arrivent |
|---|---|---|
| connecteur numérique (D0 à D13) | gauche, D0 en haut | écran, LED, boutons, caméra (SPI), buzzer (signal) |
| barrettes 5V/GND de droite | haut | caméra, MQ-2, buzzer, BME680 (alimentation) |
| connecteurs d'alimentation et analogique | droite | Step-Up (VIN), MQ-2 (A0) |
| zone SOIC/RESET | bas | USB-C |

## Faits vérifiés

- `pins.h`, la table D3 et le schéma KiCad (impression du 2026-11-30) donnent les mêmes broches ; le dossier n'en change aucune.
- Photo de la carte (2026-12-04) : grille de 23 colonnes et 14 lignes ; 10 barrettes de 3 trous au-dessus et 10 en dessous des rails du centre (confirmé par l'étudiant) ; rails de 12 trous ; barrettes femelles de 5 broches soudées sur les barres 5V et GND de droite ; broches mâles et prises femelles soudées dans les deux rangées de chaque connecteur ; 3 trous isolés et une barrette de 5 trous décalée au bord droit (laissés en réserve).
- Continuité vérifiée par l'étudiant : rails et barres 5V/GND ; A4 = SDA, A5 = SCL.
- MAX17048 Adafruit 5580 : 25,7 × 20,3 × 7,2 mm ; deux prises JST PH équivalentes (batterie sur l'une, charge sur l'autre) ; alimenté par la batterie ; adresse I2C 0x36 ; STEMMA QT compatible Qwiic (documentation Adafruit).
- Qwiic de l'UNO R4 WiFi : 3,3 V, bus `Wire1`, distinct de `Wire` (A4/A5) (documentation Arduino et SparkFun).
- Connecteur JST PH : 2 A (fiche JST).

## Hypothèses [H]

- Position des connecteurs du shield par rapport à la grille : lue sur la photo, à environ 1 mm près.
- Trous métallisés (pastilles du dessus et du dessous reliées) : contrôlé à l'étape 0 de `procedure.md`.
- Hauteurs : empilage UNO + shield 11 mm, entretoises de l'UNO 5 mm, prise femelle 8,5 mm, boîtier Dupont 14 mm.
- Position des broches du buzzer, du MQ-2, du Step-Up et de la barrette de la carte des boutons dans le boîtier (`liaisons_modules.md`) ; ordre des broches de l'écran de haut en bas.
- Tensions directes des LED : 2,0 V (rouge, jaune, orange), 3,0 V (bleue).
- LED2 du shield : témoin d'alimentation entre 5V et GND.

## Points à valider

1. Fils B1 à B9 sous le shield, au lieu de fils couchés dessus : imposé par les deux rangées occupées.
2. Ponts en fil nu P1 à P6 et pattes de résistance repliées R1' à R4', sous la carte, voulus.
3. 3,3 V : la broche J2.2 tient lieu de « barrette 3,3 V dédiée », reliée à la prise 3V par B4 (l'écran est le seul module en 3,3 V).
4. Alimentation des modules par les barrettes 5V/GND de droite plutôt que par un connecteur par module.
5. LED : cathodes rouge, bleue et jaune reliées derrière la face avant (un fil), orange à part ; fils soudés aux pattes (un Dupont femelle tient mal sur une patte ronde de LED).
6. Carte des boutons : B2 des 5 boutons reliées, barrette mâle coudée de 6 broches (centre, droite, gauche, haut, bas, GND).
7. Support DIP-16 pour le 74HC595.
8. Charnière du fond sur son bord droit (voir « Contraintes pour le boîtier »).
9. Étiquettes sur J1 à J4 et sur les barrettes 5V et GND : un Dupont 5V dans J4 (GND) ferait un court-circuit.

## Niveaux logiques et courants

| Point | Valeur | Verdict |
|---|---|---|
| Boutons, 74HC595, caméra, BME680, MQ-2, buzzer | signaux 5 V, câblage de D3 inchangé | conforme (compatibilite.md) |
| Écran 3,3 V à signaux 5 V | 4,57 V mesurés sur CS, au-dessus de VDDI + 0,3 V | remarque de D3 inchangée : le shield ne change rien ; repli C3 (diviseurs) possible plus tard dans la zone libre des colonnes 1 à 7 |
| 4 LED par le 74HC595 | (5 − 2,0) / 270 ≈ 11 mA × 3 + (5 − 3,0) / 270 ≈ 7 mA ≈ 41 mA [CALC, H] | sous 35 mA par sortie et 70 mA par VCC/GND ; borne haute 74 mA (C9) toujours à mesurer |
| 5 V | caméra 300 mA + MQ-2 150 mA + LED 41 mA + reste non mesuré | mode batterie : 0,75 A mesurés sous 7,3 V sur VIN ; régulateur ISL854102 de l'UNO annoncé à 1,2 A (source secondaire) |
| 3,3 V | écran seul, régulateur SGM2205 partagé avec l'ESP32-S3 | inchangé (C10) |
| I2C | `Wire` (A4/A5) : caméra 0x3C, BME680 0x76 ; `Wire1` (Qwiic) : MAX17048 0x36 | deux bus séparés, aucun conflit d'adresse |
| VIN par Dupont | environ 0,75 A [MES] | acceptable pour un contact 2,54 mm [H] ; câble court, bien enfoncé |
| Côté batterie | 5,5 W ÷ 0,85 à 0,9 ÷ 3,7 V ≈ 1,7 A [CALC, H] | proche des 2 A des JST PH du MAX17048 et du SunFlower : vérifier qu'ils restent tièdes |

## Contraintes pour le boîtier (à reprendre en P9.2)

1. **Charnière du fond sur son bord droit** (axe vertical, x = 150), ouverture d'environ 100°. Le DS12A et le Step-Up restent près de l'axe ; le shield en est à 30 à 75 mm, ce qui fixe la marge de longueur déjà comptée dans `liaisons_modules.md`. Avec une charnière en bas, le Step-Up et le SunFlower (en haut du fond) s'éloigneraient de 10 à 13 cm du DS12A et de la cellule à l'ouverture.
2. **Entretoises de l'UNO** : 4 petites colonnes imprimées sur le fond, sous les trous de fixation de la carte (vis M3), d'au moins 5 mm, pour que les soudures du dessous de l'UNO ne touchent pas le fond.
3. **Profondeur** : avec 5 mm d'entretoises, le bout des Dupont verticaux arrive vers z ≈ 21 mm, et l'arrière de la carte des boutons vers z ≈ 9 mm avec une barrette coudée [CALC, H]. Il reste 5 à 10 mm une fois les fils courbés. Une barrette droite (environ 20 mm avec le Dupont) ou un composant haut au dos de la carte des boutons ne passerait pas : une bonne partie du shield est juste derrière elle.
4. **Carte des boutons** : barrette coudée dans son coin haut gauche (vers x 86 à 90, y 74 à 88), en face des prises D1 à D5 (x ≈ 74, y 74 à 84).
5. **USB-C** : ouverture dans la paroi du bas, en face du connecteur de l'UNO (position à mesurer en P9.1). Débrancher l'USB-C avant d'ouvrir le fond : la prise bloquerait la rotation. Jamais USB-C et batterie ensemble.
6. **DS12A** : il dépasse jusqu'à x ≈ 123 ; l'UNO s'arrête à x = 121,4. Pas de chevauchement en profondeur (DS12A vers z 22 à 42 [H], shield au-delà de z 44), et environ 7 mm entre le DS12A et les Dupont VIN, GND et A0 (x ≈ 116) : garder cet écart.
7. **BME680** : son câble de 30 cm longe le bas du boîtier ; prévoir un clip ou une rainure sous l'écran.
8. Le bouton RESET du shield n'est accessible que fond ouvert.
