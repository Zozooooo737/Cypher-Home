#pragma once

// Se connecte au broker (secrets.h, config.h) avec le testament « offline » retenu, publie « online » retenu sur cypherhome/status et s'abonne à cypherhome/config, cypherhome/state, cypherhome/pin et cypherhome/command ; false si échec
bool mqtt_setup();

// Entretient la connexion ouverte (keep-alive, réception) ; à appeler au moins toutes les MQTT_KEEP_ALIVE_MS
void mqtt_poll();

// Comme mqtt_poll(), puis, si la connexion est perdue et que reconnect vaut true, une tentative (Wi-Fi compris) au plus toutes les MQTT_RECONNECT_INTERVAL_MS, avec une ligne série
void mqtt_loop(bool reconnect);

// Publie un message en QoS 0 si la connexion est ouverte, sans tenter de reconnexion ; false sinon
bool mqtt_publish(const char *topic, const char *payload);

// true si la connexion au broker est ouverte (une commande au module Wi-Fi)
bool mqtt_connected();

// Test : publie sur cypherhome/test et affiche broker, durée de connexion, sujet et message, ou « [mqtt] KO » suivi du code d'erreur
bool mqtt_test();
