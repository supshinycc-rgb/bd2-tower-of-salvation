#!/usr/bin/env python3
"""
BrownDust II - Tower of Salvation (救赎之塔) Pure-Vision Automation Helper.

Constraints & Safety:
- Pure screen capture + OpenCV template/color recognition + standard mouse input.
- NEVER reads or writes game process memory; NEVER modifies game files.
- Automatically detects and DISABLES in-game Auto Battle whenever found ON.
- Resolution-adaptive: maps normalized coordinates to the live BrownDust II window rect.
"""

import sys
import os
import time
import json
import ctypes
from ctypes import wintypes
import cv2
import numpy as np
from PIL import Image, ImageGrab

# Enable per-monitor DPI awareness so pixel coordinates match physical screen pixels
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

user32 = ctypes.windll.user32

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
TPL_DIR = os.path.join(SKILL_DIR, "resources", "templates")
SHOT_PATH = os.path.join(os.environ.get("TEMP", SCRIPT_DIR), "bd2_tower_latest.png")
PARTY_SHOT_PATH = os.path.join(os.environ.get("TEMP", SCRIPT_DIR), "bd2_tower_party.png")

# Reference layout dimensions (all ratios derived from 2560x1600 baseline)
REF_W = 2560.0
REF_H = 1600.0

# Normalized coordinates (fx, fy) within the BrownDust II client area
NORM = {
    "battle": (2291 / REF_W, 1395 / REF_H),
    "leave": (2291 / REF_W, 1424 / REF_H),
    "confirm": (2248 / REF_W, 1408 / REF_H),
    "reroll": (1950 / REF_W, 1408 / REF_H),
    "go_floor": (2258 / REF_W, 1416 / REF_H),
    "map_reset": (317 / REF_W, 1414 / REF_H),
    "map_drag_x": 1280 / REF_W,
    "topdown": (1897 / REF_W, 1379 / REF_H),
    "replace_btn": (166 / REF_W, 1379 / REF_H),
    "prep_battle": (565 / REF_W, 1387 / REF_H),
    "prep_reward": (312 / REF_W, 1408 / REF_H),
    "prep_shop": (361 / REF_W, 1421 / REF_H),
    "prep_map": (1960 / REF_W, 1402 / REF_H),
    "back_btn": (230 / REF_W, 144 / REF_H),
    "popup_confirm": (1393 / REF_W, 896 / REF_H),
    "shop_buy_confirm": (1748 / REF_W, 1059 / REF_H),
    "auto_battle_btn": (2122 / REF_W, 148 / REF_H),
    "speed_btn": (2258 / REF_W, 148 / REF_H),
    "pause_btn": (2390 / REF_W, 148 / REF_H),
    "pause_retry": (1321 / REF_W, 1421 / REF_H),
    "defeat_retry": (1408 / REF_W, 1408 / REF_H),
    "defeat_return": (1152 / REF_W, 1408 / REF_H),
    "retry_prev_turn": (1280 / REF_W, 992 / REF_H),
    "retry_from_start": (1562 / REF_W, 992 / REF_H),
    "prep_tabs": {
        "costume": (230 / REF_W, 280 / REF_H),
        "relic": (230 / REF_W, 405 / REF_H),
        "mix": (230 / REF_W, 535 / REF_H),
    },
    "reward_cards_4": [
        (775 / REF_W, 832 / REF_H),
        (1108 / REF_W, 832 / REF_H),
        (1449 / REF_W, 832 / REF_H),
        (1785 / REF_W, 832 / REF_H),
    ],
    "reward_cards_3": [
        (945 / REF_W, 832 / REF_H),
        (1280 / REF_W, 832 / REF_H),
        (1615 / REF_W, 832 / REF_H),
    ],
    "order_arrows": [
        (323 / REF_W, 291 / REF_H),
        (323 / REF_W, 408 / REF_H),
        (323 / REF_W, 526 / REF_H),
        (323 / REF_W, 643 / REF_H),
        (323 / REF_W, 760 / REF_H),
        (323 / REF_W, 879 / REF_H),   # slot 6 (summon 1)
        (323 / REF_W, 996 / REF_H),   # slot 7 (summon 2)
        (323 / REF_W, 1113 / REF_H),  # slot 8 (summon 3)
        (323 / REF_W, 1230 / REF_H),  # slot 9 (summon 4)
    ],
    "order_avatars": [
        (200 / REF_W, 291 / REF_H),
        (200 / REF_W, 408 / REF_H),
        (200 / REF_W, 526 / REF_H),
        (200 / REF_W, 643 / REF_H),
        (200 / REF_W, 760 / REF_H),
        (200 / REF_W, 879 / REF_H),   # slot 6 (summon 1)
        (200 / REF_W, 996 / REF_H),   # slot 7 (summon 2)
        (200 / REF_W, 1113 / REF_H),  # slot 8 (summon 3)
        (200 / REF_W, 1230 / REF_H),  # slot 9 (summon 4)
    ],
    # Exact thin HP bar center Y for slots 1..5 (white-to-green gradient, x spans 123..289 on 2560x1600)
    "hp_bar_ys": [
        342.2 / REF_H,
        459.3 / REF_H,
        576.3 / REF_H,
        693.3 / REF_H,
        810.4 / REF_H,
    ],
    "hp_bar_x": (123 / REF_W, 289 / REF_W),
    "shop_scroll_center": (1555 / REF_W, 880 / REF_H),
    "skill_slots": [
        (490 / REF_W, 290 / REF_H),  # 0: basic attack
        (490 / REF_W, 410 / REF_H),  # 1: knockback
        (490 / REF_W, 526 / REF_H),  # 2: costume 1
        (490 / REF_W, 643 / REF_H),  # 3: costume 2
        (490 / REF_W, 760 / REF_H),  # 4: costume 3
    ],
    # Ally 3x4 grid in top-down view (rows 1..3, cols 1..4)
    "ally_rows": [664 / REF_H, 800 / REF_H, 936 / REF_H],
    "ally_cols": [730 / REF_W, 858 / REF_W, 988 / REF_W, 1119 / REF_W],
    # Enemy 3x4 grid in top-down view (rows 1..3, cols 1..4)
    "enemy_rows": [664 / REF_H, 800 / REF_H, 936 / REF_H],
    "enemy_cols": [1441 / REF_W, 1572 / REF_W, 1702 / REF_W, 1830 / REF_W],
    # Bench slots in Replace UI (2 cols x 4 rows)
    "bench_cols": [195 / REF_W, 364 / REF_W],
    "bench_rows": [320 / REF_H, 490 / REF_H, 660 / REF_H, 830 / REF_H],
    # Shop card click points (blank/art area, avoiding '?' tooltip icons)
    "shop_cols": [1060 / REF_W, 1390 / REF_W, 1720 / REF_W, 2050 / REF_W],
    "shop_rows": [280 / REF_H, 880 / REF_H],
}


# --- Window & Geometry ---
EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


def find_window(title_substr):
    found = []

    def cb(hwnd, lparam):
        if user32.IsWindowVisible(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                if title_substr.lower() in buf.value.lower():
                    found.append((hwnd, buf.value))
        return True

    user32.EnumWindows(EnumWindowsProc(cb), 0)
    return found[0] if found else (None, None)


def get_client_rect_screen(hwnd):
    rect = wintypes.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(rect))
    pt = POINT(0, 0)
    user32.ClientToScreen(hwnd, ctypes.byref(pt))
    w = max(1, rect.right - rect.left)
    h = max(1, rect.bottom - rect.top)
    return pt.x, pt.y, w, h


def get_game_rect():
    hwnd, title = find_window("BrownDust II")
    if not hwnd:
        raise RuntimeError("BrownDust II window not found. Make sure the game is running.")
    x, y, w, h = get_client_rect_screen(hwnd)
    return hwnd, (x, y, w, h)


def focus_window(title_substr):
    hwnd, title = find_window(title_substr)
    if not hwnd:
        return False, f"Window '{title_substr}' not found"
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)  # SW_RESTORE
    fg = user32.GetForegroundWindow()
    cur_tid = ctypes.windll.kernel32.GetCurrentThreadId()
    fg_tid = user32.GetWindowThreadProcessId(fg, None) if fg else 0
    if fg_tid and fg_tid != cur_tid:
        user32.AttachThreadInput(fg_tid, cur_tid, True)
    user32.SetForegroundWindow(hwnd)
    user32.BringWindowToTop(hwnd)
    if fg_tid and fg_tid != cur_tid:
        user32.AttachThreadInput(fg_tid, cur_tid, False)
    time.sleep(0.25)
    return True, title


def focus_game():
    ok, msg = focus_window("BrownDust II")
    if not ok:
        raise RuntimeError(msg)
    _, rect = get_game_rect()
    return rect


