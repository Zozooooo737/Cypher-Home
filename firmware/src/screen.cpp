#include <Arduino.h>

#include "screen.h"
#include "config.h"
#include "board_config.h"
#include "components/display.h"

struct Tile {
    int16_t x;
    int16_t y;
    uint16_t color;
    const char *label;
    const char *unit;
};

struct StateStyle {
    const char *text;
    uint16_t color;
};

constexpr Tile TILES[CONFIG_PARAM_COUNT] = {
    {1, 16, COL_TEMP, "Temp.", "\xF8" "C"},
    {81, 16, COL_HUM, "Humidit\x82", "%"},
    {81, 64, COL_PRES, "Pression", "hPa"},
    {1, 64, COL_AIR, "Air", "%"},
};

constexpr StateStyle STATE_STYLES[] = {
    {"Sans cons.", COL_OFF}, {"OK", COL_OK}, {"Hors tol.", COL_OUT}, {"Critique", COL_CRIT}};

constexpr const char *EDIT_TITLES[CONFIG_PARAM_COUNT] = {
    "Temp\x82rature \xFA consigne", "Humidit\x82 \xFA consigne", "Pression \xFA consigne", "Qualit\x82 air \xFA consigne"};

constexpr int16_t HOLD_STEP_PX = 8;

static Adafruit_GFX &s_gfx = display_gfx();
static int8_t s_online;
static int16_t s_battery_pct;
static int8_t s_armed;
static int16_t s_minute;
static uint8_t s_tile_states[CONFIG_PARAM_COUNT];
static char s_tile_values[CONFIG_PARAM_COUNT][8];
static bool s_tile_selected[CONFIG_PARAM_COUNT];
static char s_edit_value[8];
static char s_footer[28];
static int16_t s_hold_width = -1;
static int8_t s_eco = -1;
static int16_t s_countdown;
static int16_t s_lock_seconds;
static int32_t s_smoke_value;
static int8_t s_smoke_banner;

static void screen_text(int16_t x, int16_t y, uint8_t size, uint16_t color, const char *text) {
    s_gfx.setCursor(x, y);
    s_gfx.setTextSize(size);
    s_gfx.setTextColor(color);
    s_gfx.print(text);
}

static void screen_text_center(int16_t y, uint8_t size, uint16_t color, const char *text) {
    screen_text(80 - static_cast<int16_t>(strlen(text)) * 3 * size, y, size, color, text);
}

static void screen_thick_line(int16_t x0, int16_t y0, int16_t x1, int16_t y1) {
    int16_t steps = max(abs(x1 - x0), abs(y1 - y0));
    for (int16_t i = 0; i <= steps; i++) {
        s_gfx.fillCircle(x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps, 2, COL_LOGO);
    }
}

static void screen_header_frame() {
    s_gfx.fillRect(0, 0, 160, 13, COL_CARD);
    s_gfx.fillRect(0, 13, 160, 1, COL_BORDER);
    s_online = -1;
    s_battery_pct = -2;
    s_armed = -1;
    s_minute = -2;
}

void screen_boot_logo() {
    s_gfx.fillScreen(COL_BG);
    screen_thick_line(61, 54, 61, 30);
    screen_thick_line(61, 30, 80, 12);
    screen_thick_line(80, 12, 99, 30);
    screen_thick_line(99, 30, 99, 54);
    screen_thick_line(99, 54, 61, 54);
    s_gfx.fillCircle(80, 33, 7, COL_LOGO);
    s_gfx.fillCircle(80, 33, 3, COL_BG);
    s_gfx.fillRoundRect(78, 38, 4, 9, 2, COL_LOGO);
    screen_text_center(68, 2, COL_TEXT, "Cypher Home");
}

