# Synthèse pour la soutenance : Cypher Home

Dossier de synthèse tiré du dépôt le 2026-12-10 (commit `98e27f2`), pour préparer le rapport, les slides et la démo du 11/12/2026. C'est de la matière première, pas un texte à rendre tel quel.

**Sources de chaque affirmation**
- **[code]** : lu dans le code ou la configuration du dépôt par Claude Code le 2026-12-10.
- **[suivi]** : écrit dans `DECISIONS.md` ou `PLAN.md` (résultats fournis et validés par l'étudiant). Non revérifié sur le matériel par Claude Code.
- **[exécuté]** : commande lancée par Claude Code le 2026-12-10 (compilation du firmware, tests pytest). Aucun test sur le matériel n'a été fait pour ce document.
- **[calcul]** : déduit des constantes du code, jamais mesuré.
- **non vérifié** : ni dans le code ni dans les fichiers de suivi.

---

## 0. Repères chiffrés

| Élément | Valeur | Source |
|---|---|---|
| Firmware C++ (`firmware/src`, `pins.h`, `config.h`, hors bibliothèque ArduCAM) | 3 406 lignes | [exécuté] `wc -l` |
| Serveur + dashboard Python (hors tests) | 3 098 lignes, dont 1 642 pour `server/dashboard/` | [exécuté] |
| Tests pytest du serveur | 1 137 lignes ; 208 tests collectés : 206 réussis, 2 échecs (§ 6.6) | [exécuté] |
| Boîtier CadQuery (`cad/*.py`) | 885 lignes | [exécuté] |
| Occupation du firmware compilé | RAM 10 828 / 32 768 octets (33 %) ; flash 134 084 / 262 144 octets (51 %) | [exécuté] `platformio run` |
| Historique Git | 234 commits | [exécuté] `git log` |
| Phases cochées dans `PLAN.md` | P0 à P5, P7, P9, P10, P11 | [suivi] |
| Étapes non cochées | P8.1, P8.2, P8.3, P12.1 (ESSENTIEL ou IMPORTANT) ; P6.7, P10.2 (BONUS) | [suivi] |

---

## 1. Architecture réelle

### 1.1 Vue d'ensemble

```text
             Partage de connexion de l'iPhone (Wi-Fi 2,4 GHz, « Maximiser la compatibilité »)

  CARTE Arduino UNO R4 WiFi                               PC Windows (serveur)
  (RA4M1 + module Wi-Fi ESP32-S3)                         ┌─────────────────────────────────────────────┐
  BME680, MQ-2, OV5642, écran,       MQTT, TCP 1883       │ Docker : Mosquitto 2.0.22 (port 1883)       │
  5 boutons, 4 LED, buzzer,  ───────────────────────────▶ │          MongoDB 8.0.38 (127.0.0.1:27018)   │
  jauge MAX17048             ◀─────────────────────────── │                                             │
                                                          │ Python main.py (un seul processus, 8000) :  │
                             HTTP POST /upload, TCP 8000  │  FastAPI (/upload, /login, /api)            │
                             ───────────────────────────▶ │  client MQTT paho-mqtt (son propre fil)     │
                                                          │  dashboard NiceGUI (WebSocket)              │
                                                          │  fil d'écriture des mesures (30 s)          │
                                                          └──────┬──────────────┬──────────────┬────────┘
                                                                 │ HTTP 8000    │ HTTPS        │ SMTP SSL 465
                                                                 ▼              ▼              ▼
                                                     navigateur PC /     Tailscale Funnel   Gmail
                                                     iPhone (même        (iPhone en 4G,     (courriel
                                                     réseau)             autre réseau)       d'alerte)
```

Répartition des rôles [suivi, P5.1] : la carte mesure, calcule la conformité (LED, alerte fumée, événements de franchissement), détecte la présence et exécute. Le serveur stocke, valide les entrées, vérifie le PIN, gère le délai de 10 s et l'intrusion. Le dashboard n'a aucun calcul de conformité : il affiche l'état envoyé par la carte.

### 1.2 Matériel

| Composant | Rôle | Bus / broches de la carte | Alimentation | Source |
|---|---|---|---|---|
| Arduino UNO R4 WiFi (ABX00087) | microcontrôleur Renesas RA4M1 (32 ko de SRAM, 256 ko de flash) ; Wi-Fi par l'ESP32-S3 interne (bibliothèque WiFiS3, firmware du module 0.6.1) | | USB-C ou VIN | [code] [suivi] |
| BME680, module Joy-IT SEN-BME680 | température, humidité, pression, résistance du gaz | I2C `Wire` (SDA, SCL), adresse 0x76 | VIN sur 5V | [code] |
| ArduCAM Mini 5MP Plus, OV5642 (B0068) | photos JPEG et détection de présence | SPI (CS D10, MOSI D11, MISO D12, SCK D13) + I2C (0x3C) | 5V | [code] |
| MQ-2 | fumée et gaz | A0, ADC 14 bits ; D0 non connectée | 5V | [code] |
| Écran TFT ST7735S 1,8″ (160 × 128 en paysage) | interface locale | SPI partagé (D11, D13) ; CS D7, RES D8, DC D9, BLK D6 (PWM) | 3.3V ; signaux 5 V reliés directement | [code] |
| 74HC595 + 4 LED (270 Ω chacune) | voyants : rouge température, bleue humidité, jaune qualité de l'air, orange surveillance | SER A1, RCLK A2, SRCLK A3 (`shiftOut` logiciel) | 5V | [code] |
| 5 boutons poussoirs | navigation, PIN, armement | centre D1, gauche D2, droite D3, bas D4, haut D5 (`INPUT_PULLUP`) | | [code] `pins.h` |
| Buzzer passif SVM06N | sons et alarme | D0, `tone()` | 5V | [code] |
| Jauge Adafruit MAX17048 (réf. 5580) | tension, charge et vitesse de charge de la batterie | I2C `Wire1` (connecteur Qwiic), adresse 0x36 | alimentée par la batterie | [code] |
| Batterie LiPo 3,7 V 5 000 mAh, SunFlower DFR0579 + cellule, interrupteur DS12A, convertisseur Step-Up | mode autonome (BONUS) | chaîne : batterie → MAX17048 → SunFlower → DS12A (sur le +) → Step-Up réglé à ~7,5 V → VIN | | [suivi] D6, D14 |

Bus partagés voulus : SPI (caméra + écran, CS distincts mis à HIGH au début de `setup()`), I2C `Wire` (caméra + BME680). La jauge est sur un second bus I2C (`Wire1`). [code]

### 1.3 Firmware (`firmware/`)

- `setup()` [code] : port série à 460 800 bauds, CS de la caméra et de l'écran à HIGH, écran et logo (1 s), puis `camera_setup()`, `bme680_setup()`, `mq2_setup()`, `leds_setup()`, `buttons_setup()`, `buzzer_setup()`, `http_setup()`, `board_config_setup()` (relecture de l'EEPROM), `max17048_setup()`, puis `self_test_run()` (une fois).
- `loop()` [code], sans `delay` : `mqtt_loop()` (reconnexion suspendue pendant la saisie d'un PIN), `measure_loop()`, `conformity_leds_loop()`, `surveillance_loop()`, `buzzer_loop()`, `ui_loop()`.
- Un module par composant dans `src/components/` (`camera`, `bme680`, `mq2`, `display`, `leds`, `buttons`, `buzzer`, `wifi`, `mqtt`, `http`, `max17048`), chacun avec `<composant>_setup()`, ses fonctions principales et `<composant>_test()`.
- Logique applicative dans `src/` : `measure` (lecture toutes les 5 s et publication), `board_config` (config reçue, RAM + EEPROM), `conformity` (états, LED, événements, sons), `presence` (détection par taille de JPEG), `surveillance` (état reçu, photos, alarme), `screen` (dessin) et `ui` (écrans E1 à E15, boutons), `self_test`.

### 1.4 Serveur (`server/`)

`main.py` lance un seul processus [code] : connexion à MongoDB et `db_init()` (index et config initiale), fil d'écriture des mesures, client MQTT (`mqtt_start()`), dashboard NiceGUI monté après les routes FastAPI, puis uvicorn sur `0.0.0.0:8000`.

| Fichier | Rôle [code] |
|---|---|
| `mqtt_client.py` | abonnements, aiguillage des messages, publication de la config retenue |
| `measures.py` | validation des mesures (pydantic strict), dernière mesure en mémoire, écriture toutes les 30 s |
| `events.py` | validation des événements de la carte, statut `online`/`offline` → `connection_lost` / `connection_restored` |
| `surveillance.py` | armement, présence, minuterie de 10 s, intrusion, PIN (Argon2id, blocage), réponses sur `cypherhome/pin`, consigne reçue des boutons |
| `config.py` | validation et enregistrement des réglages, un `config_changed` par champ, config republiée |
| `upload.py` | `POST /upload` : contrôle du JPEG, stockage, rattachement à l'événement |
| `photo.py` | photo à la demande (commande MQTT, fenêtre de 20 s, mémoire seulement) |
| `auth.py` | compte unique, Argon2id, sessions, blocage après 5 échecs, `/login`, `/api/login`, `/api/logout` |
| `api.py` | routes GET `/api/...` protégées par session |
| `mail.py` | courriels d'alerte (Gmail, SMTP SSL), fil à part |
| `db/database.py` | seul accès à MongoDB ; valeurs initiales de la config (`DEFAULT_CONFIG`) ; TTL 30 jours |
| `setup_account.py` | mise en service : remise à zéro facultative, création du compte (identifiant, courriel, mot de passe, PIN) |
| `traffic.py` | fenêtre « Trafic » : messages MQTT `cypherhome/#` en direct, PIN masqué, lecture seule |
| `mail_check.py` | envoi manuel d'un courriel de test |
| `dashboard/` | `home.py` (page, minuteries 1 s et 5 s, notifications), `alarm.py` (carte de surveillance, PIN, photos), `tiles.py`, `setpoint.py`, `history.py` (graphique, journal), `screen.py` (fenêtre « Paramètres »), `battery.py`, `login.py`, `style.py` (CSS) |
| `test_page_server.py` | serveur de test de P2.4, gardé (aucune fonction de test) |

### 1.5 Flux de données

1. **Mesure** [code] : toutes les 5 s, la carte lit le MQ-2, la jauge et le BME680, calcule `air_quality_pct = min(100, round(100 × gas_ohm / 462 823))`, met à jour la conformité, puis publie sur `cypherhome/measures` si l'heure UTC (NTP du module Wi-Fi) est connue. Le serveur valide, garde la dernière mesure en mémoire et l'écrit en base toutes les 30 s. Le dashboard relit la mémoire chaque seconde (fraîcheur) et la base toutes les 5 s.
2. **Franchissement de seuil** [code] : après 2 mesures consécutives dans le nouvel état, la carte allume ou fait clignoter la LED, joue un son et publie `out_of_tolerance`, `critical` ou `back_in_tolerance` sur `cypherhome/events`. Le serveur ajoute `source=board`, écrit aussitôt, envoie un courriel pour `critical` si ce type est coché.
3. **Réglage** [code] : dashboard (ou consigne aux boutons via `cypherhome/input`) → `config_save()` valide → base + un `config_changed` par champ → `cypherhome/config` republié retenu → la carte valide, garde en RAM et en EEPROM si la config a changé.
4. **Surveillance** [code] : armement (dashboard, ou appui long de 2 s sur le centre qui publie `arm`) → le serveur met `surveillance_enabled` à vrai, écrit `surveillance_on`, publie `cypherhome/state` retenu → la carte joue le son d'activation, prend et envoie la photo d'activation (`kind=arming`), puis capture un JPEG 320x240 par seconde → écart de taille > 200 octets : `presence_detected` publié, photo de détection prise et gardée dans la mémoire de la caméra → le serveur passe en phase `delay` et lance une minuterie de 10 s → PIN juste pendant le délai : `neutralized`, photo de détection jamais envoyée ; sinon `intrusion`, son continu, la carte envoie la photo (`kind=detection`), le serveur la rattache au `presence_detected` et envoie le courriel.
5. **Statut** [code] : la carte se connecte avec un testament (LWT) `offline` retenu et publie `online` retenu ; le broker publie `offline` quand la carte ne répond plus. Le serveur en tire `connection_lost` / `connection_restored`.
6. **Photo à la demande** [code] : bouton « Photo » du dashboard → `cypherhome/command` → la carte envoie `kind=manual` → photo gardée en mémoire du serveur seulement → `GET /api/photo/manual`.

### 1.6 Protocoles et liaisons

| Liaison | Protocole | Port | Chiffrement | Authentification | Source |
|---|---|---|---|---|---|
| Carte ↔ broker | MQTT (version par défaut des bibliothèques, non fixée dans le code) sur TCP | 1883 | aucun | utilisateur `cypherhome-board` + mot de passe | [code] |
| Serveur ↔ broker | MQTT, paho-mqtt 2.2.0 | 127.0.0.1:1883 | aucun | utilisateur `cypherhome-server` + mot de passe | [code] |
| Carte → serveur (photos) | HTTP/1.1, requête `POST` écrite à la main, corps en blocs de 2 048 octets | 8000 | aucun | aucune | [code] |
| Navigateur ↔ dashboard (réseau local) | HTTP + WebSocket (NiceGUI) | 8000 | aucun | cookie de session | [code] |
| Navigateur ↔ dashboard (accès distant) | HTTPS par Tailscale Funnel | 443 côté Internet | TLS géré par Tailscale | cookie de session | [suivi] D13 ; configuration de Funnel hors dépôt, non vérifiée |
| Serveur ↔ MongoDB | protocole MongoDB (PyMongo) | 127.0.0.1:27018 | aucun (local) | compte applicatif `readWrite` | [code] |
| Serveur → Gmail | SMTP sur SSL | 465 | TLS | mot de passe d'application | [code] |
| Heure de la carte | NTP via le module Wi-Fi (`WiFi.getTime()`) | | | | [code] |
| Composants | I2C (`Wire`, `Wire1`), SPI 4 MHz, ADC, UART interne vers l'ESP32-S3 | | | | [code] |

### 1.7 Sujets MQTT

| Sujet | Sens | QoS publication | Retenu | Contenu | Contrôle à la réception | Source |
|---|---|---|---|---|---|---|
| `cypherhome/measures` | carte → serveur | 0 | non | `measured_at` (UTC), `temperature_c`, `humidity_pct`, `pressure_hpa`, `gas_ohm`, `air_quality_pct`, `mq2_raw` (après le préchauffage), `battery_pct`, `battery_v`, `battery_rate_pct_h` (si la jauge répond), `states` (`ok`, `out`, `critical` par paramètre qui a une consigne) | pydantic strict : champ inconnu, type faux ou valeur hors plage = message rejeté | [code] |
| `cypherhome/events` | carte → serveur | 0 | non | `at`, `type` (6 types de la carte), `param`, `value`, `details` (`high`/`low`, ou « seuil N ») | pydantic strict, `details` ≤ 200 caractères | [code] |
| `cypherhome/input` | carte → serveur | 0 | non | `{"action":"arm"}`, `{"action":"pin","pin":"1234"}`, `{"action":"setpoint","param":…,"field":"setpoint","value":…}` | pydantic strict, PIN `^[1-4]{4}$` | [code] |
| `cypherhome/status` | carte (et broker par LWT) → serveur | 1 | oui | `online` / `offline` en texte brut | deux valeurs acceptées | [code] |
| `cypherhome/test` | carte → personne (self-test) | 0 | non | « bonjour de la carte, N s » | aucun abonné hors `traffic.py` | [code] |
| `cypherhome/config` | serveur → carte | 1 | oui | document `config` entier | ≤ 1 024 octets, 4 paramètres × 4 champs (nombre ou `null`), seuils MQ-2 entiers 0 à 16 383, veille dans sa liste ; sinon config précédente gardée | [code] |
| `cypherhome/state` | serveur → carte | 1 | oui | `surveillance_enabled`, `phase` (`idle`, `delay`, `intrusion`) | ≤ 128 octets, forme contrôlée | [code] |
| `cypherhome/pin` | serveur → carte | 0 | non | `{"result":"rejected"}` ou `{"result":"locked","wait":N}` | ≤ 64 octets | [code] |
| `cypherhome/command` | serveur → carte | 0 | non | `{"action":"photo"}` | ≤ 32 octets, une seule clé | [code] |

Abonnements [code] : la carte à `config`, `state`, `pin`, `command` (QoS 0) ; le serveur à `measures`, `events`, `status`, `input` (QoS 0) ; `traffic.py` à `cypherhome/#`. Mosquitto n'a pas de persistance : le serveur republie config et état à chaque connexion au broker [code].

### 1.8 Routes HTTP du serveur (port 8000)

| Route | Session exigée | Entrée | Réponses | Source |
|---|---|---|---|---|
| `POST /upload?kind=arming\|detection\|manual\|test` | non | JPEG brut, `Content-Length` obligatoire, 1 Mo au plus | 200 ; 400 (`kind` inconnu, JPEG sans FF D8 au début ou sans FF D9, photo `manual` non demandée) ; 411 ; 413 | [code] `upload.py` |
| `POST /login` (formulaire du dashboard) | non | `username`, `password` ; corps ≤ 1 ko | 303 vers `/`, ou vers `/login?error=bad` / `?error=locked&wait=N` ; 413 | [code] `auth.py` |
| `POST /api/login` (JSON) | non | `username` (1 à 64), `password` (1 à 128), champ inconnu refusé | 200 + cookie ; 401 ; 429 pendant un blocage ; 422 | [code] |
| `POST /api/logout` | non | cookie | 200 | [code] |
| `GET /api/measures/latest` | oui | | dernière mesure en mémoire ou `null` | [code] `api.py` |
| `GET /api/measures?since=…&until=…` | oui | dates UTC, 7 jours au plus | liste ; 422 | [code] |
| `GET /api/events?type=…&limit=…` | oui | type de la liste D7, `limit` 1 à 200 (50 par défaut) | liste ; 422 | [code] |
| `GET /api/status` | oui | | statut de la carte, heure de la dernière mesure | [code] |
| `GET /api/images/{id}` | oui | identifiant MongoDB | `image/jpeg` ; 400 ; 404 | [code] |
| `GET /api/photo/manual` | oui | | `image/jpeg` ; 404 | [code] |
| `GET /login`, `GET /` (pages NiceGUI) | `/` oui (sinon renvoi vers `/login`) | | | [code] `dashboard/home.py` |
| `GET /apple-touch-icon.png` | non | | icône pour l'écran d'accueil iOS | [code] |

Les routes internes de NiceGUI (fichiers statiques, WebSocket) ne sont pas déclarées dans le dépôt : non vérifié.

### 1.9 Base MongoDB (`cypherhome`)

Conteneur `mongo:8.0.38`, port publié sur `127.0.0.1:27018` seulement, authentification activée ; le serveur utilise un compte applicatif `readWrite` sur la base `cypherhome` seulement (`docker/mongo/init/create-app-user.js`), le compte root ne sert qu'à l'administration [code]. Dates en UTC, affichées à l'heure de Paris.

| Collection | Champs [code] | Index [code] | Remarques |
|---|---|---|---|
| `measures` | `measured_at` (heure NTP de la carte), `received_at`, `temperature_c`, `humidity_pct`, `pressure_hpa`, `gas_ohm`, `air_quality_pct`, `mq2_raw`, `battery_pct`, `battery_v`, `battery_rate_pct_h` (les 6 derniers facultatifs) | TTL 30 jours sur `received_at` | 1 document toutes les 30 s ; `states` non enregistré ; environ 86 000 documents sur 30 jours [suivi] |
| `events` | `at`, `type`, `source` (`board`, `dashboard`, `server`), `param`, `value`, `image_id`, `details` | TTL 30 jours sur `at` | 14 types : `out_of_tolerance`, `back_in_tolerance`, `critical`, `smoke_gas`, `smoke_gas_end`, `surveillance_on`, `surveillance_off`, `presence_detected`, `neutralized`, `intrusion`, `pin_rejected`, `connection_lost`, `connection_restored`, `config_changed` |
| `images` | `received_at`, `kind` (`arming`, `detection`), `jpeg` (binaire), `size` | TTL 30 jours sur `received_at` | moins de 16 Mo par document : pas de GridFS [suivi] |
| `config` | `params.{temperature,humidity,pressure,gas}.{setpoint,tolerance,critical_low,critical_high}`, `mq2_alert`, `mq2_release`, `surveillance_enabled`, `screen_sleep_s`, `screen_sleep_mode`, `eco_mode`, `notify_email.{intrusion,smoke_gas,critical}`, `updated_at` | aucun | un seul document, sans expiration |
| `users` | `username`, `email`, `password_hash`, `pin_hash` (Argon2id), `created_at` | unique sur `username` | un seul compte |

Hors base [code] : dernière mesure, statut de la carte, phase d'alarme, sessions, photo à la demande (mémoire du serveur) ; config et état aussi en messages retenus.

Alternatives écartées dans D7 [suivi] : un document par paramètre (trop de documents), collection *time series* (inutile pour ce volume), photos sur disque (le TTL ne supprime pas le fichier), PIN dans `secrets.h` (deuxième copie).

### 1.10 Fichiers clés du dépôt

| Fichier | Contenu |
|---|---|
| `DECISIONS.md`, `PLAN.md`, `CONTEXTE_TECHNIQUE.md` | décisions D1 à D14, étapes et cases, composants et broches |
| `firmware/include/config.h` | toutes les constantes du produit (périodes, seuils, sons, couleurs) |
| `firmware/include/pins.h` | câblage courant |
| `firmware/include/secrets.example.h` | modèle des secrets du firmware (le vrai `secrets.h` est ignoré par Git) |
| `firmware/src/main.cpp`, `measure.cpp`, `conformity.cpp`, `surveillance.cpp`, `presence.cpp`, `ui.cpp` | cœur du firmware |
| `firmware/lib/ArduCAM/CYPHER_SOURCE.md` | origine de la bibliothèque caméra |
| `server/main.py`, `surveillance.py`, `auth.py`, `upload.py`, `measures.py` | cœur du serveur |
| `server/db/database.py` | modèle de données appliqué, valeurs initiales |
| `server/.env.example` | modèle des secrets du serveur |
| `docker/docker-compose.yml`, `docker/mongo/compose.yml`, `docker/mosquitto/config/mosquitto.conf` | services |
| `launch/start.ps1` (+ `database.ps1`, `server.ps1`, `traffic.ps1`, `setup.ps1`) | lancement en 4 panneaux Windows Terminal |
| `docs/cours/mqtt.md` | cours MQTT (tient lieu de fiche de test) |
| `docs/interface/ecran.md` | interface physique : écrans E1 à E15, boutons |
| `docs/tests/*.md` | fiches de test des composants |
| `docs/compatibilite.md` | matrice de compatibilité électrique |
| `hardware/kicad/cypher-home.pdf` | schéma de câblage exporté (voir § 6.7 pour la source) |
| `cad/*.py`, `cad/export/` | boîtier CadQuery et exports |

---

## 2. Fonctions : prévu, implémenté, testé

Colonnes : **Prévu** = priorité et statut « Impl. » de `DECISIONS.md` ; **Code** = ce que Claude Code a trouvé dans le dépôt ; **Testé** = résultat consigné dans le suivi (validé par l'étudiant, avec la date).

| Réf. | Fonction | Prévu | Code [code] | Testé [suivi] | Écart |
|---|---|---|---|---|---|
| F1 | Mesurer (BME680, toutes les 5 s) | ESSENTIEL, Fait | `measure.cpp`, `MEASURE_PERIOD_MS` = 5 000 | P6.1, 2026-11-28 : publiées toutes les 5 s, enregistrées toutes les 30 s | température corrigée de −2,4 °C (§ 6.3) |
| F2 | Consignes et tolérances (dashboard / boutons) | IMPORTANT, Fait | `config.py`, `dashboard/setpoint.py` ; boutons : consigne seule (`ui.cpp`, écran E5) | P7.3 2026-11-29 ; boutons P6.6 2026-11-30 | tolérance et seuils non réglables aux boutons (hors périmètre décidé) |
| F3 | Conformité (conforme / hors tolérance / critique) | ESSENTIEL, Fait | `conformity.cpp`, confirmation après 2 mesures | P6.1, P6.8 | test « consigne à `null` » reporté en P8, non fait |
| F4 | Enregistrer mesures (30 s) et événements | ESSENTIEL, Fait | `measures.py`, `events.py`, TTL 30 jours | P5.2, 2026-11-27 (`mosquitto_pub`, pytest) | champs `battery_*` enregistrés mais absents du modèle D7 |
| F5 | Historique (graphiques, événements) | IMPORTANT, Fait | `dashboard/history.py` : 1 h, 24 h, 7 j ; journal filtré ; « Voir tout » 30 jours | P7.4, 2026-11-29, PC et iPhone | |
| F6 | Signaler les écarts (dashboard, buzzer) | ESSENTIEL, **En cours** | LED, sons, bulles du dashboard, pastille « N alertes » | P6.1, P6.2, P6.9, P7.1 cochées | selon la légende de `DECISIONS.md` (toutes les étapes cochées), le statut devrait être « Fait » |
| F7 | Présence par caméra + image d'intrusion | ESSENTIEL, Fait | `presence.cpp`, `surveillance.cpp`, `upload.py` | P6.3 2026-11-28, P6.4 2026-11-29 | détection sensible à la lumière (§ 6.2) |
| F8 | Estimer le nombre de personnes | BONUS, À faire | aucun code | non | non réalisé (1re réduction du périmètre) |
| F9 | Activer / désactiver la surveillance | ESSENTIEL, Fait | `surveillance_arm()`, `surveillance_pin()` ; dashboard ; appui long du centre | P6.3, P7.2, P6.5 lot 4 | |
| F10 | Intrusion (délai de 10 s puis intrusion) | ESSENTIEL, En cours | complet : minuterie de 10 s (`surveillance.py`), alarme et photo (`surveillance.cpp`) | morceaux testés : P6.3 (2026-11-28), P6.4, P7.2 (2026-11-29) | scénario complet P8.1 (fiche + vidéo) non fait |
| F11 | Code PIN (dashboard ; 5 boutons) | ESSENTIEL / IMPORTANT, Fait | Argon2id, 5 échecs = 60 s, réponse `cypherhome/pin` (D12) | P6.3, P7.2, P6.3b (2026-11-30) | |
| F12 | Fumée / gaz (MQ-2) | IMPORTANT, En cours | `mq2.cpp`, `measure_smoke()`, écran E15, courriel | P6.2, 2026-11-30 (briquet non allumé) | P8.2 (scénarios) non cochée |
| F13 | État du système (connexion, dernière communication) | ESSENTIEL, Fait | LWT, `events_on_status()`, pastille de statut | P6.1, P7.1 | |
| F14 | Notifications configurables | BONUS, Fait | cases par type pour les **courriels** (`notify_email`) | P7.5, 2026-11-30 | les bulles du dashboard restent une liste fixe (réduction n° 6) |
| F15 | Notifications web | IMPORTANT, Fait | `ui.notify` ; `critical`, `smoke_gas`, `intrusion` restent jusqu'à « Fermer » | P7.2, P7.4 | |
| F16 | Veille de l'écran | BONUS, Fait | `ui.cpp`, délais 0 à 600 s, éteint ou atténué | P6.6, 2026-11-30 | |
| F17 | Mode « respect de l'environnement » | BONUS, Fait | `eco_mode` : veille après 5 s, écran éteint, feuille verte | P6.6 | |
| F18 | Authentification | ESSENTIEL, Fait | `auth.py` | P5.3 2026-11-27, P7.1 | |
| N1 | Écran local | IMPORTANT, Fait | `screen.cpp`, `ui.cpp`, écrans E1 à E15 | P6.5 | |
| N2 | Voyants LED | IMPORTANT, **En cours** | `conformity_leds_loop()`, `surveillance_loop()` | P1.5, P6.1, P6.3 cochées | devrait être « Fait » selon la légende |
| N3 | Boutons et menus | IMPORTANT, Fait | menus remplacés par sélection des tuiles + appui long | P6.5 | |
| N4 | Buzzer | ESSENTIEL, **En cours** | `buzzer.cpp` (mélodies non bloquantes), sons dans `config.h` | P1.5, P6.2, P6.9 cochées | devrait être « Fait » selon la légende |
| N5 | Interrupteur général | BONUS, Fait | matériel seul (DS12A, mode batterie) | P11.2 | |
| N6 | Alimentation USB-C | ESSENTIEL, Fait | matériel | P1.7, P3.3 | |
| N7 | Batterie + solaire | BONUS, Fait | jauge MAX17048 lue par registres, pastille et fenêtre « Batterie » du dashboard | P11.2 2026-12-04 (0,75 A sur VIN) ; jauge 2026-12-09 | autonomie non mesurée ; charge solaire jamais observée ; la jauge (D14) n'est pas dans le tableau des fonctions |
| N8 | Courriel d'alerte avec image | BONUS, Fait | `mail.py` | P7.5, 2026-11-30 | |
| N9 | Conservation configurable | BONUS, En cours | TTL fixe de 30 jours, aucun réglage | non | réglage non implémenté |
| N10 | Sécurité de base | ESSENTIEL, Fait | § 4 | P2.2, P5.3, P10.1 | ACL Mosquitto non faites, `/upload` sans authentification, règles `python.exe` non revues (§ 4.7) |
| N11 | Consultation depuis l'iPhone | IMPORTANT, Fait | page sur une colonne, mode app iOS | P7.1 à P7.4 | |
| N12 | Contrôle depuis n'importe quel réseau | IMPORTANT, Fait | aucun code : Tailscale Funnel configuré hors dépôt ; `launch/server.ps1` lit son état | P10.3, 2026-11-30 | configuration de Funnel non vérifiable dans le dépôt |

**Réalisé hors du tableau des fonctions** [code] : self-test au démarrage avec écran de progression (P4.1) ; photo à la demande (P7.6, BONUS) ; jauge de batterie (D14) ; mise en service `setup_account.py` ; fenêtres de lancement `launch/` ; fenêtre « Trafic » MQTT.

**Autres écarts entre les fichiers de suivi et le code**
- `PLAN.md` : la phase P6 n'est pas cochée dans le tableau d'avancement alors que toutes ses étapes ESSENTIEL et IMPORTANT le sont (seule P6.7, BONUS, reste ouverte), et le Journal du 2026-11-30 la dit terminée.
- `DECISIONS.md` (P1.4) indique la rotation 3 de l'écran ; `config.h` a `DISPLAY_ROTATION = 1` depuis le commit `2e02c32` du 2026-12-07 (« Écran retourné pour le montage dans le boîtier »).
- `DECISIONS.md` (P1.5) donne « droite D2, gauche D3, haut D4, bas D5 » ; la table D3 du même fichier et `pins.h` donnent gauche D2, droite D3, bas D4, haut D5 (carte des boutons retournée le 2026-12-07).
- `DECISIONS.md` (P4.1) liste 10 tests au démarrage ; le code en a 11 (MAX17048 ajouté entre MQ2 et WIFI).
- `DECISIONS.md` (P6.8) parle d'un tampon de 320 octets pour `cypherhome/measures` ; le code utilise 384 octets (champs de batterie ajoutés).
- `DECISIONS.md` (P3.2) cite `hardware/kicad/cypher-home.kicad_sch`, supprimé du dépôt (§ 6.7).
- `README.md` mentionne un dossier `firmware/tests/` qui n'existe pas (structure abandonnée, voir `DECISIONS.md`, Méthode).
- Nombre de tests pytest : 189 d'après le dernier bloc du suivi (P7.5) ; 208 collectés aujourd'hui.

---

## 3. Choix techniques et raisons

Toutes les lignes viennent de `DECISIONS.md` [suivi] ; les versions viennent de `platformio.ini`, `requirements.txt` et des fichiers Docker [code].

| Sujet | Choix | Raison consignée | Écarté |
|---|---|---|---|
| Carte | Arduino UNO R4 WiFi, C++ sous PlatformIO | carte du bon de commande, langages confirmés | |
| BME680 (D1) | I2C, adresse 0x76 ; Adafruit BME680 2.0.6 ; résistance du gaz brute | SPI réservé à la caméra et à l'écran | BSEC (indice IAQ) : non utilisé |
| Qualité de l'air (P6.8) | indice relatif `100 × gas_ohm / 462 823`, plafonné à 100, calculé par la carte | référence = médiane d'une minute en air propre (2026-11-29) | |
| Caméra (D2) | copie locale du fork keeeal/ArduCAM-Arduino-Uno-R4 (commit 8b276d3, LGPL 2.1) | support de l'UNO R4 | |
| Résolution des photos (D9) | 640x480 | envoi 2,6 à 3,2 s, sous la période de mesure de 5 s ; 1024x768 : 5,3 à 5,9 s ; plus grand : 7,6 à 28 s | 1024x768 (choix provisoire de P1.1) |
| Détection de présence (D11) | écart de taille entre deux JPEG 320x240 consécutifs > 200 octets, sur la carte | mesuré au banc (pièce vide ±50 octets, main +860 à +1 416) | référence fixe à l'armement (passages ratés, dérive lumière) ; comparaison sur le serveur (envoi bloquant d'environ 3 s par photo) ; photo à la demande seule |
| MQ-2 | seuils absolus (alerte 3 000, fin 2 500), préchauffage 300 s, 2 échantillons | seuil relatif : référence en retard, alerte bloquée après le gaz (log du 2026-11-08) | seuil relatif (gardé en plan B) |
| LED | 74HC595 par `shiftOut` logiciel | ne pas utiliser le SPI matériel partagé | |
| Écran | Adafruit ST7735 1.12.0 + GFX 1.13.0, sans adaptation de niveaux | choix de l'étudiant, écran fonctionnel sur des essais de plusieurs heures | diviseurs de tension (repli possible) |
| Interface locale (P6.5) | sélection des tuiles et appui long de 2 s au lieu de menus | maquette validée `docs/interface/` | |
| Communication (D4) | MQTT pour mesures, alertes, statut, commandes ; HTTP pour les photos | les deux validés sur la carte (P2.2, P2.5) | « HTTP partout » (repli non utilisé) |
| Client MQTT de la carte | ArduinoMqttClient 0.1.8 ; abonnements en QoS 0 | en QoS 1, accusé de réception non garanti si un message est lu partiellement, renvoi en boucle possible | |
| Envoi des photos | requête HTTP écrite à la main, blocs de 2 048 octets lus dans la mémoire de la caméra | image jamais entière en RAM (32 ko) | bibliothèque HTTP |
| JSON sur la carte | ArduinoJson 7.4.3 | choix non consigné dans `DECISIONS.md` | |
| Broker (D8) | Mosquitto 2.0.22 sous Docker Desktop (WSL2) | testé en P2.2 sans blocage | installation native (repli non utilisé) |
| Base (D7) | MongoDB 8.0.38 sous Docker, PyMongo 4.20.2, TTL 30 jours | | voir § 1.9 |
| Config sur la carte (P5.1, P6.1) | dernière config reçue en RAM et en EEPROM, binaire avec signature, version et somme de contrôle ; aucune valeur par défaut dans le firmware | LED et alertes continuent si le serveur tombe ; binaire environ 80 octets contre 480 en JSON | JSON brut en EEPROM |
| Serveur | un processus : FastAPI 0.165.0 + uvicorn + paho-mqtt dans un fil + NiceGUI | | |
| Dashboard (D5) | NiceGUI 4.1.0 (repose sur FastAPI, mises à jour en direct) | | Streamlit (pas de serveur d'API ou d'upload intégré, relance à chaque interaction) |
| Connexion | formulaire classique vers `POST /login` | le cookie HttpOnly doit être posé par une réponse HTTP, pas par le WebSocket | appel `fetch` en JavaScript |
| Mots de passe et PIN | Argon2id (`argon2-cffi` 25.1.0, réglages par défaut) | | |
| PIN | vérifié par le serveur seul | | hachage sur la carte (rejeu possible, 256 combinaisons) |
| Réponse au PIN des boutons (D12) | sujet `cypherhome/pin` | | attente de 2 s sans réponse |
| Accès distant (D13) | Tailscale Funnel (HTTPS géré par Tailscale, aucun port ouvert sur la box) | | redirection de port (exposition directe, CGNAT) ; Tailscale seul (installation sur chaque appareil) |
| Courriel (P7.5) | Gmail, SMTP SSL 465, mot de passe d'application ; envoi dans un fil à part | | |
| Mise en service | `setup_account.py` sur le PC serveur, serveur arrêté | l'accès physique au PC fait autorité | interface dans le dashboard (le premier venu prendrait le compte après une remise à zéro) |
| Fenêtre « Trafic » | `traffic.py` | résumé lisible, PIN masqué | `mosquitto_sub` (JSON brut, PIN en clair) |
| Alimentation (D10, D6) | USB-C en mode principal sans interrupteur ; batterie par SunFlower, DS12A sur le +, Step-Up à ~7,5 V sur VIN | | |
| Jauge (D14) | MAX17048 lue directement par ses registres | `begin()` de la bibliothèque Adafruit réinitialise la jauge à chaque démarrage | Adafruit_MAX1704X |
| Boîtier (P9) | CadQuery 2.8.0 (Python 3.13), cotes en paramètres ; Bambu Lab A1 mini, PLA, sans support ; plaque de test imprimée avant le boîtier | cotes validées par la plaque du 2026-12-04 | |
| Données de démo | aucune fausse donnée : tests avec la carte et `mosquitto_pub` | | mode démo (code en plus) |

---

## 4. Sécurité

### 4.1 Secrets [code]
- Firmware : SSID, mot de passe Wi-Fi, identifiants MQTT et IP du PC dans `firmware/include/secrets.h`, ignoré par Git ; modèle factice `secrets.example.h`.
- Serveur : identifiants MQTT, MongoDB (root et applicatif) et SMTP dans `server/.env`, ignoré par Git ; modèle factice `server/.env.example`.
- Mosquitto : `docker/mosquitto/config/passwd` (empreintes créées par `mosquitto_passwd`), ignoré par Git.
- `.gitignore` : `.env`, `*.env`, `**/secrets.h`, `**/passwd`, `*.pem`, `*.key`, `.venv/`, `firmware/output/`, `server/output/`, données Docker.
- MongoDB : seules les 4 variables utiles sont transmises au conteneur, par interpolation dans `docker/mongo/compose.yml` (moindre privilège) ; `:?` arrête Compose si l'une manque, au lieu de créer une base sans authentification.
- Le compte du dashboard n'est jamais dans `.env` : créé par `setup_account.py` (saisie masquée, récapitulatif masqué).
- Historique Git parcouru (229 commits) : `secrets.h`, `.env` et `passwd` jamais commités (P10.1, 2026-12-09) [suivi].

### 4.2 Authentification
| Élément | Mécanisme [code] | Testé [suivi] |
|---|---|---|
| Broker MQTT | `allow_anonymous false`, fichier de mots de passe, un utilisateur par usage (`cypherhome-board`, `cypherhome-server`) | P2.2 : connexions sans mot de passe et avec un mauvais mot de passe refusées (« not authorised ») |
| Dashboard | compte unique ; Argon2id ; jeton aléatoire de 32 octets en mémoire ; cookie `cypherhome_session` HttpOnly + SameSite=Strict, 8 h ; session revérifiée chaque seconde et à chaque action | P5.3, P7.1 : 401 sans session, 429 / « réessaie dans N s » après 5 échecs |
| Force brute sur la connexion | 5 échecs consécutifs = blocage de 60 s, compteur global ; une vérification à la fois (verrou) ; même message pour identifiant ou mot de passe faux ; hachage calculé même pour un identifiant inconnu (durée identique) | blocage testé (P5.3) ; égalité des durées non mesurée |
| PIN | 4 chiffres parmi 1 à 4 ; Argon2id ; 5 échecs = 60 s, comptés tous canaux confondus ; pendant le blocage, le délai de 10 s continue | P6.3 (2026-11-28), P7.2, P6.3b |
| MongoDB | authentification, compte applicatif `readWrite` sur `cypherhome` seulement, port sur 127.0.0.1 | non vérifié dans le suivi |
| Carte → `/upload` | **aucune** | limite acceptée en P5.3 |

### 4.3 Validation des entrées [code]
| Entrée | Règle |
|---|---|
| Mesures MQTT | pydantic strict, champ inconnu refusé, NaN et infini refusés, `measured_at` en UTC obligatoire ; plages : température −40 à 85, humidité 0 à 100, pression 300 à 1 100, `gas_ohm` > 0, indice 0 à 100, MQ-2 0 à 16 383, batterie 0 à 100 %, 0 à 5,12 V, ±6 816 %/h |
| Événements MQTT | 6 types acceptés de la carte, `param` dans une liste, `details` ≤ 200 caractères |
| Commandes MQTT (`input`) | union discriminée `arm` / `pin` / `setpoint` ; PIN `^[1-4]{4}$` ; rejet = une ligne en console sans le PIN |
| Réglages (dashboard et boutons) | critique bas < consigne − tolérance < consigne + tolérance < critique haut ; tolérance > 0 ; plages par paramètre ; MQ-2 entiers, fin < alerte ; veille dans une liste ; booléens stricts |
| Photos | `Content-Length` obligatoire, ≤ 1 Mo, `kind` dans une liste, FF D8 au début et FF D9 présent, coupée après FF D9 ; `manual` acceptée seulement dans les 20 s d'une demande |
| Connexion | formulaire ≤ 1 ko lu par morceaux (413) ; longueurs bornées ; page d'erreur à message fixe (aucun texte de la requête réaffiché) |
| Routes `/api` | pydantic, paramètre inconnu refusé, période ≤ 7 jours, `limit` ≤ 200, identifiant d'image contrôlé |
| Côté carte | config ≤ 1 024 octets, état ≤ 128, réponse PIN ≤ 64, commande ≤ 32, forme stricte ; message invalide = état précédent gardé |
| Mise en service | identifiant 1 à 64, courriel de forme `nom@domaine.fr` (≤ 254), mot de passe 12 à 128 avec confirmation, PIN `[1-4]{4}` |

### 4.4 Accès distant [suivi, D13]
- Tailscale Funnel publie le dashboard en HTTPS sans port ouvert sur la box ; validé le 2026-11-30 (P10.3) depuis l'iPhone en 4G.
- MQTT et l'envoi des photos restent sur le réseau local.
- Limite : le PC serveur doit rester allumé.
- La configuration de Funnel (port, chemins publiés) n'est pas dans le dépôt : non vérifiée. `DECISIONS.md` dit « authentification sur toutes les routes » : c'est vrai des pages et de `/api`, pas de `/upload` [code]. Si Funnel publie tout le port 8000, `/upload` est joignable depuis Internet [hypothèse, non vérifiée].

### 4.5 Minimisation des données [code]
- Photo de détection jamais envoyée si le PIN est saisi pendant le délai (personne autorisée).
- Photo à la demande jamais écrite en base, effacée à l'activation de la surveillance.
- Expiration automatique à 30 jours (mesures, événements, photos).
- Aucun PIN, identifiant ni adresse dans les journaux et les courriels ; erreur SMTP affichée par son type seul.

### 4.6 Scénarios d'attaque et contre-mesures
Aucun test d'intrusion (écoute du réseau, outil d'attaque) n'est consigné dans le dépôt. Le tableau reprend les menaces que `DECISIONS.md`, le cours MQTT ou le code traitent, avec leur contre-mesure et ce qui a été testé.

