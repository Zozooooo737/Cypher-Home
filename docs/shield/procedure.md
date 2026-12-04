# Procédure : soudure, contrôles, premier essai

Rien n'a encore été soudé ni testé : chaque contrôle ci-dessous est à faire sur la carte.
Repère et noms : `fils.md`, plans `plan_dessus.svg` (vue de dessus) et `plan_dessous.svg` (vue de dessous, en miroir : colonne 23 à gauche).

## 0. Préparation

1. Shield retiré de l'UNO, aucun module branché, rien sur l'USB-C ni la batterie.
2. Repérer la grille sur la carte : colonnes 1 à 23, lignes A à N (au feutre fin, une marque toutes les 5 colonnes aide).
3. Contrôles avant de souder, au multimètre en mode continuité :
   - un trou de la grille : pastille du dessus ↔ pastille du dessous = bip (trous métallisés) ;
   - prise 5V (connecteur d'alimentation) ↔ rail A, rail H, barrette 5V de droite = bip ;
   - prise GND (connecteur d'alimentation) ↔ rail G, rail N, barrette GND de droite = bip ;
   - prise 5V ↔ prise GND : pas de bip franc. Une lecture de quelques kΩ ou une LED2 qui s'allume faiblement vient sans doute du témoin LED2 du shield [H] ; un bip franc ou moins de 10 Ω = court-circuit à trouver avant d'aller plus loin.
4. Couper et dénuder les fils de `fils.md` (garder un peu de marge).

## 1. Ordre de soudure

Du plus bas au plus haut, une étape à la fois, contrôle rapide à la fin de chacune.

1. **Support DIP-16** (U1), colonnes 10 à 17, pattes dans les lignes F et I, à cheval sur les rails G et H, **encoche vers la colonne 18** (vers les barrettes 5V/GND de droite). La colonne 18 reste libre. Souder deux coins, vérifier qu'il est à plat, souder le reste. Le 74HC595 n'est pas encore en place.
2. **Ponts P1 à P6** (dessous) : F10–G10 et G10–G11 (un L), I11–H11, I17–H17, F19–G19, F20–G20.
3. **J1** (1 × 4, B14 à B17), puis **R1 à R4** debout : R4 en D14/C14, R3 en D15/C15, R2 en D16/C16, R1 en D17/C17, corps au-dessus de la ligne C. Sous la carte, replier chaque patte de C vers la broche de J1 en B et souder ensemble (R1' à R4').
4. **J2** (1 × 4, B9 à B12), **J4** (2 × 2, D19, D20, E19, E20), **J3** (2 × 2, I19, I20, J19, J20).
5. **T1** (dessus, noir) : K14 → N14.
6. **B1, B2, B3** (dessous) : patte GND → B9, patte D13 → B11, patte D11 → B12.
7. **B4** (dessous, orange) : patte 3V → B10, par la colonne 8.
8. **B5, B6, B7** (dessous) : patte A1 → K15, patte A2 → K13, patte A3 → K12.
9. **B8, B9** (dessous) : patte A4 → K19, patte A5 → K20.
10. Nettoyer le flux, inspecter chaque soudure à la loupe, surtout entre les pattes des connecteurs.

## 2. Contrôles au multimètre (avant la première mise sous tension)

Shield seul, 74HC595 hors de son support. « Broche n du support » = trou du support où ira la broche n du 74HC595 (broche 1 = F17, broche 8 = F10, broche 9 = I10, broche 16 = I17).

### 2.1 Pas de court-circuit entre alimentations

| Entre | Attendu |
|---|---|
| prise 5V ↔ prise GND | pas de bip (voir la remarque sur LED2) |
| prise 3V ↔ prise GND | pas de bip |
| prise 3V ↔ prise 5V | pas de bip |
| prise VIN ↔ prise 5V, prise VIN ↔ prise GND | pas de bip |
| J2.2 ↔ J2.1 | pas de bip |
| J3.1 (SDA) ↔ 5V, ↔ GND ; J3.2 (SCL) ↔ 5V, ↔ GND | pas de bip |

### 2.2 Continuité de chaque liaison

| Liaison | Pointe 1 | Pointe 2 | Attendu |
|---|---|---|---|
| P1, P2 | broche 8 du support | prise GND | bip |
| P3 | broche 10 du support | prise 5V | bip |
| P4 | broche 16 du support | prise 5V | bip |
| T1 | broche 13 du support | prise GND | bip |
| P5, P6 | J4.1, J4.2, J4.3, J4.4 | prise GND | bip (les 4) |
| R1 | J1.4 | broche 1 du support | 270 Ω (± 5 %) |
| R2 | J1.3 | broche 2 du support | 270 Ω |
| R3 | J1.2 | broche 3 du support | 270 Ω |
| R4 | J1.1 | broche 4 du support | 270 Ω |
| B1 | prise GND (connecteur numérique) | J2.1 | bip |
| B2 | prise D13 | J2.3 | bip |
| B3 | prise D11 | J2.4 | bip |
| B4 | prise 3V | J2.2 | bip |
| B5 | prise A1 | broche 14 du support | bip |
| B6 | prise A2 | broche 12 du support | bip |
| B7 | prise A3 | broche 11 du support | bip |
| B8 | prise A4 | J3.1 et J3.3 | bip (les 2) |
| B9 | prise A5 | J3.2 et J3.4 | bip (les 2) |

Pour mesurer dans une prise femelle, glisser un bout de fil rigide ou la broche mâle d'un Dupont dans la prise.

### 2.3 Aucun pont entre voisins

Pas de bip entre :
- les prises voisines des pattes soudées : GND ↔ AREF, GND ↔ D13, D13 ↔ D12, D12 ↔ D11, D11 ↔ D10, RST ↔ 3V, 3V ↔ 5V, A0 ↔ A1, A1 ↔ A2, A2 ↔ A3, A3 ↔ A4, A4 ↔ A5 ;
- les broches voisines de J1 (J1.1 ↔ J1.2 ↔ J1.3 ↔ J1.4) et de J2 (J2.1 ↔ J2.2 ↔ J2.3 ↔ J2.4) ;
- J3.1 ↔ J3.2 (SDA ↔ SCL) ;
- deux broches voisines du support, sur chaque rangée (1 ↔ 2 … 7 ↔ 8, 9 ↔ 10 … 15 ↔ 16). Normal en revanche : broches 10 et 16 reliées entre elles (5V), broches 8 et 13 reliées entre elles (GND) ;
- une barrette verticale et sa voisine, sur les 20 barrettes (colonnes 11 à 20, en haut puis en bas), sauf colonnes 19 et 20 du haut (GND toutes les deux).

## 3. Première mise sous tension, sans modules

1. Mettre le 74HC595 dans son support, **encoche vers la colonne 18**.
2. Empiler le shield sur l'UNO, broches bien alignées, sans forcer.
3. **USB-C seul, batterie débranchée** (jamais les deux ensemble).
4. Mesurer (voltmètre) : prise 5V ↔ GND ≈ 4,7 à 5 V (environ 4,7 V par l'USB-C, d'après compatibilite.md) ; J2.2 ↔ J2.1 ≈ 3,3 V ; prise VIN ↔ GND : rien de branché, valeur sans importance.
5. Toucher le 74HC595 et les résistances : ils doivent rester froids. Débrancher l'USB-C.

## 4. Branchement des modules et self_test_run()

1. Hors tension, brancher les modules avec `liaisons_modules.md`, module par module, en vérifiant chaque Dupont contre le tableau. Ne rien brancher sur RST, AREF ni dans les prises marquées « libre ».
2. Brancher l'USB-C (batterie toujours débranchée) et ouvrir `serial_monitor.py`.
3. Lire le récapitulatif de `self_test_run()` : CAMERA, BME680, MQ2, WIFI, MQTT, PHOTO HTTP, DISPLAY, LEDS, BUZZER, BUTTONS. Pendant BUTTONS, appuyer sur les 5 boutons dans les 7 s. Regarder les 4 LED et écouter le buzzer.
4. Un KO : couper l'alimentation, refaire les contrôles 2.2 et 2.3 pour ce module, vérifier son câble Dupont broche par broche.
5. Noter les résultats dans une fiche `docs/tests/shield.md` (modèle `_modele.md`).

## 5. Mode batterie (après le point 4)

1. USB-C débranché.
2. Avant de brancher chaque câble JST : vérifier sa polarité au multimètre (+ sur +).
3. Chaîne : batterie → MAX17048 (JST) → SunFlower (JST) → DS12A → Step-Up → VIN et GND du shield (`schema_alimentation.svg`). Câble Qwiic du MAX17048 vers l'UNO.
4. DS12A sur ON, refaire `self_test_run()`. Après 10 minutes, toucher les prises JST : tièdes au plus.
