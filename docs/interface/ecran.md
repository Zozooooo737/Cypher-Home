# Interface physique : écran ST7735S, 5 boutons, buzzer

> Référence de l'interface du prototype, validée par l'étudiant le 2026-11-29. Maquette : `docs/interface/maquette_ecran.html` (ouvrir dans un navigateur, sources dans le fichier).
> Étapes : P6.5 (écran et navigation), P6.3b (PIN aux boutons), P6.6 (consignes aux boutons ; veille et mode « respect de l'environnement », BONUS), P6.2 (écran fumée, seulement si P6.2 est faite).
> Les LED (P6.1, P6.3) et les sons (P6.9) ne changent pas. Aucun son nouveau.

## 1. Principes

- **Source de vérité** : la carte n'applique jamais localement un changement de surveillance ou de consigne. Elle publie sur `cypherhome/input` (`arm`, `pin`, `setpoint`) et affiche l'état reçu (`cypherhome/state`, `cypherhome/config`). Une commande du dashboard l'emporte donc d'elle-même (CC 14.4).
- **En ligne** = client MQTT connecté. **Hors ligne** = Wi-Fi ou MQTT coupé.
- **Rafraîchissement partiel** : effacement complet seulement au changement d'écran ; sinon, seule la zone modifiée est redessinée (fond de la zone puis texte). Aucun tampon d'image (40 ko > RAM).
- **SPI partagé** : `loop()` n'a qu'un fil d'exécution ; aucun dessin pendant une capture ou un envoi de photo. Écran figé pendant ces moments, appui éventuellement perdu (limite acceptée).
- **Pas de reconnexion MQTT** tant qu'un écran PIN est ouvert (E10 à E14), règle de P5.1.
- **Police** : police classique d'Adafruit GFX, `cp437(true)`. Cellule d'un caractère : taille 1 = 6 × 8, 2 = 12 × 16, 3 = 18 × 24, 4 = 24 × 32 px. Largeur d'un texte = nombre de caractères × 6 × taille. « Centré » = x = 80 − largeur / 2.
- **Caractères CP437** : é `0x82`, è `0x8A`, à `0x85`, É `0x90`, ° `0xF8`, • `0x07`, ↑ `0x18`, ↓ `0x19`, → `0x1A`, ← `0x1B`, ▲ `0x1E`, ▼ `0x1F`. [H] rendu à vérifier sur l'écran.
- **Orientation** : paysage 160 × 128 (rotation 3, P1.4). Coordonnées (x, y) en pixels depuis le coin haut gauche.

## 2. Couleurs (RGB565, variante INITR_BLACKTAB : valeurs utilisées telles quelles)

| Nom | Rôle | Hex | RGB565 |
|---|---|---|---|
| `COL_BG` | fond d'écran | `#0d1117` | `0x0882` |
| `COL_CARD` | fond des cartes, en-tête, pied | `#161b22` | `0x10C4` |
| `COL_BORDER` | bordures 1 px | `#262d36` | `0x2166` |
| `COL_SELECT` | fond de la tuile sélectionnée | `#30363d` | `0x31A7` |
| `COL_TEXT` | texte principal, bord de sélection | `#e6edf3` | `0xE77E` |
| `COL_TEXT2` | texte secondaire clair | `#c9d1d9` | `0xCE9B` |
| `COL_MUTED` | libellés, heure, aides | `#8b949e` | `0x8CB3` |
| `COL_OFF` | inactif, sans consigne | `#6e7681` | `0x6BB0` |
| `COL_BLUE` | barre de chargement | `#1f6feb` | `0x1B7D` |
| `COL_LOGO` | logo | `#388bfd` | `0x3C5F` |
| `COL_TEMP` | accent température | `#ff7b72` | `0xFBCE` |
| `COL_HUM` | accent humidité | `#58a6ff` | `0x5D3F` |
| `COL_AIR` | accent qualité de l'air | `#e3b341` | `0xE588` |
| `COL_PRES` | accent pression | `#bc8cff` | `0xBC7F` |
| `COL_SURV` | surveillance (badge, délai, maintien) | `#f0883e` | `0xF447` |
| `COL_OK` | conforme, en ligne | `#53c556` | `0x562A` |
| `COL_OUT` | hors tolérance | `#fbb315` | `0xFD82` |
| `COL_CRIT` | critique (texte, bordure), hors ligne | `#ff6b6b` | `0xFB4D` |
| `COL_CRIT_FILL` | fond critique (intrusion, fumée) | `#b42d2f` | `0xB165` |

[H] `COL_BG` et `COL_CARD` peuvent paraître identiques sur le ST7735S : la bordure `COL_BORDER` sépare les tuiles ; éclaircir `COL_CARD` si besoin après essai.

## 3. Paramètres (`config.h`)

| Constante | Valeur | Rôle |
|---|---|---|
| `UI_BOOT_LOGO_MS` | 1000 | logo seul avant la barre |
| `UI_LONG_PRESS_MS` | 2000 | appui long du centre |
| `UI_HOLD_SHOW_MS` | 300 | la barre de maintien n'apparaît qu'après ce temps |
| `UI_SELECT_TIMEOUT_MS` | 10000 | désélection automatique |
| `UI_EDIT_TIMEOUT_MS` | 15000 | réglage abandonné sans appui |
| `UI_ARM_WAIT_MS` | 5000 | attente de l'état après `arm` |
| `UI_PIN_REJECT_MS` | 2000 | affichage de « Code refusé » |
| `UI_PIN_REPLY_MS` | 3000 | attente d'une réponse au PIN |
| `UI_UTC_OFFSET_S` | 3600 | heure affichée = UTC + 1 h fixe (pas d'heure d'été) |
| `UI_STEP_TEMP` / `_HUM` / `_GAS` / `_PRES` | 0.5 / 1 / 5 / 1 | pas du réglage de consigne |
| `UI_ECO_SLEEP_S` | 5 | délai de veille du mode « respect de l'environnement » (écran éteint) |
| `DISPLAY_BRIGHTNESS_ON` / `_DIM` | 255 / 16 | rétroéclairage (PWM sur BLK, D6) normal et en veille « dim » |

## 4. Éléments communs

### En-tête (écrans E3 à E9, E12, E14c)
| Élément | Position, taille | Contenu, couleur |
|---|---|---|
| Fond | `fillRect(0, 0, 160, 13, COL_CARD)` | |
| Ligne | `fillRect(0, 13, 160, 1, COL_BORDER)` | |
| Voyant | `fillRect(3, 4, 5, 5)` | `COL_OK` en ligne, `COL_OFF` hors ligne |
| Statut | texte taille 1 en (11, 3) | « En ligne » `COL_TEXT` / « Hors ligne » `COL_CRIT` |
| Badge | `fillRect(82, 2, 40, 9, COL_SURV)` + texte taille 1 en (85, 3) | « ARMÉE » en `COL_BG` ; seulement si `surveillance_enabled` |
| Heure | texte taille 1 en (128, 3) | « HH:MM » `COL_MUTED` ; « --:-- » si l'heure UTC est inconnue |

Redessiné : statut et badge à chaque changement ; heure à chaque changement de minute.

### Tuiles (E3, E4, E6 à E9)
Positions (coin haut gauche), taille 78 × 46 : température (1, 16), humidité (81, 16), air (1, 64), pression (81, 64).

| Élément | Position (x, y = coin de la tuile) | Contenu, couleur |
|---|---|---|
| Fond | `fillRect(x, y, 78, 46)` | `COL_CARD` ; `COL_SELECT` si sélectionnée |
| Bordure | rectangle 1 px `COL_BORDER` ; 2 px `COL_TEXT` si sélectionnée ; 2 px `COL_CRIT` si critique (sélection prioritaire) | |
| Barre d'accent | `fillRect(x, y, 3, 46)` | couleur d'accent du paramètre |
| Libellé | taille 1 en (x+7, y+4) | « Temp. », « Humidité », « Air », « Pression » `COL_MUTED` |
| Valeur | taille 2 en (x+7, y+18) | `COL_TEXT` ; température « %.1f », autres entiers ; « -- » si inconnue |
| Unité | taille 1 en (x+9+largeur de la valeur, y+25) | « °C », « % », « % », « hPa » `COL_MUTED` |
| Voyant d'état | `fillRect(x+7, y+37, 5, 5)` | couleur de l'état |
| État | taille 1 en (x+15, y+36) | « OK » `COL_OK`, « Hors tol. » `COL_OUT`, « Critique » `COL_CRIT`, « Sans cons. » `COL_OFF` |

État lu dans le calcul de conformité de la carte (état confirmé de P6.1, celui des LED). Tuile redessinée seulement si sa valeur affichée, son état ou sa sélection change.

### Pied (E3, E4, E6 à E9)
| Élément | Position | Contenu |
|---|---|---|
| Fond | `fillRect(0, 113, 160, 15, COL_CARD)` + ligne `fillRect(0, 113, 160, 1, COL_BORDER)` | |
| Texte | taille 1 en (4, 117) | « Fumée : normal » `COL_MUTED` ; « Fumée : préchauf. N min » `COL_MUTED` (minutes restantes arrondies au-dessus ; abrégé pour laisser la place à la feuille) ; « Fumée : alerte » `COL_CRIT` (seulement avec P6.2) ; « Activation... » `COL_SURV` (E7) |
| Barre de maintien (E6) | `fillRect(0, 113, 160 × f, 15, COL_SURV)`, f = durée d'appui / 2000 | « Maintenir pour armer » ou « Maintenir pour désarmer » en (4, 117), `COL_BG` si f > 0,55, sinon `COL_TEXT` |
| Feuille (mode « respect de l'environnement ») | zone `fillRect(148, 115, 11, 11, COL_CARD)` ; `fillCircle(152, 121, 3, COL_OK)` + `fillTriangle(152, 118, 157, 116, 155, 121, COL_OK)`, nervure `drawLine(149, 124, 156, 117, COL_CARD)` | seulement si `eco_mode` est actif ; redessinée avec le pied ; masquée par la barre de maintien (E6) |

Hors ligne, le pied garde la ligne fumée (pas de « Serveur injoignable » : l'en-tête suffit).

### Veille (P6.6, BONUS)
- Délai et mode d'après la config : `eco_mode` actif = `UI_ECO_SLEEP_S` et écran éteint ; sinon `screen_sleep_s` (0 = jamais) et `screen_sleep_mode`. Sans config connue : jamais de veille.
- Seulement depuis le repos (E3, E4), après le délai sans appui ni changement d'écran, aucun bouton tenu, pas d'activation en attente (E7). Les écrans E5 et E12 reviennent d'abord au repos (`UI_EDIT_TIMEOUT_MS`) ; l'écran fumée (E15, P6.2) n'est pas le repos.
- « off » : écran noir et BLK à 0, aucun dessin. « dim » : BLK à `DISPLAY_BRIGHTNESS_DIM`, affichage mis à jour normalement.
- Réveil : premier appui (réveil seul : touche ignorée, ni appui court ni appui long) ; état confirmé d'un paramètre qui passe hors tolérance ou critique ; phase `delay` ou `intrusion` (E10, E11) ; délai mis à 0. Le délai repart au réveil et à chaque alerte.
- LED, sons, captures de présence et MQTT inchangés pendant la veille.

## 5. Écrans

### E1 / E2 : démarrage (logo fixe, puis barre)
Le logo et le titre ne bougent jamais entre E1 et E2.

- Fond `COL_BG`.
- Logo `COL_LOGO`, centre (80, 34), d'après `apple-touch-icon.png` du dashboard : maison pentagonale au trait de 5 px, coins arrondis (sommets : (61, 54), (61, 30), (80, 12), (99, 30), (99, 54), fermée) ; trou de serrure = anneau de centre (80, 33), rayon extérieur 7, intérieur 3 (`fillCircle` logo puis `fillCircle` fond), tige `fillRoundRect(78, 38, 4, 9, 2)`. Trait épais : plusieurs `drawLine` décalés ou `fillTriangle`, avec `fillCircle(r = 2)` aux sommets. Pas de bitmap.
- Titre « Cypher Home » taille 2 centré en y = 68, `COL_TEXT`.
- E1 : affiché dès `display_setup()`, pendant `UI_BOOT_LOGO_MS`.
- E2 : barre ajoutée sous le titre au début de `self_test_run()` : piste `fillRect(20, 96, 120, 5, COL_CARD)`, remplissage `fillRect(20, 96, 120 × k / 10, 5, COL_BLUE)` après le test k ; nom du test en cours taille 1 centré en y = 108, `COL_MUTED`, suivi de « ... » : « Caméra », « BME680 », « MQ-2 », « Wi-Fi », « MQTT », « Photo HTTP », « Écran », « LED », « Buzzer », « Boutons ». Zone du nom effacée (`fillRect(0, 106, 160, 10, COL_BG)`) avant chaque nom.
- Un test KO ne change rien à l'affichage.
- Le test DISPLAY de `self_test_run()` ne doit pas effacer E2 (ou E2 est redessiné aussitôt après, à la même progression).
- Fin du self-test : barre pleine, puis E3.

### E3 : repos
En-tête + 4 tuiles + pied. Aucune tuile sélectionnée.

### E4 : tuile sélectionnée
Comme E3, une tuile avec fond `COL_SELECT` et bordure 2 px `COL_TEXT`.

### E5 : réglage de la consigne (P6.6)
| Élément | Position | Contenu |
|---|---|---|
| En-tête | commun | |
| Carte | `fillRect(1, 16, 158, 95, COL_CARD)`, bordure 1 px `COL_BORDER`, accent `fillRect(1, 16, 3, 95)` | couleur d'accent du paramètre |
| Titre | taille 1 en (10, 21) | « Température · consigne », « Humidité · consigne », « Qualité de l'air · consigne », « Pression · consigne » `COL_MUTED` (· = `0xFA` en CP437) |
| ▲ | taille 1 centré en y = 35 | `COL_MUTED` |
| Valeur | taille 3 centrée en y = 47 | « 21.5°C », « 50% », « 100% », « 1013hPa » `COL_TEXT` |
| ▼ | taille 1 centré en y = 75 | `COL_MUTED` |
| Plage | taille 1 centrée en y = 91 | « Conforme X à Y » (C − T et C + T, même format que la valeur, sans unité) `COL_OK` |
| Pied | fond et ligne communs ; « ← annuler » en (4, 117) `COL_MUTED` ; « • valider » aligné à droite : x = 156 − largeur, y = 117, `COL_TEXT` | |

Bornes : critique bas < C − T et C + T < critique haut (seuils `null` ignorés) et plages de P5.2 (gaz : 0 à 100). Les touches ▲/▼ s'arrêtent aux bornes. Le serveur valide de nouveau.

### E6 : maintien du centre
Repos (E3 ou E4) avec la barre de maintien dans le pied (section 4). « armer » si inactive, « désarmer » si armée.

### E7 : activation en attente
Repos, pied « Activation... » `COL_SURV`.

### E8 : armée, critique
Repos avec badge « ARMÉE » et tuile critique (bordure 2 px `COL_CRIT`).

### E9 : hors ligne
Repos, en-tête « Hors ligne ». Valeurs et états gardés (dernière mesure, dernière config).

### E10 : délai (PIN)
| Élément | Position | Contenu |
|---|---|---|
| Fond | `COL_BG` | |
| Bandeau | `fillRect(0, 0, 160, 16, COL_SURV)` ; texte taille 1 centré en y = 4 | « PRÉSENCE DÉTECTÉE » `COL_BG` |
| Compte à rebours | n taille 4 en (x0, 26) ; « s » taille 1 en (x0 + largeur(n) + 2, 43) ; x0 = 80 − (largeur(n) + 8) / 2 | `COL_SURV` ; n = 10 − secondes écoulées depuis la réception de `delay`, minimum 0 ; zone `fillRect(30, 26, 100, 32, COL_BG)` redessinée chaque seconde |
| « Code PIN » | taille 1 centré en y = 62 | `COL_MUTED` |
| Cases | 4 × `fillRect(28 + 28i, 74, 20, 20, COL_CARD)` + bordure 1 px `COL_BORDER` | point `fillRect(35 + 28i, 81, 6, 6, COL_TEXT)` par chiffre saisi ; jamais le chiffre |
| Aide | taille 1 centré en y = 104 | « ↑1 →2 ↓3 ←4  • OK » `COL_MUTED` |

### E11 : intrusion (PIN)
Bandeau `fillRect(0, 0, 160, 16, COL_CRIT_FILL)`, « INTRUSION » taille 1 centré y = 4 `COL_TEXT` ; « ALARME » taille 3 centré y = 28 `COL_CRIT` ; « Code PIN », cases et aide comme E10.

### E12 : désactivation (PIN)
En-tête commun (badge « ARMÉE ») ; « Désactiver » taille 2 centré y = 26 `COL_SURV` ; « Code PIN » et cases comme E10 ; aide « • vide : retour » taille 1 centré y = 104 `COL_MUTED`.

### E13 : code refusé (sur E10, E11 ou E12)
Cadre `fillRect(10, 70, 140, 28, COL_CARD)` + bordure 1 px `COL_CRIT` ; « Code refusé » taille 2 centré y = 76 `COL_CRIT`. Pendant `UI_PIN_REJECT_MS`, puis retour à la saisie (cases vides). Le bandeau et le compte à rebours restent à jour.

### E14 : blocage (sur E10, E11 ou E12)
Cadre `fillRect(10, 66, 140, 36, COL_CARD)` + bordure 1 px `COL_CRIT` ; « Trop d'essais » taille 1 centré y = 72 `COL_CRIT` ; « Réessaie dans N s » taille 1 centré y = 86 `COL_TEXT`. N = `wait` reçu, décompté par la carte chaque seconde (zone de la ligne redessinée). Touches du PIN ignorées. À 0 : retour à la saisie. Le délai et l'intrusion continuent (P5.2).

### E15 : fumée / gaz (seulement si P6.2 est faite)
Fond `COL_CRIT_FILL` ; « FUMÉE » taille 3 centré y = 24 `COL_TEXT` ; « ou gaz » taille 2 centré y = 54 `COL_TEXT2` ; « MQ-2 : N » taille 1 centré y = 84 `COL_TEXT2` ; « • masquer » taille 1 centré y = 110 `COL_TEXT2`. Masqué jusqu'à la fin de l'alerte ; le pied du repos affiche alors « Fumée : alerte ».

Bandeau fumée sur E10, E11 et E12 (P6.2) : `fillRect(0, 114, 160, 14, COL_CRIT_FILL)`, « ALERTE FUMÉE » taille 1 centré y = 117 `COL_TEXT` ; effacé (`COL_BG`) à la fin de l'alerte. La saisie garde l'écran.

## 6. Boutons par écran

Détection sur front d'appui (anti-rebond de 20 ms existant). Le centre se décide au **relâchement** (court) ou à l'atteinte de `UI_LONG_PRESS_MS` (long, déclenché une fois, relâchement suivant ignoré).

| Écran | Haut | Bas | Gauche | Droite | Centre court | Centre long (2 s) |
|---|---|---|---|---|---|---|
| E3 repos | sélectionne Temp. | sélectionne Temp. | sélectionne Temp. | sélectionne Temp. | rien | en ligne : inactive → `arm`, E7 ; armée (phase `idle`) → E12. Hors ligne : rien, pas de barre |
| E4 sélection | ligne du haut | ligne du bas | colonne de gauche | colonne de droite | en ligne et consigne non nulle → E5 ; sinon rien | comme E3 |
| E5 réglage | + pas | − pas | annule → E3 | rien | valeur changée → `setpoint`, E3 ; inchangée → E3 | rien |
| E7 attente | rien | rien | rien | rien | rien | rien |
| E10, E11, E12 saisie | chiffre 1 | chiffre 3 | chiffre 4 | chiffre 2 | 4 chiffres → envoi `pin` ; 0 chiffre en E12 → E3 ; sinon rien | rien |
| E13 refus | ignoré | ignoré | ignoré | ignoré | ignoré | rien |
| E14 blocage | ignoré | ignoré | ignoré | ignoré | ignoré | rien |
| E15 fumée | rien | rien | rien | rien | masque E15 → écran précédent | rien |

- Sélection : pas de bouclage ; disparaît après `UI_SELECT_TIMEOUT_MS` sans appui (→ E3).
- Un 5e chiffre est ignoré. Aucun son aux touches.
- E5 : retour à E3 sans enregistrer après `UI_EDIT_TIMEOUT_MS`, ou si la carte passe hors ligne.
- E12 : retour à E3 après `UI_EDIT_TIMEOUT_MS` sans appui.

## 7. Transitions

Priorité d'affichage : E11 intrusion > E10 délai > E12 > E15 fumée > E5 > repos (E10, E11, E12 : bandeau fumée, P6.2).

| Événement | Transition |
|---|---|
| Mise sous tension | E1 → E2 (self-test) → E3 |
| État reçu `phase = delay` | → E10 (depuis tout écran, saisie vide) |
| État reçu `phase = intrusion` | → E11 (saisie vide) |
| État reçu `idle` après E10 / E11 / E12 | → E3 |
| État reçu `surveillance_enabled = true` en E7 | → E3 (badge « ARMÉE ») |
| Pas d'état en `UI_ARM_WAIT_MS` en E7 | → E3, rien d'autre |
| État reçu `surveillance_enabled = false` en E12 | → E3 (désactivé depuis le dashboard, CC 14.4) |
| `cypherhome/pin` `rejected` | → E13 pendant 2 s, puis saisie |
| `cypherhome/pin` `locked` | → E14 jusqu'à la fin du décompte |
| PIN envoyé, aucune réponse ni changement d'état en `UI_PIN_REPLY_MS` | retour à la saisie, cases vides |
| Config reçue | tuiles mises à jour (état, « Sans cons. ») ; E5 fermé si son paramètre a changé |
| Mesure (5 s) | tuiles mises à jour si besoin |
| Passage hors ligne | en-tête mis à jour ; E5 et E7 → E3 |
| Alerte MQ-2 (P6.2) | → E15 si aucun écran prioritaire, sinon bandeau ; fin d'alerte → repos |

## 8. Messages MQTT

- Carte → serveur, `cypherhome/input` (existant) : `{"action":"arm"}`, `{"action":"pin","pin":"1234"}`, et nouveau `{"action":"setpoint","param":"temperature","field":"setpoint","value":21.5}` (`param` : `temperature`, `humidity`, `pressure`, `gas`).
- Serveur → carte, nouveau sujet `cypherhome/pin` (D12) : `{"result":"rejected"}` ou `{"result":"locked","wait":58}`. QoS 0, non retenu, publié seulement pour un PIN reçu de la carte (`source = board`). Un PIN juste ne produit aucun message (l'état change). PIN ignoré hors surveillance : aucun message.
- Serveur, action `setpoint` : validation et enregistrement par `config_save()` (mêmes règles que le dashboard), `config_changed` avec `source = board`, `cypherhome/config` republié ; rejet = une ligne en console.

## 9. Sons

Aucun son nouveau. Sons de P6.9 inchangés (activation et désactivation joués à la réception de l'état ; bips du délai et alarme de P6.3).

## 10. Volume estimé

Firmware : environ 500 lignes (démarrage et repos ~190, PIN ~120, appui long ~50, réglage ~110, fumée ~20). Serveur : environ 60 lignes (`cypherhome/pin`, action `setpoint`) et leurs tests pytest.

## 11. À vérifier sur le matériel

Contraste `COL_BG` / `COL_CARD` ; rendu du logo au trait épais ; accents CP437 ; temps d'un effacement complet (estimé à 80-100 ms à 4 MHz) ; lisibilité de la taille 1 à 30-50 cm ; confort de l'appui long de 2 s.
