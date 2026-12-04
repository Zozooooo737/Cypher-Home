# Fils et ponts du shield

Repère : grille du shield vue de dessus comme sur `plan_dessus.svg`, colonnes 1 à 23 (de la zone SOIC vers les barrettes 5V/GND), lignes A à N (du connecteur numérique vers le connecteur d'alimentation). « Patte X » = patte de la prise femelle X, sous la carte.
Plans : `plan_dessus.svg` (composants, T1) et `plan_dessous.svg` (vue miroir, tout le reste).

## Liste

| N°  | Face    | Type          | De                                                  | À                         | Signal                 | Couleur | À couper | Étape |
| --- | ------- | ------------- | --------------------------------------------------- | ------------------------- | ---------------------- | ------- | -------- | ----- |
| P1  | dessous | pont, fil nu  | F10 (U1 broche 8, GND)                              | G10 (trou isolé)          | GND du 74HC595         | nu      | 5 mm     | 2     |
| P2  | dessous | pont, fil nu  | G10                                                 | G11 (rail GND)            | GND du 74HC595         | nu      | 5 mm     | 2     |
| P3  | dessous | pont, fil nu  | I11 (U1 broche 10, SRCLR)                           | H11 (rail 5V)             | SRCLR à 5V             | nu      | 5 mm     | 2     |
| P4  | dessous | pont, fil nu  | I17 (U1 broche 16, VCC)                             | H17 (rail 5V)             | VCC du 74HC595         | nu      | 5 mm     | 2     |
| P5  | dessous | pont, fil nu  | F19                                                 | G19 (rail GND)            | GND de J4 (colonne 19) | nu      | 5 mm     | 2     |
| P6  | dessous | pont, fil nu  | F20                                                 | G20 (rail GND)            | GND de J4 (colonne 20) | nu      | 5 mm     | 2     |
| R1' | dessous | patte repliée | C17 (patte de R1)                                   | B17 (J1.4)                | LED rouge              | patte   | —        | 3     |
| R2' | dessous | patte repliée | C16 (patte de R2)                                   | B16 (J1.3)                | LED bleue              | patte   | —        | 3     |
| R3' | dessous | patte repliée | C15 (patte de R3)                                   | B15 (J1.2)                | LED jaune              | patte   | —        | 3     |
| R4' | dessous | patte repliée | C14 (patte de R4)                                   | B14 (J1.1)                | LED orange             | patte   | —        | 3     |
| T1  | dessus  | fil isolé     | K14 (U1 broche 13, OE)                              | N14 (rail GND)            | OE à GND               | noir    | 16 mm    | 5     |
| B1  | dessous | fil isolé     | patte GND (connecteur numérique, entre D13 et AREF) | B9 (J2.1)                 | GND de l'écran         | noir    | 16 mm    | 6     |
| B2  | dessous | fil isolé     | patte D13                                           | B11 (J2.3)                | SPI SCK, écran SCL     | vert    | 15 mm    | 6     |
| B3  | dessous | fil isolé     | patte D11                                           | B12 (J2.4)                | SPI MOSI, écran SDA    | violet  | 16 mm    | 6     |
| B4  | dessous | fil isolé     | patte 3V (connecteur d'alimentation)                | B10 (J2.2)                | 3,3 V de l'écran       | orange  | 65 mm    | 7     |
| B5  | dessous | fil isolé     | patte A1                                            | K15 (U1 broche 14, SER)   | LEDS_SER               | blanc   | 30 mm    | 8     |
| B6  | dessous | fil isolé     | patte A2                                            | K13 (U1 broche 12, RCLK)  | LEDS_RCLK              | gris    | 38 mm    | 8     |
| B7  | dessous | fil isolé     | patte A3                                            | K12 (U1 broche 11, SRCLK) | LEDS_SRCLK             | marron  | 43 mm    | 8     |
| B8  | dessous | fil isolé     | patte A4                                            | K19 (barrette SDA de J3)  | I2C SDA                | bleu    | 30 mm    | 9     |
| B9  | dessous | fil isolé     | patte A5                                            | K20 (barrette SCL de J3)  | I2C SCL                | jaune   | 30 mm    | 9     |

« À couper » : longueur du trajet plus 4 mm dénudés à chaque bout, arrondie au-dessus. Coupe plus long et ajuste sur place.
Les couleurs sont un conseil : si une couleur manque, garde au moins noir pour GND et orange pour le 3,3 V, et note la couleur réelle dans le tableau.

## Trajets particuliers

- B4 : depuis la patte 3V, monter jusqu'au-dessus de la ligne N sans la toucher, longer vers la colonne 8, remonter toute la colonne 8 jusqu'à la ligne C, aller en C10, puis entrer en B10. Il passe à gauche de tout le reste et ne croise aucun fil.
- B5, B6, B7 : depuis les pattes A1, A2, A3, en diagonale jusqu'à la ligne M, puis droit vers K15, K13, K12. Ils se croisent (l'ordre A1, A2, A3 est inversé côté 74HC595) : c'est normal avec du fil isolé.
- B8, B9 : depuis A4, A5, en diagonale jusqu'à la ligne M (colonnes 19 et 20), puis droit vers K19, K20. Ils ne croisent rien.
- Aucun fil sous la zone RESET/S1 : le jack de l'UNO est juste en dessous.

## Gestes

- Soudure le long d'une patte (départ de B1 à B9) : dénuder 4 mm, étamer, plaquer le fil contre la patte de la prise femelle côté dessous, chauffer patte et fil ensemble, ajouter un peu de soudure. La patte reste dans son trou. Vérifier à la loupe que les pattes voisines (2,54 mm) restent séparées.
- Entrée par en dessous (arrivée de B5 à B9, en K12, K13, K15, K19, K20) : dénuder 3 mm, passer le bout dans le trou depuis le dessous, souder côté dessus, couper ce qui dépasse.
- Pont P1 à P6 : chute de patte de résistance posée à plat sur les deux pastilles voisines, soudée des deux côtés. P1, P3 et P4 se soudent sur la soudure de la patte du support ; P1 et P2 forment un L qui passe par G10.
- Patte repliée R1' à R4' : après avoir soudé la résistance, plier sa patte de la ligne C sous la carte jusqu'à la pastille de J1 en B, souder les deux ensemble, couper le reste.
