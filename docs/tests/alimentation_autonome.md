# Fiche de test : alimentation autonome (batterie et solaire)

## En-tête

| | |
|---|---|
| Composants | Batterie LiPo AFTERTECH 3,7 V 5 000 mAh, SunFlower DFR0579 et sa cellule, interrupteur DS12A, convertisseur Step-Up |
| Réf. `CONTEXTE_TECHNIQUE.md` | § 3.14, § 3.15 |
| Étape du plan | P11.1, P11.2 |
| Date du test | 2026-12-01, 2026-12-04 |
| Datasheet | https://wiki.dfrobot.com/dfr0579/ |
| **Verdict** | **OK avec réserve** |

Montage provisoire (câbles non soudés) ; courants photo/Wi-Fi et autonomie non mesurés.

## Alimentation

| Élément | Valeur | Source |
|---|---|---|
| Batterie | 3,8 V, pas de gonflement | mesure |
| Cellule (ciel couvert) | 2,2 V, polarité correcte | mesure |
| Step-Up à vide | réglé à 7,5 V | mesure |
| Step-Up en charge (VOUT) | 7,3 V stable, y compris pendant photo et Wi-Fi | mesure |
| Broche 5V de la carte | 5 V | mesure |
| Courant sur batterie, fonctionnement normal | 0,75 A | mesuré au multimètre |
| Courant pendant photo / Wi-Fi | à compléter | |

## Câblage testé

| De | Vers | Remarque |
|---|---|---|
| Cellule | Solar Panel IN du SunFlower | |
| Batterie (JST) | JST du SunFlower | fil rouge = + ; même polarité que le JST du module (+ → BAT+), continuité |
| Pad BAT+ du SunFlower | DS12A puis VIN+ du Step-Up | interrupteur sur le + |
| Pad BAT- du SunFlower | VIN- du Step-Up | |
| VOUT+ du Step-Up | VIN de la carte | |
| VOUT- du Step-Up | GND de la carte | |

- USB-C débranché pendant l'essai. Sortie 3,3 V du SunFlower non utilisée.
- Cette table est le câblage **testé** à la date ci-dessus.

## Logiciel

N/A (aucun code ajouté).

## Résultat

- Pads BAT+/BAT- : aucun court-circuit (la LED « REV » s'allume pendant le test de continuité : réaction normale à la tension du multimètre).
- DS12A : 0 V sur OFF, tension nominale sur ON.
- Carte sur VIN : démarre.
- USB Charge IN : LED « CHG USB » allumée ; charge effective non mesurée.
- Solaire : aucun voyant de charge observé (ciel couvert).
- Photo : à compléter.

## Pièges et limites

- Ne jamais brancher USB-C et batterie en même temps pendant les essais.
- Non testé : courants photo/Wi-Fi (à compléter), autonomie (à compléter), charge effective par USB et par la cellule (à compléter). Mesures à refaire après soudure.

## À reporter (si applicable)

- [x] Polarité du JST batterie → `CONTEXTE_TECHNIQUE.md` § 3.15
- [x] Décisions D6 et D10 → `DECISIONS.md`
- [ ] Éléments pour le compte rendu (P12.1) : photo du montage soudé, mesures d'autonomie
