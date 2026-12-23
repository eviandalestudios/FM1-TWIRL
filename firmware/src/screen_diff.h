/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 euskali */
/* The screen, only what moved. A whole view is 115200 bytes, 77 ms at the panel's 12 MHz: longer than a step at 200 BPM.
 * So a view is still drawn whole into the canvas (cv_px), but what goes to the panel is the cells of 8 x 8 dots that
 * differ from what it shows (scr_px, a copy). Nothing waits: scr_show() finds them, scr_pump() sends them a piece at a
 * time, each by DMA, a piece whenever the last one is out.
 *
 *   scr_free()       1: all of the last view has gone out; only then is the next drawn and shown
 *   scr_show(full)   the canvas is the view now (full: every cell, whatever the panel is thought to show)
 *   scr_pump()       each main-loop pass
 *
 * lcd_other (lcd.c): something else has drawn on the panel (the platform's UPDATE, the backup's RESTORE): the next view
 * goes out whole. Needs a canvas of 240 x 240 (CV_MAX). */
#define SCR_CELL 8u
#define SCR_N 30u                               /* cells across, and down */
#define SCR_PACK (240u * 32u)                   /* the dots of one piece, when it is narrower than the screen */
static uint16_t scr_px[240u * 240u] __attribute__((section(".pool")));     /* what the panel shows, once all is out */
static uint16_t scr_pack[SCR_PACK] __attribute__((section(".pool")));
static uint32_t scr_todo[SCR_N];                /* a row of cells each, a bit a cell: still to go out */
static uint32_t scr_left;                       /* the rows of cells that may have some */

static int scr_free(void) { return !scr_left && lcd_idle(); }

static void scr_show(uint32_t full)
{
    uint32_t r, c, y, x;
    if (lcd_other) { full = 1; lcd_other = 0; }
    for (r = 0; r < SCR_N; r++) {
        uint32_t m = 0;
        for (c = 0; c < SCR_N; c++) {
            const uint16_t *a = cv_px + (r * 240u + c) * SCR_CELL;
            uint16_t *b = scr_px + (r * 240u + c) * SCR_CELL;
            uint32_t d = full;
            for (y = 0; y < SCR_CELL && !d; y++)
                for (x = 0; x < SCR_CELL; x++) d |= (uint32_t)(a[y * 240u + x] ^ b[y * 240u + x]);
            if (!d) continue;
            m |= 1u << c;
            for (y = 0; y < SCR_CELL; y++)
                for (x = 0; x < SCR_CELL; x++) b[y * 240u + x] = a[y * 240u + x];
        }
        scr_todo[r] = m;
        if (m) scr_left |= 1u << r;
    }
}

static void scr_pump(void)
{
    while (scr_left && lcd_idle()) {            /* the topmost cells to go: a run of them, and down as far as it goes */
        uint32_t r = 0, c = 0, w = 0, h = 0, run, most, x, y;
        while (!(scr_left >> r & 1u)) r++;
        while (!(scr_todo[r] >> c & 1u)) c++;
        while (c + w < SCR_N && (scr_todo[r] >> (c + w) & 1u)) w++;
        run = ((1u << w) - 1u) << c;
        most = w == SCR_N ? SCR_N : SCR_PACK / (w * SCR_CELL * SCR_CELL);
        while (r + h < SCR_N && h < most && (scr_todo[r + h] & run) == run) {
            scr_todo[r + h] &= ~run;
            if (!scr_todo[r + h]) scr_left &= ~(1u << (r + h));
            h++;
        }
        x = c * SCR_CELL; y = r * SCR_CELL; w *= SCR_CELL; h *= SCR_CELL;
        if (w == 240u) lcd_blit(0, y, w, h, scr_px + y * 240u);     /* (whole rows lie one after the other already) */
        else {
            const uint16_t *s = scr_px + y * 240u + x;
            uint16_t *d = scr_pack;
            uint32_t i, j;
            for (j = 0; j < h; j++, s += 240u) for (i = 0; i < w; i++) *d++ = s[i];
            lcd_blit(x, y, w, h, scr_pack);
        }
    }
}