def alert_user():
    for cand in ["Antigravity", "Claude", "Codex", "Windows PowerShell", "Terminal"]:
        ok, _ = focus_window(cand)
        if ok:
            break
    try:
        import winsound
        winsound.Beep(880, 220)
        time.sleep(0.08)
        winsound.Beep(1046, 320)
    except Exception:
        pass


# --- Mouse Primitives ---
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_WHEEL = 0x0800
MOUSEEVENTF_ABSOLUTE = 0x8000


def _screen_size():
    return user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)


def _abs_xy(sx, sy):
    sw, sh = _screen_size()
    ax = int(sx * 65535 / max(1, sw - 1))
    ay = int(sy * 65535 / max(1, sh - 1))
    return ax, ay


def to_screen(fx, fy, rect):
    gx, gy, gw, gh = rect
    return int(gx + fx * gw), int(gy + fy * gh)


def move_to_screen(sx, sy):
    ax, ay = _abs_xy(sx, sy)
    user32.mouse_event(MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE, ax, ay, 0, 0)


KEYEVENTF_KEYUP = 0x0002
VK_ESCAPE = 0x1B


def press_esc(delay=0.4):
    """Send a standard ESC keypress to cancel Auto Battle cleanly without touching toggle icons."""
    user32.keybd_event(VK_ESCAPE, 0x01, 0, 0)
    time.sleep(0.06)
    user32.keybd_event(VK_ESCAPE, 0x01, KEYEVENTF_KEYUP, 0)
    time.sleep(delay)


def wheel_scroll_norm(fx, fy, ticks, rect, delay=0.45):
    """Scroll mouse wheel at normalized position without clicking any card (ticks < 0 scrolls down)."""
    sx, sy = to_screen(fx, fy, rect)
    move_to_screen(sx, sy)
    time.sleep(0.08)
    step = -120 if ticks < 0 else 120
    for _ in range(abs(ticks)):
        user32.mouse_event(MOUSEEVENTF_WHEEL, 0, 0, ctypes.c_uint(step & 0xFFFFFFFF).value, 0)
        time.sleep(0.08)
    time.sleep(delay)


def click_norm(fx, fy, rect, delay=0.18):
    sx, sy = to_screen(fx, fy, rect)
    move_to_screen(sx, sy)
    time.sleep(0.05)
    user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
    time.sleep(0.05)
    user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
    time.sleep(delay)


def drag_norm(fx1, fy1, fx2, fy2, rect, duration=0.45, steps=20):
    x1, y1 = to_screen(fx1, fy1, rect)
    x2, y2 = to_screen(fx2, fy2, rect)
    move_to_screen(x1, y1)
    time.sleep(0.08)
    user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
    time.sleep(0.10)
    for i in range(1, steps + 1):
        nx = int(x1 + (x2 - x1) * i / steps)
        ny = int(y1 + (y2 - y1) * i / steps)
        move_to_screen(nx, ny)
        time.sleep(duration / steps)
    move_to_screen(x2, y2)
    time.sleep(0.10)
    user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
    time.sleep(0.28)


# --- Screenshot & Vision ---
def grab_game_bgr(rect, save_path=None):
    gx, gy, gw, gh = rect
    img = ImageGrab.grab(bbox=(gx, gy, gx + gw, gy + gh))
    if save_path:
        img.resize((1280, int(1280 * gh / max(1, gw))), Image.Resampling.BILINEAR).save(save_path)
    arr = np.array(img)
    return cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)


def save_party_crop(bgr, save_path=PARTY_SHOT_PATH):
    """Save an un-downscaled native-resolution crop of left party cards (slots 1..5) for crisp portrait reading."""
    gh, gw = bgr.shape[:2]
    x1 = max(0, int(round(90.0 * gw / REF_W)))
    x2 = min(gw, int(round(360.0 * gw / REF_W)))
    y1 = max(0, int(round(220.0 * gh / REF_H)))
    y2 = min(gh, int(round(880.0 * gh / REF_H)))
    crop = bgr[y1:y2, x1:x2]
    if crop.size > 0:
        cv2.imwrite(save_path, crop)
    return save_path


def match_tpl(bgr, name, norm_roi=None, thresh=0.75):
    tpl_path = os.path.join(TPL_DIR, f"{name}.png")
    if not os.path.exists(tpl_path):
        return False, 0.0, None
    tpl = cv2.imread(tpl_path)
    if tpl is None:
        return False, 0.0, None
    gh, gw = bgr.shape[:2]
    # Scale template from 2560x1600 baseline to live client dimensions
    sx = gw / REF_W
    sy = gh / REF_H
    if abs(sx - 1.0) > 0.01 or abs(sy - 1.0) > 0.01:
        tw = max(4, int(round(tpl.shape[1] * sx)))
        th = max(4, int(round(tpl.shape[0] * sy)))
        tpl = cv2.resize(tpl, (tw, th), interpolation=cv2.INTER_AREA if sx < 1 else cv2.INTER_CUBIC)
    if norm_roi:
        rx1, ry1, rx2, ry2 = norm_roi
        x1, y1 = max(0, int(rx1 * gw)), max(0, int(ry1 * gh))
        x2, y2 = min(gw, int(rx2 * gw)), min(gh, int(ry2 * gh))
        search = bgr[y1:y2, x1:x2]
        ox, oy = x1, y1
    else:
        search = bgr
        ox, oy = 0, 0
    if search.shape[0] < tpl.shape[0] or search.shape[1] < tpl.shape[1]:
        return False, 0.0, None
    res = cv2.matchTemplate(search, tpl, cv2.TM_CCOEFF_NORMED)
    _, max_val, _, max_loc = cv2.minMaxLoc(res)
    cx = (ox + max_loc[0] + tpl.shape[1] / 2.0) / gw
    cy = (oy + max_loc[1] + tpl.shape[0] / 2.0) / gh
    return (max_val >= thresh), float(max_val), (round(cx, 4), round(cy, 4))


