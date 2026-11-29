#pragma once
#include <time.h>

// Se connecte au réseau de secrets.h (attempts tentatives de WIFI_CONNECT_TIMEOUT_MS au plus) ; false si échec
bool wifi_setup(uint8_t attempts);

// Indique si la carte est connectée au réseau
bool wifi_connected();

// Relance la connexion (WIFI_CONNECT_ATTEMPTS tentatives au plus) si la liaison est perdue ; false si elle n'a pas pu être rétablie
bool wifi_ensure_connected();

// Heure UTC du module Wi-Fi (NTP), en secondes depuis 1970 ; false tant qu'elle n'est pas synchronisée
bool wifi_utc(time_t &now);

// Écrit l'heure UTC du module Wi-Fi (NTP) au format 2026-11-27T18:00:00Z (21 octets avec la fin) ; false tant qu'elle n'est pas synchronisée
bool wifi_utc_iso(char *buf, size_t len);

// Test : version du firmware Wi-Fi, SSID, durée et tentatives de connexion, IP, RSSI, heure UTC et attente de l'heure, ou « [wifi] KO »
bool wifi_test();