void screen_boot_progress(uint8_t done, uint8_t total, const char *label) {
    int16_t filled = 120 * done / total;
    s_gfx.fillRect(20, 90, filled, 5, COL_BLUE);
    s_gfx.fillRect(20 + filled, 90, 120 - filled, 5, COL_CARD);
    s_gfx.fillRect(0, 100, 160, 10, COL_BG);
    if (label != nullptr) {
        char text[16];
        snprintf(text, sizeof(text), "%s...", label);
        screen_text_center(102, 1, COL_MUTED, text);
    }
    for (uint8_t i = done; i < total; i++) {
        s_gfx.fillCircle(30 + 10 * i, 121, 2, COL_OFF);
    }
}

void screen_boot_result(uint8_t index, bool ok) {
    s_gfx.fillCircle(30 + 10 * index, 121, 2, ok ? COL_OK : COL_CRIT);
}

void screen_boot_failures(const char *text) {
    screen_text_center(102, 1, COL_CRIT, text);
}

void screen_idle() {
    s_gfx.fillScreen(COL_BG);
    screen_header_frame();
    memset(s_tile_states, 0xFF, sizeof(s_tile_states));
    s_footer[0] = '\0';
}

void screen_header(bool online, int8_t battery_pct, bool armed, int16_t minute) {
    if (online != s_online) {
        s_online = online;
        s_gfx.fillRect(3, 4, 5, 5, online ? COL_OK : COL_CRIT);
    }
    if (battery_pct != s_battery_pct) {
        s_battery_pct = battery_pct;
        s_gfx.fillRect(11, 3, 60, 8, COL_CARD);
        if (battery_pct >= 0) {
            char text[5];
            snprintf(text, sizeof(text), "%d%%", battery_pct);
            screen_text(11, 3, 1, COL_TEXT, text);
        }
    }
    if (armed != s_armed) {
        s_armed = armed;
        s_gfx.fillRect(82, 2, 40, 9, armed ? COL_SURV : COL_CARD);
        if (armed) {
            screen_text(85, 3, 1, COL_BG, "ARM\x90" "E");
        }
    }
    if (minute != s_minute) {
        s_minute = minute;
        char text[6] = "--:--";
        if (minute >= 0) {
            snprintf(text, sizeof(text), "%02d:%02d", minute / 60, minute % 60);
        }
        s_gfx.fillRect(128, 3, 30, 8, COL_CARD);
        screen_text(128, 3, 1, COL_MUTED, text);
    }
}

void screen_tile(uint8_t param, const char *value, State state, bool selected) {
    const Tile &tile = TILES[param];
    bool full = state != s_tile_states[param] || selected != s_tile_selected[param];
    if (!full && strcmp(value, s_tile_values[param]) == 0) {
        return;
    }
    uint16_t background = selected ? COL_SELECT : COL_CARD;
    if (full) {
        const StateStyle &style = STATE_STYLES[state];
        uint16_t border = selected ? COL_TEXT : state == STATE_CRITICAL ? COL_CRIT : COL_BORDER;
        s_gfx.fillRect(tile.x, tile.y, 78, 46, background);
        s_gfx.drawRect(tile.x, tile.y, 78, 46, border);
        if (selected || state == STATE_CRITICAL) {
            s_gfx.drawRect(tile.x + 1, tile.y + 1, 76, 44, border);
        }
        s_gfx.fillRect(tile.x, tile.y, 3, 46, tile.color);
        screen_text(tile.x + 7, tile.y + 4, 1, COL_MUTED, tile.label);
        s_gfx.fillRect(tile.x + 7, tile.y + 37, 5, 5, style.color);
        screen_text(tile.x + 15, tile.y + 36, 1, style.color, style.text);
    } else {
        s_gfx.fillRect(tile.x + 7, tile.y + 18, 69, 16, background);
    }
    screen_text(tile.x + 7, tile.y + 18, 2, COL_TEXT, value);
    screen_text(tile.x + 9 + strlen(value) * 12, tile.y + 25, 1, COL_MUTED, tile.unit);
    s_tile_states[param] = state;
    s_tile_selected[param] = selected;
    snprintf(s_tile_values[param], sizeof(s_tile_values[param]), "%s", value);
}