def detect_auto_battle_on(bgr):
    """
    Detect whether Auto Battle is active by matching the dedicated '× 结束自动战斗 [ESC]'
    cancel button template (end_auto_battle.png) with multi-scale tolerance (0.95x, 1.0x, 1.05x).
    Never guesses from top-right icon glow (which caused false positives on bright backgrounds).
    """
    tpl_path = os.path.join(TPL_DIR, "end_auto_battle.png")
    if not os.path.exists(tpl_path):
        return False, {"end_auto_score": 0.0, "pos": None}
    tpl0 = cv2.imread(tpl_path)
    if tpl0 is None:
        return False, {"end_auto_score": 0.0, "pos": None}
    gh, gw = bgr.shape[:2]
    base_sx = gw / REF_W
    base_sy = gh / REF_H
    best_val = -1.0
    best_pos = None
    best_scale = 1.0
    for mult in (1.0, 0.95, 1.05):
        tw = max(8, int(round(tpl0.shape[1] * base_sx * mult)))
        th = max(8, int(round(tpl0.shape[0] * base_sy * mult)))
        if th >= gh or tw >= gw:
            continue
        tpl = cv2.resize(tpl0, (tw, th), interpolation=cv2.INTER_AREA if (base_sx * mult) < 1 else cv2.INTER_CUBIC)
        res = cv2.matchTemplate(bgr, tpl, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(res)
        if max_val > best_val:
            best_val = float(max_val)
            best_pos = (round((max_loc[0] + tw / 2.0) / gw, 4), round((max_loc[1] + th / 2.0) / gh, 4))
            best_scale = mult
        if best_val >= 0.92:
            break
    ok = best_val >= 0.82
    return ok, {"end_auto_score": round(best_val, 3), "pos": best_pos, "scale": best_scale}


def ensure_auto_battle_off(rect, bgr=None):
    """If the '× 结束自动战斗 [ESC]' button is visible, press ESC to disable Auto Battle and verify."""
    if bgr is None:
        bgr = grab_game_bgr(rect)
    is_on, metrics = detect_auto_battle_on(bgr)
    if not is_on:
        return True, False, metrics
    press_esc(delay=0.45)
    bgr2 = grab_game_bgr(rect)
    still_on, metrics2 = detect_auto_battle_on(bgr2)
    if still_on:
        press_esc(delay=0.45)
        bgr2 = grab_game_bgr(rect)
        still_on, metrics2 = detect_auto_battle_on(bgr2)
    return True, (not still_on), {"before": metrics, "after": metrics2, "still_on": still_on}


def match_slot_out(bgr, idx, tpl_out):
    """
    Match the pure-white 'OUT' overlay stamped on dead character cards in battle.
    Uses min(B, G, R) whiteness channel so bright white '#FFFFFF' letters stand out
    regardless of portrait color or isometric/topdown background (typical scores:
    0.90-0.96 on dead OUT slots vs <= 0.35 on alive slots & [K.O] previews).
    """
    if tpl_out is None:
        return False, 0.0
    gh, gw = bgr.shape[:2]
    cy = int(round((NORM["hp_bar_ys"][idx] - 54.0 / REF_H) * gh))
    x1 = max(0, int(round(140.0 * gw / REF_W)))
    x2 = min(gw, int(round(270.0 * gw / REF_W)))
    dy = max(6, int(round(30.0 * gh / REF_H)))
    y1, y2 = max(0, cy - dy), min(gh, cy + dy)
    patch = bgr[y1:y2, x1:x2]
    if patch.size == 0:
        return False, 0.0
    ws = patch.min(axis=2)
    base_sx = gw / REF_W
    base_sy = gh / REF_H
    best_val = -1.0
    for mult in (1.0, 0.95, 1.05):
        tw = max(8, int(round(tpl_out.shape[1] * base_sx * mult)))
        th = max(8, int(round(tpl_out.shape[0] * base_sy * mult)))
        if th >= ws.shape[0] or tw >= ws.shape[1]:
            continue
        t_res = cv2.resize(
            tpl_out,
            (tw, th),
            interpolation=cv2.INTER_AREA if (base_sx * mult) < 1 else cv2.INTER_CUBIC,
        )
        res = cv2.matchTemplate(ws, t_res, cv2.TM_CCOEFF_NORMED)
        _, mx, _, _ = cv2.minMaxLoc(res)
        if mx > best_val:
            best_val = float(mx)
        if best_val >= 0.85:
            break
    return (best_val >= 0.65), max(0.0, best_val)


def count_party(bgr):
    """
    Count active alive heroes and estimate each slot's remaining HP % (0..100) on left slots 1..5.
    Distinguishes true dead slots ('OUT' text overlay via slot_out.png) from enemy [K.O] damage
    previews (which simulate 0 HP without stamping 'OUT').
    Note: Dead units sink to the bottom slots as OUT; slot index after a death does NOT match
    original turn order. Always inspect the screenshot to identify which specific hero died.
    """
    gh, gw = bgr.shape[:2]
    alive = 0
    slots = []
    hp_pcts = []
    hx1 = int(round(NORM["hp_bar_x"][0] * gw))
    hx2 = int(round(NORM["hp_bar_x"][1] * gw))
    bar_w = max(1, hx2 - hx1)
    hp_half_h = max(1, int(round(2.5 * gh / REF_H)))
    min_bar_rows = 2 if gh >= 900 else 1

    out_tpl_path = os.path.join(TPL_DIR, "slot_out.png")
    tpl_out = cv2.imread(out_tpl_path, cv2.IMREAD_GRAYSCALE) if os.path.exists(out_tpl_path) else None

    # Strictly inspect hero slots 1..5 only (never count summons in slots 6..9 as heroes)
    for idx, (afx, afy) in enumerate(NORM["order_arrows"][:5]):
        ax, ay = int(afx * gw), int(afy * gh)
        rx, ry = max(4, int(18 * gw / REF_W)), max(4, int(18 * gh / REF_H))
        patch = bgr[max(0, ay - ry):min(gh, ay + ry), max(0, ax - rx):min(gw, ax + rx)]
        hsv = cv2.cvtColor(patch, cv2.COLOR_BGR2HSV)
        bright_ratio = float(np.mean(hsv[:, :, 2] > 160))
        present = bright_ratio > 0.04

        # Stage 1: Measure rightmost filled column along the thin white-to-green gradient HP bar
        # (bit-for-bit original bright-green check for normal >=50% HP bars; tight hp_half_h avoids
        # adjacent cards' buff icons).
        hy = int(round(NORM["hp_bar_ys"][idx] * gh))
        strip = bgr[max(0, hy - hp_half_h):min(gh, hy + hp_half_h + 1), max(0, hx1):min(gw, hx2)]
        B_ch = strip[:, :, 0].astype(np.int16)
        G_ch = strip[:, :, 1].astype(np.int16)
        R_ch = strip[:, :, 2].astype(np.int16)
        need_rows = min(min_bar_rows, strip.shape[0])
        filled_mask = (G_ch >= 165) & ((G_ch - R_ch) >= 12) & ((G_ch - B_ch) >= 12)
        col_g = filled_mask.sum(axis=0) >= need_rows
        has_hp = bool(np.any(col_g))
        if has_hp:
            right = int(np.where(col_g)[0][-1]) + 1
            hp_pct = int(round(min(100.0, right * 100.0 / bar_w)))
        else:
            hp_pct = 0

        # Exact 'OUT' stamp check: dead units ALWAYS show crisp white 'OUT' text over the card;
        # [K.O] enemy damage previews simulate 0 HP WITHOUT stamping 'OUT'.
        is_out, out_score = match_slot_out(bgr, idx, tpl_out) if present else (False, 0.0)

        # Stage 2 fallback ONLY when present, NOT OUT, and Stage 1 found 0 bright-green pixels:
        # Handles <50% HP bars darkened by the red low-HP warning pulse (filled green dims to
        # G=85..164 while empty right segment turns reddish R>G). Walks contiguously from x=0
        # so stray background green on the right cannot inflate HP, and rejects >=92% dim-only
        # full-width olive [K.O] flashes.
        if present and (not is_out) and (not has_hp):
            dim_mask = (G_ch >= 85) & ((G_ch - R_ch) >= 10) & ((G_ch - B_ch) >= 12)
            col_dim = dim_mask.sum(axis=0) >= need_rows
            if bool(np.any(col_dim[:max(3, int(round(bar_w * 0.05)))])):
                gap = 0
                max_gap = max(2, int(round(3.0 * gw / REF_W)))
                last_x = -1
                for ci, val in enumerate(col_dim):
                    if val:
                        last_x = ci
                        gap = 0
                    elif last_x >= 0:
                        gap += 1
                        if gap > max_gap:
                            break
                if last_x >= 0:
                    cand_pct = int(round(min(100.0, (last_x + 1) * 100.0 / bar_w)))
                    if cand_pct < 92:
                        has_hp = True
                        hp_pct = cand_pct
        if not present:
            is_alive = False
            ko_preview = False
        elif is_out:
            is_alive = False
            ko_preview = False
        elif has_hp:
            is_alive = True
            ko_preview = False
        else:
            # No HP bar pixels and NOT stamped 'OUT': [K.O] preview or sub-pixel 1 HP
            # (fail safe to dead only if slot_out.png template is unavailable)
            is_alive = bool(tpl_out is not None)
            ko_preview = bool(tpl_out is not None)

        if is_alive:
            alive += 1
        if present:
            hp_pcts.append(hp_pct if is_alive else 0)
        slots.append({
            "slot": idx + 1,
            "present": present,
            "alive": is_alive,
            "out": is_out,
            "out_score": round(out_score, 3),
            "hp_pct": hp_pct if is_alive else 0,
            "ko_preview": ko_preview,
        })
    return alive, slots, hp_pcts


def is_unit_drawer_open(bgr, slot_idx):
    """
    Detect whether the left-panel skill drawer is ALREADY open for `slot_idx` (0-based, slots 0..8).
    Requires BOTH:
      1. The ally skill drawer boxes (Basic Attack / Knockback at x=375..480) are visible
         (rules out closed state AND enemy-inspection white brackets on targeted allies).
      2. Crisp pure-white L-corner selection brackets surround `slot_idx`'s portrait card.
    Prevents `set_skill` and `inspect_unit` from clicking an already-selected unit and toggling its drawer closed.
    """
    gh, gw = bgr.shape[:2]
    d1 = bgr[int(250 * gh / REF_H):int(335 * gh / REF_H), int(375 * gw / REF_W):int(480 * gw / REF_W)]
    d2 = bgr[int(375 * gh / REF_H):int(455 * gh / REF_H), int(375 * gw / REF_W):int(480 * gw / REF_W)]
    w1 = float(np.mean(d1.min(axis=2) > 200)) if d1.size else 0.0
    w2 = float(np.mean(d2.min(axis=2) > 200)) if d2.size else 0.0
    drawer_open = (w1 >= 0.025) and (w2 >= 0.015)

    cy = NORM["order_avatars"][slot_idx][1] * gh
    lx1, lx2 = max(0, int(round(111 * gw / REF_W))), min(gw, int(round(123 * gw / REF_W)))
    rx1, rx2 = max(0, int(round(288 * gw / REF_W))), min(gw, int(round(300 * gw / REF_W)))
    ty1, ty2 = max(0, int(round(cy - 60 * gh / REF_H))), min(gh, int(round(cy - 40 * gh / REF_H)))
    by1, by2 = max(0, int(round(cy + 42 * gh / REF_H))), min(gh, int(round(cy + 62 * gh / REF_H)))
    corners = [
        bgr[ty1:ty2, lx1:lx2],
        bgr[by1:by2, lx1:lx2],
        bgr[ty1:ty2, rx1:rx2],
        bgr[by1:by2, rx1:rx2],
    ]
    w_fracs = [float(np.mean(p.min(axis=2) > 210)) if p.size else 0.0 for p in corners]
    bracket_min = min(w_fracs)
    is_open = bool(drawer_open and bracket_min >= 0.08)
    return is_open, {"drawer_w": [round(w1, 3), round(w2, 3)], "bracket": round(bracket_min, 3)}


def detect_selected_skill_slot(bgr):
    """Identify which skill slot (0..4) is currently highlighted/selected inside an open ally skill drawer."""
    gh, gw = bgr.shape[:2]
    x1 = max(0, int(375 * gw / REF_W))
    x2 = min(gw, int(605 * gw / REF_W))
    pad = max(3, int(round(6.0 * gh / REF_H)))
    sk_edges = []
    for _, sfy in NORM["skill_slots"]:
        sy_ref = sfy * REF_H
        yt = int(round((sy_ref - 53.0) * gh / REF_H))
        yb = int(round((sy_ref + 53.0) * gh / REF_H))
        top_strip = bgr[max(0, yt - pad):min(gh, yt + pad + 1), x1:x2]
        bot_strip = bgr[max(0, yb - pad):min(gh, yb + pad + 1), x1:x2]
        tb = float(np.mean(top_strip.max(axis=0).mean(axis=1) > 175)) if top_strip.size else 0.0
        bb = float(np.mean(bot_strip.max(axis=0).mean(axis=1) > 175)) if bot_strip.size else 0.0
        sk_edges.append(round((tb + bb) / 2.0, 3))
    best_val = max(sk_edges) if sk_edges else 0.0
    best_idx = int(np.argmax(sk_edges)) if best_val >= 0.05 else -1
    return best_idx, sk_edges


def verify_grid_drag(before_bgr, after_bgr, r1, c1, r2, c2):
    """
    Verify whether drag_grid (r1,c1) -> (r2,c2) actually moved/swapped the unit.
    Uses Sobel edge-structure NCC + chroma-only (S >= 50, excluding uniform gray floor)
    occupancy shifts so it remains accurate even when:
      - Dropping an unselected unit turns its sprite neon green.
      - Giant/floating sprites (e.g., Octopus Mamonir, Bunny Spirit) overlap adjacent rows.
    Returns (verified, still_at_src, metrics):
      - still_at_src is True ONLY when strong evidence shows an occupied unit never left src
        (safe to retry once without double-swapping a completed swap or retrying an empty cell).
    """
    if (r1, c1) == (r2, c2):
        return True, False, {"same_cell": True}
    gh, gw = before_bgr.shape[:2]

    def _tile(im, r, c):
        x = int(round(NORM["ally_cols"][c] * gw))
        y = int(round(NORM["ally_rows"][r] * gh))
        y1 = max(0, y - int(round(35.0 * gh / REF_H)))
        y2 = min(gh, y + int(round(52.0 * gh / REF_H)))
        x1 = max(0, x - int(round(44.0 * gw / REF_W)))
        x2 = min(gw, x + int(round(44.0 * gw / REF_W)))
        return im[y1:y2, x1:x2]

    def _edge_map(p):
        g = cv2.cvtColor(p, cv2.COLOR_BGR2GRAY).astype(np.float32)
        gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
        return np.sqrt(gx * gx + gy * gy)

    def _chroma_hist(p):
        hsv = cv2.cvtColor(p, cv2.COLOR_BGR2HSV)
        mask = (hsv[:, :, 1] >= 50).astype(np.uint8) * 255
        cf = float(np.mean(mask > 0))
        if np.count_nonzero(mask) < 10:
            return None, cf
        h = cv2.calcHist([hsv], [0, 1], mask, [18, 6], [0, 180, 50, 256])
        cv2.normalize(h, h)
        return h, cf

    def _cmp(p1, p2):
        if p1.size == 0 or p2.size == 0 or p1.shape != p2.shape:
            return 0.0, 0.0, 0.0, 0.0, 0.0
        g1 = cv2.cvtColor(p1, cv2.COLOR_BGR2GRAY).astype(np.float32)
        g2 = cv2.cvtColor(p2, cv2.COLOR_BGR2GRAY).astype(np.float32)
        gc = float(cv2.matchTemplate(g1, g2, cv2.TM_CCOEFF_NORMED)[0, 0])
        e1, e2 = _edge_map(p1), _edge_map(p2)
        ec = float(cv2.matchTemplate(e1, e2, cv2.TM_CCOEFF_NORMED)[0, 0])
        h1, cf1 = _chroma_hist(p1)
        h2, cf2 = _chroma_hist(p2)
        hc = float(cv2.compareHist(h1, h2, cv2.HISTCMP_CORREL)) if (h1 is not None and h2 is not None) else 0.0
        return gc, ec, hc, cf1, cf2

    ps1, ps2 = _tile(before_bgr, r1, c1), _tile(after_bgr, r1, c1)
    pd1, pd2 = _tile(before_bgr, r2, c2), _tile(after_bgr, r2, c2)
    sgc, sec, shc, scf1, scf2 = _cmp(ps1, ps2)
    dgc, dec, dhc, dcf1, dcf2 = _cmp(pd1, pd2)
    _, _, xhc, _, _ = _cmp(ps1, pd2)

    min_ec = min(sec, dec)
    max_dcf = max(abs(scf2 - scf1), abs(dcf2 - dcf1))
    move_ok = (min_ec <= 0.12) and (max_dcf >= 0.30)
    both_occ = (scf1 >= 0.25) and (dcf1 >= 0.25) and (scf2 >= 0.25) and (dcf2 >= 0.25)
    swap_ok = both_occ and (
        (shc < 0.45 and dhc < 0.45 and xhc > shc + 0.15)
        or (sec < 0.15 and dec < 0.15 and sgc < 0.35 and dgc < 0.35)
    )
    verified = bool(move_ok or swap_ok)
    still_at_src = bool(
        (not verified)
        and (scf1 >= 0.15)
        and (sgc >= 0.45)
        and (sec >= 0.25)
        and (abs(scf2 - scf1) < 0.20)
        and (abs(dcf2 - dcf1) < 0.20)
    )
    metrics = {
        "sgc": round(sgc, 3),
        "sec": round(sec, 3),
        "shc": round(shc, 3),
        "dgc": round(dgc, 3),
        "dec": round(dec, 3),
        "dhc": round(dhc, 3),
        "xhc": round(xhc, 3),
        "scf": [round(scf1, 2), round(scf2, 2)],
        "dcf": [round(dcf1, 2), round(dcf2, 2)],
    }
    return verified, still_at_src, metrics


def detect_map_highlights(bgr):
    """Detect glowing purple diamond selectable nodes on the Tower map (returns normalized coords)."""
    gh, gw = bgr.shape[:2]
    x1, y1 = int(550 * gw / REF_W), int(200 * gh / REF_H)
    x2, y2 = int(1950 * gw / REF_W), int(1300 * gh / REF_H)
    crop = bgr[y1:y2, x1:x2]
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, np.array([120, 60, 180]), np.array([155, 255, 255]))
    k = max(5, int(15 * gw / REF_W))
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    area_scale = (gw / REF_W) * (gh / REF_H)
    nodes = []
    for cnt in contours:
        area = cv2.contourArea(cnt) / max(0.01, area_scale)
        if 1500 < area < 25000:
            M = cv2.moments(cnt)
            if M["m00"] > 0:
                fx = (M["m10"] / M["m00"] + x1) / gw
                fy = (M["m01"] / M["m00"] + y1) / gh
                nodes.append([round(fx, 4), round(fy, 4), int(area)])
    nodes.sort(key=lambda t: t[0])
    return nodes


