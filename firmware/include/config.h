#pragma once
#include <Arduino.h>

constexpr uint32_t SERIAL_BAUD = 460800;


// Résolution du JPEG : copier une des constantes ci-dessous.
// #define et non constexpr : la valeur vient de la bibliothèque ArduCAM, incluse seulement dans camera.cpp.
// OV5642_320x240, OV5642_640x480, OV5642_1024x768, OV5642_1280x960, OV5642_1600x1200, OV5642_2048x1536, OV5642_2592x1944
// OV5642_1920x1080 existe dans la bibliothèque mais n'y est pas implémentée : ne pas l'utiliser.
#define CAMERA_RESOLUTION OV5642_640x480

constexpr uint32_t CAMERA_SPI_FREQUENCY_HZ = 4000000;

// Détection de présence (D11) : résolution des petits JPEG comparés (même liste que ci-dessus) et période des captures.
#define PRESENCE_RESOLUTION OV5642_320x240
constexpr unsigned long PRESENCE_PERIOD_MS = 1000;

// Détection : écart de taille avec la capture précédente, en valeur absolue, au-dessus duquel une présence est détectée.
// 200 octets d'après le banc du 2026-11-28 (pièce vide : ±50) ; à régler sur le lieu de la démo (premier essai : 150).
constexpr uint32_t PRESENCE_THRESHOLD_BYTES = 200;

// Détection : captures ignorées après l'armement, le temps que l'exposition se règle.
constexpr uint8_t PRESENCE_SKIPPED_CAPTURES = 3;

// Surveillance : bip court à chaque seconde du délai de 10 s, puis son continu pendant l'intrusion (2000 Hz : fréquence du self-test).
constexpr unsigned int SURVEILLANCE_BEEP_HZ = 2000;
constexpr unsigned long SURVEILLANCE_BEEP_MS = 100;
constexpr unsigned int SURVEILLANCE_ALARM_HZ = 2000;

// Sons joués une fois : changement d'état confirmé d'un paramètre, activation et désactivation de la surveillance.
// Suites de notes {fréquence en Hz, durée en ms} terminées par {0, 0} ; une fréquence de 0 est un silence.
// Retour à conforme : arpège montant do, mi, sol ; critique -> hors tolérance : deux notes montantes ;
// conforme -> hors tolérance : deux notes descendantes ; -> critique : trois bips aigus ; activation : sol puis do aigu ;
// désactivation (PIN juste, neutralisation comprise) : do aigu puis sol ; alerte fumée (P6.2) : trois alternances aiguë, grave
// (fin de l'alerte : SOUND_BACK_OK).
constexpr uint16_t SOUND_BACK_OK[][2] = {{1047, 90}, {1319, 90}, {1568, 180}, {0, 0}};
constexpr uint16_t SOUND_LESS_CRITICAL[][2] = {{988, 150}, {1319, 200}, {0, 0}};
constexpr uint16_t SOUND_OUT[][2] = {{1319, 150}, {988, 300}, {0, 0}};
constexpr uint16_t SOUND_CRITICAL[][2] = {{2637, 70}, {0, 50}, {2637, 70}, {0, 50}, {2637, 70}, {0, 0}};
constexpr uint16_t SOUND_ARMED[][2] = {{1568, 100}, {2093, 250}, {0, 0}};
constexpr uint16_t SOUND_DISARMED[][2] = {{2093, 100}, {1568, 250}, {0, 0}};
constexpr uint16_t SOUND_SMOKE[][2] = {{2349, 150}, {1760, 150}, {2349, 150}, {1760, 150}, {2349, 150}, {1760, 300}, {0, 0}};


// BME680 : adresse I2C (SDO relié à GND)
constexpr uint8_t BME680_I2C_ADDRESS = 0x76;

// Correction de la chaleur interne du boîtier : écart stabilisé de +2,4 C mesuré le 2026-12-09 (USB-C, boîte fermée,
// 3 essais de 30 à 45 min contre un thermomètre extérieur). Valeur trop basse pendant les ~35 min après la mise sous tension.
constexpr float BME680_TEMPERATURE_OFFSET_C = -2.4f;

// Qualité de l'air (P6.8) : résistance du gaz en air propre, qui vaut 100 % ; indice = 100 × gas_ohm / GAS_REF_OHM,
// plafonné à 100. Médiane d'une minute de gas_ohm mesurée le 2026-11-29 (procédure de P6.8).
constexpr float GAS_REF_OHM = 462823.0f;


