# Liaisons modules ↔ shield

Dupont « M-F » : mâle dans la prise du shield, femelle sur la broche du module. « M soudé » : Dupont M-F dont on coupe le bout femelle pour souder le fil (pattes de LED, Step-Up), avec gaine thermorétractable.
Noms des prises : D0 à D13, A0, VIN, GND (alim.) = prises du shield ; 5V-B à 5V-F et GND-I à GND-M = barrettes femelles de droite (lettre = ligne de la grille) ; J1 à J4 = connecteurs soudés (`plan_dessus.svg`).

Longueur = trajet × 1,2 (contournements) + marge d'ouverture du fond, arrondie à 20 ou 30 cm. Trajet : distance « en escalier » entre la broche du module et la prise, en x, y et profondeur, à partir de la disposition du prompt. Marge : distance entre la prise et la charnière proposée (bord droit du fond), 40 mm au moins. Une même longueur par module, pour faire des nappes.

## Tableau

| Module | Broche (nom officiel) | Prise du shield | Broche Arduino | Dupont | Trajet + marge (mm) | Longueur |
|---|---|---|---|---|---|---|
| Caméra OV5642 | CS | D10 | D10 | M-F | 131 + 74 | 30 cm |
| Caméra OV5642 | MOSI | D11 | D11 | M-F | 134 + 74 | 30 cm |
| Caméra OV5642 | MISO | D12 | D12 | M-F | 137 + 74 | 30 cm |
| Caméra OV5642 | SCK | D13 | D13 | M-F | 140 + 74 | 30 cm |
| Caméra OV5642 | GND | GND-I | GND | M-F | 130 + 50 | 30 cm |
| Caméra OV5642 | VCC | 5V-C | 5V | M-F | 112 + 65 | 30 cm |
| Caméra OV5642 | SDA | J3.1 (I19) | SDA (= A4) | M-F | 146 + 50 | 30 cm |
| Caméra OV5642 | SCL | J3.2 (I20) | SCL (= A5) | M-F | 143 + 50 | 30 cm |
| Écran ST7735S | GND | J2.1 (B9) | GND | M-F | 66 + 67 | 20 cm |
| Écran ST7735S | VCC | J2.2 (B10) | 3.3V | M-F | 63 + 67 | 20 cm |
| Écran ST7735S | SCL | J2.3 (B11) | D13 | M-F | 60 + 67 | 20 cm |
| Écran ST7735S | SDA | J2.4 (B12) | D11 | M-F | 57 + 67 | 20 cm |
| Écran ST7735S | RES | D8 | D8 | M-F | 48 + 74 | 20 cm |
| Écran ST7735S | DC | D9 | D9 | M-F | 45 + 74 | 20 cm |
| Écran ST7735S | CS | D7 | D7 | M-F | 53 + 74 | 20 cm |
| Écran ST7735S | BLK | D6 | D6 | M-F | 56 + 74 | 20 cm |
| BME680 | VIN | 5V-E | 5V | M-F | 168 + 60 | 30 cm |
| BME680 | 3Vo | non connectée | — | — | — | — |
| BME680 | GND | J4.1 (D19) | GND | M-F | 148 + 62 | 30 cm |
| BME680 | SCK | J3.4 (J20) | SCL (= A5) | M-F | 170 + 47 | 30 cm |
| BME680 | SDO | J4.3 (E19) | GND (adresse 0x76) | M-F | 151 + 60 | 30 cm |
| BME680 | SDI | J3.3 (J19) | SDA (= A4) | M-F | 167 + 47 | 30 cm |
| BME680 | CS | non connectée | — | — | — | — |
| MQ-2 | VCC | 5V-D | 5V | M-F | 118 + 62 | 30 cm |
| MQ-2 | GND | GND-K | GND | M-F | 139 + 44 | 30 cm |
| MQ-2 | D0 | non connectée | — | — | — | — |
| MQ-2 | A0 | A0 | A0 | M-F | 167 + 40 | 30 cm |
| Buzzer SVM06N | Signal | D0 | D0 | M-F | 152 + 74 | 30 cm |
| Buzzer SVM06N | V+ | 5V-B | 5V | M-F | 163 + 67 | 30 cm |
| Buzzer SVM06N | GND | GND-J | GND | M-F | 187 + 47 | 30 cm |
| Boutons | A1 (centre) | D1 | D1 | M-F | 57 + 74 | 20 cm |
| Boutons | A1 (droite) | D2 | D2 | M-F | 53 + 74 | 20 cm |
| Boutons | A1 (gauche) | D3 | D3 | M-F | 50 + 74 | 20 cm |
| Boutons | A1 (haut) | D4 | D4 | M-F | 52 + 74 | 20 cm |
| Boutons | A1 (bas) | D5 | D5 | M-F | 55 + 74 | 20 cm |
| Boutons | B2 (les 5, reliées sur la carte perforée) | GND-L | GND | M-F | 62 + 42 | 20 cm |
| LED rouge | Anode (+) | J1.4 (B17), par R1 | QB du 74HC595 | M soudé | 125 + 67 | 20 cm |
| LED bleue | Anode (+) | J1.3 (B16), par R2 | QC du 74HC595 | M soudé | 110 + 67 | 20 cm |
| LED jaune | Anode (+) | J1.2 (B15), par R3 | QD du 74HC595 | M soudé | 95 + 67 | 20 cm |
| LED rouge, bleue, jaune | Cathode (−), reliées derrière la face avant | J4.2 (D20) | GND | M soudé | 122 + 62 | 20 cm |
| LED orange | Anode (+) | J1.1 (B14), par R4 | QE du 74HC595 | M soudé | 150 + 67 | 30 cm |
| LED orange | Cathode (−) | J4.4 (E20) | GND | M soudé | 141 + 60 | 30 cm |
| Step-Up | VOUT+ (~7,5 V) | VIN | VIN | M soudé | 96 + 0 (sur le fond) | 20 cm |
| Step-Up | VOUT− | GND (alim.), voisine de VIN | GND | M soudé | 99 + 0 (sur le fond) | 20 cm |
| MAX17048 | STEMMA QT | hors shield : Qwiic de l'UNO | Wire1 (3,3 V, 0x36) | câble Qwiic | — | 10 cm |