def detect_map_prep_badge(bgr):
    """Check yellow notification badge on the bottom-right Prep button (indicates craftable Relic Mix)."""
    gh, gw = bgr.shape[:2]
    x1, y1 = int(1975 * gw / REF_W), int(1355 * gh / REF_H)
    x2, y2 = int(2030 * gw / REF_W), int(1405 * gh / REF_H)
    patch = bgr[y1:y2, x1:x2]
    hsv = cv2.cvtColor(patch, cv2.COLOR_BGR2HSV)
    yellow = float(np.mean((hsv[:, :, 0] >= 15) & (hsv[:, :, 0] <= 38) & (hsv[:, :, 1] >= 120) & (hsv[:, :, 2] >= 150)))
    return yellow > 0.08


def _map_roi_gray(bgr):
    gh, gw = bgr.shape[:2]
    crop = bgr[int(200 * gh / REF_H):int(1300 * gh / REF_H), int(550 * gw / REF_W):int(1950 * gw / REF_W)]
    return cv2.resize(cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY), (160, 120), interpolation=cv2.INTER_AREA).astype(np.float32)


def wait_map_settled(rect, min_wait=0.55, max_wait=2.5, poll_interval=0.15):
    """
    Wait until map scroll/DOTween camera animation has fully stopped.
    Requires two consecutive low-diff frames (stationary map noise ~0.05 vs scrolling > 2.0)
    and stable purple highlight node Y positions.
    """
    t0 = time.time()
    if min_wait > 0:
        time.sleep(min_wait)
    prev_bgr = grab_game_bgr(rect)
    prev_g = _map_roi_gray(prev_bgr)
    prev_nodes = detect_map_highlights(prev_bgr)
    stable = 0
    settled = False
    last_diff = 0.0
    while (time.time() - t0) < max_wait:
        time.sleep(poll_interval)
        cur_bgr = grab_game_bgr(rect)
        cur_g = _map_roi_gray(cur_bgr)
        cur_nodes = detect_map_highlights(cur_bgr)
        last_diff = float(np.mean(np.abs(cur_g - prev_g)))
        nodes_stable = (len(cur_nodes) == len(prev_nodes)) and all(
            abs(a[1] - b[1]) < 0.008 for a, b in zip(cur_nodes, prev_nodes)
        )
        if last_diff < 0.6 and nodes_stable:
            stable += 1
            if stable >= 2:
                settled = True
                prev_bgr = cur_bgr
                break
        else:
            stable = 0
        prev_bgr, prev_g, prev_nodes = cur_bgr, cur_g, cur_nodes
    return prev_bgr, settled, round(time.time() - t0, 2), round(last_diff, 3)


