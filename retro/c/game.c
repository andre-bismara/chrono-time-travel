/* Ecos do Tempo para Mega Drive, Game Boy e Game Gear.
   Criado e programado por André Bismara. */
#include "hal.h"
#include "data.h"

#ifdef PLAT_MD
#define VIEW_W 16             /* cenário inteiro (em blocos de 16x16) */
#define VIEW_H 14
#define MAP_X 4
#define UI_X 10               /* as telas de 20x18 ficam centralizadas */
#define UI_Y 5
#else
#define VIEW_W 10             /* câmera que segue a Lia */
#define VIEW_H 9
#define MAP_X 0
#define UI_X 0
#define UI_Y 0
#endif
#define CONFIRM (PAD_A | PAD_B | PAD_SELECT | PAD_START)
enum { TITLE, WALK, DIALOG, MENU, MESSAGE, ENDING };

uint8_t mode, cur_map, hx, hy, face, hp, maxhp, mp, maxmp, atk, level, potions, enemy, ehp, sel;
uint8_t flags[8];
static uint8_t seed, steps, song, text_row, text_col;

/* Wait for the next video frame. */
static void frame(void) { hal_frame(); }
/* Wait until a confirm button is pressed. */
static void wait_confirm(void) { do frame(); while (!(pressed & CONFIRM)); }
/* Change the music unless that song is already playing (0xFF = silence). */
static void play_song(uint8_t id) {
    if (song == id) return;
    song = id;
    if (id == 0xFF) music(0, 0); else music(m_songs[id], b_songs[id]);
}

/* ---------------- texto e caixas ---------------- */
/* Move the text cursor. */
static void at(uint8_t row, uint8_t col) { text_row = row; text_col = col; }
/* Write one tile and advance. */
static void putc_(uint8_t tile) { put(text_row, text_col++, tile); }
/* Print a string by id (254 = new line). */
static void print(uint8_t row, uint8_t col, uint8_t id) {
    const uint8_t *s = strings[id];
    uint8_t c;
    at(row, col);
    while ((c = *s++) != 0) {
        if (c == 254) at(text_row + 1, col); else putc_(c);
    }
}
/* Print a number from 0 to 255. */
static void number(uint8_t value) {                /* escreve onde o texto parou */
    uint8_t h = 0, t = 0;
    while (value >= 100) { value -= 100; h++; }
    while (value >= 10) { value -= 10; t++; }
    if (h) putc_(digit_tiles[h]);
    if (h || t) putc_(digit_tiles[t]);
    putc_(digit_tiles[value]);
}
/* Draw a dialogue box. */
static void box(uint8_t top) {                     /* caixa de 20x6 */
    uint8_t r, c, left, mid, right;
    for (r = 0; r < 6; r++) {
        if (r == 0) { left = box_tiles[0]; mid = box_tiles[1]; right = box_tiles[2]; }
        else if (r == 5) { left = box_tiles[5]; mid = box_tiles[6]; right = box_tiles[7]; }
        else { left = box_tiles[3]; mid = TILE_SPACE; right = box_tiles[4]; }
        put(top + r, UI_X, left);
        for (c = 1; c < 19; c++) put(top + r, UI_X + c, mid);
        put(top + r, UI_X + 19, right);
    }
}

/* ---------------- cenário ---------------- */
static const uint8_t *entity;
/* Is this entity shown, given the story flags? */
static uint8_t visible(const uint8_t *e) {
    return (!e[3] || flags[e[3]]) && (!e[4] || !flags[e[4]]);
}
/* Visible entity at a map position, if any. */
static const uint8_t *find_entity(uint8_t x, uint8_t y) {
    const uint8_t *e;
    for (e = entities[cur_map]; *e != 255; e += 6)
        if (e[1] == x && e[2] == y && visible(e)) return e;
    return 0;
}

/* Draw a 16x16 block from four tiles. */
static void metatile(uint8_t row, uint8_t col, const uint8_t *t) {
    put(row, col, t[0]); put(row, col + 1, t[1]);
    put(row + 1, col, t[2]); put(row + 1, col + 1, t[3]);
}
/* Draw a character over its ground type. */
static void sprite(uint8_t row, uint8_t col, uint8_t id, uint8_t ground) {
    metatile(row, col, &sprite_tiles[((uint16_t)id << 3) + (ground == 5 ? 4 : 0)]);
}