Ordre des nappes, pour brancher sans réfléchir :
- Caméra, broches 1 à 4 (CS, MOSI, MISO, SCK) → D10, D11, D12, D13 : même ordre.
- Écran, broches 1 à 4 (GND, VCC, SCL, SDA) → J2.1 à J2.4 : même ordre ; broches 5 à 8 (RES, DC, CS, BLK) → D8, D9, D7, D6.
- Boutons : nappe de 6 depuis la barrette coudée de la carte perforée (centre, droite, gauche, haut, bas, GND) ; les 5 premiers → D1 à D5 dans l'ordre, le 6e → GND-L.

## Position des prises dans le boîtier (pour P9.2)

Repère du prompt (vue de face, mm), shield vu de face, USB-C en bas. Valeurs tirées de la photo (± 2 mm) [H].

| Prises | x | y |
|---|---|---|
| D0 … D13 (de haut en bas) | 74 | 72 … 106 |
| J2 (écran) | 81 | 105 … 112 |
| J1 (LED) | 81 | 92 … 100 |
| J4 (GND) | 86 … 88 | 85 … 87 |
| J3 (I2C) | 98 … 101 | 85 … 87 |
| 5V-B … 5V-F | 81 … 91 | 74 |
| GND-I … GND-M | 98 … 109 | 74 |
| VIN, GND (alim.), A0 | 116 | 90, 92, 84 |

Profondeur : haut des prises vers z ≈ 35, bout des Dupont vers z ≈ 21 (entretoises de 5 mm, empilage UNO + shield de 11 mm) [CALC, H].

## Hypothèses de position des modules

Buzzer : broches au milieu du bord bas du circuit (17,5 ; 30). Caméra : broches au milieu du bord bas (47,5 ; 45). Écran : broches de GND (en haut) à BLK (en bas) entre y 90 et 108. MQ-2 : broches vers (75 ; 5), z ≈ 16. BME680 : broches vers (6 ; 128), z ≈ 32. Carte des boutons : barrette coudée vers (88 ; 80). Step-Up : sorties vers (126 ; 43), sur le fond. À corriger quand les cotes réelles seront relevées (P9.1).