// MQ-2 : préchauffage tiré du démarrage à froid du 2026-11-08 (P1.3) ; aucune alerte avant MQ2_PREHEAT_S depuis la mise sous tension.
constexpr uint32_t MQ2_PREHEAT_S = 300;

// Alerte au-dessus de mq2_alert (config reçue) sur N échantillons consécutifs ; fin sous mq2_release.
constexpr uint8_t MQ2_ALERT_CONFIRM_SAMPLES = 2;


// Écran ST7735S 128x160 : variante d'initialisation de la bibliothèque Adafruit ST7735.
// #define et non constexpr : la valeur vient de la bibliothèque, incluse seulement dans display.cpp.
// Variantes 128x160 : INITR_BLACKTAB, INITR_GREENTAB, INITR_REDTAB
#define DISPLAY_INIT_VARIANT INITR_BLACKTAB

// Fréquence SPI de l'écran après l'initialisation (la bibliothèque envoie l'initialisation à sa vitesse par défaut).
constexpr uint32_t DISPLAY_SPI_FREQUENCY_HZ = 4000000;

// Début de la zone visible dans la mémoire du contrôleur, en colonnes et lignes du portrait (rotation 0).
// Constat du 2026-11-08 : avec 0 et 0, affichage décalé de 1 pixel à gauche et en haut.
// En rotation 1 et 3, la bibliothèque applique le décalage de colonne en vertical et celui de ligne en horizontal.
constexpr int8_t DISPLAY_COL_OFFSET = 2;
constexpr int8_t DISPLAY_ROW_OFFSET = 1;

// Orientation : 0 ou 2 = portrait 128x160 ; 1 ou 3 = paysage 160x128 (changer 1 <-> 3 si l'image est à l'envers).
constexpr uint8_t DISPLAY_ROTATION = 1;

// Rétroéclairage (BLK, PWM sur D6, transistor du module) : 0 = éteint, 255 = normal ; veille « dim » réglée à l'œil.
constexpr uint8_t DISPLAY_BRIGHTNESS_ON = 255;
constexpr uint8_t DISPLAY_BRIGHTNESS_DIM = 16;

// Interface de l'écran (docs/interface/ecran.md) : couleurs RGB565, utilisées telles quelles (variante INITR_BLACKTAB).
constexpr uint16_t COL_BG = 0x0882;
constexpr uint16_t COL_CARD = 0x10C4;
constexpr uint16_t COL_BORDER = 0x2166;
constexpr uint16_t COL_SELECT = 0x31A7;
constexpr uint16_t COL_TEXT = 0xE77E;
constexpr uint16_t COL_TEXT2 = 0xCE9B;
constexpr uint16_t COL_MUTED = 0x8CB3;
constexpr uint16_t COL_OFF = 0x6BB0;
constexpr uint16_t COL_BLUE = 0x1B7D;
constexpr uint16_t COL_LOGO = 0x3C5F;
constexpr uint16_t COL_TEMP = 0xFBCE;
constexpr uint16_t COL_HUM = 0x5D3F;
constexpr uint16_t COL_AIR = 0xE588;
constexpr uint16_t COL_PRES = 0xBC7F;
constexpr uint16_t COL_SURV = 0xF447;
constexpr uint16_t COL_OK = 0x562A;
constexpr uint16_t COL_OUT = 0xFD82;
constexpr uint16_t COL_CRIT = 0xFB4D;
constexpr uint16_t COL_CRIT_FILL = 0xB165;

// Interface : durée du logo seul (E1) avant la barre du self-test (E2).
constexpr unsigned long UI_BOOT_LOGO_MS = 1000;
// Interface : durée de la ligne « KO: ... » sous la barre du self-test (E2) quand au moins un test a échoué.
constexpr unsigned long UI_BOOT_KO_MS = 3000;

// Interface : heure affichée = UTC + 1 h fixe (pas d'heure d'été).
constexpr long UI_UTC_OFFSET_S = 3600;