def detect_state(bgr):
    ok_vic, s_vic, _ = match_tpl(bgr, "victory", norm_roi=(0.68, 0.05, 0.86, 0.19), thresh=0.72)
    ok_leave, s_leave, _ = match_tpl(bgr, "leave", norm_roi=(0.82, 0.84, 0.97, 0.94), thresh=0.75)
    ok_def, s_def, _ = match_tpl(bgr, "defeat", norm_roi=(0.40, 0.40, 0.60, 0.56), thresh=0.72)
    ok_bat, s_bat, _ = match_tpl(bgr, "battle", norm_roi=(0.86, 0.81, 0.98, 0.93), thresh=0.75)
    ok_conf, s_conf, _ = match_tpl(bgr, "confirm", norm_roi=(0.81, 0.84, 0.95, 0.92), thresh=0.75)
    ok_go, s_go, _ = match_tpl(bgr, "go_floor", norm_roi=(0.81, 0.84, 0.96, 0.93), thresh=0.72)
    ok_shop, s_shop, _ = match_tpl(bgr, "shop_title", norm_roi=(0.11, 0.05, 0.22, 0.13), thresh=0.75)
    ok_map1, s_map1, _ = match_tpl(bgr, "map_abandon", norm_roi=(0.12, 0.10, 0.24, 0.18), thresh=0.75)
    ok_map2, s_map2, _ = match_tpl(bgr, "map_bottom", norm_roi=(0.60, 0.82, 0.82, 0.95), thresh=0.72)
    ok_pause, s_pause, _ = match_tpl(bgr, "pause", norm_roi=(0.90, 0.05, 0.98, 0.14), thresh=0.72)

    scores = {
        "victory": round(s_vic, 3),
        "leave": round(s_leave, 3),
        "defeat": round(s_def, 3),
        "battle": round(s_bat, 3),
        "confirm": round(s_conf, 3),
        "go_floor": round(s_go, 3),
        "shop": round(s_shop, 3),
        "map": round(max(s_map1, s_map2), 3),
        "pause": round(s_pause, 3),
    }

    if ok_def:
        return "DEFEAT", scores
    if ok_vic or (ok_leave and s_leave > s_conf and s_leave > s_go):
        return "VICTORY", scores
    if ok_bat:
        alive, slots, hp_pcts = count_party(bgr)
        auto_on, auto_m = detect_auto_battle_on(bgr)
        alive_hps = [s["hp_pct"] for s in slots if s["alive"] and not s["ko_preview"]]
        scores["alive"] = alive
        scores["hp_pcts"] = hp_pcts
        scores["min_hp_pct"] = min(alive_hps) if alive_hps else 0
        scores["slots"] = slots
        scores["auto_battle_on"] = auto_on
        scores["auto_metrics"] = auto_m
        return "BATTLE_READY", scores
    if ok_shop:
        return "SHOP", scores
    if ok_conf:
        return "REWARD", scores
    if ok_go:
        scores["map_nodes"] = detect_map_highlights(bgr)
        scores["prep_badge"] = detect_map_prep_badge(bgr)
        return "MAP_SELECTED", scores
    if ok_map1 or ok_map2:
        scores["map_nodes"] = detect_map_highlights(bgr)
        scores["prep_badge"] = detect_map_prep_badge(bgr)
        return "MAP", scores
    if ok_pause:
        auto_on, auto_m = detect_auto_battle_on(bgr)
        scores["auto_battle_on"] = auto_on
        scores["auto_metrics"] = auto_m
        return "BATTLE_RUNNING", scores
    return "OTHER", scores


# --- High-Level Commands ---
def cmd_step(rect, timeout_s=45):
    """Execute exactly ONE turn, enforcing Auto Battle OFF, and stop at next BATTLE_READY / VICTORY / DEFEAT."""
    bgr = grab_game_bgr(rect)
    st, sc = detect_state(bgr)
    if st != "BATTLE_READY":
        grab_game_bgr(rect, SHOT_PATH)
        return {"ok": False, "reason": f"not_battle_ready({st})", "state": st, "scores": sc, "shot": SHOT_PATH}

    _, disabled, auto_info = ensure_auto_battle_off(rect, bgr)
    click_norm(*NORM["battle"], rect, delay=0.3)
    time.sleep(3.5)

    t0 = time.time()
    while time.time() - t0 < timeout_s:
        bgr2 = grab_game_bgr(rect)
        st2, sc2 = detect_state(bgr2)
        if st2 == "BATTLE_RUNNING" and sc2.get("auto_battle_on"):
            ensure_auto_battle_off(rect, bgr2)
        if st2 in ("BATTLE_READY", "VICTORY", "DEFEAT", "REWARD", "MAP"):
            grab_game_bgr(rect, SHOT_PATH)
            return {
                "ok": True,
                "state": st2,
                "auto_battle_disabled": disabled,
                "scores": sc2,
                "shot": SHOT_PATH,
            }
        time.sleep(0.7)

    grab_game_bgr(rect, SHOT_PATH)
    return {"ok": False, "reason": "step_timeout", "shot": SHOT_PATH}


