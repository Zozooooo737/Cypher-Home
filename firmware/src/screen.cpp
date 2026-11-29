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

static Adafruit_GFX &s_gfx = display_gfx();
static int8_t s_online;
static int8_t s_armed;
static int16_t s_minute;
static uint8_t s_tile_states[CONFIG_PARAM_COUNT];
static char s_tile_values[CONFIG_PARAM_COUNT][8];
static char s_footer[28];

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
    s_gfx.fillRect(20, 96, filled, 5, COL_BLUE);
    s_gfx.fillRect(20 + filled, 96, 120 - filled, 5, COL_CARD);
    s_gfx.fillRect(0, 106, 160, 10, COL_BG);
    if (label != nullptr) {
        char text[16];
        snprintf(text, sizeof(text), "%s...", label);
        screen_text_center(108, 1, COL_MUTED, text);
    }
}

void screen_idle() {
    s_gfx.fillScreen(COL_BG);
    s_gfx.fillRect(0, 0, 160, 13, COL_CARD);
    s_gfx.fillRect(0, 13, 160, 1, COL_BORDER);
    s_gfx.fillRect(0, 113, 160, 15, COL_CARD);
    s_gfx.fillRect(0, 113, 160, 1, COL_BORDER);
    s_online = -1;
    s_armed = -1;
    s_minute = -2;
    memset(s_tile_states, 0xFF, sizeof(s_tile_states));
    s_footer[0] = '\0';
}

void screen_header(bool online, bool armed, int16_t minute) {
    if (online != s_online) {
        s_online = online;
        s_gfx.fillRect(3, 3, 68, 8, COL_CARD);
        s_gfx.fillRect(3, 4, 5, 5, online ? COL_OK : COL_OFF);
        screen_text(11, 3, 1, online ? COL_TEXT : COL_CRIT, online ? "En ligne" : "Hors ligne");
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

void screen_tile(uint8_t param, const char *value, State state) {
    const Tile &tile = TILES[param];
    bool full = state != s_tile_states[param];
    if (!full && strcmp(value, s_tile_values[param]) == 0) {
        return;
    }
    if (full) {
        const StateStyle &style = STATE_STYLES[state];
        uint16_t border = state == STATE_CRITICAL ? COL_CRIT : COL_BORDER;
        s_gfx.fillRect(tile.x, tile.y, 78, 46, COL_CARD);
        s_gfx.drawRect(tile.x, tile.y, 78, 46, border);
        if (state == STATE_CRITICAL) {
            s_gfx.drawRect(tile.x + 1, tile.y + 1, 76, 44, border);
        }
        s_gfx.fillRect(tile.x, tile.y, 3, 46, tile.color);
        screen_text(tile.x + 7, tile.y + 4, 1, COL_MUTED, tile.label);
        s_gfx.fillRect(tile.x + 7, tile.y + 37, 5, 5, style.color);
        screen_text(tile.x + 15, tile.y + 36, 1, style.color, style.text);
    } else {
        s_gfx.fillRect(tile.x + 7, tile.y + 18, 69, 16, COL_CARD);
    }
    screen_text(tile.x + 7, tile.y + 18, 2, COL_TEXT, value);
    screen_text(tile.x + 9 + strlen(value) * 12, tile.y + 25, 1, COL_MUTED, tile.unit);
    s_tile_states[param] = state;
    snprintf(s_tile_values[param], sizeof(s_tile_values[param]), "%s", value);
}

void screen_footer(const char *text) {
    if (strcmp(text, s_footer) == 0) {
        return;
    }
    snprintf(s_footer, sizeof(s_footer), "%s", text);
    s_gfx.fillRect(0, 114, 160, 14, COL_CARD);
    screen_text(4, 117, 1, COL_MUTED, text);
}