// Interface : appui long du centre (un appui plus court est un appui court), barre de maintien affichée seulement après
// UI_HOLD_SHOW_MS ; délai sans appui au-delà duquel la sélection d'une tuile disparaît (E4) ; délai sans appui au-delà
// duquel la désactivation (E12) et le réglage de la consigne (E5) sont abandonnés et un écran PIN laisse reprendre la
// reconnexion MQTT ; attente de l'état après l'envoi de arm (E7).
constexpr unsigned long UI_LONG_PRESS_MS = 2000;
constexpr unsigned long UI_HOLD_SHOW_MS = 300;
constexpr unsigned long UI_SELECT_TIMEOUT_MS = 10000;
constexpr unsigned long UI_EDIT_TIMEOUT_MS = 15000;
constexpr unsigned long UI_ARM_WAIT_MS = 5000;

// Interface (veille, P6.6) : délai sans appui du mode « respect de l'environnement », écran éteint.
constexpr unsigned long UI_ECO_SLEEP_S = 5;

// Interface (PIN) : affichage de « Code refusé », attente d'une réponse au PIN envoyé, et durée du délai affichée par le
// compte à rebours (celle du serveur : DELAY_SECONDS de server/surveillance.py).
constexpr unsigned long UI_PIN_REJECT_MS = 2000;
constexpr unsigned long UI_PIN_REPLY_MS = 3000;
constexpr long UI_DELAY_S = 10;

// Interface (PIN) : retard ajouté au compte à rebours pour suivre celui du dashboard (rafraîchi chaque seconde, arrondi
// au-dessus) ; constaté le 2026-11-30 : compté depuis la publication de presence_detected, l'écran avait 1 s d'avance.
constexpr long UI_DELAY_LAG_S = 1;

// Interface (réglage de la consigne, E5) : pas des touches haut et bas, et plages acceptées par le serveur (P5.2 ; gaz =
// indice de qualité de l'air de 0 à 100 %), dans l'ordre de board_config.h : température, humidité, pression, gaz.
constexpr float UI_STEP_TEMP = 0.5f;
constexpr float UI_STEP_HUM = 1;
constexpr float UI_STEP_GAS = 5;
constexpr float UI_STEP_PRES = 1;
constexpr float UI_SETPOINT_RANGES[4][2] = {{-40, 85}, {0, 100}, {300, 1100}, {0, 100}};


// Boutons : durée pendant laquelle une lecture doit rester stable pour être prise en compte (anti-rebond).
constexpr unsigned long BUTTONS_DEBOUNCE_MS = 20;

// Wi-Fi : délai maximal d'une tentative de connexion et nombre de tentatives.
constexpr unsigned long WIFI_CONNECT_TIMEOUT_MS = 10000;
constexpr uint8_t WIFI_CONNECT_ATTEMPTS = 3;

// MQTT : port du broker sur le PC (1883 = port standard de MQTT sans chiffrement).
constexpr uint16_t MQTT_BROKER_PORT = 1883;

// MQTT : identifiant de la carte auprès du broker (deux clients de même identifiant se déconnectent l'un l'autre).
constexpr char MQTT_CLIENT_ID[] = "cypherhome-board";

// MQTT : keep-alive (carte jugée hors ligne par le broker après 1,5 fois ce délai sans échange, soit environ 30 s)
// et délai minimal entre deux tentatives de reconnexion.
constexpr unsigned long MQTT_KEEP_ALIVE_MS = 20000;
constexpr unsigned long MQTT_RECONNECT_INTERVAL_MS = 30000;

// Mesures : période de lecture du BME680 et du MQ-2 et de publication sur cypherhome/measures.
constexpr unsigned long MEASURE_PERIOD_MS = 5000;

// MQTT : délai maximal d'attente de la réponse du broker (CONNACK) à la connexion.
constexpr unsigned long MQTT_CONNECT_TIMEOUT_MS = 5000;

// HTTP : port et chemin du serveur de réception sur le PC (server/main.py), complété par le type de photo :
// arming (activation), detection, manual (photo à la demande), test (photo du self-test contrôlée, non enregistrée).
constexpr uint16_t HTTP_SERVER_PORT = 8000;
constexpr char HTTP_UPLOAD_PATH[] = "/upload?kind=";

// HTTP : délais maximaux de connexion au serveur et d'attente de sa réponse.
constexpr unsigned long HTTP_CONNECT_TIMEOUT_MS = 5000;
constexpr unsigned long HTTP_RESPONSE_TIMEOUT_MS = 5000;

// HTTP : taille des blocs du corps envoyés au module Wi-Fi (ESP32-S3) ; un bloc = une commande au module.
constexpr size_t HTTP_BLOCK_BYTES = 2048;