def cmd_fight(rect, max_turns=10, require_full=True, stop_on_death=True, stop_low_hp=0):
    """Auto-advance turns until VICTORY (then click Leave -> REWARD/MAP), tracking per-turn HP%."""
    turns_clicked = 0
    initial_alive = None
    last_hp_pcts = []
    min_hp_seen = 100
    history = []
    auto_disabled_any = False
    t0 = time.time()

    while time.time() - t0 < 150:
        bgr = grab_game_bgr(rect)
        st, sc = detect_state(bgr)

        if st == "DEFEAT":
            grab_game_bgr(rect, SHOT_PATH)
            return {
                "ok": False,
                "reason": "defeat",
                "last_hp_pcts": last_hp_pcts,
                "history": history,
                "shot": SHOT_PATH,
            }

        if st == "VICTORY":
            history.append(f"VICTORY(turns={turns_clicked})")
            click_norm(*NORM["leave"], rect, delay=0.4)
            for _ in range(16):
                time.sleep(0.5)
                bgr2 = grab_game_bgr(rect, SHOT_PATH)
                st2, sc2 = detect_state(bgr2)
                if st2 in ("REWARD", "MAP", "MAP_SELECTED"):
                    return {
                        "ok": True,
                        "end_state": st2,
                        "auto_battle_disabled": auto_disabled_any,
                        "last_hp_pcts": last_hp_pcts,
                        "min_hp_pct": min_hp_seen,
                        "scores": sc2,
                        "history": history,
                        "shot": SHOT_PATH,
                    }
            bgr2 = grab_game_bgr(rect, SHOT_PATH)
            st2, sc2 = detect_state(bgr2)
            return {
                "ok": True,
                "end_state": st2,
                "last_hp_pcts": last_hp_pcts,
                "min_hp_pct": min_hp_seen,
                "scores": sc2,
                "history": history,
                "shot": SHOT_PATH,
            }

        if st == "BATTLE_RUNNING":
            if sc.get("auto_battle_on"):
                _, dis, _ = ensure_auto_battle_off(rect, bgr)
                if dis:
                    auto_disabled_any = True
                    history.append("disabled_auto_battle_midturn")
            time.sleep(0.8)
            continue

        if st == "BATTLE_READY":
            if sc.get("auto_battle_on"):
                _, dis, _ = ensure_auto_battle_off(rect, bgr)
                if dis:
                    auto_disabled_any = True
                    history.append("disabled_auto_battle")
                    bgr = grab_game_bgr(rect)
                    st, sc = detect_state(bgr)
                    if st != "BATTLE_READY":
                        continue

            alive = sc.get("alive", 0)
            slots = sc.get("slots", [])
            hp_pcts = sc.get("hp_pcts", [])
            cur_min_hp = sc.get("min_hp_pct", 100)
            last_hp_pcts = hp_pcts
            if hp_pcts:
                min_hp_seen = min(min_hp_seen, cur_min_hp)

            if turns_clicked == 0:
                initial_alive = alive
                if require_full and alive < 5:
                    bgr_s = grab_game_bgr(rect, SHOT_PATH)
                    pshot = save_party_crop(bgr_s)
                    return {
                        "ok": False,
                        "reason": "party_shortage",
                        "alive": alive,
                        "hp_pcts": hp_pcts,
                        "slots": slots,
                        "shot": SHOT_PATH,
                        "party_shot": pshot,
                    }
            else:
                if stop_on_death and initial_alive is not None and alive < initial_alive:
                    bgr_s = grab_game_bgr(rect, SHOT_PATH)
                    pshot = save_party_crop(bgr_s)
                    return {
                        "ok": False,
                        "reason": "hero_died",
                        "warning": "Dead units sink to bottom OUT slots (slot index != original order, and portraits can change across costume CDs). Inspect party_shot to identify who died; if unsure, use inspect_unit <slot> or prep open_battle to verify Chinese names before deciding retry prev vs retry start.",
                        "initial_alive": initial_alive,
                        "alive": alive,
                        "out_count": sum(1 for s in slots if s["present"] and not s["alive"]),
                        "hp_pcts": hp_pcts,
                        "slots": slots,
                        "history": history,
                        "shot": SHOT_PATH,
                        "party_shot": pshot,
                    }
                if stop_low_hp > 0 and cur_min_hp < stop_low_hp:
                    grab_game_bgr(rect, SHOT_PATH)
                    return {
                        "ok": False,
                        "reason": "low_hp_warning",
                        "alive": alive,
                        "hp_pcts": hp_pcts,
                        "min_hp_pct": cur_min_hp,
                        "slots": slots,
                        "history": history,
                        "shot": SHOT_PATH,
                    }

            turns_clicked += 1
            if turns_clicked > max_turns:
                grab_game_bgr(rect, SHOT_PATH)
                return {"ok": False, "reason": "max_turns_reached", "alive": alive, "hp_pcts": hp_pcts, "history": history, "shot": SHOT_PATH}

            click_norm(*NORM["battle"], rect, delay=0.25)
            history.append(f"battle_#{turns_clicked}(alive={alive}, hp={hp_pcts})")
            time.sleep(4.2)
            continue

        if st in ("REWARD", "MAP", "MAP_SELECTED"):
            grab_game_bgr(rect, SHOT_PATH)
            return {
                "ok": True,
                "end_state": st,
                "last_hp_pcts": last_hp_pcts,
                "min_hp_pct": min_hp_seen,
                "scores": sc,
                "history": history,
                "shot": SHOT_PATH,
            }

        time.sleep(0.8)

    grab_game_bgr(rect, SHOT_PATH)
    return {"ok": False, "reason": "timeout", "last_hp_pcts": last_hp_pcts, "history": history, "shot": SHOT_PATH}


def parse_coord_token(tok):
    """Accept normalized floats (0..1) or 2560x1600 baseline pixel ints."""
    a, b = [float(v) for v in tok.split(",")]
    if a > 1.0 or b > 1.0:
        return a / REF_W, b / REF_H
    return a, b


