#!/usr/bin/env python3
"""
KBWarrior - a terminal typing speed test.

Run:  kbwarrior            (after `pip install -e .`)
  or: python kbwarrior.py
(Windows users: pip install windows-curses  -- see README.md)
"""

import json
import math
import os
import random
import sys
import time
from pathlib import Path

# Make the Esc key respond instantly (must be set before curses starts).
os.environ.setdefault("ESCDELAY", "25")

try:
    import curses
except ImportError:  # Windows without windows-curses
    print("KBWarrior needs the 'curses' module.")
    print("On Windows, install it with:  pip install windows-curses")
    sys.exit(1)

VERSION = "1.1.0"
DURATIONS = (15, 30, 60, 120)
MODE_NAMES = {15: "Sprint", 30: "Classic", 60: "Marathon", 120: "Endurance"}
SCORES_FILE = Path.home() / ".kbwarrior_scores.json"
HISTORY_FILE = Path.home() / ".kbwarrior_history.json"
HISTORY_LIMIT = 500  # keep the most recent tests only

WORDS = """
the be to of and a in that have it for not on with he as you do at this but his by from they we say her she or an
will my one all would there their what so up out if about who get which go me when make can like time no just him
know take people into year your good some could them see other than then now look only come its over think also
back after use two how our work first well way even new want because any these give day most us keyboard practice
speed accuracy finger screen window python simple random sentence typing quick brown jump lazy river mountain
coffee garden planet bridge silver orange thunder pencil journey whisper pattern balance rhythm warrior shield
sword castle dragon forest battle honor courage steady focus precise swift legend master command terminal
""".split()

FONT = {
    "K": ["#   #", "#  # ", "###  ", "#  # ", "#   #"],
    "B": ["#### ", "#   #", "#### ", "#   #", "#### "],
    "W": ["#   #", "#   #", "# # #", "## ##", "#   #"],
    "A": [" ### ", "#   #", "#####", "#   #", "#   #"],
    "R": ["#### ", "#   #", "#### ", "#  # ", "#   #"],
    "I": ["#####", "  #  ", "  #  ", "  #  ", "#####"],
    "O": [" ### ", "#   #", "#   #", "#   #", " ### "],
}


def make_banner(name="KBWARRIOR"):
    return [" ".join(FONT[c][row] for c in name) for row in range(5)]


RANKS = [(100, "LEGEND"), (80, "CHAMPION"), (60, "WARRIOR"),
         (40, "KNIGHT"), (20, "SQUIRE"), (0, "ROOKIE")]


def rank_for(wpm):
    for threshold, name in RANKS:
        if wpm >= threshold:
            return name
    return "ROOKIE"


def mode_name(duration):
    return MODE_NAMES.get(duration, "Custom")