void screen_footer(const char *text, uint16_t color) {
    if (strcmp(text, s_footer) == 0) {
        return;
    }
    snprintf(s_footer, sizeof(s_footer), "%s", text);
    s_gfx.fillRect(0, 113, 160, 1, COL_BORDER);
    s_gfx.fillRect(0, 114, 160, 14, COL_CARD);
    screen_text(4, 117, 1, color, text);
    s_hold_width = -1;
    s_eco = -1;
}

void screen_eco(bool on) {
    if (on == s_eco) {
        return;
    }
    s_eco = on;
    s_gfx.fillRect(148, 115, 11, 11, COL_CARD);
    if (on) {
        s_gfx.fillCircle(152, 121, 3, COL_OK);
        s_gfx.fillTriangle(152, 118, 157, 116, 155, 121, COL_OK);
        s_gfx.drawLine(149, 124, 156, 117, COL_CARD);
    }
}

void screen_blank() {
    s_gfx.fillScreen(0x0000);
}

void screen_hold(int16_t width, bool disarm) {
    width = width / HOLD_STEP_PX * HOLD_STEP_PX;
    if (width == s_hold_width) {
        return;
    }
    if (s_hold_width < 0) {
        s_gfx.fillRect(0, 113, 160, 15, COL_CARD);
        s_hold_width = 0;
    }
    s_gfx.fillRect(s_hold_width, 113, width - s_hold_width, 15, COL_SURV);
    s_hold_width = width;
    s_footer[0] = '\0';
    screen_text(4, 117, 1, width > 88 ? COL_BG : COL_TEXT, disarm ? "Maintenir pour d\x82sarmer" : "Maintenir pour armer");
}

void screen_edit(uint8_t param) {
    const char validate[] = "\x07 valider";
    s_gfx.fillScreen(COL_BG);
    screen_header_frame();
    s_gfx.fillRect(1, 16, 158, 95, COL_CARD);
    s_gfx.drawRect(1, 16, 158, 95, COL_BORDER);
    s_gfx.fillRect(1, 16, 3, 95, TILES[param].color);
    screen_text(10, 21, 1, COL_MUTED, EDIT_TITLES[param]);
    screen_text_center(35, 1, COL_MUTED, "\x1E");
    screen_text_center(75, 1, COL_MUTED, "\x1F");
    s_gfx.fillRect(0, 113, 160, 1, COL_BORDER);
    s_gfx.fillRect(0, 114, 160, 14, COL_CARD);
    screen_text(4, 117, 1, COL_MUTED, "\x1B annuler");
    screen_text(156 - static_cast<int16_t>(strlen(validate)) * 6, 117, 1, COL_TEXT, validate);
    s_edit_value[0] = '\0';
}

void screen_edit_value(uint8_t param, const char *value, const char *low, const char *high) {
    if (strcmp(value, s_edit_value) == 0) {
        return;
    }
    snprintf(s_edit_value, sizeof(s_edit_value), "%s", value);
    char text[24];
    snprintf(text, sizeof(text), "%s%s", value, TILES[param].unit);
    s_gfx.fillRect(4, 47, 154, 24, COL_CARD);
    screen_text_center(47, 3, COL_TEXT, text);
    snprintf(text, sizeof(text), "Conforme %s \x85 %s", low, high);
    s_gfx.fillRect(4, 91, 154, 8, COL_CARD);
    screen_text_center(91, 1, COL_OK, text);
}

void screen_pin(bool intrusion) {
    s_gfx.fillScreen(COL_BG);
    s_gfx.fillRect(0, 0, 160, 16, intrusion ? COL_CRIT_FILL : COL_SURV);
    if (intrusion) {
        screen_text_center(4, 1, COL_TEXT, "INTRUSION");
        screen_text_center(28, 3, COL_CRIT, "ALARME");
    } else {
        screen_text_center(4, 1, COL_BG, "PR\x90SENCE D\x90TECT\x90" "E");
    }
    screen_pin_entry();
    screen_text_center(104, 1, COL_MUTED, "\x18" "1 \x1A" "2 \x19" "3 \x1B" "4  \x07 OK");
    s_countdown = -1;
    s_smoke_banner = -1;
}