def main():
    if len(sys.argv) < 2:
        print(json.dumps({"error": "missing command"}))
        return
    cmd = sys.argv[1]

    if cmd == "alert":
        alert_user()
        print(json.dumps({"ok": True}))
        return

    rect = focus_game()

    if cmd == "state":
        bgr = grab_game_bgr(rect, SHOT_PATH)
        st, sc = detect_state(bgr)
        auto_dis = False
        if st in ("BATTLE_READY", "BATTLE_RUNNING") and sc.get("auto_battle_on"):
            _, auto_dis, _ = ensure_auto_battle_off(rect, bgr)
            bgr = grab_game_bgr(rect, SHOT_PATH)
            st, sc = detect_state(bgr)
        print(json.dumps({"state": st, "auto_battle_disabled": auto_dis, "rect": list(rect), "scores": sc, "shot": SHOT_PATH}, ensure_ascii=False))

    elif cmd == "ensure_no_auto":
        in_bat, dis, info = ensure_auto_battle_off(rect)
        grab_game_bgr(rect, SHOT_PATH)
        print(json.dumps({"ok": True, "in_battle": in_bat, "disabled": dis, "info": info, "shot": SHOT_PATH}))

    elif cmd == "step":
        res = cmd_step(rect)
        print(json.dumps(res, ensure_ascii=False))

    elif cmd == "fight":
        require_full = ("--allow-short" not in sys.argv)
        stop_on_death = ("--ignore-death" not in sys.argv)
        max_turns = 10
        stop_low_hp = 0
        if "--max-turns" in sys.argv:
            i = sys.argv.index("--max-turns")
            max_turns = int(sys.argv[i + 1])
        if "--stop-low-hp" in sys.argv:
            i = sys.argv.index("--stop-low-hp")
            stop_low_hp = int(sys.argv[i + 1])
        res = cmd_fight(rect, max_turns=max_turns, require_full=require_full, stop_on_death=stop_on_death, stop_low_hp=stop_low_hp)
        print(json.dumps(res, ensure_ascii=False))

    elif cmd == "retry":
        mode = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else "start"
        want_topdown = ("--topdown" in sys.argv)
        bgr = grab_game_bgr(rect)
        st, sc = detect_state(bgr)
        if st == "DEFEAT":
            click_norm(*NORM["defeat_retry"], rect, delay=0.8)
        else:
            # If an enemy/skill inspection overlay is open, the top-right Pause button is hidden;
            # click blank space first to dismiss the overlay so Pause becomes visible.
            if sc.get("pause", 0.0) < 0.72:
                click_norm(0.50, 0.25, rect, delay=0.45)
            click_norm(*NORM["pause_btn"], rect, delay=0.8)
            # Verify Pause menu actually opened (BATTLE_READY disappeared) before clicking retry
            if detect_state(grab_game_bgr(rect))[0] == "BATTLE_READY":
                click_norm(0.50, 0.25, rect, delay=0.45)
                click_norm(*NORM["pause_btn"], rect, delay=0.8)
                if detect_state(grab_game_bgr(rect))[0] == "BATTLE_READY":
                    grab_game_bgr(rect, SHOT_PATH)
                    print(json.dumps({"ok": False, "reason": "pause_menu_not_opened", "mode": mode, "shot": SHOT_PATH}, ensure_ascii=False))
                    return
            click_norm(*NORM["pause_retry"], rect, delay=0.8)
        target = NORM["retry_prev_turn"] if mode == "prev" else NORM["retry_from_start"]
        click_norm(*target, rect, delay=1.2)
        # Wait for BATTLE_READY after battle reload
        st2, sc2 = "OTHER", {}
        for _ in range(18):
            time.sleep(0.5)
            bgr2 = grab_game_bgr(rect)
            st2, sc2 = detect_state(bgr2)
            if st2 == "BATTLE_READY":
                ensure_auto_battle_off(rect, bgr2)
                if want_topdown:
                    click_norm(*NORM["topdown"], rect, delay=0.5)
                    for _ in range(8):
                        bgr_t = grab_game_bgr(rect)
                        if detect_state(bgr_t)[0] == "BATTLE_READY":
                            break
                        time.sleep(0.25)
                break
        bgr_f = grab_game_bgr(rect, SHOT_PATH)
        st2, sc2 = detect_state(bgr_f)
        print(json.dumps({"ok": st2 == "BATTLE_READY", "mode": mode, "state": st2, "scores": sc2, "shot": SHOT_PATH}, ensure_ascii=False))

    elif cmd == "topdown":
        click_norm(*NORM["topdown"], rect, delay=0.5)
        # Wait for the brief camera fade transition to finish so shot is never black
        st, sc = "OTHER", {}
        for _ in range(8):
            bgr = grab_game_bgr(rect)
            st, sc = detect_state(bgr)
            if st == "BATTLE_READY":
                break
            time.sleep(0.25)
        bgr = grab_game_bgr(rect, SHOT_PATH)
        st, sc = detect_state(bgr)
        print(json.dumps({"ok": st == "BATTLE_READY", "state": st, "scores": sc, "shot": SHOT_PATH}, ensure_ascii=False))

    elif cmd == "inspect_enemy":
        r, c = [int(v) - 1 for v in sys.argv[2].split(",")]
        click_norm(NORM["enemy_cols"][c], NORM["enemy_rows"][r], rect, delay=0.35)
        grab_game_bgr(rect, SHOT_PATH)
        print(json.dumps({"ok": True, "enemy_cell": [r + 1, c + 1], "shot": SHOT_PATH}))

    elif cmd == "inspect_unit":
        # Click left-panel unit card (slot 1..9, 6+ = summons) to view top-left Chinese name & skills.
        # Checks if drawer is already open for this slot so it NEVER toggles the drawer closed!
        oslot = int(sys.argv[2]) - 1
        if not (0 <= oslot < len(NORM["order_avatars"])):
            print(json.dumps({"ok": False, "reason": f"slot_out_of_range({oslot + 1})"}))
            return
        bgr = grab_game_bgr(rect)
        already_open, info = is_unit_drawer_open(bgr, oslot)
        if already_open:
            grab_game_bgr(rect, SHOT_PATH)
            print(json.dumps({"ok": True, "slot": oslot + 1, "already_open": True, "info": info, "shot": SHOT_PATH}))
        else:
            click_norm(*NORM["order_avatars"][oslot], rect, delay=0.35)
            bgr2 = grab_game_bgr(rect, SHOT_PATH)
            opened, info2 = is_unit_drawer_open(bgr2, oslot)
            print(json.dumps({"ok": True, "slot": oslot + 1, "already_open": False, "opened": opened, "info": info2, "shot": SHOT_PATH}))

    elif cmd == "swap_order":
        a, b = int(sys.argv[2]) - 1, int(sys.argv[3]) - 1
        drag_norm(*NORM["order_arrows"][a], *NORM["order_arrows"][b], rect, duration=0.45)
        grab_game_bgr(rect, SHOT_PATH)
        print(json.dumps({"ok": True, "swapped": [a + 1, b + 1], "shot": SHOT_PATH}))

    elif cmd == "drag_grid":
        r1, c1 = [int(v) - 1 for v in sys.argv[2].split(",")]
        r2, c2 = [int(v) - 1 for v in sys.argv[3].split(",")]
        before = grab_game_bgr(rect)
        drag_norm(NORM["ally_cols"][c1], NORM["ally_rows"][r1],
                  NORM["ally_cols"][c2], NORM["ally_rows"][r2], rect, duration=0.45)
        after = grab_game_bgr(rect, SHOT_PATH)
        verified, still_at_src, metrics = verify_grid_drag(before, after, r1, c1, r2, c2)
        attempts = 1
        if (not verified) and still_at_src:
            time.sleep(0.25)
            drag_norm(NORM["ally_cols"][c1], NORM["ally_rows"][r1],
                      NORM["ally_cols"][c2], NORM["ally_rows"][r2], rect, duration=0.60, steps=25)
            after = grab_game_bgr(rect, SHOT_PATH)
            verified, still_at_src, metrics = verify_grid_drag(before, after, r1, c1, r2, c2)
            attempts = 2
        print(json.dumps({
            "ok": verified,
            "verified": verified,
            "attempts": attempts,
            "moved": [[r1 + 1, c1 + 1], [r2 + 1, c2 + 1]],
            "metrics": metrics,
            "shot": SHOT_PATH,
        }))

    elif cmd == "replace":
        # replace <bench_slot 1..8> <row,col>
        # Bench index 1..8 fills left-to-right, top-to-bottom (2 columns per row)
        bslot = int(sys.argv[2]) - 1
        r, c = [int(v) - 1 for v in sys.argv[3].split(",")]
        br, bc = bslot // 2, bslot % 2
        click_norm(*NORM["replace_btn"], rect, delay=0.4)
        click_norm(NORM["bench_cols"][bc], NORM["bench_rows"][br], rect, delay=0.3)
        click_norm(NORM["ally_cols"][c], NORM["ally_rows"][r], rect, delay=0.35)
        click_norm(*NORM["replace_btn"], rect, delay=0.35)  # X button at same position
        bgr = grab_game_bgr(rect, SHOT_PATH)
        st, sc = detect_state(bgr)
        print(json.dumps({"ok": True, "state": st, "scores": sc, "shot": SHOT_PATH}, ensure_ascii=False))

    elif cmd == "set_skill":
        # set_skill <order_slot 1..9> <skill_idx 0..4>
        # Checks whether slot's skill drawer is already open so it NEVER toggles it closed!
        oslot = int(sys.argv[2]) - 1
        sidx = int(sys.argv[3])
        if not (0 <= oslot < len(NORM["order_avatars"])) or not (0 <= sidx < len(NORM["skill_slots"])):
            print(json.dumps({"ok": False, "reason": f"arg_out_of_range(slot={oslot + 1}, skill={sidx})"}))
            return
        bgr = grab_game_bgr(rect)
        was_open, _ = is_unit_drawer_open(bgr, oslot)
        if not was_open:
            click_norm(*NORM["order_avatars"][oslot], rect, delay=0.30)
            bgr = grab_game_bgr(rect)
            opened, _ = is_unit_drawer_open(bgr, oslot)
            if not opened:
                click_norm(*NORM["order_avatars"][oslot], rect, delay=0.35)
        click_norm(*NORM["skill_slots"][sidx], rect, delay=0.32)
        after = grab_game_bgr(rect, SHOT_PATH)
        sel_idx, sk_scores = detect_selected_skill_slot(after)
        verified = (sel_idx == sidx)
        if (not verified) and is_unit_drawer_open(after, oslot)[0]:
            click_norm(*NORM["skill_slots"][sidx], rect, delay=0.35)
            after = grab_game_bgr(rect, SHOT_PATH)
            sel_idx, sk_scores = detect_selected_skill_slot(after)
            verified = (sel_idx == sidx)
        print(json.dumps({
            "ok": verified,
            "verified": verified,
            "slot": oslot + 1,
            "skill": sidx,
            "selected_skill": sel_idx,
            "drawer_was_open": was_open,
            "sk_scores": sk_scores,
            "shot": SHOT_PATH,
        }))

    elif cmd == "pick":
        idx = int(sys.argv[2]) - 1
        total = int(sys.argv[3]) if len(sys.argv) > 3 else 4
        cards = NORM["reward_cards_3"] if total == 3 else NORM["reward_cards_4"]
        click_norm(*cards[idx], rect, delay=0.25)
        click_norm(*NORM["confirm"], rect, delay=0.4)
        time.sleep(1.5)
        bgr = grab_game_bgr(rect, SHOT_PATH)
        st, sc = detect_state(bgr)
        print(json.dumps({"ok": True, "picked": idx + 1, "state": st, "scores": sc, "shot": SHOT_PATH}, ensure_ascii=False))

    elif cmd == "reroll":
        click_norm(*NORM["reroll"], rect, delay=0.7)
        bgr = grab_game_bgr(rect, SHOT_PATH)
        st, sc = detect_state(bgr)
        print(json.dumps({"ok": True, "state": st, "scores": sc, "shot": SHOT_PATH}, ensure_ascii=False))

    elif cmd == "map_go":
        idx = int(sys.argv[2]) if len(sys.argv) > 2 else 0
        bgr = grab_game_bgr(rect)
        nodes = detect_map_highlights(bgr)
        if not nodes:
            st, sc = detect_state(bgr)
            if st == "MAP_SELECTED":
                click_norm(*NORM["go_floor"], rect, delay=0.5)
            else:
                grab_game_bgr(rect, SHOT_PATH)
                print(json.dumps({"ok": False, "reason": "no_highlight_nodes", "state": st, "shot": SHOT_PATH}))
                return
        else:
            fx, fy, _ = nodes[min(idx, len(nodes) - 1)]
            click_norm(fx, fy, rect, delay=0.5)
            click_norm(*NORM["go_floor"], rect, delay=0.5)
        # Wait until map screen is left so caller never mis-clicks BATTLE
        st2, sc2 = "OTHER", {}
        auto_dis = False
        for _ in range(14):
            time.sleep(0.5)
            bgr2 = grab_game_bgr(rect)
            st2, sc2 = detect_state(bgr2)
            if st2 not in ("MAP", "MAP_SELECTED", "OTHER"):
                if st2 in ("BATTLE_READY", "BATTLE_RUNNING") and sc2.get("auto_battle_on"):
                    _, auto_dis, _ = ensure_auto_battle_off(rect, bgr2)
                    bgr2 = grab_game_bgr(rect)
                    st2, sc2 = detect_state(bgr2)
                break
        grab_game_bgr(rect, SHOT_PATH)
        print(json.dumps({"ok": True, "all_nodes": nodes, "state": st2, "auto_battle_disabled": auto_dis, "scores": sc2, "shot": SHOT_PATH}, ensure_ascii=False))

    elif cmd == "map_peek":
        # map_peek <up|down|reset> [steps] — inspect higher/lower floors or snap back via '前往当前楼层'
        action = sys.argv[2] if len(sys.argv) > 2 else "up"
        steps = 1
        if len(sys.argv) > 3 and not sys.argv[3].startswith("--"):
            steps = max(1, min(3, int(sys.argv[3])))
        bgr = grab_game_bgr(rect)
        st, sc = detect_state(bgr)
        if st not in ("MAP", "MAP_SELECTED"):
            grab_game_bgr(rect, SHOT_PATH)
            print(json.dumps({"ok": False, "reason": f"not_in_map({st})", "state": st, "scores": sc, "shot": SHOT_PATH}, ensure_ascii=False))
            return
        cx = NORM["map_drag_x"]
        attempts = 1
        settled = True
        elapsed = 0.0
        frame_diff = 0.0
        if action == "up":
            for _ in range(steps):
                drag_norm(cx, 0.30, cx, 0.78, rect, duration=0.45, steps=20)
                time.sleep(0.15)
            _, settled, elapsed, frame_diff = wait_map_settled(rect, min_wait=0.20, max_wait=1.2, poll_interval=0.15)
        elif action == "down":
            for _ in range(steps):
                drag_norm(cx, 0.78, cx, 0.30, rect, duration=0.45, steps=20)
                time.sleep(0.15)
            _, settled, elapsed, frame_diff = wait_map_settled(rect, min_wait=0.20, max_wait=1.2, poll_interval=0.15)
        elif action == "reset":
            before_nodes = sc.get("map_nodes", [])
            before_y = (sum(n[1] for n in before_nodes) / len(before_nodes)) if before_nodes else None
            click_norm(*NORM["map_reset"], rect, delay=0.05)
            bgr_s, settled, elapsed, frame_diff = wait_map_settled(rect, min_wait=0.55, max_wait=2.5, poll_interval=0.15)
            after_nodes = detect_map_highlights(bgr_s)
            after_y = (sum(n[1] for n in after_nodes) / len(after_nodes)) if after_nodes else None
            # Retry once if nodes are still missing, or stayed unmoved near bottom edge (y > 0.72)
            # (safe & idempotent even on 1F where current floor naturally sits near bottom)
            need_retry = (len(after_nodes) == 0) or (
                after_y is not None and after_y > 0.72 and before_y is not None and abs(after_y - before_y) < 0.02
            )
            if need_retry:
                attempts = 2
                click_norm(*NORM["map_reset"], rect, delay=0.05)
                _, settled, elapsed2, frame_diff = wait_map_settled(rect, min_wait=0.55, max_wait=2.5, poll_interval=0.15)
                elapsed = round(elapsed + elapsed2, 2)
        else:
            print(json.dumps({"ok": False, "reason": f"unknown_map_peek_action({action})"}, ensure_ascii=False))
            return
        bgr2 = grab_game_bgr(rect, SHOT_PATH)
        st2, sc2 = detect_state(bgr2)
        nodes2 = sc2.get("map_nodes", [])
        ok = True if action != "reset" else (len(nodes2) > 0)
        out = {
            "ok": ok,
            "action": action,
            "attempts": attempts,
            "settled": settled,
            "elapsed_s": elapsed,
            "frame_diff": frame_diff,
            "state": st2,
            "scores": sc2,
            "note": "Run `map_peek reset` before `map_go` after scrolling so all current-floor glowing nodes stay centered." if action != "reset" else "Camera settled on current floor; map_nodes refreshed.",
            "shot": SHOT_PATH,
        }
        if not ok:
            out["reason"] = "map_reset_no_nodes"
        print(json.dumps(out, ensure_ascii=False))

    elif cmd == "shop_scroll":
        # shop_scroll <down|up> [ticks] [--drag] — scrolls ONLY and saves shot; NEVER auto-clicks items
        bgr = grab_game_bgr(rect)
        st, _ = detect_state(bgr)
        if st != "SHOP":
            grab_game_bgr(rect, SHOT_PATH)
            print(json.dumps({"ok": False, "reason": f"not_in_shop({st})", "state": st, "shot": SHOT_PATH}))
            return
        direction = sys.argv[2] if len(sys.argv) > 2 else "down"
        ticks = 5
        for arg in sys.argv[3:]:
            if not arg.startswith("--"):
                ticks = int(arg)
                break
        use_drag = ("--drag" in sys.argv)
        cx, cy = NORM["shop_scroll_center"]
        if use_drag:
            dy = -0.25 if direction == "down" else 0.25
            drag_norm(cx, cy, cx, max(0.20, min(0.85, cy + dy)), rect, duration=0.45)
        else:
            signed = -abs(ticks) if direction == "down" else abs(ticks)
            wheel_scroll_norm(cx, cy, signed, rect, delay=0.45)
        grab_game_bgr(rect, SHOT_PATH)
        print(json.dumps({"ok": True, "direction": direction, "note": "Inspect shot to verify exact post-scroll card coordinates before clicking.", "shot": SHOT_PATH}))

    elif cmd == "shop_buy":
        # Buy items ONLY (never auto-leave; caller must verify screenshot before shop_leave)
        bought = []
        for tok in sys.argv[2:]:
            r, c = [int(v) for v in tok.split(",")]
            click_norm(NORM["shop_cols"][c], NORM["shop_rows"][r], rect, delay=0.55)
            click_norm(*NORM["shop_buy_confirm"], rect, delay=0.75)
            bought.append([r, c])
        grab_game_bgr(rect, SHOT_PATH)
        print(json.dumps({"ok": True, "bought": bought, "shot": SHOT_PATH}))

    elif cmd == "shop_leave":
        click_norm(*NORM["back_btn"], rect, delay=0.35)
        click_norm(*NORM["popup_confirm"], rect, delay=0.4)
        time.sleep(1.5)
        bgr = grab_game_bgr(rect, SHOT_PATH)
        st, sc = detect_state(bgr)
        print(json.dumps({"ok": True, "state": st, "scores": sc, "shot": SHOT_PATH}, ensure_ascii=False))

    elif cmd == "prep":
        # prep open | open_reward | open_shop | open_map | open_battle | tab <costume|relic|mix> | close
        sub = sys.argv[2] if len(sys.argv) > 2 else "open"
        opened_from = None
        if sub == "open":
            bgr0 = grab_game_bgr(rect)
            st0, sc0 = detect_state(bgr0)
            state_to_key = {
                "REWARD": "prep_reward",
                "SHOP": "prep_shop",
                "MAP": "prep_map",
                "MAP_SELECTED": "prep_map",
                "BATTLE_READY": "prep_battle",
            }
            key = state_to_key.get(st0)
            if not key:
                grab_game_bgr(rect, SHOT_PATH)
                print(json.dumps({
                    "ok": False,
                    "reason": f"prep_unavailable_in_state({st0})",
                    "state": st0,
                    "scores": sc0,
                    "shot": SHOT_PATH,
                }, ensure_ascii=False))
                return
            click_norm(*NORM[key], rect, delay=0.45)
            opened_from = key
        elif sub == "open_reward":
            click_norm(*NORM["prep_reward"], rect, delay=0.45)
            opened_from = "prep_reward"
        elif sub == "open_shop":
            click_norm(*NORM["prep_shop"], rect, delay=0.45)
            opened_from = "prep_shop"
        elif sub == "open_map":
            click_norm(*NORM["prep_map"], rect, delay=0.45)
            opened_from = "prep_map"
        elif sub == "open_battle":
            click_norm(*NORM["prep_battle"], rect, delay=0.45)
            opened_from = "prep_battle"
        elif sub == "tab":
            tname = sys.argv[3] if len(sys.argv) > 3 else ""
            if tname not in NORM["prep_tabs"]:
                print(json.dumps({"ok": False, "reason": f"unknown_prep_tab({tname})"}, ensure_ascii=False))
                return
            click_norm(*NORM["prep_tabs"][tname], rect, delay=0.35)
        elif sub == "close":
            click_norm(*NORM["back_btn"], rect, delay=0.45)
        else:
            print(json.dumps({"ok": False, "reason": f"unknown_prep_subcommand({sub})"}, ensure_ascii=False))
            return
        bgr = grab_game_bgr(rect, SHOT_PATH)
        st, sc = detect_state(bgr)
        out = {"ok": True, "sub": sub, "state": st, "scores": sc, "shot": SHOT_PATH}
        if opened_from:
            out["opened_from"] = opened_from
        print(json.dumps(out, ensure_ascii=False))

    elif cmd == "click":
        for tok in sys.argv[2:]:
            fx, fy = parse_coord_token(tok)
            click_norm(fx, fy, rect, delay=0.3)
        time.sleep(0.4)
        bgr = grab_game_bgr(rect, SHOT_PATH)
        st, sc = detect_state(bgr)
        print(json.dumps({"ok": True, "state": st, "scores": sc, "shot": SHOT_PATH}, ensure_ascii=False))

    else:
        print(json.dumps({"error": f"unknown command: {cmd}"}))


if __name__ == "__main__":
    main()