def num(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


# ---------------------------------------------------------------- Persistence
def load_scores():
    try:
        return json.loads(SCORES_FILE.read_text())
    except (OSError, ValueError):
        return {}


def save_scores(scores):
    try:
        SCORES_FILE.write_text(json.dumps(scores, indent=2))
    except OSError:
        pass


def load_history():
    try:
        data = json.loads(HISTORY_FILE.read_text())
    except (OSError, ValueError):
        return []
    return [e for e in data if isinstance(e, dict)] if isinstance(data, list) else []


def add_history(history, result):
    if result["wpm"] <= 0:
        return
    history.append({
        "ts": int(time.time()),
        "duration": result["duration"],
        "wpm": round(result["wpm"], 1),
        "raw": round(result["raw"], 1),
        "acc": round(result["acc"], 1),
    })
    del history[:-HISTORY_LIMIT]
    try:
        HISTORY_FILE.write_text(json.dumps(history))
    except OSError:
        pass


# ------------------------------------------------------------------- Palette
class Palette:
    def __init__(self):
        curses.start_color()
        try:
            curses.use_default_colors()
            bg = -1
        except curses.error:
            bg = curses.COLOR_BLACK
        gray = 8 if curses.COLORS >= 16 else curses.COLOR_WHITE
        curses.init_pair(1, curses.COLOR_GREEN, bg)
        curses.init_pair(2, curses.COLOR_RED, bg)
        curses.init_pair(3, curses.COLOR_YELLOW, bg)
        curses.init_pair(4, curses.COLOR_CYAN, bg)
        curses.init_pair(5, curses.COLOR_WHITE, curses.COLOR_RED)
        curses.init_pair(6, gray, bg)
        self.good = curses.color_pair(1)
        self.bad = curses.color_pair(2)
        self.accent = curses.color_pair(3)
        self.info = curses.color_pair(4)
        self.bad_space = curses.color_pair(5)
        self.dim = curses.color_pair(6) | (0 if curses.COLORS >= 16 else curses.A_DIM)
        self.bold = curses.A_BOLD


# ------------------------------------------------------------ Drawing helpers
def put(win, y, x, text, attr=0):
    h, w = win.getmaxyx()
    if y < 0 or y >= h or x >= w:
        return
    if x < 0:
        text, x = text[-x:], 0
    try:
        win.addstr(y, x, text[: max(0, w - x - 1)], attr)
    except curses.error:
        pass


def put_segs(win, y, x, segs):
    for text, attr in segs:
        put(win, y, x, text, attr)
        x += len(text)


def center(win, y, text, attr=0, x0=0, width=None):
    if width is None:
        width = win.getmaxyx()[1]
    put(win, y, x0 + max(0, (width - len(text)) // 2), text, attr)


def center_segs(win, y, segs, x0=0, width=None):
    if width is None:
        width = win.getmaxyx()[1]
    total = sum(len(t) for t, _ in segs)
    put_segs(win, y, x0 + max(0, (width - total) // 2), segs)


def hints(win, y, items, pal, x0=0, width=None, gap=3):
    """Draw key hints in the style: [H] History   [Q] Quit"""
    if width is None:
        width = win.getmaxyx()[1]
    total = sum(len(k) + 3 + len(label) for k, label in items) + gap * (len(items) - 1)
    x = x0 + max(0, (width - total) // 2)
    for key, label in items:
        put(win, y, x, f"[{key}]", pal.accent | pal.bold)
        put(win, y, x + len(key) + 2, " " + label, pal.dim)
        x += len(key) + 3 + len(label) + gap


def rule(win, y, x, w, attr=0):
    try:
        win.hline(y, x, curses.ACS_HLINE | attr, w)
    except curses.error:
        pass


def box(win, y, x, h, w, attr=0):
    try:
        win.hline(y, x + 1, curses.ACS_HLINE | attr, w - 2)
        win.hline(y + h - 1, x + 1, curses.ACS_HLINE | attr, w - 2)
        win.vline(y + 1, x, curses.ACS_VLINE | attr, h - 2)
        win.vline(y + 1, x + w - 1, curses.ACS_VLINE | attr, h - 2)
    except curses.error:
        pass
    for yy, xx, ch in ((y, x, curses.ACS_ULCORNER), (y, x + w - 1, curses.ACS_URCORNER),
                       (y + h - 1, x, curses.ACS_LLCORNER), (y + h - 1, x + w - 1, curses.ACS_LRCORNER)):
        try:
            win.addch(yy, xx, ch | attr)
        except curses.error:
            pass


def panel(win, y, x, h, w, pal, title=None):
    box(win, y, x, h, w, pal.dim)
    if title:
        put(win, y, x + 2, title, pal.accent | pal.bold)


def wrap(text, width):
    """Split text into lines of (start, end) char ranges, plus a char->line map."""
    lines, char_line = [], []
    start = pos = 0
    for word in text.split(" ")[:-1]:  # text always ends with a space
        tok = len(word) + 1
        if pos > start and pos - start + tok > width:
            lines.append((start, pos))
            start = pos
        char_line.extend([len(lines)] * tok)
        pos += tok
    lines.append((start, pos))
    return lines, char_line


def sparkline(samples, width):
    if not samples:
        return "n/a"
    if len(samples) > width:
        samples = samples[:: math.ceil(len(samples) / width)]
    ramp = "._-~=+*#"
    mx = max(samples) or 1
    return "".join(ramp[int(v / mx * (len(ramp) - 1))] for v in samples)


def draw_chart(win, y, x, samples, width, height, pal):
    """A small bar chart of WPM over time. Uses only plain ASCII."""
    label_w = 5
    plot_w = max(1, width - label_w)
    if not samples:
        put(win, y + height // 2, x + label_w, "not enough data", pal.dim)
        return
    mx = max(samples) or 1
    n = len(samples)
    if n > plot_w:
        data, col_w = samples[:: math.ceil(n / plot_w)], 1
    else:
        data, col_w = samples, max(1, min(3, plot_w // n))
    for r in range(height):
        label = f"{mx:.0f}" if r == 0 else ("0" if r == height - 1 else "")
        put(win, y + r, x, label.rjust(label_w - 1) + "|", pal.dim)
        for ci, v in enumerate(data):
            fill = max(1, int(round(v / mx * height))) if v > 0 else 0
            if fill >= height - r:
                bar = "#" * (col_w - 1 if col_w > 1 else 1)
                put(win, y + r, x + label_w + ci * col_w, bar, pal.info)
    put(win, y + height, x + label_w - 1, "+" + "-" * (min(len(data) * col_w, plot_w) + 1), pal.dim)
    put(win, y + height + 1, x + label_w, "0s", pal.dim)
    end_label = f"{len(samples)}s"
    put(win, y + height + 1, x + label_w + min(len(data) * col_w, plot_w) - len(end_label) + 1, end_label, pal.dim)


# -------------------------------------------------------------------- Session
class Session:
    def __init__(self, duration):
        self.duration = duration
        words = []
        while len(words) < 400:
            w = random.choice(WORDS)
            if not words or w != words[-1]:
                words.append(w)
        self.text = " ".join(words) + " "
        self.typed = []
        self.correct = 0
        self.errors = 0
        self.total = 0
        self.start = None
        self.samples = []
        self.next_sample = 1
        self.wrap_width = None
        self.lines = []
        self.char_line = []

    def rewrap(self, width):
        self.wrap_width = width
        self.lines, self.char_line = wrap(self.text, width)

    def elapsed(self):
        return 0.0 if self.start is None else time.time() - self.start

    def wpm(self, elapsed=None):
        e = self.elapsed() if elapsed is None else elapsed
        return (self.correct / 5) / (e / 60) if e > 0.5 else 0.0

    def accuracy(self):
        return 100.0 * (self.total - self.errors) / self.total if self.total else 100.0

    def type_char(self, ch):
        if self.start is None:
            self.start = time.time()
        idx = len(self.typed)
        self.typed.append(ch)
        self.total += 1
        if ch == self.text[idx]:
            self.correct += 1
        else:
            self.errors += 1

    def backspace(self):
        if self.typed:
            idx = len(self.typed) - 1
            if self.typed.pop() == self.text[idx]:
                self.correct -= 1

    def result(self):
        e = max(0.001, min(self.elapsed(), self.duration))
        return {
            "duration": self.duration,
            "elapsed": e,
            "wpm": self.wpm(e),
            "raw": (len(self.typed) / 5) / (e / 60),
            "acc": self.accuracy(),
            "correct": self.correct,
            "wrong": len(self.typed) - self.correct,
            "samples": self.samples,
        }


# ------------------------------------------------------------------ Test view
def draw_test(stdscr, pal, s):
    h, w = stdscr.getmaxyx()
    stdscr.erase()
    if h < 15 or w < 50:
        put(stdscr, 0, 0, "Terminal too small - need at least 50x15", pal.bad)
        stdscr.refresh()
        return

    bw = min(w - 4, 78)
    x0 = (w - bw) // 2
    y0 = max(0, (h - 15) // 2)
    inner = bw - 4
    if s.wrap_width != inner:
        s.rewrap(inner)

    e = s.elapsed()
    remaining = max(0.0, s.duration - e)
    started = s.start is not None
    acc = s.accuracy()
    acc_attr = pal.good if acc >= 95 else pal.accent if acc >= 85 else pal.bad
    time_attr = (pal.bad if remaining <= 5 else pal.accent if remaining <= 10 else pal.info) if started else pal.info

    # header
    put(stdscr, y0, x0, "KBWARRIOR", pal.accent | pal.bold)
    tag = f"{mode_name(s.duration)} - {s.duration}s"
    put(stdscr, y0, x0 + bw - len(tag), tag, pal.dim)
    rule(stdscr, y0 + 1, x0, bw, pal.dim)

    # stats
    for col, (label, value, attr) in enumerate((
        ("TIME", f"{math.ceil(remaining)}s", time_attr),
        ("WPM", f"{s.wpm():.0f}", pal.good),
        ("ACCURACY", f"{acc:.0f}%", acc_attr),
    )):
        cx = x0 + col * (bw // 3)
        put(stdscr, y0 + 2, cx, label, pal.dim)
        put(stdscr, y0 + 3, cx, value, attr | pal.bold)

    # progress bar
    fill = int((bw - 2) * min(1.0, e / s.duration))
    bar = ("=" * (fill - 1) + ">") if fill > 0 else ""
    put_segs(stdscr, y0 + 4, x0, [("[", pal.dim), (bar.ljust(bw - 2), time_attr), ("]", pal.dim)])

    # text panel
    panel(stdscr, y0 + 6, x0, 6, bw, pal, " TYPE THIS ")
    pos = len(s.typed)
    cur = s.char_line[min(pos, len(s.text) - 1)]
    top = max(0, cur - 1)
    for row, (start, end) in enumerate(s.lines[top: top + 4]):
        for i in range(start, end):
            ch = s.text[i]
            if i < pos:
                if s.typed[i] == ch:
                    attr = pal.good
                else:
                    attr = pal.bad_space if ch == " " else pal.bad | curses.A_BOLD
            elif i == pos:
                attr = curses.A_REVERSE | pal.bold
            else:
                attr = pal.dim
            put(stdscr, y0 + 7 + row, x0 + 2 + (i - start), ch, attr)

    # status line
    if not started:
        blink = "_" if int(time.time() * 2) % 2 == 0 else " "
        put_segs(stdscr, y0 + 12, x0, [("C:\\KBWARRIOR> ", pal.accent),
                                       ("start typing to begin", pal.dim), (blink, pal.accent)])
    else:
        put_segs(stdscr, y0 + 12, x0, [
            ("keys ", pal.dim), (f"{s.total}", pal.bold),
            ("   errors ", pal.dim), (f"{s.errors}", pal.bad if s.errors else pal.bold),
        ])

    hints(stdscr, y0 + 14, [("Tab", "Restart"), ("Esc", "Menu"), ("Ctrl+C", "Quit")], pal, x0, bw)
    stdscr.refresh()


def run_test(stdscr, pal, duration):
    s = Session(duration)
    stdscr.timeout(100)
    while True:
        draw_test(stdscr, pal, s)
        key = stdscr.getch()
        if key == 27:
            return "menu", None
        if key == 9:
            return "restart", None
        if key in (curses.KEY_BACKSPACE, 127, 8):
            s.backspace()
        elif 32 <= key <= 126:
            s.type_char(chr(key))
            if len(s.typed) >= len(s.text):
                return "done", s.result()
        if s.start is not None:
            e = s.elapsed()
            while s.next_sample <= min(e, duration):
                s.samples.append(s.wpm())
                s.next_sample += 1
            if e >= duration:
                return "done", s.result()


# ---------------------------------------------------------------- Results view
def draw_results(stdscr, pal, r, new_best, best):
    h, w = stdscr.getmaxyx()
    stdscr.erase()
    bw = min(w - 2, 58)
    with_chart = h >= 21 and bw >= 50
    bh = 19 if with_chart else 14
    if h < bh or bw < 44:
        put(stdscr, 0, 0, "Terminal too small for results", pal.bad)
        put(stdscr, 1, 0, f"WPM {r['wpm']:.1f}  ACC {r['acc']:.1f}%  [Enter] Retry  [Esc] Menu")
        stdscr.refresh()
        return
    x0, y0 = (w - bw) // 2, max(0, (h - bh) // 2)
    panel(stdscr, y0, x0, bh, bw, pal, " RESULTS ")
    mode = f" {mode_name(r['duration'])} - {r['duration']}s "
    put(stdscr, y0, x0 + bw - len(mode) - 2, mode, pal.dim)

    center(stdscr, y0 + 2, f"~ {rank_for(r['wpm'])} ~", pal.accent | pal.bold, x0, bw)

    acc_attr = pal.good if r["acc"] >= 95 else pal.accent if r["acc"] >= 85 else pal.bad

    def row(y, label, value, attr=0, extra=None):
        put(stdscr, y, x0 + 4, f"{label:<12}", pal.dim)
        put(stdscr, y, x0 + 17, value, attr | pal.bold)
        if extra:
            put(stdscr, y, x0 + 17 + len(value) + 2, extra, pal.accent | pal.bold)

    row(y0 + 4, "WPM", f"{r['wpm']:.1f}", pal.good, "** NEW BEST **" if new_best else None)
    row(y0 + 5, "RAW WPM", f"{r['raw']:.1f}")
    row(y0 + 6, "ACCURACY", f"{r['acc']:.1f}%", acc_attr)
    row(y0 + 7, "CHARACTERS", f"{r['correct']} ok / {r['wrong']} wrong")
    row(y0 + 8, f"BEST ({r['duration']}s)", f"{best:.1f} wpm" if best else "--", pal.info)

    if with_chart:
        put(stdscr, y0 + 10, x0 + 4, "SPEED", pal.dim)
        put(stdscr, y0 + 10, x0 + 10, "words per minute, second by second", pal.dim)
        draw_chart(stdscr, y0 + 11, x0 + 3, r["samples"], bw - 7, 4, pal)
        hints_y = y0 + 17
    else:
        put(stdscr, y0 + 10, x0 + 4, f"{'SPEED':<12}", pal.dim)
        put(stdscr, y0 + 10, x0 + 17, sparkline(r["samples"], bw - 21), pal.info)
        hints_y = y0 + 12
    hints(stdscr, hints_y, [("Enter", "Retry"), ("Esc", "Menu")], pal, x0, bw)
    stdscr.refresh()


def drain_input(stdscr):
    """Discard any queued keystrokes (curses.flushinp() crashes on Windows)."""
    stdscr.timeout(0)
    for _ in range(2000):
        if stdscr.getch() == -1:
            break


def show_results(stdscr, pal, r, new_best, best):
    drain_input(stdscr)
    stdscr.timeout(100)
    shown = time.time()
    while True:
        draw_results(stdscr, pal, r, new_best, best)
        key = stdscr.getch()
        if time.time() - shown < 1.5:  # ignore keystrokes still in flight
            continue
        # Only non-typing keys act here, so stray letters can't close the game.
        if key in (10, 13, 9, curses.KEY_ENTER):
            return "retry"
        if key == 27:
            return "menu"


# --------------------------------------------------------------- History view
def draw_history(stdscr, pal, history, offset):
    h, w = stdscr.getmaxyx()
    stdscr.erase()
    bw, bh = min(w - 2, 64), min(h - 1, 24)
    if bw < 54 or bh < 12:
        put(stdscr, 0, 0, "Terminal too small for history (need 54x13)", pal.bad)
        put(stdscr, 1, 0, "[Esc] Back", pal.dim)
        stdscr.refresh()
        return offset
    x0, y0 = (w - bw) // 2, max(0, (h - bh) // 2)
    panel(stdscr, y0, x0, bh, bw, pal, " HISTORY ")

    entries = list(reversed(history))  # newest first
    rows = bh - 9
    offset = max(0, min(offset, max(0, len(entries) - rows)))

    if not entries:
        center(stdscr, y0 + bh // 2 - 1, "No tests yet. Go set a record!", pal.dim, x0, bw)
        hints(stdscr, y0 + bh - 2, [("Esc", "Back")], pal, x0, bw)
        stdscr.refresh()
        return offset

    wpms = [num(e.get("wpm")) for e in entries[::-1]]
    best = max(wpms)
    put_segs(stdscr, y0 + 2, x0 + 3, [
        ("TESTS ", pal.dim), (f"{len(wpms)}", pal.bold),
        ("   AVG ", pal.dim), (f"{sum(wpms) / len(wpms):.1f}", pal.bold),
        ("   BEST ", pal.dim), (f"{best:.1f}", pal.accent | pal.bold),
    ])
    trend_w = bw - 14
    put(stdscr, y0 + 3, x0 + 3, "TREND ", pal.dim)
    put(stdscr, y0 + 3, x0 + 9, sparkline(wpms[-trend_w:], trend_w), pal.info)

    put(stdscr, y0 + 5, x0 + 3, f"{'DATE':<16}  {'TIME':>5}  {'WPM':>6}  {'ACC':>6}  RANK", pal.dim)
    rule(stdscr, y0 + 6, x0 + 3, bw - 6, pal.dim)

    for i, e in enumerate(entries[offset: offset + rows]):
        try:
            date = time.strftime("%Y-%m-%d %H:%M", time.localtime(int(num(e.get("ts")))))
        except (OSError, ValueError, OverflowError):
            date = "unknown"
        wpm = num(e.get("wpm"))
        is_best = wpm == best
        put(stdscr, y0 + 7 + i, x0 + 3,
            f"{date:<16}  {int(num(e.get('duration'))):>4}s  {wpm:>6.1f}  {num(e.get('acc')):>5.1f}%  "
            f"{rank_for(wpm):<8}{' *' if is_best else ''}",
            pal.accent if is_best else 0)

    shown = f" {offset + 1}-{min(offset + rows, len(entries))} of {len(entries)} "
    put(stdscr, y0 + bh - 1, x0 + bw - len(shown) - 3, shown, pal.dim)
    hints(stdscr, y0 + bh - 2, [("Up/Down", "Scroll"), ("PgUp/PgDn", "Page"), ("Esc", "Back")], pal, x0, bw)
    stdscr.refresh()
    return offset


def run_history(stdscr, pal, history):
    stdscr.timeout(-1)
    offset = 0
    while True:
        offset = draw_history(stdscr, pal, history, offset)
        key = stdscr.getch()
        if key in (curses.KEY_UP, ord("k")):
            offset -= 1
        elif key in (curses.KEY_DOWN, ord("j")):
            offset += 1
        elif key == curses.KEY_PPAGE:
            offset -= 10
        elif key == curses.KEY_NPAGE:
            offset += 10
        elif key == curses.KEY_HOME:
            offset = 0
        elif key == curses.KEY_END:
            offset = 10 ** 6
        elif key in (27, 10, 13, curses.KEY_ENTER, ord("q"), ord("Q"), ord("h"), ord("H")):
            return


# ------------------------------------------------------------------ Menu view
def draw_menu(stdscr, pal, scores, history, idx):
    h, w = stdscr.getmaxyx()
    stdscr.erase()
    panel_h = len(DURATIONS) + 4
    pw = 46

    banner = make_banner()
    compact = w < len(banner[0]) + 4 or h < len(banner) + 2 + panel_h + 7
    if compact:
        banner = ["[ KBWARRIOR ]"]
    sub_lines = 1 if compact else 2
    total = len(banner) + sub_lines + panel_h + 7
    y = max(0, (h - total) // 2)

    shades = [pal.accent, pal.accent, pal.good, pal.info, pal.info]
    for i, line in enumerate(banner):
        center(stdscr, y, line, (shades[i % len(shades)] if not compact else pal.accent) | pal.bold)
        y += 1
    y += 1
    if not compact:
        center(stdscr, y, f"KBWarrior [Version {VERSION}]", pal.dim)
        y += 1
    center(stdscr, y, "Train your fingers. Defeat your WPM.", pal.dim)
    y += 2

    px = max(0, (w - pw) // 2)
    panel(stdscr, y, px, panel_h, pw, pal, " SELECT MODE ")
    for i, d in enumerate(DURATIONS):
        best = scores.get(str(d), {}).get("wpm")
        best_text = f"{best:.0f} wpm" if best else "--"
        selected = i == idx
        text = f" {'>' if selected else ' '} [{i + 1}]  {d:>3}s  {mode_name(d):<10}  best: {best_text:<8}"
        put(stdscr, y + 2 + i, px + 1, text.ljust(pw - 2),
            (curses.A_REVERSE | pal.bold) if selected else pal.info)
    y += panel_h + 1

    if history:
        top = max(num(e.get("wpm")) for e in history)
        center_segs(stdscr, y, [
            ("Tests played ", pal.dim), (f"{len(history)}", pal.bold),
            ("    Best ", pal.dim), (f"{top:.1f} WPM", pal.accent | pal.bold),
            ("    Rank ", pal.dim), (rank_for(top), pal.good | pal.bold),
        ])
    else:
        center(stdscr, y, "No tests yet - pick a mode and start typing!", pal.dim)
    y += 2

    hints(stdscr, y, [("Up/Down", "Select"), ("Enter", "Start"), ("1-4", "Quick start")], pal)
    hints(stdscr, y + 1, [("H", "History"), ("Q", "Quit")], pal)
    stdscr.refresh()


def run_menu(stdscr, pal, scores, history, idx):
    stdscr.timeout(-1)
    while True:
        draw_menu(stdscr, pal, scores, history, idx)
        key = stdscr.getch()
        if key in (curses.KEY_UP, curses.KEY_LEFT, ord("k")):
            idx = (idx - 1) % len(DURATIONS)
        elif key in (curses.KEY_DOWN, curses.KEY_RIGHT, ord("j")):
            idx = (idx + 1) % len(DURATIONS)
        elif ord("1") <= key < ord("1") + len(DURATIONS):
            return "start", key - ord("1")
        elif key in (10, 13, 32, curses.KEY_ENTER):
            return "start", idx
        elif key in (ord("h"), ord("H")):
            return "history", idx
        elif key in (27, ord("q"), ord("Q")):
            return "quit", idx


# ------------------------------------------------------------------------ App
def record(scores, result):
    key = str(result["duration"])
    prev = scores.get(key, {}).get("wpm", 0)
    if result["wpm"] > 0 and result["wpm"] > prev:
        scores[key] = {"wpm": round(result["wpm"], 1), "acc": round(result["acc"], 1)}
        save_scores(scores)
        return True
    return False


def app(stdscr):
    try:
        curses.curs_set(0)
    except curses.error:
        pass
    pal = Palette()
    scores = load_scores()
    history = load_history()
    idx = 1
    while True:
        choice, idx = run_menu(stdscr, pal, scores, history, idx)
        if choice == "quit":
            return
        if choice == "history":
            run_history(stdscr, pal, history)
            continue
        duration = DURATIONS[idx]
        while True:
            action, result = run_test(stdscr, pal, duration)
            if action == "menu":
                break
            if action == "restart":
                continue
            new_best = record(scores, result)
            add_history(history, result)
            best = scores.get(str(duration), {}).get("wpm")
            choice = show_results(stdscr, pal, result, new_best, best)
            if choice == "retry":
                continue
            if choice == "menu":
                break
            return


def main():
    try:
        curses.wrapper(app)
    except KeyboardInterrupt:
        pass
    except Exception:
        import traceback
        details = traceback.format_exc()
        log = Path.home() / ".kbwarrior_crash.log"
        try:
            log.write_text(details)
        except OSError:
            pass
        print("KBWarrior crashed. Please copy the error below:\n")
        print(details)
        print(f"(also saved to {log})")
        input("\nPress Enter to exit...")
        return
    print("Thanks for playing KBWarrior. Stay fast!")


if __name__ == "__main__":
    main()