/* Camera position that follows the hero without leaving the map. */
static uint8_t camera(uint8_t pos, uint8_t view, uint8_t size) {
    int8_t c = pos - (view >> 1);
    if (c < 0) c = 0;
    if (c > size - view) c = size - view;
    return c;
}

/* Draw the visible map, characters and place name. */
static void draw_world(void) {
    static const uint8_t hero[4] = { S_LIA_DOWN, S_LIA_UP, S_LIA_LEFT, S_LIA_RIGHT };
    uint8_t x, y, mx, my, ground;
    uint8_t cx = camera(hx, VIEW_W, 16), cy = camera(hy, VIEW_H, 14);
    for (y = 0; y < VIEW_H; y++) {
        my = cy + y;
        for (x = 0; x < VIEW_W; x++) {
            mx = cx + x;
            ground = maps[cur_map][(my << 4) + mx];
            if (mx == hx && my == hy) sprite(y << 1, MAP_X + (x << 1), hero[face], ground);
            else if ((entity = find_entity(mx, my)) != 0) sprite(y << 1, MAP_X + (x << 1), entity[0], ground);
#ifndef PLAT_MD
            else if (y == 0) continue;              /* o nome do lugar cobre esta linha */
#endif
            else metatile(y << 1, MAP_X + (x << 1), &meta_tiles[ground << 2]);
        }
    }
#ifdef PLAT_MD
    print(0, MAP_X + 1, place_names[cur_map]);
#else
    {
        uint8_t i;
        for (i = 0; i < 40; i++) put(i / 20, i % 20, TILE_SPACE);
        print(0, 1, place_names[cur_map]);
    }
#endif
}

/* Clear the whole screen. */
static void clear_screen(void) {
    uint8_t r, c;
    for (r = 0; r < SCREEN_H; r++)
        for (c = 0; c < SCREEN_W; c++) put(r, c, 0);
}
/* Fill the title, battle and ending background. */
static void arena(void) {                          /* fundo das telas de título, batalha e final */
    uint8_t r, c;
    hal_colors(0, palettes[4], 16);
    for (r = 0; r < SCREEN_H; r += 2)
        for (c = 0; c < SCREEN_W; c += 2) metatile(r, c, &meta_tiles[0]);
}

/* Load the current map: music, colours and drawing. */
static void load_map(void) {
    play_song(SONG_VILLAGE + cur_map);
    clear_screen();
    hal_colors(0, palettes[cur_map], 16);
    draw_world();
}

/* ---------------- diálogo ---------------- */
/* Show dialogue page by page with a typing effect. */
static void say(uint8_t id, uint8_t top) {
    const uint8_t *s = strings[id];
    uint8_t c, row, col, blip = 0;
    mode = DIALOG;
    do {
        box(top);
        row = top + 1; col = UI_X + 1;
        while ((c = *s++) != 0 && c != 253) {
            if (c == 254) { row++; col = UI_X + 1; continue; }
            put(row, col++, c);
            if ((++blip & 3) == 0) effect(sfx_blip, 1);
            if (!(pad & (PAD_A | PAD_B))) frame();
        }
        put(top + 5, UI_X + 18, TILE_ARROW);
        wait_confirm();
        effect(sfx_confirm, 0);
    } while (c);
}

/* ---------------- batalha ---------------- */
#define BOX_ROW (UI_Y + 12)
/* Small pseudo-random number (0..3). */
static uint8_t random4(void) {
    seed = (seed << 1) ^ ((seed & 0x80) ? 0x1D : 0);
    return seed & 3;
}
/* Print level, HP, MP and enemy HP. */
static void status(void) {
    uint8_t c;
    for (c = 0; c < 20; c++) { put(UI_Y + 10, UI_X + c, TILE_SPACE); put(UI_Y + 11, UI_X + c, TILE_SPACE); }
    print(UI_Y + 10, UI_X + 1, T_LV); text_col++; number(level);
    print(UI_Y + 10, UI_X + 9, T_PV); text_col++; number(hp); print(text_row, text_col, T_BAR); number(maxhp);
    print(UI_Y + 11, UI_X + 9, T_PM); text_col++; number(mp); print(text_row, text_col, T_BAR); number(maxmp);
    print(UI_Y + 1, UI_X + 1, T_ENEMY); text_col++; number(ehp);
    putc_(TILE_SPACE); putc_(TILE_SPACE);
}
/* Show or hide the enemy sprites. */
static void battle_sprites(uint8_t show) {
    uint8_t r, boss = enemy == 2;
    for (r = 3; r < 7; r += 2) {
        if (r == 5 && !boss) break;
        if (show) sprite(UI_Y + r, UI_X + 9, r == 3 ? enemy_sprite[enemy] : S_BOSS2, 0);
        else metatile(UI_Y + r, UI_X + 9, &meta_tiles[0]);
    }
}
/* Show a message and wait. */
static void message(uint8_t id) {
    mode = MESSAGE;
    box(BOX_ROW);
    print(BOX_ROW + 1, UI_X + 1, id);
    wait_confirm();
}
/* Show a message with a damage value and wait. */
static void message_damage(uint8_t id, uint8_t damage) {
    mode = MESSAGE;
    box(BOX_ROW);
    print(BOX_ROW + 1, UI_X + 1, id);
    text_col++;
    number(damage);
    wait_confirm();
}