| Scénario | Contre-mesure | Testé [suivi] | Reste ouvert |
|---|---|---|---|
| Un appareil du Wi-Fi se connecte au broker | `allow_anonymous false`, mots de passe | oui (P2.2) | tout client accepté lit et publie sur tous les sujets (pas d'ACL) |
| Écoute du Wi-Fi | aucune (pas de TLS, P10.2 BONUS non faite) | | mots de passe MQTT, PIN, messages, mot de passe du dashboard et cookie en clair sur le réseau local |
| Force brute du mot de passe du dashboard | blocage de 60 s après 5 échecs, Argon2id | oui | |
| Énumération des identifiants par la durée de réponse | hachage factice pour un identifiant inconnu, message unique | non mesuré | |
| Force brute du PIN | blocage de 60 s après 5 échecs, tous canaux ; chaque échec = `pin_rejected` dans le journal | oui | 256 combinaisons, au plus 5 essais par minute : moins d'une heure pour toutes les essayer avec une session ou un accès MQTT [calcul] |
| Rejeu d'un PIN haché par la carte | PIN vérifié par le serveur seul | choix de conception | PIN en clair sur MQTT |
| Texte énorme pour surcharger le hachage | longueurs bornées (128), formulaire ≤ 1 ko | 413 testé (P7.1) | taille du corps JSON de `/api/login` non bornée dans le code avant décodage [code] |
| Fausse image envoyée au serveur | `kind=manual` refusé hors des 20 s d'une demande ; contrôle FF D8 / FF D9 | refus testé (P7.6) | `kind=arming` ou `detection` acceptés de n'importe quelle machine qui atteint le port 8000, enregistrés, et rattachés au dernier événement sans image des 5 dernières minutes s'il y en a un [code] |
| Message MQTT malformé ou trop gros vers la carte | tailles maximales, forme stricte, config précédente gardée | oui (P6.3, P7.6) | |
| État de surveillance forgé | aucune : la carte suit tout état bien formé de `cypherhome/state` [code] | non | un client MQTT authentifié pourrait publier un état retenu (déduit du code, non testé) |
| Fuite de secrets par Git | `.gitignore`, modèles factices, historique parcouru | oui (P10.1) | |
| Prise du compte après remise à zéro | mise en service seulement sur le PC serveur, serveur arrêté | oui (2026-12-07) | |
| Accès à MongoDB depuis le réseau | port sur 127.0.0.1, authentification, moindre privilège | non consigné | |
| Exposition du dashboard sur Internet | Funnel + authentification ; aucun port de la box | oui (P10.3) | `/upload` sans authentification (§ 4.4) |
| Pare-feu Windows | règles entrantes 1883 et 8000 limitées au profil privé | | deux règles `python.exe` (TCP et UDP, tous ports, privé et public) laissent passer `main.py` même règle 8000 désactivée, non revues (P6.4, P10.1) |
| Secrets du firmware lus dans la flash par accès physique | aucune | non | non vérifié |

### 4.7 Ce qui n'est pas protégé (résumé)
Pas de TLS local ; pas d'ACL Mosquitto (prévues en P10.1 dans le bloc PIN de P5.1, non faites) ; `/upload` sans authentification ; PIN en clair sur MQTT ; cookie sans attribut `Secure` ; règles `python.exe` trop larges ; sessions et blocages en mémoire (perdus au redémarrage du serveur).

---

## 5. Chiffres présents dans le code

### 5.1 Firmware (`firmware/include/config.h` sauf mention) [code]
| Domaine | Valeur |
|---|---|
| Période de mesure et de publication | 5 000 ms |
| Port série | 460 800 bauds |
| Photos | 640x480 (`OV5642_640x480`), JPEG ; SPI caméra 4 MHz ; capture abandonnée après 10 s ; 1 s de stabilisation à chaque changement de résolution (`camera.cpp`) |
| Détection de présence | JPEG 320x240, une capture toutes les 1 000 ms, seuil 200 octets, 3 captures ignorées après l'armement ; lecture par blocs de 256 octets (`presence.cpp`) |
| Surveillance | bip de 100 ms à 2 000 Hz à chaque seconde du délai ; alarme continue à 2 000 Hz ; LED orange clignotante à 1 Hz |
| Conformité | état confirmé après 2 mesures ; LED critique clignotante à 1 Hz (`conformity.cpp`) |
| BME680 | adresse 0x76 ; correction −2,4 °C ; suréchantillonnage T × 8, H × 2, P × 4 ; filtre IIR 3 ; chauffage du gaz 320 °C pendant 150 ms (`bme680.cpp`) |
| Qualité de l'air | référence 462 823 Ω = 100 % |
| MQ-2 | ADC 14 bits (0 à 16 383), moyenne de 16 lectures (`mq2.cpp`) ; préchauffage 300 s ; alerte après 2 échantillons consécutifs au-dessus de `mq2_alert` |
| Sons (Hz, ms) | retour à conforme 1 047 / 1 319 / 1 568 ; hors tolérance 1 319 → 988 ; critique 3 × 2 637 ; critique → hors tolérance 988 → 1 319 ; activation 1 568 → 2 093 ; désactivation 2 093 → 1 568 ; fumée 3 × (2 349, 1 760) |
| Écran | SPI 4 MHz ; rotation 1 ; décalage 2 colonnes, 1 ligne ; rétroéclairage 255, veille atténuée 16 ; heure affichée UTC + 1 h fixe |
| Interface | appui long 2 000 ms (barre après 300 ms) ; sélection abandonnée après 10 s ; réglage et PIN abandonnés après 15 s ; attente de l'état après `arm` 5 s ; mode environnement : veille après 5 s ; « Code refusé » 2 s ; attente de la réponse au PIN 3 s ; compte à rebours 10 s avec 1 s de retard ajouté ; logo 1 s ; ligne « KO: … » 3 s |
| Pas de réglage aux boutons | 0,5 °C ; 1 % ; 1 hPa ; 5 % |
| Boutons | anti-rebond 20 ms ; fenêtre du test au démarrage 7 s (`buttons.cpp`) |
| Wi-Fi | 3 tentatives de 10 s au plus ; attente de l'heure NTP 5 s dans le test (`wifi.cpp`) |
| MQTT | port 1883 ; identifiant `cypherhome-board` ; keep-alive 20 s (hors ligne vu par le broker vers 30 s) ; reconnexion au plus toutes les 30 s ; attente du CONNACK 5 s ; tampon de mesure 384 octets (`measure.cpp`) |
| HTTP | port 8000 ; chemin `/upload?kind=` ; délais de connexion et de réponse 5 s ; blocs de 2 048 octets ; codes −1 connexion, −2 envoi, −3 pas de réponse (`http.cpp`) |
| Config en EEPROM | signature 0xC7, version 2, message ≤ 1 024 octets (`board_config.cpp`) ; délais de veille acceptés 0, 5, 10, 30, 60, 120, 300, 600 s |
| Jauge MAX17048 | adresse 0x36 ; tension = VCELL × 78,125 µV ; charge = SOC / 256 % ; vitesse = CRATE × 0,208 %/h (`max17048.cpp`) |

### 5.2 Serveur [code]
| Domaine | Valeur |
|---|---|
| Écriture des mesures | toutes les 30 s (`measures.py`) |
| Conservation | 30 jours (index TTL) |
| Délai avant intrusion | 10 s (`DELAY_SECONDS`) |
| PIN | 5 échecs = 60 s de blocage |
| Connexion | session 8 h ; 5 échecs = 60 s ; formulaire ≤ 1 ko ; identifiant ≤ 64, mot de passe ≤ 128 (12 au moins à la mise en service) |
| Photos | ≤ 1 Mo ; rattachement à un événement des 5 dernières minutes ; photo à la demande : 10 s entre deux demandes, 20 s pour la recevoir |
| Courriel | Gmail port 465 ; délai SMTP 20 s ; intrusion : attente de la photo 20 s au plus |
| Dashboard | état en mémoire relu chaque seconde, base toutes les 5 s ; « données anciennes » après 15 s sans mesure ; graphique relu toutes les 30 s ; journal 30 événements ; « Voir tout » par pages de 50 ; photo attendue 20 s puis « Image indisponible » |
| API | période ≤ 7 jours ; 50 événements par défaut, 200 au plus |
| Config initiale (`DEFAULT_CONFIG`) | température 20 °C ± 1, critique ≤ 5 ou ≥ 35 ; humidité 50 % ± 5, critique ≤ 20 ou ≥ 80 ; pression sans consigne ; qualité de l'air 100 % ± 25, critique bas 50 ; MQ-2 alerte 3 000, fin 2 500 ; écran jamais en veille ; courriel d'intrusion seul activé |

### 5.3 Mesures consignées par l'étudiant [suivi]
| Mesure | Valeur |
|---|---|
| Envoi d'une photo 640x480 | total médian 2,9 s (P2.5) ; en surveillance, 11 à 18 ko envoyés en 1,2 à 1,8 s (P6.4) |
| Débit HTTP carte → PC | environ 10,3 à 10,8 ko/s (plafond attribué à la liaison interne carte–ESP32-S3 [H]) |
| Détection (banc 320x240) | capture + lecture 146 à 276 ms ; pièce vide ±50 octets ; main à 20–30 cm +860 à +1 416 ; passages à 1–2 m 185 à 1 114 |
| Intrusion de bout en bout | `delay` à 12:13:32, `intrusion` à 12:13:42 ; photo de détection reçue 10,8 s après la détection (2026-11-28/29) |
| Self-test au démarrage | 17 à 24 s ; 47 s Wi-Fi coupé (P4.1, avant l'ajout du test de la jauge) |
| Perte de la carte vue par le serveur | environ 30 s après le débranchement |
| Heure NTP au démarrage à froid | environ 34 s après le branchement |
| MQ-2 | air normal 1 400 à 1 550 ; allumette jusqu'à 8 326 ; briquet jusqu'à 9 926 ; A0 de 0,41 à 2,83 V |
| BME680 dans le boîtier | +2,4 °C stabilisé vers 35 min ; humidité 3 à 7 points au-dessus de la référence |
| Batterie | 0,75 A moyen sous 7,3 V sur VIN ; Step-Up réglé à 7,5 V à vide ; jauge à 0 % pour 3,3 V mesurés sous charge (2026-12-09) |
| Écran | 4,57 V mesurés sur CS (module 3,3 V) |

---

## 6. Limites et bugs connus

### 6.1 Sécurité
Voir § 4.6 et § 4.7.

### 6.2 Fonctionnement [suivi sauf mention]
- Détection de présence : fausse détection si la lumière change brusquement (lampe, volets près du noir) ; passage rapide détecté de justesse (−231 octets pour un seuil de 200, un seul essai) ; mise au point de l'objectif non faite ; seuil dans `config.h`, non réglable depuis le dashboard (changer = recompiler et téléverser).
- Pas de file d'attente : un événement est perdu si l'heure UTC n'est pas connue, si la connexion MQTT est fermée ou si la base est injoignable ; en QoS 0, « publié » veut dire parti, pas reçu.
- Pendant une capture ou un envoi de photo, la carte est bloquée : écran figé, appui perdu, message MQTT lu après l'envoi (son arrêté jusqu'à environ 1,5 s plus tard).
- Wi-Fi perdu pendant un envoi : blocage possible de 3 × 10 s, `connection_lost` possible pendant l'intrusion.
- Redémarrage du serveur : sessions perdues (reconnexion), phase d'alarme perdue (`true`/`idle` republié, son arrêté, captures reprises).
- Intrusion sans fin automatique : son continu jusqu'au PIN juste.
- Premier démarrage de la carte avec `main.py` : MQTT (−2) et PHOTO HTTP (−1) KO une fois, OK après redémarrage de la carte ; cause non identifiée.
- Après un redémarrage du broker : premières publications perdues pendant 30 s au plus [H].
- IP du PC écrite dans `secrets.h` : elle change à chaque session de partage, il faut alors modifier et téléverser ; changement d'IP non testé.
- Mode app iOS : cookies propres, connexion à refaire [H].
- Compte à rebours de l'écran : retard d'une seconde ajouté (`UI_DELAY_LAG_S`) ; correction non revérifiée dans le suivi.
- `surveillance_enabled` gardé dans la config de la carte sans être utilisé : sa modification fait réécrire l'EEPROM (retrait prévu après l'échéance).
- Heure de l'écran en UTC + 1 h fixe, sans heure d'été.

