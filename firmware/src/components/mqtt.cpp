#include <Arduino.h>
#include <WiFiS3.h>
#include <ArduinoMqttClient.h>

#include "mqtt.h"
#include "wifi.h"
#include "config.h"
#include "secrets.h"
#include "self_test.h"
#include "board_config.h"
#include "surveillance.h"
#include "ui.h"

constexpr char TEST_TOPIC[] = "cypherhome/test";
constexpr char CONFIG_TOPIC[] = "cypherhome/config";
constexpr char STATE_TOPIC[] = "cypherhome/state";
constexpr char STATUS_TOPIC[] = "cypherhome/status";
constexpr char PIN_TOPIC[] = "cypherhome/pin";
constexpr char COMMAND_TOPIC[] = "cypherhome/command";
constexpr char STATUS_ONLINE[] = "online";
constexpr char STATUS_OFFLINE[] = "offline";

static WiFiClient s_wifi_client;
static MqttClient s_mqtt_client(s_wifi_client);

static unsigned long s_connect_ms = 0;
static unsigned long s_last_attempt_ms = 0;

static bool mqtt_send(const char *topic, const char *payload, bool retain, uint8_t qos) {
    s_mqtt_client.beginMessage(topic, strlen(payload), retain, qos);
    s_mqtt_client.print(payload);
    return s_mqtt_client.endMessage();
}

static void mqtt_on_message(int size) {
    if (s_mqtt_client.messageTopic() == CONFIG_TOPIC) {
        board_config_receive(s_mqtt_client, size);
    } else if (s_mqtt_client.messageTopic() == STATE_TOPIC) {
        surveillance_receive(s_mqtt_client, size);
    } else if (s_mqtt_client.messageTopic() == PIN_TOPIC) {
        ui_pin_receive(s_mqtt_client, size);
    } else if (s_mqtt_client.messageTopic() == COMMAND_TOPIC) {
        surveillance_command(s_mqtt_client, size);
    }
}

bool mqtt_setup() {
    unsigned long start_ms = millis();
    s_mqtt_client.setId(MQTT_CLIENT_ID);
    s_mqtt_client.setUsernamePassword(MQTT_USERNAME, MQTT_PASSWORD);
    s_mqtt_client.setConnectionTimeout(MQTT_CONNECT_TIMEOUT_MS);
    s_mqtt_client.setKeepAliveInterval(MQTT_KEEP_ALIVE_MS);
    s_mqtt_client.beginWill(STATUS_TOPIC, strlen(STATUS_OFFLINE), true, 1);
    s_mqtt_client.print(STATUS_OFFLINE);
    s_mqtt_client.endWill();
    s_mqtt_client.onMessage(mqtt_on_message);
    if (!s_mqtt_client.connect(MQTT_BROKER_IP, MQTT_BROKER_PORT)) {
        return false;
    }
    s_connect_ms = millis() - start_ms;
    return mqtt_send(STATUS_TOPIC, STATUS_ONLINE, true, 1) && s_mqtt_client.subscribe(CONFIG_TOPIC) && s_mqtt_client.subscribe(STATE_TOPIC) &&
           s_mqtt_client.subscribe(PIN_TOPIC) && s_mqtt_client.subscribe(COMMAND_TOPIC);
}

void mqtt_poll() {
    s_mqtt_client.poll();
}

void mqtt_loop(bool reconnect) {
    mqtt_poll();
    if (!reconnect || s_mqtt_client.connected() || millis() - s_last_attempt_ms < MQTT_RECONNECT_INTERVAL_MS) {
        return;
    }
    s_last_attempt_ms = millis();
    if (!wifi_connected()) {
        bool wifi_ok = wifi_setup(1);
        self_test_print("wifi", "reconnexion", wifi_ok ? "OK" : "KO");
        if (!wifi_ok) {
            return;
        }
    }
    char result[16] = "OK";
    if (!mqtt_setup()) {
        snprintf(result, sizeof(result), "KO (%d)", s_mqtt_client.connectError());
    }
    self_test_print("mqtt", "reconnexion", result);
}

bool mqtt_publish(const char *topic, const char *payload) {
    return s_mqtt_client.connected() && mqtt_send(topic, payload, false, 0);
}

bool mqtt_connected() {
    return s_mqtt_client.connected();
}

bool mqtt_test() {
    char payload[40];
    snprintf(payload, sizeof(payload), "bonjour de la carte, %lu s", millis() / 1000);
    if (!(s_mqtt_client.connected() || mqtt_setup()) || !mqtt_publish(TEST_TOPIC, payload)) {
        Serial.println("[mqtt] KO");
        char code[8];
        snprintf(code, sizeof(code), "%d", s_mqtt_client.connectError());
        self_test_print("mqtt", "code erreur", code);
        return false;
    }

    char broker[24];
    snprintf(broker, sizeof(broker), "%s:%u", MQTT_BROKER_IP, MQTT_BROKER_PORT);
    self_test_print("mqtt", "broker", broker);
    self_test_print("mqtt", "connexion", s_connect_ms, "ms");
    self_test_print("mqtt", "sujet", TEST_TOPIC);
    self_test_print("mqtt", "message", payload);
    return true;
}