/* Battle menu; returns the chosen option. */
static uint8_t menu(void) {
    uint8_t i;
    box(BOX_ROW);
    print(BOX_ROW + 1, UI_X + 2, T_C0);
    print(BOX_ROW + 2, UI_X + 2, T_C1);
    print(BOX_ROW + 3, UI_X + 2, T_C2);
    text_col++;
    number(potions);
    mode = MENU;
    for (;;) {
        for (i = 0; i < 3; i++) put(BOX_ROW + 1 + i, UI_X + 1, i == sel ? TILE_ARROW : TILE_SPACE);
        frame();
        if ((pressed & PAD_UP) && sel) { sel--; effect(sfx_cursor, 1); }
        if ((pressed & PAD_DOWN) && sel < 2) { sel++; effect(sfx_cursor, 1); }
        if (pressed & CONFIRM) { effect(sfx_confirm, 0); return sel; }
    }
}

/* devolve 1 em caso de derrota */
/* Turn-based battle. */
static uint8_t battle(void) {
    uint8_t choice, damage, i;
    play_song(SONG_BATTLE);
    arena();
    ehp = enemy_hp[enemy];
    sel = 0;
    print(UI_Y, UI_X + 1, enemy_name[enemy]);
    sprite(UI_Y + 7, UI_X + 9, S_LIA_UP, 0);
    battle_sprites(1);
    for (;;) {
        status();
        choice = menu();
        if (choice == 2) {
            if (!potions) { message(T_NOPOT); continue; }
            potions--;
            hp = (uint8_t)(maxhp - hp) < 30 ? maxhp : hp + 30;
            status();
            effect(sfx_potion, 0);
            message(T_DRINK);
        } else {
            if (choice == 1) {
                if (mp < 4) { message(T_NOPM); continue; }
                mp -= 4;
                damage = (atk << 1) + 2 + random4();
                effect(sfx_pulse, 0);
            } else {
                damage = atk + random4();
                effect(sfx_attack, 0);
            }
            for (i = 24; i; i--) { battle_sprites(!(i & 4)); frame(); }
            battle_sprites(1);
            ehp = damage < ehp ? ehp - damage : 0;
            status();
            message_damage(choice == 1 ? T_PULSE : T_DMG, damage);
            if (!ehp) {
                level++; maxhp += 12; maxmp += 4; atk += 3;
                hp = maxhp; mp = maxmp;
                status();
                play_song(0xFF);
                effect(sfx_win, 0);
                message(T_WIN);
                load_map();
                return 0;
            }
        }
        damage = enemy_atk[enemy] + random4();
        hp = damage < hp ? hp - damage : 0;
        status();
        effect(sfx_hurt, 0);
        message_damage(T_EDMG, damage);
        if (!hp) {
            play_song(0xFF);
            effect(sfx_lose, 0);
            message(T_LOSE);
            hp = maxhp; mp = maxmp;
            load_map();
            return 1;
        }
    }
}

/* ---------------- roteiro ---------------- */
/* Show the final screen. */
static void ending(void) {
    play_song(SONG_ENDING);
    arena();
    print(UI_Y, UI_X, T_END1);
    print(UI_Y + 3, UI_X, T_END2);
    sprite(UI_Y + 7, UI_X + 9, S_LIA_DOWN, 0);
    print(UI_Y + 9, UI_X + 8, T_FIM);
    print(UI_Y + 11, UI_X, T_THANKS);
    print(UI_Y + 13, UI_X, T_AUTHOR1);
    print(UI_Y + 14, UI_X + 1, T_AUTHOR2);
    print(UI_Y + 16, UI_X + 4, T_PRESS);
    mode = ENDING;
    wait_confirm();
}

