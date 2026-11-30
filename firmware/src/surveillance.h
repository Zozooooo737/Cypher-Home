#pragma once
#include <Arduino.h>

// Phase d'alarme reçue sur cypherhome/state
enum Phase : uint8_t { PHASE_IDLE, PHASE_DELAY, PHASE_INTRUSION, PHASE_COUNT };

// Lit et valide l'état reçu sur cypherhome/state (size octets dans payload) et l'affiche, ou affiche « rejete » et garde l'état précédent ; joue le son d'activation au passage d'inactive à active (pas au 1er état reçu après le démarrage), celui de désactivation au passage d'active à inactive
void surveillance_receive(Stream &payload, int size);

// Lit et valide une commande reçue sur cypherhome/command ({"action":"photo"} seul), ou affiche « rejete » ; surveillance active : ignorée avec une ligne série ; sinon photo à la demande prise par surveillance_loop()
void surveillance_command(Stream &payload, int size);

// true en surveillance et phase delay ou intrusion : le buzzer sert alors aux bips du délai et à l'alarme
bool surveillance_alarm_active();

// true si le dernier état reçu a la surveillance active
bool surveillance_enabled();

// Phase du dernier état reçu
Phase surveillance_phase();

// millis() de la dernière publication réussie de presence_detected (0 si aucune) : début de la minuterie du délai sur le serveur
unsigned long surveillance_detected_ms();

// LED orange fixe en surveillance, clignotante à 1 Hz avec un bip par seconde en phase delay ; son continu en phase intrusion, remplacé à la sortie par le son de désactivation s'il est en cours ; en surveillance et phase idle : détection, presence_detected publié à la 1re détection, puis plus de capture jusqu'à un état reçu en phase idle (publication en échec : captures continuées) ; au passage d'inactive à active (pas au 1er état reçu après le démarrage) : photo d'activation (kind=arming) avant la détection, prise à la fin du son d'activation ; photo de détection (kind=detection) prise après la publication de presence_detected, envoyée seulement si le 1er état suivant hors phase delay est en phase intrusion ; photo à la demande (kind=manual) après une commande acceptée, si la surveillance est toujours inactive
void surveillance_loop();