### 6.3 Capteurs
- BME680 : correction −2,4 °C trop forte pendant les ~35 premières minutes ; humidité non corrigée ; mode batterie non calibré ; pas d'indice IAQ officiel (indice relatif maison).
- MQ-2 : seuil absolu (dérive possible, plan B = seuil relatif) ; absence du capteur non détectable (entrée flottante).
- Self-test : écran, MQ-2, LED et buzzer toujours OK (absence non détectable) ; MAX17048 KO quand la jauge n'est pas alimentée par la batterie (`pins.h`), ce qui affiche « KO: Batterie » 3 s sur l'écran de démarrage [code].

### 6.4 Matériel et alimentation
- Écran 3,3 V piloté en 5 V (4,57 V mesurés sur CS, au-dessus de la limite absolue de la datasheet si le module n'a pas de tampon [H]).
- Courant total en USB-C non mesuré ; autonomie sur batterie non mesurée ; pics de courant non mesurés ; charge par la cellule jamais observée (ciel couvert) ; charge USB du SunFlower non mesurée.
- Jauge : 0 % affiché le 2026-12-09 ; conservation du suivi après arrêt-relance à vérifier au-dessus de 10 %.
- Ne jamais brancher USB-C et batterie en même temps.
- Boîtier : corrections demandées après la plaque de test (objectif, trous des boutons, logement de la cellule, jupe du BME680, plots et fenêtre de l'écran) notées « non réimprimées » dans `DECISIONS.md` ; leur présence dans le boîtier imprimé : non vérifiée ; P9 cochée le 2026-12-09 (boîtier monté et fonctionnel) ; aucune photo du boîtier dans le dépôt.
- Shield de prototypage (`docs/shield/`) : « rien n'est encore soudé ni testé » au 2026-12-04 ; montage final avec ou sans shield : non vérifié.

### 6.5 Non réalisé
F8 (nombre de personnes), N9 (conservation réglable), P10.2 (TLS), P8.1 (fiche + vidéo du scénario d'intrusion), P8.2 (fumée, perte de communication, commandes contradictoires), P8.3 (critères A1 à A19), P12.1 (compte rendu), ACL Mosquitto, authentification de la carte sur `/upload`.

### 6.6 Tests automatisés [exécuté le 2026-12-10]
208 tests collectés, 206 réussis, 2 échecs :
- `db/test_database.py::test_db_init_idempotent` : exige MongoDB démarré (absent pendant l'exécution) ;
- `test_api.py::test_measures_until_defaults_to_now` : test daté (`since` = 2026-11-26) ; depuis le 2026-12-03, la période dépasse 7 jours et le test échoue. Défaut du test, pas du code.

### 6.7 Dépôt
- Schéma KiCad : la source complète `hardware/kicad/cypher-home.kicad_sch` (9 403 lignes) a été supprimée par le commit `41b6fd3` du 2026-11-30, qui a ajouté un `CypherHome_SchémaElectronique.kicad_sch` vide (aucun symbole). Le PDF `cypher-home.pdf` régénéré le même jour (boutons D1 à D5, BLK sur D6) est la seule version à jour dans le dépôt ; la dernière source complète, antérieure à ce changement, reste dans l'historique (`41b6fd3^`).
- Code gardé sans appel : `display_test()`, `camera_http_bench()`, `presence_bench_loop()` (bancs de mesure, voulu) ; `server/test_page_server.py` (P2.4).
- Écarts de documentation : § 2, fin.

---

## 7. Démontrable en live

Les durées viennent du code ([code], [calcul]) ou des mesures consignées ([suivi]) ; « non mesuré » sinon. Le niveau de risque est une **appréciation de Claude Code** fondée sur les faits cités, à valider.

### 7.1 Préparation commune
1. **Réseau** : partage de connexion de l'iPhone en 2,4 GHz, « Maximiser la compatibilité » ; PC connecté au partage ; profil réseau Windows « privé » ; règles « Cypher Home - MQTT 1883 » et « Cypher Home - HTTP 8000 » actives [suivi].
2. **IP du PC** : la fenêtre Serveur affiche `http://IP:8000` ; cette IP doit être celle de `MQTT_BROKER_IP` et `HTTP_SERVER_IP` dans `secrets.h`, sinon modifier et téléverser avant la soutenance [code] [suivi].
3. **Services** : Docker Desktop démarré, puis `powershell -File launch\start.ps1` depuis la racine du dépôt (4 panneaux : Base de données, Setup, Serveur, Trafic) [code].
4. **Compte** : créé par `setup_account.py`, serveur arrêté (fenêtre Setup) : identifiant, courriel des alertes, mot de passe d'au moins 12 caractères, PIN de 4 chiffres parmi 1 à 4. Ne pas répondre « o » à la remise à zéro si l'historique doit apparaître dans les graphiques (elle efface mesures, événements, photos et compte) [code].
5. **Courriel** : `SMTP_USER` et `SMTP_APP_PASSWORD` dans `server/.env`, Internet par le partage ; types envoyés : intrusion seule par défaut [code].
6. **Tailscale** : Funnel actif (la fenêtre Serveur affiche l'URL ou « inactif ») [code].
7. **Carte** : alimentée au moins 5 min avant toute démo fumée (préchauffage de 300 s) et idéalement 35 min avant la lecture de la température (correction juste une fois stabilisée) [code] [suivi]. Pendant le self-test, appuyer les 5 boutons dans la fenêtre de 7 s pour éviter `[buttons] KO` (sans effet sur le fonctionnement) [code].
8. **Sessions** : se connecter à l'avance sur le PC et sur l'iPhone ; une session dure 8 h mais disparaît si le serveur redémarre [code].
9. **Caméra** : éclairage stable [suivi] ; champ de la caméra loin du public et du vidéoprojecteur (déduit de la règle de détection : tout mouvement ou changement de lumière déclenche) ; régler le cadrage avec la photo à la demande. Le seuil de détection est fixe (premier réglage à essayer sur le lieu : 150, d'après le suivi), il faut recompiler pour le changer.
10. **Ordre de démarrage** : services et serveur d'abord, carte ensuite. Si MQTT ou PHOTO HTTP sont KO au premier démarrage, redémarrer la carte (limite constatée en P5.2) [suivi].

### 7.2 Par fonction

#### A. Démarrage et self-test (P4.1)
- Déclencher : brancher l'USB-C (ou bouton RESET). Écran : logo, barre de progression avec un point vert ou rouge par test. Sortie détaillée si le PC lit le port série : `firmware\scripts\.venv\Scripts\python firmware\scripts\serial_monitor.py`.
- Durée : 17 à 24 s mesurés (avant l'ajout du test de la jauge) [suivi], dont 7 s de fenêtre des boutons [code] ; heure NTP environ 34 s après un démarrage à froid, aucune mesure publiée avant [suivi].
- Risque : moyen. « KO: Batterie » affiché 3 s si la jauge n'est pas alimentée ; KO MQTT/HTTP possible au premier démarrage (§ 6.2).
- Préparer : § 7.1 points 2, 3, 10.

#### B. Connexion et protection du dashboard (F18)
- Déclencher : ouvrir `http://IP:8000` (ou l'URL Funnel), se connecter. Blocage : 5 mauvais mots de passe → « Trop d'essais : réessaie dans N s ».
- Durée : blocage 60 s [code].
- Risque : faible ; le blocage est global, il empêche aussi la bonne connexion pendant 60 s : avoir une autre session déjà ouverte.
- Préparer : compte créé, URL notée.

#### C. Mesures, conformité et état du système (F1, F3, F13)
- Déclencher : rien ; tuiles (valeur, voyant, bande d'état), ligne fumée / gaz (« Préchauffage » pendant 300 s), pastille « En ligne · Mesuré à … · il y a N s ».
- Durée : nouvelle mesure toutes les 5 s, tuiles atténuées après 15 s sans mesure [code].
- Risque : faible.
- Préparer : carte démarrée depuis plus de 34 s (heure NTP).

#### D. Écart provoqué par un réglage (F2, F3, F6, LED, buzzer)
- Déclencher : dans le dashboard, pastille de consigne de la température → mettre la consigne loin de la mesure (hors tolérance) ou un seuil critique de l'autre côté (critique) → Enregistrer. Remettre ensuite les valeurs initiales (§ 5.2).
- Effet : `config_changed` dans le journal, LED rouge fixe (hors tolérance) ou clignotante (critique), son, bulle, événement ; courriel si « Seuil critique » est coché.
- Durée : 2 mesures pour confirmer, soit 5 à 10 s après réception de la config [calcul].
- Risque : faible ; testé ainsi en P6.1 (critique haut 22 °C) et P7.3 [suivi].
- Préparer : noter les valeurs initiales pour les remettre.

#### E. Consigne aux boutons (F2, P6.6)
- Déclencher : flèche → sélection d'une tuile ; centre → réglage (E5) ; haut / bas → valeur ; centre → envoi. La nouvelle consigne apparaît dans le dashboard et le journal (« prototype »).
- Durée : non mesurée.
- Risque : faible.
- Préparer : carte en ligne (aucun réglage hors ligne).

#### F. Qualité de l'air (P6.8)
- Déclencher : gel hydroalcoolique près du BME680 → LED jaune, `critical` avec « trop basse », puis `back_in_tolerance`.
- Durée : confirmation en 5 à 10 s [calcul] ; retour à la normale non mesuré.
- Risque : moyen : durée de retour inconnue ; le BME680 est dans une jupe du boîtier.
- Préparer : gel, temps de retour à vérifier avant.

#### G. Activation de la surveillance (F9)
- Déclencher : bouton « Activer » du dashboard, ou appui de 2 s sur le centre de la carte (en ligne seulement).
- Effet : LED orange fixe, son d'activation, badge « ARMÉE », photo d'activation (vignette dans le dashboard, `surveillance_on` avec sa source).
- Durée : envoi de la photo 1,2 à 1,8 s, blocage total estimé à environ 4 s [suivi] ; puis 1 s de stabilisation et 3 captures ignorées avant la détection, soit environ 4 s de plus [calcul].
- Risque : faible.
- Préparer : personne dans le champ pendant ces ~8 s.

#### H. Détection, délai et neutralisation (F7, F10, F11)
- Déclencher : passer ou mettre la main devant la caméra → bips chaque seconde, LED orange clignotante, fenêtre du PIN ouverte dans le dashboard, compte à rebours à l'écran (E10) → saisir le PIN (dashboard ou boutons : haut 1, droite 2, bas 3, gauche 4, centre = valider).
- Effet : `neutralized`, son de désactivation, surveillance inactive, aucune photo de détection envoyée.
- Durée : 10 s de délai [code].
- Risque : moyen : détection sensible à l'éclairage ; marge faible pour un passage rapide (§ 6.2).
- Préparer : éclairage stable, geste répété avant la soutenance.

#### I. Intrusion avec image (F7, F10, courriel)
- Déclencher : comme H, sans saisir le PIN.
- Effet : son continu, LED orange fixe, écran « INTRUSION / ALARME » (E11), alerte d'intrusion dans le dashboard (plein écran sur iPhone) avec l'image de détection, bulle persistante, courriel avec la photo. Arrêt : PIN juste → `surveillance_off`.
- Durée : intrusion 10 s après la détection ; image reçue 10,8 s après la détection (mesure du 2026-11-29) [suivi] ; le dashboard attend l'image 20 s ; délai d'arrivée du courriel non mesuré.
- Risque : moyen : envoi de l'image dépendant du réseau (« Image indisponible » si échec) ; courriel dépendant d'Internet. Son continu fort dans la salle.
- Préparer : boîte de réception ouverte ; type « Intrusion » coché.

#### J. Blocage du PIN (F11, D12)
- Déclencher : 5 PIN faux (dashboard ou boutons) → « Code refusé », puis « Trop d'essais » avec décompte.
- Durée : 60 s de blocage [code] ; pendant le délai, l'intrusion arrive quand même.
- Risque : faible, mais 60 s d'attente avant de pouvoir désarmer.
- Préparer : le faire hors délai ou en fin de démo.

#### K. Fumée / gaz (F12)
- Déclencher : gaz d'un briquet **non allumé** près du MQ-2 (méthode testée en P6.2).
- Effet : son de fumée, écran rouge « FUMÉE » (E15), `smoke_gas`, bulle persistante, ligne fumée / gaz en « Alerte » ; courriel si « Fumée / gaz » est coché (décoché par défaut). Fin sous 2 500 : `smoke_gas_end`.
- Durée : 2 échantillons au-dessus de 3 000, soit 5 à 10 s [calcul] ; retour sous 2 500 non mesuré.
- Risque : moyen : impossible pendant les 300 s de préchauffage ; durée de retour inconnue ; gaz dans une salle.
- Préparer : carte alimentée depuis plus de 5 min ; cocher le courriel si voulu.

#### L. Perte et retour de connexion (F13)
- Déclencher : débrancher l'USB-C de la carte.
- Effet : pastille « Hors ligne · depuis HH:MM:SS », `connection_lost` ; au rebranchement, self-test puis `connection_restored`.
- Durée : environ 30 s pour la détection [suivi] ; retour = self-test (17 à 24 s) + reconnexion.
- Risque : faible ; long à l'oral (près d'une minute au total).
- Préparer : rien.

#### M. Historique et journal (F5)
- Déclencher : graphique « Évolution » (paramètre, 1 h / 24 h / 7 j), journal filtré (Tous, Alertes, Sécurité, Environnement, Système), « Voir tout ».
- Durée : immédiate (non mesurée).
- Risque : faible ; graphique vide si le serveur n'a pas tourné avant (rien en base).
- Préparer : laisser tourner carte et serveur plusieurs heures avant, sans remise à zéro.

#### N. Photo à la demande (P7.6)
- Déclencher : bouton « Photo » (surveillance inactive, carte en ligne) → vignette → agrandie, « Reprendre ».
- Durée : 10 s au moins entre deux demandes ; attente maximale 20 s [code] ; envoi 1,2 à 1,8 s [suivi].
- Risque : faible.
- Préparer : rien ; utile pour cadrer la caméra.

#### O. Veille de l'écran et mode environnement (F16, F17)
- Déclencher : « Paramètres » → « Mode respect de l'environnement » → Enregistrer ; l'écran s'éteint après 5 s sans appui, feuille verte dans le pied ; un appui réveille.
- Durée : 5 s [code].
- Risque : faible.
- Préparer : le désactiver ensuite (sinon l'écran s'éteint pendant la démo).

#### P. Accès depuis un autre réseau (N12)
- Déclencher : URL Funnel sur un téléphone en 4G (Wi-Fi coupé), connexion, puis une commande (activer ou photo).
- Durée : non mesurée.
- Risque : moyen : dépend d'Internet et de Tailscale ; configuration de la démo (PC sur le partage du même iPhone) non vérifiée.
- Préparer : URL ouverte et connectée à l'avance ; Funnel actif.

#### Q. Trafic MQTT en direct (lancement)
- Déclencher : panneau « Trafic » : chaque message avec l'heure, le sens (carte → serveur, serveur → carte) et un résumé ; un PIN s'affiche « PIN **** ».
- Durée : en continu.
- Risque : faible.
- Préparer : `launch/start.ps1`.

#### R. Démonstrations de sécurité
Commandes non exécutées par Claude Code, résultats attendus d'après le code et le suivi :
- Broker sans mot de passe (P2.2) : depuis `docker/`, `docker compose exec mosquitto mosquitto_pub -t cypherhome/test -m test` → refus « not authorised ».
- API sans session (P5.3) : `curl.exe -i http://localhost:8000/api/status` → `401`.
- Fausse photo à la demande (P7.6) : `curl.exe -i -X POST "http://localhost:8000/upload?kind=manual" --data-binary "@docs\tests\photo.jpg"` → `400`, ligne `[upload] photo manual refusee` dans la fenêtre Serveur. Ne pas utiliser `kind=arming` ou `kind=detection` : l'image serait enregistrée et rattachée à un événement.
- Mesure invalide (P5.2) : `mosquitto_pub` avec le compte serveur et une température de 200 → ligne `[measures] rejete` ; le mot de passe tapé reste dans l'historique de PowerShell.
- Sous PowerShell 5.1, `curl` est un alias d'`Invoke-WebRequest` : écrire `curl.exe`.

#### S. Batterie (N7, D14)
- Déclencher : USB-C débranché, batterie raccordée, DS12A sur ON ; pastille « N % » dans l'en-tête, fenêtre « Batterie » (état, tension, courbe).
- Durée : non mesurée.
- Risque : élevé : jauge à 0 % le 2026-12-09, charge effective non mesurée, présence de la batterie dans le boîtier non vérifiée. Ne jamais brancher USB-C et batterie ensemble.
- Préparer : batterie chargée et vérifiée avant.

---

## 8. Schémas et visuels existants

| Fichier | Contenu | État |
|---|---|---|
| `hardware/kicad/cypher-home.pdf` | schéma de câblage complet, une feuille A4 | régénéré le 2026-11-30 (boutons D1 à D5, BLK sur D6) ; source KiCad absente (§ 6.7) ; antérieur au retournement de la carte des boutons du 2026-12-07 : correspondance des directions (gauche, droite, haut, bas) à vérifier |
| `hardware/kicad/CypherHome.kicad_sym` | bibliothèque de 15 symboles du projet | empreintes non terminées |
| `hardware/datasheets/ST7735S.pdf` | datasheet de l'écran | |
| `docs/shield/plan_dessus.svg`, `plan_dessous.svg` | plan du shield de prototypage | projet du 2026-12-04, montage non confirmé |
| `docs/shield/schema_alimentation.svg` | chaîne batterie → MAX17048 → SunFlower → DS12A → Step-Up → VIN, et Qwiic | |
| `cad/export/assemblage.svg` | vue éclatée du boîtier (3 pièces, vis, inserts, charnière) | |
| `cad/export/front_panel.svg`, `frame.svg`, `back_panel.svg`, `test_plate.svg` | vues des pièces | |
| `cad/export/*.stl`, `*.step` | face avant, cadre, fond, plaque de test, tourniquet | exportés le 2026-12-04, après la plaque de test ; prise en compte des corrections demandées : non vérifiée |
| `docs/tests/photo.jpg` | photo de test de la caméra (P1.1) | |
| `docs/tests/cablage_prototype.jpg` | prototype câblé (P3.3) | |
| `docs/tests/essai_ensemble.jpg` | essai d'ensemble sur breadboard (P1.7) | remplacée le 2026-11-30 |
| `docs/tests/self_test_capture.txt` | sortie série complète du self-test (SSID masqué) | 2026-11-20, avant l'écran de progression et la jauge |
| `docs/maquette/*.dc.html` | maquettes du dashboard (PC et iPhone, 12 écrans) | valeurs fictives ; à ouvrir dans un navigateur |
| `docs/interface/maquette_ecran.html` | maquette de l'interface de l'écran | |
| `server/dashboard/apple-touch-icon.png` | logo (180 × 180) | |
| `docs/E200_CypherHome_CC.pdf`, `docs/E200_CypherHome_BC.pdf` | cahier des charges, bon de commande | |

**Absent du dépôt** : captures d'écran du vrai dashboard ; photos du boîtier monté (« non jugées nécessaires », P9.2) ; vidéo du scénario d'intrusion (livrable de P8.1) ; schéma d'architecture logicielle sous forme d'image ; photo du montage batterie.