/* Resolve a two-byte script jump address. */
static const uint8_t *jump_target(const uint8_t *p) {
    uint16_t at = p[1];
    at = at * 256 + p[0];
    return script + at;
}

/* devolve 1 quando o jogo terminou */
/* Story script interpreter. */
static uint8_t run_script(uint8_t id) {
    const uint8_t *p = &script[script_start[id]];
    uint8_t flag;
    for (;;) {
        switch (*p++) {
        case 0: return 0;
        case 1: say(*p++, SCREEN_H - 6); break;
        case 2: flags[*p++] = 1; break;
        case 3:
            flag = *p++;
            if (flags[flag]) p = jump_target(p); else p += 2;
            break;
        case 4:
            enemy = *p++;
            if (battle()) return 0;
            break;
        case 5:
            effect(sfx_portal, 0);
            cur_map = p[0]; hx = p[1]; hy = p[2];
            p += 3;
            load_map();
            break;
        case 6: hp = maxhp; mp = maxmp; effect(sfx_potion, 0); break;
        case 7: potions = 3; break;
        case 8: ending(); return 1;
        default: p = jump_target(p); break;
        }
        if (mode == DIALOG) draw_world();          /* apaga a caixa de texto */
    }
}

/* ---------------- principal ---------------- */
/* Title screen and new game setup. */
static void title(void) {
    uint8_t i;
    play_song(SONG_TITLE);
    clear_screen();
    arena();
    print(UI_Y + 1, UI_X + 3, T_TITLE);
    print(UI_Y + 3, UI_X + 3, T_SUB);
    sprite(UI_Y + 6, UI_X + 6, S_LIA_DOWN, 0);
    sprite(UI_Y + 6, UI_X + 12, S_PORTAL, 0);
    print(UI_Y + 9, UI_X + 4, T_PRESS);
    print(UI_Y + 11, UI_X + 4, T_KEYS);
    print(UI_Y + 15, UI_X, T_BY);
    mode = TITLE;
    do { frame(); seed++; } while (!(pressed & CONFIRM));
    effect(sfx_confirm, 0);
    seed |= 1;
    for (i = 0; i < 8; i++) flags[i] = 0;
    hp = maxhp = 40; mp = maxmp = 12; atk = 9; level = 1; potions = 2;
    cur_map = 0; hx = 7; hy = 8; face = 0;
    load_map();
}

/* Move the hero one tile if the destination is free. */
static void step(void) {
    uint8_t x = hx, y = hy;
    if (pad & PAD_UP) { y--; face = 1; }
    else if (pad & PAD_DOWN) { y++; face = 0; }
    else if (pad & PAD_LEFT) { x--; face = 2; }
    else if (pad & PAD_RIGHT) { x++; face = 3; }
    else return;
    if (x < 16 && y < 14 && !solid[maps[cur_map][(y << 4) + x]] && !find_entity(x, y)) { hx = x; hy = y; }
    draw_world();
}

/* Return an entity next to the hero, if any. */
static const uint8_t *neighbour(void) {
    const uint8_t *e;
    for (e = entities[cur_map]; *e != 255; e += 6)
        if (visible(e) && (uint8_t)(e[1] - hx + 1) < 3 && (uint8_t)(e[2] - hy + 1) < 3) return e;
    return 0;
}

/* Main loop: walk around and trigger scripts. */
void main(void) {
    const uint8_t *e;
    hal_init(tiles, TILE_COUNT);
    song = 0xFE;
    title();
    for (;;) {
        mode = WALK;
        frame();
        if (pressed & CONFIRM) {
            e = neighbour();
            if (e) {
                if (run_script(e[5])) title(); else draw_world();
            }
        } else if (pressed & (PAD_UP | PAD_DOWN | PAD_LEFT | PAD_RIGHT)) { step(); steps = 12; }
        else if ((pad & (PAD_UP | PAD_DOWN | PAD_LEFT | PAD_RIGHT)) && --steps == 0) { step(); steps = 8; }
    }
}