void screen_disarm() {
    s_gfx.fillScreen(COL_BG);
    screen_header_frame();
    screen_text_center(26, 2, COL_SURV, "D\x82sactiver");
    screen_pin_entry();
    screen_text_center(104, 1, COL_MUTED, "\x07 vide : retour");
    s_smoke_banner = -1;
}

void screen_pin_entry() {
    s_gfx.fillRect(10, 62, 140, 40, COL_BG);
    screen_text_center(62, 1, COL_MUTED, "Code PIN");
    for (uint8_t i = 0; i < 4; i++) {
        s_gfx.fillRect(28 + 28 * i, 74, 20, 20, COL_CARD);
        s_gfx.drawRect(28 + 28 * i, 74, 20, 20, COL_BORDER);
    }
    s_lock_seconds = -1;
}

void screen_pin_digit(uint8_t index) {
    s_gfx.fillRect(35 + 28 * index, 81, 6, 6, COL_TEXT);
}

void screen_countdown(uint8_t seconds) {
    if (seconds == s_countdown) {
        return;
    }
    s_countdown = seconds;
    char text[4];
    snprintf(text, sizeof(text), "%u", seconds);
    int16_t width = strlen(text) * 24;
    int16_t x = 80 - (width + 8) / 2;
    s_gfx.fillRect(30, 26, 100, 32, COL_BG);
    screen_text(x, 26, 4, COL_SURV, text);
    screen_text(x + width + 2, 43, 1, COL_SURV, "s");
}

void screen_pin_rejected() {
    s_gfx.fillRect(10, 70, 140, 28, COL_CARD);
    s_gfx.drawRect(10, 70, 140, 28, COL_CRIT);
    screen_text_center(76, 2, COL_CRIT, "Code refus\x82");
}

void screen_pin_locked(uint8_t seconds) {
    if (seconds == s_lock_seconds) {
        return;
    }
    if (s_lock_seconds < 0) {
        s_gfx.fillRect(10, 66, 140, 36, COL_CARD);
        s_gfx.drawRect(10, 66, 140, 36, COL_CRIT);
        screen_text_center(72, 1, COL_CRIT, "Trop d'essais");
    }
    s_lock_seconds = seconds;
    char text[24];
    snprintf(text, sizeof(text), "R\x82" "essaie dans %u s", seconds);
    s_gfx.fillRect(11, 86, 138, 8, COL_CARD);
    screen_text_center(86, 1, COL_TEXT, text);
}

void screen_smoke() {
    s_gfx.fillScreen(COL_CRIT_FILL);
    screen_text_center(24, 3, COL_TEXT, "FUMEE");
    for (int16_t i = 0; i < 3; i++) {
        s_gfx.drawLine(94 + i, 21, 98 + i, 16, COL_TEXT);
    }
    screen_text_center(54, 2, COL_TEXT2, "ou gaz");
    screen_text_center(110, 1, COL_TEXT2, "\x07 masquer");
    s_smoke_value = -1;
}

void screen_smoke_value(uint16_t value) {
    if (value == s_smoke_value) {
        return;
    }
    s_smoke_value = value;
    char text[16];
    snprintf(text, sizeof(text), "MQ-2 : %u", value);
    s_gfx.fillRect(0, 84, 160, 8, COL_CRIT_FILL);
    screen_text_center(84, 1, COL_TEXT2, text);
}

void screen_smoke_banner(bool on) {
    if (on == s_smoke_banner) {
        return;
    }
    s_smoke_banner = on;
    s_gfx.fillRect(0, 114, 160, 14, on ? COL_CRIT_FILL : COL_BG);
    if (on) {
        screen_text_center(117, 1, COL_TEXT, "ALERTE FUM\x90" "E");
    }
}
