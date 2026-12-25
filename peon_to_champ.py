#!/usr/bin/env python3
"""
PEON TO CHAMP  -  a 2D boxing incremental + life sim, with Punch-Out style fights.

Setup:   pip install pygame
Run:     python peon_to_champ.py

THE DAY     24-hour clock (1 hour = 20 seconds). Sleep before 2:00 AM or you PASS OUT and wake
            at 8:00 AM FATIGUED. Night sleep beats daytime naps. Jobs, exams and the store have hours.
CURRENCIES  Strength Power (SP) and study hours only grow. Cash ($) is what you spend.
NEEDS       Energy, Food, Spirit drain over time. Automate them (LIFE), upgrade your HOME,
            or grab a quick fix from the SHOP (energy bars, shakes, juices, boosts - some crash).
STUDYING    Press Q (or STUDY) to start a study session: time flies and your study HOURS are logged.
            Sit exams in the EXAM tab (9AM-5PM). More logged hours = better odds; 100% once you
            have put in the full hours. Degrees unlock higher-paying JOBS.
SKILL TREE  Press K. Seven branches (bag, gloves, sleep, study, body, business, fighter). Buy with
            cash; higher tiers need more Strength Power. Time is paused while you browse.
FREELANCE   Own a Laptop? Take a gamble from home (JOBS tab): Safe, Risky or Moonshot.
BAGS        Upgrade your punching bag (GYM tab): sack > leather > barbed wire > rocks > raw meat > iron > meteorite.
KEYS        SPACE train  S sleep  E eat  R relax  Q study  W work  K skill tree  ESC menu  F11 fullscreen
AUDIO       All sounds and music are generated in code. Adjust in ESC > Settings.
OFFLINE     Closed-game progress: 2% of passive rate, max 4h credit per 24h, capped per return.
FIGHTING    LEFT/RIGHT (A/D) dodge AWAY from the punch  DOWN (S) block  Z / X punch  ESC give up
            Punch in the last instant of a wind-up for a COUNTER; punch after a whiff for full damage.
"""
import json
import math
import os
import random
import sys
import time
from array import array

import pygame
from pygame import gfxdraw

W, H = 960, 600
FPS = 60
def _save_path():
    # Next to the script when run normally; in %APPDATA% (or home) when packaged as an .exe.
    if getattr(sys, "frozen", False):
        base = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "PeonToChamp")
        try:
            os.makedirs(base, exist_ok=True)
        except Exception:
            base = os.path.dirname(sys.executable)
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "peon_save.json")


SAVE = _save_path()

# ----------------------------------------------------------------- game data
LOC = [  # name, punch-power multiplier (training quality), cost
    ("Dusty Basement", 1.0, 0),
    ("Cheapskate Gym", 1.5, 200),
    ("Neighborhood Boxing Gym", 2.2, 1800),
    ("Rooftop Ring", 3.2, 14000),
    ("Pro Arena", 4.6, 90000),
    ("The Dojo", 6.5, 350000),
]
PARTNER_PS = [0.4, 3, 25, 250, 3000, 40000]   # SP/sec one sparring partner adds at each gym. Nothing is passive until you buy it.
STUDENT_MULT = 0.6                          # a dojo student is worth this many sparring partners
RANKS = ["Peon", "Rookie", "Scrapper", "Brawler", "Contender", "Veteran",
         "Ring Legend", "Champ", "Machine Breaker"]

ALL = ["jab", "hookL", "hookR"]
OPP = [
    dict(n="Street Scrapper", d="Picks fights outside corner stores.", p=100, atk=8,
         wind=0.95, idle=(0.9, 1.5), moves=ALL, combo=0.0,
         look=dict(kind="tank", skin=(224, 172, 125), shirt=(190, 190, 190), pants=(60, 70, 110),
                   glove=(200, 50, 50), w=110, hr=40)),
    dict(n="Alley Gang Thug", d="Brought three friends. You face one.", p=800, atk=10,
         wind=0.85, idle=(0.8, 1.3), moves=ALL, combo=0.15,
         look=dict(kind="bandana", skin=(170, 120, 85), shirt=(90, 40, 120), pants=(30, 30, 40),
                   glove=(40, 40, 40), w=120, hr=42)),
    dict(n="Biker Brute", d="Leather vest, chain wallet, bad attitude.", p=6000, atk=13,
         wind=0.75, idle=(0.8, 1.2), moves=ALL + ["heavy"], combo=0.2,
         look=dict(kind="helmet", skin=(210, 160, 120), shirt=(28, 28, 28), pants=(45, 50, 70),
                   glove=(30, 30, 30), w=150, hr=44)),
    dict(n="Scrawny Eddie", d="Looks like an underdog. Hits like a truck.", p=60000, atk=15,
         wind=0.6, idle=(0.5, 1.0), moves=ALL, combo=0.35,
         look=dict(kind="glasses", skin=(240, 200, 170), shirt=(230, 230, 230), pants=(120, 120, 140),
                   glove=(60, 120, 200), w=80, hr=36)),
    dict(n="Mountain Marcus", d="Every muscle has its own muscle.", p=800000, atk=18,
         wind=0.65, idle=(0.7, 1.1), moves=ALL + ["heavy"], combo=0.2,
         look=dict(kind="buff", skin=(200, 140, 100), shirt=None, pants=(200, 60, 40),
                   glove=(240, 240, 240), w=190, hr=40)),
    dict(n="The Gang Boss", d="Nobody has ever seen him lose.", p=15000000, atk=20,
         wind=0.55, idle=(0.6, 1.0), moves=ALL + ["heavy"], combo=0.35,
         look=dict(kind="suit", skin=(210, 160, 120), shirt=(30, 30, 40), pants=(30, 30, 40),
                   glove=(20, 20, 20), w=140, hr=42)),
    dict(n="Reigning Champ", d="Undefeated for twelve years.", p=500000000, atk=23,
         wind=0.5, idle=(0.5, 0.9), moves=ALL + ["heavy"], combo=0.4,
         look=dict(kind="champ", skin=(160, 110, 80), shirt=None, pants=(230, 190, 50),
                   glove=(230, 190, 50), w=150, hr=42)),
    dict(n="CLANKER-9000", d="Calculates your every move. No mercy.", p=25000000000, atk=28,
         wind=0.42, idle=(0.4, 0.8), moves=ALL + ["heavy"], combo=0.5,
         look=dict(kind="robot", skin=None, shirt=(120, 125, 135), pants=(80, 85, 95),
                   glove=(200, 40, 40), w=170, hr=44)),
]


# Per-opponent difficulty, index 0 (Scrapper) .. 7 (CLANKER). Reaction time gets tighter every round.
DIFF = dict(
    tell=[0.90, 0.72, 0.58, 0.46, 0.38, 0.34, 0.30, 0.28],       # wind-up (your warning) in seconds
    jit=[0.04, 0.10, 0.14, 0.18, 0.22, 0.24, 0.26, 0.28],        # random variation, so you can't learn the rhythm
    cw=[0.16, 0.13, 0.105, 0.085, 0.072, 0.064, 0.058, 0.052],    # counter window: the last slice before the strike
    feint=[0, 0, 0.06, 0.10, 0.14, 0.16, 0.20, 0.24],           # chance of a fake wind-up
    adapt=[0, 0, 0, 0.12, 0.20, 0.30, 0.40, 0.55],              # chance he reads your dodge / block habits
    riposte=[0, 0, 0.05, 0.10, 0.15, 0.20, 0.28, 0.35],         # chance he punishes you for mashing at his guard
    rec=[1.0, 0.9, 0.78, 0.66, 0.55, 0.46, 0.38, 0.32],         # opening after you dodge
    rec_hit=[0.7, 0.62, 0.55, 0.48, 0.42, 0.36, 0.30, 0.26],    # opening after his punch lands
    stun=[0.8, 0.7, 0.6, 0.5, 0.42, 0.36, 0.30, 0.26],         # stun after a counter
    cmult=[2.0, 2.0, 1.8, 1.7, 1.6, 1.5, 1.4, 1.3],             # counter damage multiplier
    smult=[1.3, 1.25, 1.2, 1.15, 1.1, 1.05, 1.0, 1.0],             # damage vs a stunned fighter
    guard=[0.25, 0.22, 0.18, 0.14, 0.10, 0.07, 0.04, 0.02],     # damage vs his guard
    idle=[(0.9, 1.5), (0.8, 1.3), (0.65, 1.1), (0.5, 0.9), (0.4, 0.75), (0.32, 0.6), (0.25, 0.48), (0.2, 0.38)],
    chain=[0, 1, 1, 1, 2, 2, 2, 2], combo=[0.0, 0.10, 0.14, 0.18, 0.22, 0.24, 0.27, 0.30],
    atk=[9, 12, 15, 18, 21, 24, 27, 30],
    hp=[100, 130, 165, 205, 250, 300, 340, 400],                # bosses take a real fight to bring down
)
PATTERNS = [None, ["hookL", "hookR"], ["jab", "hookL", "hookR"], ["hookR", "hookL", "jab"], ["jab", "jab", "hookL"],
            ["hookL", "hookR", "heavy"], ["jab", "hookR", "hookL", "heavy"], None]   # learnable combos (the robot improvises)
for _i, _o in enumerate(OPP):
    for _k, _v in DIFF.items():
        _o[_k] = _v[_i]


def clamp(x, a, b):
    return max(a, min(b, x))


def lerp(a, b, t):
    return a + (b - a) * t


def fmt(n):
    if n < 1000:
        return f"{n:.1f}" if n < 10 and n != int(n) else str(int(n))
    for u in "KMBT":
        n /= 1000
        if n < 1000 or u == "T":
            return f"{n:.2f}{u}" if n < 10 else f"{n:.1f}{u}"


# ----------------------------------------------------------------- fight logic
# ----------------------------------------------------------------- modern look: cached gradients, soft shadows, glows
_GRAD, _SHADOW, _GLOW = {}, {}, {}


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def shade(c, f):
    return tuple(int(clamp(v * f, 0, 255)) for v in c[:3])


def vgrad(w, h, top, bot, radius=0):
    key = (w, h, top, bot, radius)
    g = _GRAD.get(key)
    if g is None:
        g = pygame.Surface((w, h), pygame.SRCALPHA)
        for y in range(h):
            pygame.draw.line(g, mix(top, bot, y / max(1, h - 1)) + (255,), (0, y), (w, y))
        if radius:
            m = pygame.Surface((w, h), pygame.SRCALPHA)
            pygame.draw.rect(m, (255, 255, 255, 255), (0, 0, w, h), border_radius=radius)
            g.blit(m, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        _GRAD[key] = g
    return g


def soft_shadow(w, h, radius=10, spread=8, alpha=110):
    key = (w, h, radius, spread, alpha)
    sh = _SHADOW.get(key)
    if sh is None:
        big = pygame.Surface((w + spread * 2, h + spread * 2), pygame.SRCALPHA)
        pygame.draw.rect(big, (0, 0, 0, alpha), (spread, spread, w, h), border_radius=radius)
        small = pygame.transform.smoothscale(big, (max(2, big.get_width() // 4), max(2, big.get_height() // 4)))
        sh = pygame.transform.smoothscale(small, big.get_size())
        _SHADOW[key] = sh
    return sh


def glow_dot(r, col, strength=1.0):
    key = (r, col, strength)
    g = _GLOW.get(key)
    if g is None:
        g = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
        for rad in range(r, 0, -1):
            a = int(255 * strength * (1 - rad / r) ** 2)
            pygame.draw.circle(g, col + (min(255, a),), (r, r), rad)
        _GLOW[key] = g
    return g


def aa_circle(surf, x, y, r, col):
    x, y, r = int(x), int(y), max(1, int(r))
    gfxdraw.aacircle(surf, x, y, r, col)
    gfxdraw.filled_circle(surf, x, y, r, col)


def aa_poly(surf, pts, col):
    pts = [(int(x), int(y)) for x, y in pts]
    gfxdraw.aapolygon(surf, pts, col)
    gfxdraw.filled_polygon(surf, pts, col)


def ease_out(t):
    t = clamp(t, 0.0, 1.0)
    return 1 - (1 - t) ** 3



class Fight:
    STRIKE = 0.22

    def __init__(self, idx, sp, cond=1.0, perks=None):
        p = self.p = perks or dict(dmg=1.0, counter=0.0, dodge=0.0, taken=1.0, hp=0, cool=0.0, wind=0)
        self.idx, self.o = idx, OPP[idx]
        r = max(sp, 1) / self.o["p"]
        self.r = r
        self.dealt = 4.2 * clamp(math.sqrt(r), 0.5, 1.6) * (0.6 + 0.4 * cond) * p["dmg"]
        self.taken = self.o["atk"] * clamp(1 / math.sqrt(r), 0.7, 1.6) * (1.4 - 0.4 * cond) * p["taken"]
        self.maxhp = self.hp = self.lag = float(self.o["hp"])
        self.maxphp = 100.0 + p["hp"]
        self.php = self.maxphp
        self.wind_used = False
        self.mode = "intro"       # intro / fight / end
        self.t = 1.6
        self.result = None
        self.ost = "idle"         # idle / windup / feint / strike / recover / stunned
        self.ot = random.uniform(*self.o["idle"]) + 0.5
        self.move = "jab"
        self.wdur = 1.0
        self.feint = False
        self.checked = False
        self.chain_n, self.chain_i, self.dodged = 1, 0, False
        self.rage, self.phase = 1.0, 0
        self.pos = 0
        self.dodge_t = self.dodge_cd = 0.0
        self.last_dodge = (0, -99.0)
        self.block = False
        self.block_hist = 0.0
        self.guard_broken = 0.0
        self.stam, self.stam_delay = 100.0, 0.0
        self.cool = self.rattled = self.hitstun = 0.0
        self.pL = self.pR = 0.0
        self.ox = 0.0
        self.msg, self.msg_t = "", 0.0
        self.hurt = 0.0           # opponent hit-flash
        self.flash = 0.0          # player hit-flash
        self.anim = self.clock = 0.0
        self.events = [("bell",)]

    # --- helpers
    def say(self, text, t=0.7):
        self.msg, self.msg_t = text, t

    def counter_window(self):
        """Seconds before the strike in which a punch counts as a COUNTER. Shrinks every round."""
        return min(self.o["cw"] + 0.75 * self.p["counter"], self.wdur * 0.6)

    def counter_live(self):
        return self.ost == "windup" and not self.feint and self.ot <= self.counter_window()

    def pick_move(self):
        o = self.o
        pat = PATTERNS[self.idx]
        if random.random() < o["adapt"]:                       # smarter fighters read your habits
            if self.block_hist > 0.8:
                return "heavy"                                  # you keep blocking? here's a heavy
            d, t0 = self.last_dodge
            if d and self.clock - t0 < 3.0:
                return "hookL" if d == -1 else "hookR"          # you keep dodging one way? caught
        return random.choice(o["moves"])

    def start_attack(self):
        """Begin an attack. Sometimes it's a multi-hit chain that keeps coming even if you dodge."""
        o, pat = self.o, PATTERNS[self.idx]
        self.chain_n, self.chain_i = 1, 0
        if o["chain"] and random.random() < o["combo"]:
            self.chain_n = random.randint(2, o["chain"] + 1)
            if pat:
                self.start_windup(forced=pat[0], chain=True)
                return
        self.start_windup()

    def start_windup(self, fast=False, forced=None, chain=False):
        o = self.o
        self.move = forced or self.pick_move()
        base = o["tell"] * (1.3 if self.move == "heavy" else 1.0) * self.rage
        if fast:
            base = max(0.22, base * 0.85)
        base *= 1 + random.uniform(-o["jit"], o["jit"]) * (0.3 if fast else 1.0)   # no rhythm to memorise
        self.wdur = max(0.16, base)
        self.feint = (not fast) and (not chain) and forced is None and self.chain_n == 1 and random.random() < o["feint"]
        self.ost, self.ot = "windup", self.wdur

    # --- input
    def key(self, k):
        if self.mode != "fight":
            return
        if k in (pygame.K_LEFT, pygame.K_a):
            self.dodge(-1)
        elif k in (pygame.K_RIGHT, pygame.K_d):
            self.dodge(1)
        elif k in (pygame.K_z, pygame.K_j):
            self.punch("L")
        elif k in (pygame.K_x, pygame.K_k):
            self.punch("R")
        elif k == pygame.K_ESCAPE:
            self.finish("lose")

    def dodge(self, d):
        if self.dodge_t <= 0 and self.dodge_cd <= 0 and not self.block and self.rattled <= 0 and self.hitstun <= 0:
            self.stam, self.stam_delay = max(0.0, self.stam - 6), 0.4
            self.pos, self.dodge_t = d, 0.34 + self.p["dodge"]
            self.last_dodge = (d, self.clock)

    def punch(self, side):
        if self.cool > 0 or self.pos != 0 or self.block or self.rattled > 0 or self.hitstun > 0:
            return
        o = self.o
        tired = self.stam < 10                                  # mashing burns stamina
        self.stam, self.stam_delay = max(0.0, self.stam - 10), 0.5
        self.cool = max(0.12, 0.28 - self.p["cool"]) * (2.0 if tired else 1.0)
        if side == "L":
            self.pL = 0.18
        else:
            self.pR = 0.18
        st, mult = self.ost, 0.0
        if st == "idle":
            mult = o["guard"]                                   # he's guarding: chip damage at best
            if random.random() < o["riposte"] and not tired:
                self.say("RIPOSTE!", 0.6)
                self.events.append(("riposte",))
                self.start_windup(fast=True, forced="jab")      # and he punishes the mash
        elif st == "windup":
            if self.feint:
                self.rattled = 0.45
                self.say("BAITED!", 0.7)
                self.events.append(("bait",))
            elif self.counter_live():
                mult = o["cmult"]
                self.ost, self.ot = "stunned", o["stun"]
                self.stam = min(100.0, self.stam + 15)
                self.php = min(self.maxphp, self.php + 5)           # a clean counter steadies you
                self.say("COUNTER!", 0.9)
                self.events.append(("counter",))
            else:
                self.rattled = 0.25 + 0.03 * self.idx            # too early: you overcommit
                self.say("TOO EARLY!", 0.7)
                self.events.append(("early",))
        elif st == "strike":
            mult = 0.2
        elif st == "recover":
            mult = 1.0
            self.say("OPEN!", 0.5)
        elif st == "stunned":
            mult = o["smult"]
        if tired:
            mult *= 0.5
        dmg = self.dealt * mult
        self.hp -= dmg
        self.events.append(("punch", mult, dmg))
        if mult > 0:
            self.hurt = 0.15
        if self.hp <= 0:
            self.hp = 0
            self.finish("win")

    def finish(self, res):
        self.mode, self.result, self.t = "end", res, 2.4
        self.events.append((res,))

    # --- update
    def update(self, dt, block_held):
        o = self.o
        self.anim += dt
        self.msg_t = max(0, self.msg_t - dt)
        self.hurt = max(0, self.hurt - dt)
        self.flash = max(0, self.flash - dt)
        self.pL = max(0, self.pL - dt)
        self.pR = max(0, self.pR - dt)
        self.ox += (-self.pos * 80 - self.ox) * min(1, dt * 14)
        if self.lag > self.hp:
            self.lag = max(self.hp, self.lag - 35 * dt)

        if self.mode == "intro":
            self.t -= dt
            if self.t <= 0:
                self.mode = "fight"
            return None
        if self.mode == "end":
            self.t -= dt
            return self.result if self.t <= 0 else None

        self.clock += dt
        self.cool = max(0, self.cool - dt)
        self.rattled = max(0, self.rattled - dt)
        self.hitstun = max(0, self.hitstun - dt)
        self.guard_broken = max(0, self.guard_broken - dt)
        self.dodge_cd = max(0, self.dodge_cd - dt)
        want = bool(block_held) and self.dodge_t <= 0 and self.hitstun <= 0 and self.guard_broken <= 0 and self.stam > 0
        self.block = want
        self.block_hist = clamp(self.block_hist + (1.0 if want else -0.5) * dt, 0.0, 2.0)
        if want:
            self.stam = max(0.0, self.stam - 12 * dt)
            if self.stam <= 0:
                self.guard_broken = 0.9
                self.say("GUARD BROKEN!", 0.9)
                self.events.append(("guardbreak",))
        elif self.stam_delay > 0:
            self.stam_delay -= dt
        else:
            self.stam = min(100.0, self.stam + 18 * dt)
        if self.dodge_t > 0:
            self.dodge_t -= dt
            if self.dodge_t <= 0:
                self.pos, self.dodge_cd = 0, 0.10
        hpf = self.hp / self.maxhp                                # bosses get angrier as they get hurt
        if self.idx >= 2 and hpf <= 0.5 and self.phase < 1:
            self.phase, self.rage = 1, 0.88
            self.say("ENRAGED!", 1.1)
            self.events.append(("rage",))
        if self.idx >= 5 and hpf <= 0.25 and self.phase < 2:
            self.phase, self.rage = 2, 0.78
            self.say("FINAL FURY!", 1.1)
            self.events.append(("rage",))

        self.ot -= dt
        st = self.ost
        if st == "idle" and self.ot <= 0:
            self.start_attack()
        elif st == "windup" and self.ot <= 0:
            if self.feint:                                        # a fake: no strike, then the real one
                self.feint = False
                self.ost, self.ot = "feint", 0.2
                self.events.append(("feint",))
            else:
                self.ost, self.ot, self.checked = "strike", self.STRIKE, False
        elif st == "feint" and self.ot <= 0:
            self.start_windup(fast=True)
        elif st == "strike":
            if not self.checked and self.ot <= self.STRIKE / 2:
                self.checked = True
                self.resolve_hit()
                if self.mode == "end":
                    return None
            if self.ost == "strike" and self.ot <= 0:
                if self.chain_i + 1 < self.chain_n:
                    self.chain_i += 1
                    pat = PATTERNS[self.idx]
                    self.start_windup(fast=True, forced=(pat[self.chain_i % len(pat)] if pat else None))
                else:
                    self.chain_n, self.chain_i = 1, 0
                    self.ost, self.ot = "recover", (o["rec"] if self.dodged else o["rec_hit"]) * self.rage
        elif st in ("recover", "stunned") and self.ot <= 0:
            self.ost, self.ot = "idle", random.uniform(*o["idle"]) * self.rage
        return None

    def resolve_hit(self):
        o, m, p = self.o, self.move, self.pos
        evaded = (m == "hookL" and p == 1) or (m == "hookR" and p == -1) or (m in ("jab", "heavy") and p != 0)
        self.dodged = evaded
        if evaded:
            self.say("DODGE!", 0.5)
            self.events.append(("dodge",))
            return
        dmg = self.taken * {"jab": 0.8, "hookL": 1.0, "hookR": 1.0, "heavy": 1.7}[m] * (0.85 if self.chain_i > 0 else 1.0)
        if self.block:
            dmg *= 0.5 if m == "heavy" else 0.25
            self.stam = max(0.0, self.stam - 15)
            self.say("BLOCKED", 0.4)
            self.events.append(("block",))
        else:
            self.flash = 0.25
            self.hitstun = 0.22 + 0.01 * self.idx
            self.events.append(("hurt", dmg))
        self.php -= dmg
        if self.php <= 0:
            if self.p["wind"] and not self.wind_used:
                self.wind_used = True
                self.php = self.maxphp * (0.15 + 0.10 * self.p["wind"])
                self.say("SECOND WIND!", 1.0)
            else:
                self.php = 0
                self.finish("lose")


# ----------------------------------------------------------------- settings, offline rules, tutorial
CFG_PATH = os.path.join(os.path.dirname(SAVE), "peon_settings.json")
SCALES = [(960, 600), (1280, 800), (1600, 1000), (1920, 1200)]
DEFAULT_CFG = dict(master=80, music=60, sfx=80, fullscreen=False, scale=0, smooth=True, night=True,
                   shake=True, floaters=True, show_fps=False, fps_cap=60, autosave=True,
                   tutorial_done=False, hints=[])
OFFLINE_RATE = 0.02            # offline progress runs at 2% of your passive rate...
OFFLINE_CAP = 4 * 3600         # ...for at most 4 hours of credit per rolling 24 hours
OFFLINE_MIN = 60               # being away less than a minute earns nothing
OFFLINE_SP_LIMIT = 0.03        # and a single return can never add more than 3% of your SP / cash

TUTORIAL = [
    ("Train, Work, Upgrade", ["Click the punching bag (or SPACE) to earn Strength Power (SP). Click fast to build a combo. SP only goes up.",
                              "Press W to work a shift for cash. Pay grows with promotions, better jobs and degrees. Spend it on gloves, bags, gyms and homes.",
                              "Nothing is passive until you buy it: sparring partners, side hustles, the Home Gym Rack and skills (press K)."]),
    ("Life, Time & Study", ["Punching and working drain Energy, Food and Spirit. Sleep (S) skips to 8 AM, but be asleep by 2 AM or you pass out. Eat (E) and Relax (R) refill the rest.",
                            "Press Q to study. Pass exams (EXAM tab, 9AM-5PM) for degrees: permanent bonuses to SP and wages, plus better jobs.",
                            "Better homes sleep and train better, but charge rent every midnight."]),
    ("Fighting", ["Press FIGHT when your SP is near your opponent's Power.",
                  "Later fighters feint, chain combos and read your habits. Counters are a risky gamble, so build your fighter skills.",
                  "ESC opens the menu to save and change settings."]),
]


def load_cfg():
    cfg = dict(DEFAULT_CFG)
    cfg["hints"] = []
    try:
        with open(CFG_PATH) as f:
            cfg.update(json.load(f))
    except Exception:
        pass
    return cfg


def hms(sec):
    sec = int(max(0, sec))
    h, m, x = sec // 3600, (sec % 3600) // 60, sec % 60
    return f"{h}h {m:02d}m {x:02d}s" if h else f"{m}m {x:02d}s"


def dur_str(sec):
    sec = int(max(0, sec))
    h, m = sec // 3600, (sec % 3600) // 60
    return f"{h}h {m:02d}m" if h else f"{m}m {sec % 60:02d}s"


# ----------------------------------------------------------------- sound (all synthesised, no files)
SR = 22050


def _sound(samples, peak=0.8):
    m = max((abs(x) for x in samples), default=1.0) or 1.0
    buf = array("h", [int(x * (peak / m) * 32767) for x in samples])
    return pygame.mixer.Sound(buffer=buf.tobytes())


def _tone(freq, dur, decay=6.0, wave="tri"):
    out = []
    for i in range(int(SR * dur)):
        t = i / SR
        ph = (freq * t) % 1.0
        w = (4 * abs(ph - 0.5) - 1) if wave == "tri" else (1.0 if ph < 0.5 else -1.0) if wave == "sq" else math.sin(6.2831853 * ph)
        out.append(w * math.exp(-t * decay) * min(1.0, t * 400))
    return out


def _thud(f0, f1, dur, noise=0.5, decay=16.0, seed=1):
    r, y, ph, out = random.Random(seed), 0.0, 0.0, []
    n = int(SR * dur)
    for i in range(n):
        t = i / SR
        ph += 6.2831853 * (f0 * (f1 / f0) ** (t / dur)) / SR
        y += 0.25 * (r.uniform(-1, 1) - y)
        out.append(math.sin(ph) * math.exp(-t * decay) + noise * y * math.exp(-t * decay * 2.2))
    return out


def _swish(dur=0.2, seed=2):
    r, a, b, out = random.Random(seed), 0.0, 0.0, []
    n = int(SR * dur)
    for i in range(n):
        x = r.uniform(-1, 1)
        a += 0.6 * (x - a)
        b += 0.08 * (x - b)
        out.append((a - b) * math.sin(math.pi * i / n) ** 1.5)
    return out


def _bell(base=660.0, dur=1.8):
    parts = [(1.0, 1.0, 2.2), (2.0, 0.5, 2.8), (2.76, 0.6, 3.4), (5.4, 0.3, 5.0), (8.93, 0.15, 7.0)]
    out = []
    for i in range(int(SR * dur)):
        t = i / SR
        out.append(sum(a * math.sin(6.2831853 * base * ratio * t) * math.exp(-t * d) for ratio, a, d in parts)
                   * min(1.0, t * 800))
    return out


def _roar(dur, seed, bright=0.18, attack=0.25, voice=0.0, fall=None):
    r, a, b, out = random.Random(seed), 0.0, 0.0, []
    fall = fall if fall is not None else (1.4 if dur > 1.5 else 3.0)
    for i in range(int(SR * dur)):
        t = i / SR
        x = r.uniform(-1, 1)
        a += bright * (x - a)
        b += 0.04 * (x - b)
        env = min(1.0, t / attack) * math.exp(-max(0.0, t - attack) * fall)
        v = (a * 0.7 + b * 1.4) * env * (0.85 + 0.15 * math.sin(6.2831853 * 6.5 * t))
        if voice:
            v += voice * env * math.sin(6.2831853 * (230 + 40 * math.sin(6.2831853 * 5 * t)) * t) * 0.5
        out.append(v)
    return out


def _groan(dur=1.1):
    base = _roar(dur, 9, bright=0.08, attack=0.12, fall=2.2)
    return [v + 0.5 * math.sin(6.2831853 * (240 - 110 * (i / SR / dur)) * (i / SR)) * math.exp(-(i / SR) * 2.2)
            for i, v in enumerate(base)]


def _concat(*parts):
    out = []
    for p in parts:
        out += p
    return out


def _mix_track(bpm, beats, notes, drums):
    spb = 60.0 / bpm
    buf = [0.0] * int(SR * spb * beats)
    kick, snare = _thud(130, 45, 0.18, 0.1, 14), _thud(220, 160, 0.14, 1.6, 22, 5)
    hat = [x - 0.0 for x in _swish(0.04, 7)]
    for beat, length, midi, vol, wave, decay in notes:
        hz, i0, dur = 440.0 * 2 ** ((midi - 69) / 12), int(beat * spb * SR), length * spb
        n = min(int(dur * SR), len(buf) - i0)
        for i in range(n):
            t = i / SR
            ph = (hz * t) % 1.0
            w = (4 * abs(ph - 0.5) - 1) if wave == "tri" else (1.0 if ph < 0.5 else -1.0) if wave == "sq" else math.sin(6.2831853 * ph)
            buf[i0 + i] += w * vol * math.exp(-t * decay) * min(1.0, t * 300) * min(1.0, (dur - t) * 40)
    for beat, kind, vol in drums:
        i0, src = int(beat * spb * SR), {"kick": kick, "snare": snare, "hat": hat}[kind]
        for i in range(min(len(src), len(buf) - i0)):
            buf[i0 + i] += src[i] * vol
    return buf


def _track(bpm, chords, lead_patterns, snare=False, kick_all=False, lead_vol=0.16):
    notes, drums = [], []
    for bar, (root, tri) in enumerate(chords):
        b0, pat = bar * 4, lead_patterns[bar % len(lead_patterns)]
        for tone in tri:
            notes.append((b0, 4, tone, 0.06, "sin", 0.4))
        for e in range(8):
            notes.append((b0 + e * 0.5, 0.45, root + (12 if e % 4 == 2 else 0), 0.30, "tri", 5.0))
            notes.append((b0 + e * 0.5, 0.5, tri[pat[e]] + 12, lead_vol, "sq", 7.0))
            if e % 2 == 1:
                drums.append((b0 + e * 0.5, "hat", 0.2))
        for kb in ((0, 1, 2, 3) if kick_all else (0, 2)):
            drums.append((b0 + kb, "kick", 0.7))
        if snare:
            drums += [(b0 + 1, "snare", 0.45), (b0 + 3, "snare", 0.45)]
    return _mix_track(bpm, len(chords) * 4, notes, drums)


class Audio:
    """Procedural sound effects and two simple music loops. Silently disabled if there's no audio device."""

    def __init__(self, cfg):
        self.cfg, self.ok, self.sfx, self.base, self.tracks = cfg, False, {}, {}, {}
        self.cur, self.duck, self.ch = None, 1.0, None
        try:
            pygame.mixer.quit()
            pygame.mixer.init(SR, -16, 1, 512)
            pygame.mixer.set_num_channels(14)
            pygame.mixer.set_reserved(1)
            self.ch = pygame.mixer.Channel(0)
            self.ok = True
        except Exception:
            self.ok = False

    def build(self):
        if not self.ok:
            return
        try:
            defs = {
                "click": (_tone(660, 0.05, 40, "sq"), 0.35), "coin": (_concat(_tone(988, 0.07, 30, "sq"), _tone(1319, 0.22, 9, "sq")), 0.45),
                "jingle": (_concat(*[_tone(f, 0.12, 5) for f in (523, 659, 784)], _tone(1047, 0.45, 3)), 0.6),
                "thud_soft": (_thud(120, 60, 0.16, 0.3, 18, 3), 0.55), "thud_soft2": (_thud(140, 70, 0.15, 0.35, 20, 4), 0.55),
                "thud": (_thud(160, 50, 0.22, 0.5, 15, 1), 0.85), "thud_hard": (_thud(110, 38, 0.34, 0.8, 11, 2), 1.0),
                "hurt": (_thud(90, 32, 0.4, 0.9, 9, 8), 1.0), "block": (_thud(240, 120, 0.09, 0.4, 30, 6), 0.6),
                "swish": (_swish(), 0.5), "bell": (_bell(), 0.7),
                "roar_long": (_roar(2.4, 11, voice=0.25), 0.9), "roar_short": (_roar(0.95, 12, 0.22, 0.12, 0.5, 3.0), 0.8),
                "groan": (_groan(), 0.8),
            }
            for k, (samples, vol) in defs.items():
                self.sfx[k], self.base[k] = _sound(samples, 0.9), vol
            self.tracks["train"] = _sound(_track(100, [(45, [57, 60, 64]), (41, [53, 57, 60]), (48, [60, 64, 67]), (43, [55, 59, 62])],
                                                 [[0, 1, 2, 1, 0, 1, 2, 1]]), 0.8)
            self.tracks["fight"] = _sound(_track(138, [(40, [64, 67, 71]), (36, [60, 64, 67]), (38, [62, 66, 69]), (35, [59, 62, 66])] * 2,
                                                 [[0, 2, 1, 2, 0, 2, 1, 2], [0, 2, 1, 2, 0, 1, 2, 1]], snare=True, kick_all=True, lead_vol=0.14), 0.8)
        except Exception:
            self.ok = False

    def play(self, name, vol=1.0):
        c = self.cfg
        v = c["master"] / 100 * c["sfx"] / 100
        if self.ok and v > 0 and name in self.sfx:
            snd = self.sfx[name]
            snd.set_volume(min(1.0, vol * self.base[name] * v))
            snd.play()

    def apply(self):
        if self.ok and self.ch:
            self.ch.set_volume(self.cfg["master"] / 100 * self.cfg["music"] / 100 * 0.6 * self.duck)

    def music(self, name):
        if not self.ok or name == self.cur:
            return
        self.cur = name
        if name is None:
            self.ch.fadeout(500)
        else:
            self.ch.play(self.tracks[name], loops=-1, fade_ms=500)
            self.apply()



# ----------------------------------------------------------------- the game
HOUR_REAL = 20.0        # real seconds per in-game hour while awake
SKIP_SPEED = 0.6        # in-game hours per real second while relaxing / studying
SPEEDS = dict(sleep=1.5, relax=0.6, study=0.6, work=0.25)   # in-game hours per real second
ACT_DRAIN = dict(sleep=dict(food=0.4, spirit=0.5), relax=dict(rest=0.5),
                 study=dict(rest=1.8, spirit=2.0), work=dict(rest=1.6, food=1.4, spirit=2.2))
TM = [1.0, 0.7, 0.4, 0.0]            # how fast a need drains at each automation tier
NAMES = dict(rest="Energy", food="Food", spirit="Spirit")
BASE_HR = dict(rest=3.0, food=4.0, spirit=2.2)   # drain per in-game hour
UP = {  # automation tiers: (cash cost, name, description)
    "rest": [(150, "Blackout Curtains", "Sleep better, tire 30% slower"),
             (2500, "Sleep Schedule", "Auto lights-out at 11PM, tire 60% less"),
             (60000, "Recovery Suite", "Never tired, never pass out")],
    "food": [(120, "Meal Planner", "Better meals, hungry 30% slower"),
             (2000, "Meal Prep", "Auto-eats when hungry (costs cash)"),
             (50000, "Personal Chef", "You never go hungry again")],
    "spirit": [(100, "Old Radio", "Relax faster, bored 30% slower"),
               (2200, "Hobby Corner", "Auto-unwinds when low spirits"),
               (55000, "Entourage", "Always motivated, forever")],
}
MEALS = [(3, 30, "Instant Noodles"), (6, 50, "Home Cooking"), (8, 50, "Meal Prep"), (0, 100, "Personal Chef")]
DEG = ["GED", "Associate's", "Bachelor's", "Master's", "Doctorate"]
# name, pay per HOUR worked (grows with promotions and education), unlock cost, degrees needed, opens, closes
JOBS = [("Odd Jobs", 20, 0, 0, 6, 22), ("Dishwasher", 40, 60, 0, 11, 23), ("Delivery Rider", 75, 250, 0, 9, 21),
        ("Night Security", 130, 900, 1, 20, 1), ("Gym Assistant", 260, 5000, 2, 8, 18),
        ("Brand Ambassador", 700, 40000, 3, 9, 21), ("Sports Analyst", 2000, 200000, 4, 9, 20),
        ("Fight Promoter", 6500, 800000, 5, 10, 22)]
JOB_RANKS = ["Rookie", "Regular", "Senior", "Lead", "Supervisor", "Manager"]
PROMO_H = 12.0          # hours worked in a job per promotion (+8% wage each, up to 5 promotions)
DEG_SHORT = ["GED", "Associate's", "Bachelor's", "Master's", "Doctorate"]
# name, fee, study hours needed (pass chance = (hours studied / hours needed) squared, capped at 100%)
EXAMS = [("GED", 200, 6), ("Associate's Degree", 1500, 20), ("Bachelor's Degree", 12000, 45),
         ("Master's Degree", 80000, 90), ("Doctorate", 400000, 160)]
# freelance gambles: name, hours, win chance, payout multiple, fee (as fraction of base)
GIGS = [("Safe Gig", 2, 0.85, 1.3, 0.05), ("Risky Gig", 3, 0.40, 4.0, 0.20), ("Moonshot", 5, 0.08, 30.0, 0.50)]
# store: name, base price, +energy, +food, +spirit, boost multiplier, boost hours, crash energy, description
SHOP = [("Energy Bar", 4, 12, 8, 0, 1.0, 0, 0, "+12 energy, +8 food"),
        ("Fruit Juice", 6, 5, 12, 12, 1.0, 0, 0, "+12 food, +12 spirit, +5 energy"),
        ("Protein Shake", 14, 10, 15, 0, 1.15, 3, 0, "+10 energy +15 food, Pumped 3h"),
        ("Energy Drink", 9, 30, 0, 0, 1.10, 2, 20, "+30 energy, 2h boost, then -20 crash"),
        ("Pre-Workout", 40, 25, 0, 0, 1.30, 4, 25, "+25 energy, x1.3 for 4h, crash -25"),
        ("Champion's Smoothie", 120, 25, 25, 25, 1.25, 6, 0, "+25 all needs, x1.25 boost 6h")]
BAGS = [("Patched Sand Sack", 0, 1.0, "Where every peon starts"),
        ("Leather Heavy Bag", 60, 1.5, "Proper boxing gear"),
        ("Barbed Wire Bag", 500, 2.2, "Hit it wrong and it hits back"),
        ("Rock-Filled Bag", 4000, 3.2, "Knuckles of stone required"),
        ("Raw Meat Slab", 30000, 4.6, "Rocky would approve"),
        ("Iron Anvil Bag", 220000, 6.8, "Riveted steel, red-hot seams"),
        ("Meteorite Titan Bag", 1500000, 10.0, "Fell from the sky. Fights back.")]
HOME = [  # name, cost, rent per day, sleep speed, energy/spirit drain multiplier, training quality (punch power)
    ("Mom's Basement", 0, 0, 1.0, 1.0, 1.00),
    ("Rented Room", 300, 15, 1.2, 0.95, 1.05),
    ("Studio Apartment", 3000, 60, 1.4, 0.90, 1.10),
    ("Row House", 30000, 250, 1.7, 0.85, 1.18),
    ("Luxury Condo", 150000, 900, 2.0, 0.80, 1.28),
    ("Penthouse", 600000, 3000, 2.3, 0.75, 1.40),
    ("Mansion", 2500000, 12000, 2.7, 0.70, 1.60)]
TOOLS = [  # key, name, cost, description, home level needed
    ("clock", "Alarm Clock", 60, "Wake at 6AM (not 8AM), pass-out energy +20", 0),
    ("coffee", "Coffee Maker", 250, "Training tires you 25% less", 0),
    ("desk", "Study Desk", 500, "Studying gives +50% knowledge", 0),
    ("fridge", "Mini Fridge", 350, "Hunger 25% slower", 1),
    ("tv", "TV & Console", 900, "Boredom 25% slower, relax +30%", 1),
    ("stove", "Stove & Cookware", 1200, "Meals 30% cheaper, +15 food", 1),
    ("laptop", "Laptop", 2500, "Study +100%, +$0.1/s, unlocks freelancing", 2),
    ("rack", "Home Gym Rack", 6000, "Passive SP, like 3 sparring partners", 2),
    ("hub", "Smart Home Hub", 60000, "All needs drain 25% slower", 3),
]
KT = [0, 5, 15, 35, 70, 120, 190, 280]   # study hours needed for each knowledge level
LOC_SP = [0, 60, 500, 3500, 25000, 120000]       # Strength Power needed to unlock each ground
PRIZE = [150, 500, 2000, 9000, 45000, 250000, 1500000, 10000000]
TABS = ("GYM", "LIFE", "HOME", "JOBS", "SHOP", "EXAM")

SK_BRANCHES = [("BAG", (232, 120, 50)), ("GLOVES", (220, 60, 60)), ("SLEEP", (90, 120, 230)),
               ("STUDY", (60, 190, 210)), ("BODY", (80, 190, 110)), ("BUSINESS", (235, 190, 60)),
               ("FIGHTER", (170, 100, 220))]
SK_COST = [400, 2500, 15000, 90000, 500000]       # base cash cost by tier (x1.7 per level owned)
SK_SP = [0, 200, 2500, 30000, 400000]             # Strength Power needed to unlock each tier
# id, branch, tier, name, effect per level, max level, prerequisites [(skill, level)]
SKILL_LIST = [
    ("bag_knuckle", 0, 0, "Iron Knuckles", "+10% punch power", 5, []),
    ("bag_combo", 0, 1, "Combo Hits", "+5% chance of a double hit", 5, [("bag_knuckle", 2)]),
    ("bag_heavy", 0, 2, "Heavy Swing", "+15% punch power", 5, [("bag_combo", 1)]),
    ("bag_auto", 0, 3, "Auto-Puncher", "+0.4 automatic punches per second", 4, [("bag_heavy", 2), ("slp_tireless", 2)]),
    ("bag_master", 0, 4, "Bag Master", "+10% to ALL Strength Power gains", 5, [("bag_auto", 2), ("glove_pad", 3)]),
    ("glove_wrap", 1, 0, "Hand Wrapping", "Glove upgrades 8% cheaper", 5, []),
    ("glove_pad", 1, 1, "Padded Gloves", "+8% punch power", 5, [("glove_wrap", 2)]),
    ("glove_fight", 1, 2, "Fight Gloves", "+5% damage in fights", 5, [("glove_pad", 1)]),
    ("glove_counter", 1, 3, "Counter Master", "Counter window +0.02s", 4, [("glove_fight", 2)]),
    ("glove_ko", 1, 4, "Knockout Power", "+10% damage in fights", 5, [("glove_counter", 2), ("fgt_chin", 1)]),
    ("slp_nap", 2, 0, "Power Nap", "Sleep restores energy 10% faster", 5, []),
    ("slp_deep", 2, 1, "Deep Sleep", "Daytime naps are 8% better", 4, [("slp_nap", 2)]),
    ("slp_tireless", 2, 2, "Tireless", "Energy drains 8% slower", 5, [("slp_deep", 1)]),
    ("slp_dream", 2, 3, "Dream Training", "Asleep, you punch in your dreams (+0.15/sec)", 4, [("slp_tireless", 2)]),
    ("slp_resil", 2, 4, "Resilience", "Pass-out wake-up energy +8", 4, [("slp_dream", 2)]),
    ("stu_speed", 3, 0, "Speed Reader", "Study hours count 15% more", 5, []),
    ("stu_notes", 3, 1, "Note Taking", "Studying tires you 12% less", 4, [("stu_speed", 2)]),
    ("stu_memory", 3, 2, "Retention", "Exams need 5% fewer hours", 4, [("stu_notes", 1)]),
    ("stu_schol", 3, 3, "Scholarship", "Exam fees 10% cheaper", 4, [("stu_memory", 1)]),
    ("stu_tutor", 3, 4, "Tutor Network", "+4% wages, +2% freelance odds", 5, [("stu_schol", 1), ("biz_hustle", 2)]),
    ("bod_stomach", 4, 0, "Iron Stomach", "Hunger 8% slower", 5, []),
    ("bod_mealpro", 4, 1, "Meal Pro", "Meals 10% cheaper", 4, [("bod_stomach", 2)]),
    ("bod_mind", 4, 2, "Mindfulness", "Boredom 8% slower", 5, [("bod_mealpro", 1)]),
    ("bod_peak", 4, 3, "Peak Condition", "Low needs hurt 10% less", 4, [("bod_mind", 2)]),
    ("bod_stack", 4, 4, "Supplement Stack", "Shop 8% cheaper, boosts +10% stronger", 4, [("bod_peak", 1)]),
    ("biz_hustle", 5, 0, "Hustle Culture", "+8% work wages", 5, []),
    ("biz_side", 5, 1, "Side Hustle Pro", "+15% side hustle income", 5, [("biz_hustle", 2)]),
    ("biz_neg", 5, 2, "Negotiator", "+10% fight prize money", 5, [("biz_side", 1)]),
    ("biz_gig", 5, 3, "Gig Economy", "Freelance pays +10%, fees -10%", 4, [("biz_neg", 1)]),
    ("biz_invest", 5, 4, "Investor", "Earn 0.01% of your cash every second", 5, [("biz_gig", 2)]),
    ("fgt_foot", 6, 0, "Footwork", "Dodges last 0.03s longer", 4, []),
    ("fgt_chin", 6, 1, "Iron Chin", "Take 5% less damage", 5, [("fgt_foot", 2)]),
    ("fgt_heart", 6, 2, "Heart", "+8 max health in fights", 5, [("fgt_chin", 1)]),
    ("fgt_spar", 6, 3, "Sparring Partner", "Punch cooldown -0.02s", 4, [("fgt_heart", 2)]),
    ("fgt_wind", 6, 4, "Second Wind", "Survive one KO per fight (more HP each level)", 3, [("fgt_spar", 2)]),
]
SKILLS = {k[0]: k for k in SKILL_LIST}

def hour_str(h):
    h = h % 24
    hh, mm = int(h), int((h - int(h)) * 6) * 10
    return f"{(hh % 12) or 12}:{mm:02d} {'AM' if hh < 12 else 'PM'}"


def hour_short(h):
    h = int(h) % 24
    return f"{(h % 12) or 12}{'AM' if h < 12 else 'PM'}"


def bag_surface(tier, t=0.0):
    """Draws the punching bag for a given upgrade tier (140x300, hung from the top centre)."""
    s = pygame.Surface((140, 300), pygame.SRCALPHA)
    body = pygame.Rect(15, 90, 110, 190)
    tex = pygame.Surface((140, 300), pygame.SRCALPHA)
    rnd = random.Random(tier * 11 + 3)
    outline = (60, 30, 20)
    if tier != 4:
        pygame.draw.line(s, (150, 150, 150), (70, 0), (70, 90), 4)
    if tier == 0:       # patched sand sack
        tex.fill((178, 140, 92))
        pygame.draw.line(tex, (140, 104, 64), (70, 100), (70, 280), 2)
        for r in ((28, 150, 30, 26), (82, 205, 34, 28)):
            pygame.draw.rect(tex, (150, 112, 70), r)
            for k in range(0, r[2], 6):
                pygame.draw.line(tex, (100, 70, 40), (r[0] + k, r[1]), (r[0] + k, r[1] + 3), 2)
        outline = (100, 74, 40)
    elif tier == 1:     # leather heavy bag
        tex.fill((190, 60, 35))
        pygame.draw.rect(tex, (225, 95, 60), (28, 100, 24, 165), border_radius=12)
        for y in (150, 215):
            pygame.draw.rect(tex, (110, 28, 14), (15, y, 110, 8))
        outline = (110, 28, 14)
    elif tier == 2:     # barbed wire
        tex.fill((92, 94, 100))
        pygame.draw.rect(tex, (124, 126, 134), (30, 100, 16, 170), border_radius=8)
        for y in range(100, 280, 24):
            pygame.draw.line(tex, (28, 28, 32), (15, y), (125, y + 14), 3)
            for x in range(25, 125, 22):
                yy = y + (x - 15) * 14 / 110
                pygame.draw.line(tex, (210, 210, 215), (x - 5, yy - 5), (x + 5, yy + 5), 2)
                pygame.draw.line(tex, (210, 210, 215), (x - 5, yy + 5), (x + 5, yy - 5), 2)
        outline = (30, 30, 34)
    elif tier == 3:     # rocks
        tex.fill((78, 74, 70))
        for _ in range(48):
            x, y, r = rnd.randint(10, 130), rnd.randint(90, 285), rnd.randint(9, 19)
            g = rnd.randint(90, 160)
            pygame.draw.circle(tex, (g, g - 5, g - 12), (x, y), r)
            pygame.draw.circle(tex, (40, 38, 36), (x, y), r, 2)
            pygame.draw.circle(tex, (min(255, g + 35),) * 3, (x - r // 3, y - r // 3), max(2, r // 4))
        outline = (40, 38, 36)
    elif tier == 4:     # raw meat on a hook
        pygame.draw.line(s, (170, 170, 175), (70, 0), (70, 62), 4)
        pygame.draw.circle(s, (190, 190, 195), (70, 76), 14, 5)
        tex.fill((178, 36, 50))
        for _ in range(8):
            pygame.draw.circle(tex, (130, 20, 36), (rnd.randint(15, 125), rnd.randint(110, 280)), rnd.randint(12, 24))
        for _ in range(16):
            x, y = rnd.randint(15, 125), rnd.randint(105, 270)
            pts = [(x, y)]
            for _ in range(4):
                x += rnd.randint(-12, 12)
                y += rnd.randint(6, 16)
                pts.append((x, y))
            pygame.draw.lines(tex, (242, 205, 198), False, pts, 3)
        pygame.draw.rect(tex, (246, 232, 205), (0, 90, 140, 24))
        pygame.draw.ellipse(tex, (232, 120, 130), (30, 140, 18, 90))
        outline = (100, 14, 26)
    elif tier == 5:     # iron anvil bag
        for y in range(90, 280, 2):
            c = 100 + int(55 * math.sin((y - 90) / 190 * math.pi))
            pygame.draw.line(tex, (c, c + 4, c + 14), (0, y), (140, y), 2)
        for y in (150, 215):
            pygame.draw.rect(tex, (30, 32, 38), (15, y, 110, 5))
        for y in range(106, 280, 34):
            for x in (26, 114):
                pygame.draw.circle(tex, (60, 64, 72), (x, y), 5)
                pygame.draw.circle(tex, (170, 175, 185), (x - 1, y - 1), 2)
        pygame.draw.line(tex, (255, 140, 40), (15, 183), (125, 183), 4)
        pygame.draw.line(tex, (255, 220, 120), (15, 183), (125, 183), 1)
        outline = (30, 32, 38)
    else:               # meteorite titan bag
        tex.fill((26, 20, 44))
        g = int(150 + 100 * math.sin(t * 3))
        glow, core = (30, 110, 190), (60, min(255, g + 60), 255)
        for pts in ([(30, 110), (55, 150), (45, 190), (75, 230), (60, 275)],
                    [(110, 100), (90, 140), (105, 185), (80, 215)], [(70, 120), (78, 160), (60, 200)]):
            pygame.draw.lines(tex, glow, False, pts, 7)
            pygame.draw.lines(tex, core, False, pts, 3)
        outline = core
    mask = pygame.Surface((140, 300), pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), body, border_radius=34)
    tex.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    s.blit(tex, (0, 0))
    pygame.draw.rect(s, outline, body, 4, border_radius=34)
    if tier == 0:
        pygame.draw.rect(s, (110, 80, 45), (50, 88, 40, 14), border_radius=4)
    return s


class Game:
    def __init__(self):
        os.environ.setdefault("SDL_RENDER_SCALE_QUALITY", "linear")
        pygame.init()
        self.cfg = load_cfg()
        self.mode = "train"
        self.fight = None
        self.view = (0, 0, 1.0)
        self.tq, self._tcache, self._sbuf, self._fade_win, self._bar_cache, self._amb_tick = [], {}, None, None, {}, 0
        self.screen = pygame.Surface((W, H))        # everything draws to this fixed canvas, then it is scaled
        self.window = None
        self.apply_display()
        pygame.display.set_caption("Peon to Champ")
        self.clock = pygame.time.Clock()
        self.fonts = {}
        self.S = self.default_state()
        self.load()
        self.mode = "train"       # train / fight / skills / ending
        self.sk_hover = None
        self.fight = None
        self.tab = 0
        self.scroll = [0] * len(TABS)
        self.act = None           # None / "sleep" / "relax"
        self.sleep_h = 0.0
        self.bed_day = 0
        self.acd = dict(rest=0.0, food=0.0, spirit=0.0)
        self.pops = []
        self.bag_ang = 0.0
        self.bag_v = 0.0
        self.bag_cache = {}
        self.combo, self.last_click, self.sparks = 0, -9.0, []
        self.real_dt = None
        self.rings = []
        self.fx, self.crowd_e, self.hitstop, self.shake_t, self.f_ready = [], 0.0, 0.0, 0.0, False
        self.motes = [[random.uniform(20, 560), random.uniform(130, 480), random.uniform(-6, 6), random.uniform(-10, -3),
                       random.uniform(1, 2.4), random.uniform(0, 6)] for _ in range(16)]
        self.disp_sp, self.disp_cash = self.S["sp"], self.S["cash"]
        self.tab_ind = 597.0
        self.fade, self._last_mode, self._fade_surf = 1.0, "train", None
        self._b_text, self._b_t0 = "", -9.0
        self.sleep_left, self.nap, self.shift = 0.0, False, dict(cash=0.0, hours=0.0)
        self.t = 0.0
        self.banner = ("", 0.0)
        self.buttons = []
        self.act_buttons = []
        self.tab_rects = [pygame.Rect(597 + i * 61, 104, 57, 28) for i in range(len(TABS))]
        rnd = random.Random(7)
        self.stars = [(rnd.randint(0, 580), rnd.randint(0, 230), rnd.randint(1, 2)) for _ in range(60)]
        self.crowd = [(rnd.randint(0, W), 250 + r * 26 + rnd.randint(-4, 4), rnd.randint(40, 110))
                      for r in range(5) for _ in range(34)]
        self.saved_at = 0.0
        # menus, audio, offline progress
        self.ui, self.drag, self.snap, self.toast = [], None, None, ("", 0.0)
        self.set_tab, self.tut_page, self.tut_back, self.confirm_reset = 0, 0, "train", False
        self.delayed = []
        self.screen.fill((10, 13, 24))
        self.txt("PEON TO CHAMP", 64, (255, 198, 70), (W // 2, 260), "center", True)
        self.txt("Loading sounds...", 28, (143, 156, 188), (W // 2, 330), "center")
        self.present()
        self.audio = Audio(self.cfg)
        self.audio.build()
        self.audio.apply()
        self.offline = self.apply_offline()
        self.draw_train()                           # first frame doubles as the menu backdrop
        self.snap = self.screen.copy()
        if self.offline:
            self.mode = "welcome"
        elif not self.cfg["tutorial_done"]:
            self.mode, self.tut_page, self.tut_back = "tutorial", 0, "train"

    # --- save / load
    def load(self):
        try:
            with open(SAVE) as f:
                data = json.load(f)
            tier = dict(self.S["tier"])
            tier.update(data.get("tier", {}))
            jobs = list(data.get("jobs", [1, 0, 0, 0, 0]))
            data["jobs"] = (jobs + [0] * len(JOBS))[:len(JOBS)]
            data["jobh"] = (list(data.get("jobh", [])) + [0.0] * len(JOBS))[:len(JOBS)]
            self.S.update(data)
            self.S["tier"] = tier
            for k, v in dict(clicks=0, passouts=0, won=0, lost=0).items():
                self.S["stats"].setdefault(k, v)
        except Exception:
            pass

    def save(self):
        self.S["last_seen"] = time.time()
        try:
            with open(SAVE, "w") as f:
                json.dump(self.S, f)
        except Exception:
            pass

    # --- display / settings / audio plumbing
    def default_state(self):
        return dict(sp=0.0, cash=0.0, kp=0.0, lvl=0, reg=0, loc=0, stu=0, wins=0, hus=0, home=0, bag=0, job=0, jobs=[1, 0, 0, 0, 0, 0, 0, 0], jobh=[0.0] * 8, own=[], deg=0, fail_day=0, sk={}, rest=100.0, food=100.0, spirit=100.0, buff=[1.0, 0.0], crash=0, bname="", tier=dict(rest=0, food=0, spirit=0), clock=8.0, day=1, fatigue=False, off_total=dict(secs=0.0, sp=0.0, cash=0.0), off_log=[], off_last={}, last_seen=0.0, late_days=0, play_s=0.0, finish_s=0.0, stats=dict(clicks=0, passouts=0, won=0, lost=0))

    def apply_display(self):
        try:
            if self.cfg["fullscreen"]:
                try:
                    dw, dh = pygame.display.get_desktop_sizes()[0]
                except Exception:
                    dw, dh = 1920, 1080
                if dw * dh > 2560 * 1600:          # 4K and up: let the GPU do the scaling, the CPU would struggle
                    try:
                        self.window = pygame.display.set_mode((W, H), pygame.SCALED | pygame.FULLSCREEN)
                        return
                    except Exception:
                        pass
                self.window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            else:
                self.window = pygame.display.set_mode(SCALES[min(self.cfg["scale"], len(SCALES) - 1)], pygame.RESIZABLE)
        except Exception:
            self.cfg["fullscreen"] = False
            self.window = pygame.display.set_mode((W, H))

    def avail_scales(self):
        try:
            dw, dh = pygame.display.get_desktop_sizes()[0]
        except Exception:
            dw, dh = 1920, 1200
        ok = [i for i, (w, h) in enumerate(SCALES) if w <= dw and h <= dh - 60]
        return ok or [0]

    def present(self):
        win = pygame.display.get_surface()
        if win is not None:
            self.window = win                       # follows window resizes
        ww, wh = self.window.get_size()
        sc = min(ww / W, wh / H)
        nw, nh = int(W * sc), int(H * sc)
        dx = dy = 0
        f = getattr(self, "fight", None)
        if self.mode == "fight" and f and (f.flash > 0 or self.shake_t > 0) and self.cfg["shake"]:
            dx, dy = random.randint(-6, 6), random.randint(-4, 4)
        ox, oy = (ww - nw) // 2, (wh - nh) // 2
        self.view = (ox, oy, sc)
        if (ww, wh) == (W, H) and not (dx or dy):
            self.window.blit(self.screen, (0, 0))
        else:
            if ox > 0 or oy > 0:
                self._amb_tick += 1
                self.ambient(ww, wh, ox, oy, nw, nh)        # no black bars: the picture's edges glow outwards
            if self._sbuf is None or self._sbuf.get_size() != (nw, nh):
                self._sbuf = pygame.Surface((nw, nh))
            try:
                if self.cfg["smooth"]:
                    pygame.transform.smoothscale(self.screen, (nw, nh), self._sbuf)
                else:
                    pygame.transform.scale(self.screen, (nw, nh), self._sbuf)
                surf = self._sbuf
            except Exception:
                surf = pygame.transform.smoothscale(self.screen, (nw, nh))
            self.window.blit(surf, (ox + dx, oy + dy))
        if self.tq:
            self.flush_text(ox + dx, oy + dy, sc)           # text is drawn at the real resolution, so it stays sharp
            self.tq = []
        if self.fade > 0.01:
            if self._fade_win is None or self._fade_win.get_size() != (ww, wh):
                self._fade_win = pygame.Surface((ww, wh))
                self._fade_win.fill((6, 8, 16))
            self._fade_win.set_alpha(int(255 * self.fade))
            self.window.blit(self._fade_win, (0, 0))
        pygame.display.flip()

    def ambient(self, ww, wh, ox, oy, nw, nh):
        """Fill the letterbox with a stretched, darkened copy of the picture's own edge instead of black bars."""
        win, src = self.window, self.screen

        def bar(strip, dest, side):
            if dest.w <= 0 or dest.h <= 0:
                return
            ikey = ("img", side, dest.size)
            ent = self._bar_cache.get(ikey)
            if ent is not None and self._amb_tick - ent[1] < 6:         # the edge colours change slowly: refresh ~10x/sec
                win.blit(ent[0], dest.topleft)
                return
            img = pygame.transform.smoothscale(src.subsurface(strip), dest.size)
            key = (dest.w, dest.h, side)
            sh = self._bar_cache.get(key)
            if sh is None:
                sh = pygame.Surface(dest.size, pygame.SRCALPHA)
                n = dest.w if side in "LR" else dest.h
                for k in range(n):
                    t = k / max(1, n - 1)
                    if side in "LT":
                        t = 1 - t                       # darker toward the outer edge of the screen
                    col = (4, 6, 14, int(95 + 120 * t))
                    if side in "LR":
                        pygame.draw.line(sh, col, (k, 0), (k, dest.h))
                    else:
                        pygame.draw.line(sh, col, (0, k), (dest.w, k))
                self._bar_cache[key] = sh
            img.blit(sh, (0, 0))
            self._bar_cache[ikey] = (img, self._amb_tick)
            win.blit(img, dest.topleft)

        if ox > 0:
            bar(pygame.Rect(0, 0, 6, H), pygame.Rect(0, 0, ox, wh), "L")
            bar(pygame.Rect(W - 6, 0, 6, H), pygame.Rect(ox + nw, 0, ww - ox - nw, wh), "R")
        if oy > 0:
            bar(pygame.Rect(0, 0, W, 6), pygame.Rect(0, 0, ww, oy), "T")
            bar(pygame.Rect(0, H - 6, W, 6), pygame.Rect(0, oy + nh, ww, wh - oy - nh), "B")

    def flush_text(self, ox, oy, sc):
        """Draw this frame's text straight onto the window at its real size (crisp at any resolution)."""
        win, cache = self.window, self._tcache
        if len(cache) > 1500:
            cache.clear()
        for s_, size, color, pos, anchor, bold, sh, alpha, outline in self.tq:
            fs = max(6, int(round(size * sc)))
            f = self.font(fs, bold)
            base = cache.get((s_, fs, bold, color))
            if base is None:
                base = cache[(s_, fs, bold, color)] = f.render(s_, True, color)
            r = base.get_rect()
            setattr(r, anchor, (int(ox + pos[0] * sc), int(oy + pos[1] * sc)))
            if sh or outline:
                dk = cache.get((s_, fs, bold, "dark"))
                if dk is None:
                    dk = cache[(s_, fs, bold, "dark")] = f.render(s_, True, (6, 8, 18))
                dk.set_alpha(min(alpha, 255 if outline else 150))
                if outline:
                    d = max(1, int(round(1.7 * sc)))
                    for ddx, ddy in ((-d, 0), (d, 0), (0, -d), (0, d), (-d, -d), (d, d), (-d, d), (d, -d)):
                        win.blit(dk, (r.x + ddx, r.y + ddy))
                else:
                    win.blit(dk, (r.x + max(1, int(sc)), r.y + max(1, int(2 * sc))))
            base.set_alpha(alpha)
            win.blit(base, r)
            base.set_alpha(255)

    def map_pos(self, p):
        ox, oy, sc = self.view
        return (int((p[0] - ox) / sc), int((p[1] - oy) / sc))

    def mouse(self):
        return self.map_pos(pygame.mouse.get_pos())

    def save_cfg(self):
        try:
            with open(CFG_PATH, "w") as f:
                json.dump(self.cfg, f)
        except Exception:
            pass

    def snd(self, name, vol=1.0):
        self.audio.play(name, vol)

    def fight_sfx(self, ev):
        self.fight_fx(ev)
        k = ev[0]
        if k == "bell":
            self.snd("bell")
            self.delayed.append([0.0, "roar_short", 0.5])
        elif k == "punch":
            self.snd("thud_hard" if ev[1] >= 1.8 else "thud" if ev[1] >= 1.0 else "thud_soft", 1.0 if ev[1] >= 1.0 else 0.7)
        elif k == "counter":
            self.snd("roar_short", 1.0)
        elif k in ("early", "bait", "guardbreak"):
            self.snd("block", 0.9)
        elif k == "rage":
            self.snd("roar_long", 0.7)
        elif k in ("feint", "riposte"):
            self.snd("swish", 0.8)
        elif k == "dodge":
            self.snd("swish")
            self.delayed.append([0.12, "roar_short", 0.8])
        elif k == "block":
            self.snd("block")
        elif k == "hurt":
            self.snd("hurt")
        elif k == "win":
            self.snd("roar_long")
            self.delayed += [[0.3, "bell", 0.9], [0.75, "bell", 0.9], [1.2, "bell", 0.9]]
        elif k == "lose":
            self.snd("groan")

    def audio_tick(self, dt):
        for d in self.delayed:
            d[0] -= dt
            if d[0] <= 0:
                self.snd(d[1], d[2])
        self.delayed = [d for d in self.delayed if d[0] > 0]
        want = "fight" if self.mode == "fight" else None if self.mode == "ending" else "train"
        self.audio.music(want)
        duck = 0.4 if (self.act == "sleep" or self.mode in ("menu", "settings")) else 1.0
        if duck != self.audio.duck:
            self.audio.duck = duck
            self.audio.apply()

    # --- offline progress (slow, capped, and only credited when you launch the game)
    def apply_offline(self, now=None):
        S = self.S
        now = time.time() if now is None else now
        last = S.get("last_seen", 0.0)
        S["last_seen"] = now
        if not last:
            return None
        away = now - last
        if away < OFFLINE_MIN:        # quick restart, or the system clock moved backwards
            return None
        log = [[t, s] for t, s in S["off_log"] if now - 86400 <= t <= now]
        left = max(0.0, OFFLINE_CAP - sum(s for _, s in log))
        credited = min(away, left)
        sp = min(self.sp_rate() * OFFLINE_RATE * credited, max(10.0, OFFLINE_SP_LIMIT * S["sp"]))
        cash = min(self.cash_ps() * OFFLINE_RATE * credited, max(5.0, OFFLINE_SP_LIMIT * S["cash"]))
        if credited > 0:
            log.append([now, credited])
        S["off_log"] = log
        S["sp"] += sp
        S["cash"] += cash
        t = S["off_total"]
        t["secs"] += credited
        t["sp"] += sp
        t["cash"] += cash
        S["off_last"] = rep = dict(away=away, credited=credited, sp=sp, cash=cash, left=left - credited, when=now)
        return rep

    def offline_left(self):
        now = time.time()
        used = sum(s for t, s in self.S["off_log"] if now - 86400 <= t <= now)
        return max(0.0, OFFLINE_CAP - used)

    # --- menus
    def open_menu(self):
        self.act = None if self.act == "relax" else self.act
        self.snap = self.screen.copy()
        self.mode = "menu"
        self.snd("click")

    def quit_game(self):
        if self.cfg["autosave"]:
            self.save()
        self.save_cfg()
        pygame.quit()
        sys.exit()

    def reset_game(self):
        self.S = self.default_state()
        self.S["tier"] = dict(self.S["tier"])
        self.S["jobs"] = list(self.S["jobs"])
        self.S["off_total"] = dict(secs=0.0, sp=0.0, cash=0.0)
        self.S["off_log"], self.S["own"], self.S["sk"] = [], [], {}
        self.act, self.fight = None, None
        self.save()

    def menu_action(self, key):
        c = self.cfg
        self.snd("click", 0.8)
        if key == "back":
            key = {"menu": "resume", "settings": "to_menu", "tutorial": "tut_done", "welcome": "welcome_ok"}.get(self.mode, "resume")
        if key == "resume":
            self.mode = "train"
        elif key == "save":
            self.save()
            self.toast = (f"Game saved at {time.strftime('%H:%M:%S')}", 3.0)
        elif key == "settings":
            self.mode, self.set_tab = "settings", 0
        elif key == "to_menu":
            self.save_cfg()
            self.mode = "menu"
        elif key == "howto":
            self.mode, self.tut_page, self.tut_back = "tutorial", 0, "menu"
        elif key == "quit":
            self.quit_game()
        elif key.startswith("tab_"):
            self.set_tab = int(key[4:])
        elif key == "tut_next":
            if self.tut_page + 1 < len(TUTORIAL):
                self.tut_page += 1
            else:
                self.menu_action("tut_done")
        elif key == "tut_prev":
            self.tut_page = max(0, self.tut_page - 1)
        elif key == "tut_done":
            c["tutorial_done"] = True
            self.save_cfg()
            self.mode = self.tut_back
        elif key == "welcome_ok":
            if not c["tutorial_done"]:
                self.mode, self.tut_page, self.tut_back = "tutorial", 0, "train"
            else:
                self.mode = "train"
        elif key == "fullscreen":
            c["fullscreen"] = not c["fullscreen"]
            self.apply_display()
        elif key == "scale":
            sc = self.avail_scales()
            c["scale"] = sc[(sc.index(c["scale"]) + 1) % len(sc)] if c["scale"] in sc else sc[0]
            if not c["fullscreen"]:
                self.apply_display()
        elif key in ("smooth", "night", "shake", "floaters", "show_fps", "autosave"):
            c[key] = not c[key]
        elif key == "fps_cap":
            c["fps_cap"] = {30: 60, 60: 120, 120: 30}.get(c["fps_cap"], 60)
        elif key.startswith("preset_"):
            lvl = key[7:]
            c.update(smooth=lvl != "low", night=lvl != "low", shake=lvl == "high", floaters=True)
        elif key == "test":
            self.snd("bell")
            self.delayed += [[0.5, "thud_hard", 1.0], [0.9, "roar_short", 1.0]]
        elif key == "reset":
            if self.confirm_reset:
                self.reset_game()
                self.confirm_reset = False
                self.toast = ("Progress reset.", 3.0)
            else:
                self.confirm_reset = True
        if key != "reset":
            self.confirm_reset = False
        self.save_cfg()

    def ui_event(self, e):
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                self.menu_action("back")
            elif self.mode == "tutorial" and e.key in (pygame.K_RIGHT, pygame.K_RETURN, pygame.K_SPACE):
                self.menu_action("tut_next")
            elif self.mode == "tutorial" and e.key == pygame.K_LEFT:
                self.menu_action("tut_prev")
            elif self.mode == "welcome" and e.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.menu_action("welcome_ok")
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for r, kind, key in reversed(self.ui):
                if r.collidepoint(e.pos):
                    if kind == "btn":
                        self.menu_action(key)
                    else:
                        self.drag = key
                        self.set_slider(e.pos[0])
                    break
        elif e.type == pygame.MOUSEMOTION and self.drag:
            self.set_slider(e.pos[0])
        elif e.type == pygame.MOUSEBUTTONUP and self.drag:
            self.drag = None
            self.save_cfg()
            self.snd("thud_soft")

    def set_slider(self, px):
        key, x, w = self.drag
        self.cfg[key] = int(clamp(round((px - x) / w * 100), 0, 100))
        self.audio.apply()

    def hint_check(self):
        S, c = self.S, self.cfg
        if self.banner[1] > 0 or self.mode != "train":
            return
        o = OPP[self.opp_idx()]
        for key, cond, text in (
                ("work", S["sp"] >= 10 and S["cash"] < 15, "Need cash? Press W to work a shift. Hours fly by, but you get paid."),
                ("tired", S["rest"] < 35 and S["tier"]["rest"] < 3, "Getting tired. Press S to sleep (you wake at 8AM)."),
                ("hungry", S["food"] < 35 and S["tier"]["food"] < 3, "Hungry! Press E to eat. Punching burns Food too."),
                ("bored", S["spirit"] < 30 and S["tier"]["spirit"] < 3, "Your spirit is low. Press R to relax."),
                ("late", 0 <= S["clock"] < 2 and S["tier"]["rest"] < 3 and self.act is None, "It's past midnight! Sleep before 2AM or you pass out."),
                ("cash", S["cash"] >= 100, "You have cash! Check the GYM, LIFE and HOME tabs for upgrades."),
                ("skills", S["cash"] >= 450, "Press K to open the skill tree and spend cash on skills."),
                ("fight", S["sp"] >= o["p"] * 1.2, f"You're strong enough to face {o['n']}. Hit FIGHT!")):
            if cond and key not in c["hints"]:
                c["hints"].append(key)
                self.banner = (text, 6.0)
                self.save_cfg()
                return

    # --- menu / settings / tutorial drawing
    def ui_btn(self, rect, label, key, enabled=True, col=(255, 102, 66), size=26):
        r = pygame.Rect(rect)
        hov = enabled and r.collidepoint(self.mouse())
        if enabled:
            top, bot = shade(col, 1.18), shade(col, 0.78)
            self.card(r, top, bot, 12, mix(top, (255, 255, 255), 0.3), hover=hov, lift=1 if hov else 0)
        else:
            self.card(r, (44, 52, 78), (30, 36, 58), 12, (58, 68, 98), shadow=False)
        self.txt(label, size, (255, 255, 255) if enabled else (110, 122, 154), r.center, "center", True, sh=enabled)
        if enabled:
            self.ui.append((r, "btn", key))

    def ui_toggle(self, x, y, label, key, w=420):
        on = self.cfg[key]
        self.txt(label, 26, (230, 236, 248), (x, y + 8))
        self.ui_btn((x + w - 110, y, 110, 40), "ON" if on else "OFF", key, True, (46, 170, 110) if on else (110, 60, 60), 24)

    def ui_slider(self, x, y, w, key, label):
        v = self.cfg[key]
        s = self.screen
        self.txt(f"{label}", 26, (230, 236, 248), (x, y - 34), sh=True)
        self.txt(f"{v}%", 26, (255, 198, 70), (x + w, y - 34), "topright", True, sh=True)
        pygame.draw.rect(s, (30, 36, 58), (x, y, w, 12), border_radius=6)
        fw = max(8, int(w * v / 100))
        s.blit(vgrad(fw, 12, (255, 140, 96), (224, 78, 48), 6), (x, y))
        kx = int(x + w * v / 100)
        s.blit(glow_dot(22, (255, 130, 90), 0.8 if self.drag and self.drag[0] == key else 0.45), (kx - 22, y + 6 - 22))
        aa_circle(s, kx, y + 6, 12, (255, 255, 255))
        aa_circle(s, kx, y + 6, 7, (255, 112, 74))
        self.ui.append((pygame.Rect(x - 14, y - 12, w + 28, 36), "slider", (key, x, w)))

    def draw_overlay_mode(self):
        s = self.screen
        if self.snap is not None:
            s.blit(self.snap, (0, 0))
        else:
            s.fill((10, 13, 24))
        dim = pygame.Surface((W, H), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 190))
        s.blit(dim, (0, 0))
        self.ui = []
        {"menu": self.draw_menu, "settings": self.draw_settings, "tutorial": self.draw_tutorial,
         "welcome": self.draw_welcome}[self.mode]()

    def draw_menu(self):
        s = self.screen
        pn = pygame.Rect(W // 2 - 210, 70, 420, 470)
        self.card(pn, (30, 38, 66), (15, 19, 36), 18, (84, 98, 138))
        self.txt("PAUSED", 56, (255, 198, 70), (W // 2, 112), "center", True)
        if self.toast[1] > 0:
            self.txt(self.toast[0], 22, (72, 208, 124), (W // 2, 152), "center", True)
        for i, (label, key) in enumerate([("Resume", "resume"), ("Save Game", "save"), ("Settings", "settings"),
                                          ("How to Play", "howto"), ("Quit Game", "quit")]):
            self.ui_btn((W // 2 - 170, 178 + i * 62, 340, 52), label, key,
                        col=(124, 88, 220) if key == "settings" else (46, 170, 110) if key == "save" else (255, 102, 66))
        self.txt("Play time: " + hms(self.S["play_s"]), 22, (230, 236, 248), (W // 2, 490), "center", True)
        self.txt("Autosave is " + ("ON" if self.cfg["autosave"] else "OFF - quitting will NOT save!"), 20,
                 (143, 156, 188) if self.cfg["autosave"] else (255, 140, 90), (W // 2, 518), "center")

    def draw_settings(self):
        s, c = self.screen, self.cfg
        pn = pygame.Rect(60, 40, W - 120, H - 80)
        self.card(pn, (30, 38, 66), (15, 19, 36), 18, (84, 98, 138))
        self.txt("SETTINGS", 46, (255, 198, 70), (90, 56), bold=True)
        for i, nm in enumerate(("AUDIO", "DISPLAY", "GRAPHICS", "GAME")):
            self.ui_btn((90 + i * 160, 112, 150, 40), nm, f"tab_{i}", True, (255, 102, 66) if i == self.set_tab else (36, 43, 64), 24)
        self.ui_btn((W - 230, 56, 130, 44), "BACK", "back", True, (78, 90, 130), 26)
        x, t = 100, self.set_tab
        if t == 0:
            self.ui_slider(x, 220, 520, "master", "Master volume")
            self.ui_slider(x, 300, 520, "music", "Music")
            self.ui_slider(x, 380, 520, "sfx", "Sound effects")
            self.ui_btn((x, 430, 240, 50), "Test sounds", "test", True, (60, 110, 170))
            self.txt("Punches, bell and crowd are synthesised in-game. No audio files needed.", 20, (150, 140, 160), (x, 500))
            if not self.audio.ok:
                self.txt("No audio device found - sound is disabled.", 22, (255, 140, 90), (x, 530), bold=True)
        elif t == 1:
            self.ui_toggle(x, 190, "Fullscreen  (F11)", "fullscreen", 560)
            sc = SCALES[min(c["scale"], len(SCALES) - 1)]
            self.txt("Window size", 26, (230, 236, 248), (x, 258))
            self.ui_btn((x + 330, 250, 230, 40), f"{sc[0]} x {sc[1]}", "scale", not c["fullscreen"], (60, 110, 170), 24)
            self.txt("The window is resizable: drag its edges. Text stays sharp at any size." if not c["fullscreen"]
                     else "Fullscreen fills your screen with sharp text. 4K+ screens use GPU scaling.", 20, (150, 140, 160), (x, 312))
            self.txt(f"Output: {self.window.get_width()} x {self.window.get_height()}   (game canvas {W} x {H})", 22, (200, 190, 210), (x, 350))
        elif t == 2:
            self.txt("Quality preset", 26, (230, 236, 248), (x, 178))
            for i, (nm, k) in enumerate((("Low", "preset_low"), ("Medium", "preset_medium"), ("High", "preset_high"))):
                self.ui_btn((x + 250 + i * 110, 170, 100, 40), nm, k, True, (124, 88, 220), 22)
            for i, (lbl, k) in enumerate((("Smooth scaling", "smooth"), ("Night lighting", "night"), ("Screen shake", "shake"),
                                          ("Floating numbers", "floaters"), ("Show FPS", "show_fps"))):
                self.ui_toggle(x, 228 + i * 52, lbl, k, 560)
            self.txt("Frame rate limit", 26, (230, 236, 248), (x, 228 + 5 * 52 + 8))
            self.ui_btn((x + 450, 228 + 5 * 52, 110, 40), f"{c['fps_cap']} FPS", "fps_cap", True, (60, 110, 170), 22)
        else:
            self.ui_btn((x, 175, 220, 46), "Save Game", "save", True, (46, 170, 110), 26)
            self.ui_btn((x + 240, 175, 220, 46), "How to Play", "howto", True, (124, 88, 220), 26)
            self.ui_btn((x + 480, 175, 200, 46), "Confirm reset?" if self.confirm_reset else "Reset progress", "reset", True,
                        (190, 50, 50) if self.confirm_reset else (110, 60, 60), 22)
            if self.toast[1] > 0:
                self.txt(self.toast[0], 22, (72, 208, 124), (x, 230), bold=True)
            self.ui_toggle(x, 252, "Autosave", "autosave", 360)
            self.txt("Off = only 'Save Game' writes your progress.", 18, (150, 140, 160), (x + 380, 266))
            S = self.S
            tot, last = S["off_total"], S.get("off_last") or {}
            fin = f"   |   Finished the game in {hms(S['finish_s'])}" if S["finish_s"] else ""
            self.txt(f"Play time: {hms(S['play_s'])}{fin}", 22, (230, 236, 248), (x, 300), bold=True)
            self.txt("OFFLINE PLAY", 24, (255, 198, 70), (x, 330), bold=True)
            lines = [f"Closed-game progress runs at {int(OFFLINE_RATE * 100)}% of your passive rate, up to {OFFLINE_CAP // 3600} hours per 24h.",
                     f"Allowance left right now: {dur_str(self.offline_left())} of {dur_str(OFFLINE_CAP)}."]
            if last:
                lines += [f"Last return: away {dur_str(last['away'])}, credited {dur_str(last['credited'])}  ->  +{fmt(last['sp'])} SP, +${fmt(last['cash'])}"]
            else:
                lines += ["Last return: none yet. Close the game and come back to see it here."]
            lines += [f"Lifetime offline: {dur_str(tot['secs'])} credited  ->  +{fmt(tot['sp'])} SP, +${fmt(tot['cash'])}",
                      "Capped per day and per return, so leaving the game closed can't be abused."]
            for i, ln in enumerate(lines):
                self.txt(ln, 21, (225, 215, 205), (x, 362 + i * 27))

    def draw_tutorial(self):
        s = self.screen
        pn = pygame.Rect(70, 50, W - 140, H - 100)
        self.card(pn, (30, 38, 66), (15, 19, 36), 18, (84, 98, 138))
        title, lines = TUTORIAL[self.tut_page]
        self.txt(f"HOW TO PLAY  {self.tut_page + 1}/{len(TUTORIAL)}", 22, (143, 156, 188), (100, 70))
        self.txt(title, 52, (255, 198, 70), (100, 98), bold=True)
        y = 262 if title == "Fighting" else 170
        for ln in lines:
            for part in self.wrap(ln, 28, W - 240):
                self.txt(part, 28, (230, 236, 248), (100, y))
                y += 34
            y += 14
        if title == "Fighting":
            for i, (k, lbl) in enumerate((("<-  ->", "dodge"), ("DOWN", "block"), ("Z   X", "punch"))):
                r = pygame.Rect(130 + i * 230, 168, 180, 56)
                pygame.draw.rect(s, (36, 43, 64), r, border_radius=10)
                pygame.draw.rect(s, (255, 198, 70), r, 2, border_radius=10)
                self.txt(k, 28, (255, 255, 255), r.center, "center", True)
                self.txt(lbl, 22, (143, 156, 188), (r.centerx, r.bottom + 6), "midtop")
        for i in range(len(TUTORIAL)):
            pygame.draw.circle(s, (255, 198, 70) if i == self.tut_page else (52, 60, 86), (W // 2 - (len(TUTORIAL) - 1) * 10 + i * 20, 532), 5)
        last = self.tut_page + 1 == len(TUTORIAL)
        self.ui_btn((100, 470, 130, 44), "BACK", "tut_prev", self.tut_page > 0, (78, 90, 130), 24)
        self.ui_btn((W - 100 - 200, 470, 200, 44), "LET'S GO!" if last else "NEXT", "tut_next", True, (255, 102, 66), 26)
        if not last:
            self.ui_btn((W - 100 - 200 - 130, 470, 120, 44), "SKIP", "tut_done", True, (36, 43, 64), 22)

    def draw_welcome(self):
        s, r = self.screen, self.S.get("off_last") or {}
        pn = pygame.Rect(W // 2 - 300, 110, 600, 380)
        self.card(pn, (30, 38, 66), (15, 19, 36), 18, (84, 98, 138))
        self.txt("WELCOME BACK", 52, (255, 198, 70), (W // 2, 150), "center", True)
        self.txt(f"You were away for {dur_str(r.get('away', 0))}", 28, (230, 236, 248), (W // 2, 214), "center")
        if r.get("credited", 0) > 0:
            self.txt(f"Offline training credited: {dur_str(r['credited'])}", 26, (200, 190, 210), (W // 2, 262), "center")
            self.txt(f"+{fmt(r['sp'])} Strength Power", 36, (255, 198, 70), (W // 2, 308), "center", True)
            self.txt(f"+${fmt(r['cash'])} cash", 36, (72, 208, 124), (W // 2, 350), "center", True)
        else:
            self.txt("Today's offline allowance is used up, so nothing was credited.", 24, (255, 170, 120), (W // 2, 290), "center")
        self.txt(f"Allowance left today: {dur_str(r.get('left', 0))}  (2% rate, 4h cap per 24h)", 20, (150, 140, 160), (W // 2, 400), "center")
        self.ui_btn((W // 2 - 110, 430, 220, 46), "CONTINUE", "welcome_ok", True, (255, 102, 66), 28)

    # --- numbers
    def has(self, key):
        return key in self.S["own"]

    def kn_level(self):
        return sum(1 for t in KT if self.S["kp"] >= t) - 1

    def mult(self):
        return 1.15 ** self.S["wins"]

    def sk(self, k):
        return self.S["sk"].get(k, 0)

    def sk_cost(self, k):
        lv, mx, t = self.sk(k), SKILLS[k][5], SKILLS[k][2]
        return None if lv >= mx else round(SK_COST[t] * 1.7 ** lv)

    def sk_reason(self, k):
        """None if you can learn it now, otherwise why not."""
        _, b, t, nm, d, mx, req = SKILLS[k]
        if self.sk(k) >= mx:
            return "MAX"
        for r, need in req:
            if self.sk(r) < need:
                return f"Needs {SKILLS[r][3]} Lv {need}"
        if self.S["sp"] < SK_SP[t]:
            return f"Needs {fmt(SK_SP[t])} SP"
        return None

    def perks(self):
        k = self.sk
        return dict(dmg=(1 + 0.06 * self.S["bag"]) * (1 + 0.05 * k("glove_fight")) * (1 + 0.10 * k("glove_ko")),
                    counter=0.02 * k("glove_counter"), dodge=0.03 * k("fgt_foot"), taken=1 - 0.05 * k("fgt_chin"),
                    hp=8 * k("fgt_heart"), cool=0.02 * k("fgt_spar"), wind=k("fgt_wind"))

    def prize(self, i):
        return PRIZE[i] * (1 + 0.10 * self.sk("biz_neg"))

    def sp_mult(self):
        """Wins, knowledge, degrees and Bag Master all multiply every Strength Power gain."""
        return (self.mult() * (1 + 0.08 * self.kn_level()) * (1 + 0.12 * self.S["deg"])
                * (1 + 0.10 * self.sk("bag_master")))

    def click_val(self):
        S = self.S
        base = (1 + S["lvl"]) * 1.1 ** S["lvl"]                 # gloves: big early jumps
        skill = (1 + 0.10 * self.sk("bag_knuckle")) * (1 + 0.08 * self.sk("glove_pad")) * (1 + 0.15 * self.sk("bag_heavy"))
        return base * LOC[S["loc"]][1] * BAGS[S["bag"]][2] * HOME[S["home"]][5] * skill * self.sp_mult()

    def sp_rate(self):
        """Passive SP per second. Zero until you buy partners, a rack, students or skills."""
        S = self.S
        units = S["reg"] + (3 if self.has("rack") else 0) + S["stu"] * STUDENT_MULT
        return units * PARTNER_PS[S["loc"]] * HOME[S["home"]][5] * self.sp_mult()

    def cash_ps(self):
        """Passive cash per second. Zero until you buy a hustle, win sponsors, hire students or invest."""
        S = self.S
        return (S["hus"] * 0.03 * 1.1 ** S["hus"] * (1 + 0.15 * self.sk("biz_side")) + S["stu"] * 0.5
                + 0.001 * sum(PRIZE[:S["wins"]])
                + (0.1 * (1 + 0.1 * self.kn_level()) if self.has("laptop") else 0.0)
                + S["cash"] * 0.0001 * self.sk("biz_invest"))

    def need_f(self, k):
        v = self.S[k]
        if v >= 50:
            return 1.0
        fl = 0.15 + 0.10 * self.sk("bod_peak")
        return fl + (1 - fl) * v / 50

    def eff(self):
        e = self.need_f("rest") * self.need_f("food") * self.need_f("spirit") * (0.85 if self.S["fatigue"] else 1.0)
        return e * (self.S["buff"][0] if self.S["buff"][1] > 0 else 1.0)

    def drain_mult(self, k):
        S = self.S
        m = TM[S["tier"][k]] * (0.75 if self.has("hub") else 1.0)
        if k != "food":
            m *= HOME[S["home"]][4]                     # a better home helps Energy and Spirit
        if k == "food":
            m *= (0.75 if self.has("fridge") else 1.0) * (1 - 0.08 * self.sk("bod_stomach"))
        if k == "spirit":
            m *= (0.75 if self.has("tv") else 1.0) * (1 - 0.08 * self.sk("bod_mind"))
        if k == "rest":
            m *= (1.25 if S["fatigue"] else 1.0) * (1 - 0.08 * self.sk("slp_tireless"))
        return m

    def sleep_rate(self):   # energy per in-game hour
        h = self.S["clock"]
        quality = 1.0 if (h >= 18 or h < 9) else 0.6 + 0.08 * self.sk("slp_deep")   # daytime naps are weaker
        return (12.5 * HOME[self.S["home"]][3] * (1 + 0.15 * min(self.S["tier"]["rest"], 2)) * quality
                * (1 + 0.10 * self.sk("slp_nap")))

    def wake_hour(self):
        return 6.0 if self.has("clock") else 8.0

    def sleep_plan(self):
        """(hours you will sleep, is_nap). Daytime = a 3h nap; otherwise sleep until the wake-up hour."""
        h, w = self.S["clock"], self.wake_hour()
        if w <= h < 18:
            return 3.0, True
        left = (w - h) % 24
        return (left if left > 0.05 else 24.0), False

    def relax_rate(self):
        return (14 * (1 + 0.2 * min(self.S["tier"]["spirit"], 2)) * (1.3 if self.has("tv") else 1.0)
                * (1 + 0.08 * self.S["home"]))

    def meal(self):
        base, nut, name = MEALS[self.S["tier"]["food"]]
        if self.has("stove"):
            base, nut = base * 0.7, nut + 15
        base *= 1 - 0.10 * self.sk("bod_mealpro")
        return (max(1, round(base * (1 + 0.8 * self.S["loc"]))) if base else 0), nut, name

    def job_open(self, i):
        _, _, _, _, o, c = JOBS[i]
        h = self.S["clock"]
        return (o <= h < c) if o < c else (h >= o or h < c)

    def promo(self, i=None):
        i = self.S["job"] if i is None else i
        return min(5, int(self.S["jobh"][i] / PROMO_H))

    def wage_hr(self, i=None):
        """Wage per in-game hour: job x promotions x education x skills."""
        S = self.S
        i = S["job"] if i is None else i
        return (JOBS[i][1] * (1 + 0.08 * self.promo(i)) * (1 + 0.25 * S["deg"]) * (1 + 0.03 * self.kn_level())
                * (1 + 0.08 * self.sk("biz_hustle")) * (1 + 0.04 * self.sk("stu_tutor")) * (0.5 + 0.5 * self.need_f("rest")))

    def study_mult(self):
        """Study hours credited per in-game hour spent studying."""
        m = 1 + (0.5 if self.has("desk") else 0) + (1.0 if self.has("laptop") else 0)
        return m * (1 + 0.15 * self.sk("stu_speed")) * (0.4 + 0.6 * self.need_f("rest"))

    def exam_req(self, i):
        return EXAMS[i][2] * (1 - 0.05 * self.sk("stu_memory"))

    def exam_fee(self, i):
        return round(EXAMS[i][1] * (1 - 0.10 * self.sk("stu_schol")))

    def exam_chance(self, i):
        return min(1.0, self.S["kp"] / self.exam_req(i)) ** 2

    def exam_open(self):
        return 9 <= self.S["clock"] < 17

    def shop_open(self):
        return self.S["clock"] >= 6

    def shop_price(self, i):
        return max(1, round(SHOP[i][1] * (1 + 0.5 * self.S["loc"]) * (1 - 0.08 * self.sk("bod_stack"))))

    def gig_base(self):
        best = max(JOBS[i][1] for i in range(len(JOBS)) if self.S["jobs"][i])
        return best * 2.5 * (1 + 0.2 * self.S["deg"])

    def gig_chance(self, i):
        return min(0.97, GIGS[i][2] + min(0.05, 0.008 * self.kn_level()) + 0.02 * self.sk("stu_tutor"))

    def opp_idx(self):
        return min(self.S["wins"], len(OPP) - 1)

    def cost(self, act):
        S = self.S
        if act == "loc":
            n = S["loc"] + 1
            return LOC[n][2] if n < len(LOC) else None
        if act == "home":
            n = S["home"] + 1
            return HOME[n][1] if n < len(HOME) else None
        if act == "bag":
            n = S["bag"] + 1
            return BAGS[n][1] if n < len(BAGS) else None
        if act.startswith("jobu_"):
            return JOBS[int(act[5:])][2]
        if act.startswith("tool_"):
            return next(t[2] for t in TOOLS if t[0] == act[5:])
        if act.startswith("exam_"):
            return self.exam_fee(int(act[5:]))
        if act.startswith("buy_"):
            return self.shop_price(int(act[4:]))
        if act.startswith("gig_"):
            return max(1, round(self.gig_base() * GIGS[int(act[4:])][4] * (1 - 0.10 * self.sk("biz_gig"))))
        if act.startswith("skill_"):
            return self.sk_cost(act[6:])
        if act == "lvl":
            return math.floor(10 * 1.45 ** S["lvl"] * (1 - 0.08 * self.sk("glove_wrap")))
        if act == "reg":
            return math.floor(60 * 1.6 ** S["reg"])
        if act == "stu":
            return math.floor(25000 * 1.2 ** S["stu"])
        if act == "hus":
            return math.floor(80 * 1.5 ** S["hus"])
        if act.startswith("up_"):
            t = S["tier"][act[3:]]
            return UP[act[3:]][t][0] if t < 3 else None
        return None

    def can(self, act):
        S = self.S
        if act == "home_down":
            return S["home"] > 0
        if act.startswith("jobs_"):
            i = int(act[5:])
            return bool(S["jobs"][i]) and S["job"] != i
        c = self.cost(act)
        if c is None or S["cash"] < c:
            return False
        if act == "loc" and S["sp"] < LOC_SP[S["loc"] + 1]:
            return False
        if act == "stu" and S["loc"] < 5:
            return False
        if act.startswith("skill_"):
            return self.sk_reason(act[6:]) is None
        if act.startswith("jobu_"):
            i = int(act[5:])
            return not S["jobs"][i] and S["deg"] >= JOBS[i][3]
        if act.startswith("tool_"):
            t = next(t for t in TOOLS if t[0] == act[5:])
            return not self.has(t[0]) and S["home"] >= t[4]
        if act.startswith("exam_"):
            i = int(act[5:])
            return (S["deg"] == i and S["kp"] >= 0.5 * self.exam_req(i) and self.exam_open()
                    and S["fail_day"] != S["day"])
        if act.startswith("buy_"):
            return self.shop_open()
        if act.startswith("gig_"):
            return self.has("laptop")
        return True

    # --- text helpers
    def font(self, size, bold=False):
        key = (size, bold)
        if key not in self.fonts:
            f = pygame.font.Font(None, size)
            f.set_bold(bold)
            self.fonts[key] = f
        return self.fonts[key]

    def txt(self, s, size, color, pos, anchor="topleft", bold=False, sh=False, alpha=255):
        f = self.font(size, bold)
        if self.view[2] > 1.02:                          # bigger window: queue it, it is drawn crisp at full resolution
            w, h = f.size(s)
            r = pygame.Rect(0, 0, w, h)
            setattr(r, anchor, pos)
            self.tq.append((s, size, color, pos, anchor, bold, sh, alpha, False))
            return r
        img = f.render(s, True, color)
        r = img.get_rect()
        setattr(r, anchor, pos)
        if sh:                                            # soft drop shadow for legibility
            d = f.render(s, True, (4, 6, 16))
            d.set_alpha(min(alpha, 150))
            self.screen.blit(d, (r.x + 1, r.y + 2))
        if alpha < 255:
            img.set_alpha(alpha)
        self.screen.blit(img, r)
        return r

    def wrap(self, text, size, width, bold=False):
        f, lines, cur = self.font(size, bold), [], ""
        for w in text.split():
            test = (cur + " " + w).strip()
            if f.size(test)[0] <= width:
                cur = test
            else:
                lines.append(cur)
                cur = w
        return lines + [cur]

    def pop(self, text, x, y, color=(255, 210, 60)):
        self.pops.append([text, x, y, 0.9, color])

    # --- actions
    def drain(self, rest, spirit, food=0.0):
        S = self.S
        for k, a in (("rest", rest), ("spirit", spirit), ("food", food)):
            if S["tier"][k] < 3:
                S[k] = clamp(S[k] - a * TM[S["tier"][k]], 0.0, 100.0)

    def click_bag(self, pos=None):
        S = self.S
        if self.act:
            self.stop_act()
        self.combo = self.combo + 1 if self.t - self.last_click < 0.7 else 1
        self.last_click = self.t
        cm = 1 + min(self.combo, 30) * 0.03                      # rapid clicking builds a combo (up to x1.9)
        v = self.click_val() * self.eff() * cm
        crit = random.random() < 0.05 * self.sk("bag_combo")
        if crit:
            v *= 2
        S["sp"] += v
        S["stats"]["clicks"] += 1
        self.drain(0.10 * (0.75 if self.has("coffee") else 1.0), 0.02, 0.06)    # punching costs Energy and Food
        self.bag_v += random.choice((-1, 1)) * 230
        self.snd(random.choice(("thud_soft", "thud_soft2")), 0.8)
        x, y = pos if pos else (280, 330)
        self.rings.append([x, y, 0.0])
        for _ in range(3 + min(self.combo // 5, 6)):
            self.sparks.append([x, y, random.uniform(-150, 150), random.uniform(-260, -60), 0.5])
        if self.combo < 6 or self.combo % 2 == 0 or crit:            # keep the numbers readable at high combos
            self.pop(("DOUBLE! " if crit else "") + f"+{fmt(v)}", x + random.randint(-30, 30), y - 20 - random.randint(0, 24),
                     (255, 140, 60) if (crit or self.combo >= 10) else (255, 210, 60))
        if S["rest"] < 10 and random.random() < 0.1:
            self.pop("Exhausted!", 290, 200, (255, 102, 66))

    def burst(self):
        for _ in range(22):
            self.sparks.append([280 + random.randint(-70, 70), 300 + random.randint(-110, 90),
                                random.uniform(-180, 180), random.uniform(-300, -60), 0.8])
        self.pop("UPGRADE!", 290, 262, (255, 235, 140))

    def work(self):
        self.toggle("work")

    def stop_act(self, reason=""):
        k = self.act
        if k == "sleep":
            self.wake()
            return
        if k == "work" and self.shift["hours"] > 0.05:
            self.banner = (f"Shift over: +${fmt(self.shift['cash'])} in {self.shift['hours']:.1f}h{reason}", 4.5)
        self.act = None

    def take_exam(self, i):
        S = self.S
        S["cash"] -= self.cost(f"exam_{i}")
        chance = self.exam_chance(i)
        self.act = None
        self.pass_hours(2.0, extra_rest=6)
        if random.random() < chance:
            S["deg"] = max(S["deg"], i + 1)
            self.banner = (f"PASSED! {EXAMS[i][0]}: +12% SP gains, +25% wages, better jobs.", 6.0)
            self.pop("PASSED!", 290, 250, (72, 208, 124))
            self.snd("jingle")
        else:
            S["fail_day"] = S["day"]
            self.banner = (f"Failed the {EXAMS[i][0]} ({int(chance * 100)}% chance). Study more and retry tomorrow.", 6.0)
            self.pop("FAILED", 290, 250, (255, 102, 66))
            self.snd("groan", 0.8)

    def eat(self):
        S = self.S
        c, n, _ = self.meal()
        if S["tier"]["food"] >= 3 or S["cash"] < c or S["food"] >= 97:
            return
        S["cash"] -= c
        S["food"] = min(100.0, S["food"] + n)
        self.pop(f"-${fmt(c)} meal", 150, 470, (255, 198, 70))

    def toggle(self, kind):
        need = {"sleep": "rest", "relax": "spirit"}.get(kind)
        if need and self.S["tier"][need] >= 3:
            return
        if self.act == kind:
            self.stop_act()
            return
        if kind == "work" and not self.job_open(self.S["job"]):
            self.pop("Closed right now", 480, 470, (255, 102, 66))
            return
        if self.act:
            self.stop_act()
        self.act, self.sleep_h = kind, 0.0
        if kind == "sleep":
            self.sleep_left, self.nap = self.sleep_plan()
        elif kind == "work":
            self.shift = dict(cash=0.0, hours=0.0)

    def wake(self):
        S = self.S
        if self.act == "sleep":
            if S["rest"] >= 70:
                S["fatigue"] = False
            self.banner = ("Nap over." if self.nap else f"Good morning! Day {S['day']}, {hour_str(S['clock'])}.", 3.0)
        self.act = None

    def tick_buff(self, hrs):
        S = self.S
        if S["buff"][1] > 0 and hrs > 0:
            S["buff"][1] -= hrs
            if S["buff"][1] <= 0:
                S["buff"] = [1.0, 0.0]
                if S["crash"] and S["tier"]["rest"] < 3:
                    S["rest"] = max(0.0, S["rest"] - S["crash"])
                    self.banner = (f"{S['bname']} wore off - energy crash!", 3.5)
                S["crash"] = 0

    def advance(self, hrs):
        S = self.S
        prev = S["clock"]
        new = prev + hrs
        wrapped = new >= 24
        if wrapped:
            new -= 24
            S["day"] += 1
        S["clock"] = new
        if wrapped:
            self.charge_rent()
        crossed = (wrapped and new >= 2.0) or (not wrapped and prev < 2.0 <= new)
        if crossed and self.act != "sleep" and S["tier"]["rest"] < 3:
            self.pass_out()

    def charge_rent(self):
        S = self.S
        rent = HOME[S["home"]][2]
        if rent <= 0:
            S["late_days"] = 0
            return
        if S["cash"] >= rent:
            S["cash"] -= rent
            S["late_days"] = 0
            self.banner = (f"Rent paid: -${fmt(rent)}", 3.0)
            return
        S["cash"] = 0.0
        S["late_days"] = S.get("late_days", 0) + 1
        S["spirit"] = max(0.0, S["spirit"] - 20)
        if S["late_days"] >= 3:
            S["home"], S["late_days"] = max(0, S["home"] - 1), 0
            self.banner = (f"EVICTED! You moved down to {HOME[S['home']][0]}.", 6.0)
        else:
            self.banner = (f"Couldn't pay ${fmt(rent)} rent! Warning {S['late_days']}/3", 6.0)

    def pass_hours(self, hrs, extra_rest=0.0):
        """Time passes while you do something else (a freelance gig, an exam)."""
        S = self.S
        scale = 1 + 0.2 * S["loc"]
        for k in ("rest", "food", "spirit"):
            if S["tier"][k] < 3:
                S[k] = clamp(S[k] - BASE_HR[k] * scale * self.drain_mult(k) * hrs, 0.0, 100.0)
        self.drain(extra_rest, 0.0)
        self.tick_buff(hrs)
        self.advance(hrs)

    def pass_out(self):
        S = self.S
        S["clock"] = 8.0
        S["stats"]["passouts"] += 1
        S["fatigue"] = True
        S["rest"] = 25 + 5 * S["home"] + (20 if self.has("clock") else 0) + 8 * self.sk("slp_resil")
        S["food"] = max(0.0, S["food"] - 15)
        S["spirit"] = max(0.0, S["spirit"] - 10)
        self.act = None
        self.banner = ("You passed out at 2AM! Woke at 8AM, FATIGUED (low energy, -15% efficiency).", 6.0)

    def freelance(self, i):
        S = self.S
        name, hours, _, mult, _ = GIGS[i]
        fee, base = self.cost(f"gig_{i}"), self.gig_base()
        self.act = None
        S["cash"] -= fee
        win = random.random() < self.gig_chance(i)
        self.pass_hours(hours, extra_rest=4 * hours)
        if win:
            pay = base * mult * random.uniform(0.9, 1.1) * (1 + 0.10 * self.sk("biz_gig"))
            S["cash"] += pay
            self.banner = (f"{name}: client loved it! +${fmt(pay)}", 5.0)
            self.pop(f"+${fmt(pay)}!", 290, 250, (72, 208, 124))
            self.snd("coin")
        else:
            self.drain(0, (5, 12, 20)[i])
            why = random.choice(["The client ghosted you.", "The project got scrapped.",
                                 "A competitor undercut you.", "Scope creep ate everything."])
            self.banner = (f"{name} failed. {why} -${fmt(fee)}", 5.0)
            self.pop(f"-${fmt(fee)}", 290, 250, (255, 102, 66))

    def buy(self, i):
        S = self.S
        name, _, er, fo, sp, bm, bh, crash, _ = SHOP[i]
        S["cash"] -= self.shop_price(i)
        for k, v in (("rest", er), ("food", fo), ("spirit", sp)):
            if v and S["tier"][k] < 3:
                S[k] = min(100.0, S[k] + v)
        if bm > 1:
            bm = 1 + (bm - 1) * (1 + 0.10 * self.sk("bod_stack"))
            if S["buff"][1] > 0 and S["crash"]:     # old drink's crash hits now
                S["rest"] = max(0.0, S["rest"] - S["crash"])
            S["buff"], S["crash"], S["bname"] = [round(bm, 3), bh], crash, name
        self.pop(name, 290, 250, (255, 235, 140))

    def do(self, act):
        S = self.S
        if act == "fight":
            self.fight = Fight(self.opp_idx(), S["sp"], min(1.2, self.eff()), self.perks())
            self.act = None
            self.mode = "fight"
            return
        if act == "skills":
            self.act = None
            self.mode = "skills"
            return
        if act == "menu":
            self.open_menu()
            return
        if act.startswith("jobs_"):
            if self.can(act):
                S["job"] = int(act[5:])
            return
        if act == "home_down":
            if S["home"] > 0:
                S["home"] -= 1
                self.banner = (f"Downsized to {HOME[S['home']][0]}.", 3.0)
            return
        if not self.can(act):
            return
        if act.startswith("buy_"):
            self.buy(int(act[4:]))
            return
        if act.startswith("gig_"):
            self.freelance(int(act[4:]))
            return
        if act.startswith("exam_"):
            self.take_exam(int(act[5:]))
            return
        S["cash"] -= self.cost(act)
        if act.startswith("skill_"):
            k = act[6:]
            S["sk"][k] = self.sk(k) + 1
            self.banner = (f"{SKILLS[k][3]} Lv {S['sk'][k]}", 2.5)
        elif act == "loc":
            S["loc"] += 1
        elif act == "home":
            S["home"] += 1
            self.banner = (f"Moved into: {HOME[S['home']][0]}", 4.0)
        elif act == "bag":
            S["bag"] += 1
            self.banner = (f"New bag: {BAGS[S['bag']][0]}!", 4.0)
        elif act.startswith("jobu_"):
            S["jobs"][int(act[5:])] = 1
            S["job"] = int(act[5:])
            self.banner = (f"Hired: {JOBS[int(act[5:])][0]}", 3.0)
        elif act.startswith("tool_"):
            S["own"].append(act[5:])
            self.banner = ("Bought: " + next(t[1] for t in TOOLS if t[0] == act[5:]), 3.0)
        elif act.startswith("up_"):
            S["tier"][act[3:]] += 1
            self.banner = (f"{UP[act[3:]][S['tier'][act[3:]] - 1][1]} acquired!", 3.0)
        else:
            S[act] += 1
        self.burst()
        self.save()

    # --- events
    def handle(self, e):
        if e.type == pygame.QUIT:
            self.quit_game()
        if e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
            self.cfg["fullscreen"] = not self.cfg["fullscreen"]
            self.apply_display()
            self.save_cfg()
            return
        m = self.mode
        if m == "train":
            if e.type == pygame.KEYDOWN:
                {pygame.K_SPACE: self.click_bag, pygame.K_s: lambda: self.toggle("sleep"),
                 pygame.K_e: self.eat, pygame.K_r: lambda: self.toggle("relax"),
                 pygame.K_q: lambda: self.toggle("study"), pygame.K_w: self.work,
                 pygame.K_k: lambda: self.do("skills"), pygame.K_ESCAPE: self.open_menu}.get(e.key, lambda: None)()
            if e.type == pygame.MOUSEWHEEL:
                self.scroll[self.tab] = max(0, self.scroll[self.tab] - e.y)
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if self.bag_rect().collidepoint(e.pos):
                    self.click_bag(e.pos)
                for i, r in enumerate(self.tab_rects):
                    if r.collidepoint(e.pos):
                        self.tab = i
                        self.snd("click", 0.6)
                for rect, act in self.buttons:
                    if rect.collidepoint(e.pos):
                        c0 = self.S["cash"]
                        self.do(act)
                        if self.S["cash"] < c0 and act not in ("fight", "skills", "menu"):
                            self.snd("coin", 0.8)
                for rect, act in self.act_buttons:
                    if rect.collidepoint(e.pos):
                        {"sleep": lambda: self.toggle("sleep"), "relax": lambda: self.toggle("relax"),
                         "study": lambda: self.toggle("study"), "eat": self.eat, "work": self.work}[act]()
                        self.snd("click", 0.6)
        elif m == "fight":
            if e.type == pygame.KEYDOWN:
                self.fight.key(e.key)
        elif m == "skills":
            if e.type == pygame.KEYDOWN and e.key in (pygame.K_ESCAPE, pygame.K_k):
                self.mode = "train"
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if pygame.Rect(560, 12, 120, 36).collidepoint(e.pos):
                    self.mode = "train"
                for k in SKILLS:
                    if self.sk_rect(k).collidepoint(e.pos):
                        c0 = self.S["cash"]
                        self.do("skill_" + k)
                        if self.S["cash"] < c0:
                            self.snd("coin", 0.8)
        elif m in ("menu", "settings", "tutorial", "welcome"):
            self.ui_event(e)
        elif m == "ending":
            if e.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                self.mode = "train"

    # --- update
    def update(self, dt):
        S = self.S
        self.t += dt
        if self.mode in ("train", "fight", "skills"):
            S["play_s"] += self.real_dt if self.real_dt else dt
        act = self.act
        ghr = 0.0
        if self.mode == "train":
            ghr = dt * SPEEDS[act] if act else dt / HOUR_REAL
        # passive upgrades work off GAME time, so partners, hustles etc. keep earning while you work, study or sleep
        pdt = ghr * HOUR_REAL if self.mode == "train" else (dt if self.mode == "fight" else 0.0)
        if pdt > 0:
            S["sp"] += self.sp_rate() * self.eff() * (0.5 if act == "sleep" else 1.0) * pdt
            S["cash"] += self.cash_ps() * pdt
            auto = 0.4 * self.sk("bag_auto") if act != "sleep" else 0.15 * self.sk("slp_dream")
            if auto:
                S["sp"] += auto * self.click_val() * self.eff() * pdt
                if act != "sleep":
                    self.drain(0.1 * auto * pdt, 0, 0.05 * auto * pdt)
        if act == "study":
            S["kp"] += ghr * self.study_mult()
        elif act == "work":
            j, before = S["job"], self.promo()
            earn = self.wage_hr() * ghr
            S["jobh"][j] += ghr
            if self.promo() > before:
                self.banner = (f"PROMOTED to {JOB_RANKS[self.promo()]} {JOBS[j][0]}! Wage +8%", 4.5)
                self.snd("jingle")
            S["cash"] += earn
            self.shift["cash"] += earn
            self.shift["hours"] += ghr
        scale = 1 + 0.2 * S["loc"]
        notes = 1 - 0.12 * self.sk("stu_notes")
        for k in ("rest", "food", "spirit"):
            tier = S["tier"][k]
            if tier >= 3:
                S[k] = 100.0
                continue
            d = BASE_HR[k] * scale * self.drain_mult(k) * ghr
            if k == "rest" and act == "sleep":
                S[k] += self.sleep_rate() * ghr
            elif k == "spirit" and act == "relax":
                S[k] += self.relax_rate() * ghr
            else:
                m = ACT_DRAIN.get(act, {}).get(k, 1.0)
                if act == "study" and k in ("rest", "spirit"):
                    m *= notes
                S[k] -= d * m
            self.acd[k] = max(0.0, self.acd[k] - dt)
            if tier == 2 and k != "rest" and S[k] < 30 and self.acd[k] <= 0:   # automation assist
                if k == "food":
                    c, n, _ = self.meal()
                    if S["cash"] >= c:
                        S["cash"] -= c
                        S[k] += n
                        self.acd[k] = 5
                    else:
                        self.acd[k] = 3
                else:
                    S[k] += 35
                    self.acd[k] = 8
                    self.pop("auto unwind", 290, 170, (150, 200, 255))
            S[k] = clamp(S[k], 0.0, 100.0)
        if ghr > 0:
            self.tick_buff(ghr)
            self.advance(ghr)
        a = self.act
        if a == "sleep":
            self.sleep_left -= ghr
            if self.sleep_left <= 0 or S["tier"]["rest"] >= 3 or (self.nap and S["rest"] >= 100):
                if not self.nap and self.sleep_left <= 0:
                    S["clock"] = self.wake_hour()          # land exactly on the wake-up hour
                self.wake()
        elif a == "relax" and (S["spirit"] >= 100 or S["tier"]["spirit"] >= 3):
            self.act = None
        elif a == "study" and (S["rest"] < 12 or S["clock"] >= 23.5 or S["clock"] < 6):
            self.act = None
            self.banner = ("You stopped studying - too tired or too late.", 3.5)
        elif a == "work":
            if not self.job_open(S["job"]):
                self.stop_act(" (job closed)")
            elif S["rest"] < 10 or (S["food"] < 5 and S["tier"]["food"] < 3):
                self.stop_act(" (too exhausted)")
        # Sleep Schedule automation: lights out at 11PM
        if (self.mode == "train" and S["tier"]["rest"] == 2 and self.act is None
                and 23 <= S["clock"] < 24 and self.bed_day != S["day"]):
            self.bed_day = S["day"]
            self.act, self.sleep_h = "sleep", 0.0
            self.sleep_left, self.nap = self.sleep_plan()
            self.banner = ("Sleep Schedule: lights out.", 3.0)
        self.banner = (self.banner[0], max(0, self.banner[1] - dt))
        self.bag_v += (-60 * self.bag_ang - 4 * self.bag_v) * dt
        self.bag_ang += self.bag_v * dt
        for p in self.pops:
            p[2] -= 60 * dt
            p[3] -= dt
        self.pops = [p for p in self.pops if p[3] > 0]
        for sp_ in self.sparks:
            sp_[0] += sp_[2] * dt
            sp_[1] += sp_[3] * dt
            sp_[3] += 500 * dt
            sp_[4] -= dt
        self.sparks = [x for x in self.sparks if x[4] > 0]
        if self.mode == "fight":
            held = pygame.key.get_pressed()
            blk = held[pygame.K_DOWN] or held[pygame.K_s]
            fo = self.fight
            if self.hitstop > 0:                                  # a tiny freeze on big hits
                self.hitstop -= dt
                res = None
            else:
                ts = 0.4 if (fo.mode == "end" and fo.result == "win" and fo.t > 2.05) else 1.0    # slow-mo for the first beat of the KO
                res = fo.update(dt * ts, blk)
            for ev in fo.events:
                self.fight_sfx(ev)
            fo.events.clear()
            if res:
                self.end_fight(res)
        self.crowd_e = max(0.0, self.crowd_e - dt * 0.7)
        self.shake_t = max(0.0, self.shake_t - dt)
        for e_ in self.fx:
            e_["age"] += dt
        self.fx = [e_ for e_ in self.fx if e_["age"] < e_["life"]]
        k = min(1.0, dt * 9)                                   # animated numbers, tabs, transitions
        self.disp_sp += (S["sp"] - self.disp_sp) * k
        self.disp_cash += (S["cash"] - self.disp_cash) * k
        if abs(S["sp"] - self.disp_sp) < 0.5:
            self.disp_sp = S["sp"]
        if abs(S["cash"] - self.disp_cash) < 0.5:
            self.disp_cash = S["cash"]
        self.tab_ind += (self.tab_rects[self.tab].x - self.tab_ind) * min(1.0, dt * 14)
        if self.mode != self._last_mode:
            self._last_mode, self.fade = self.mode, 1.0
        self.fade = max(0.0, self.fade - dt * 3.4)
        if self.banner[1] > 0 and self.banner[0] != self._b_text:
            self._b_text, self._b_t0 = self.banner[0], self.t
        for r_ in self.rings:
            r_[2] += dt
        self.rings = [r_ for r_ in self.rings if r_[2] < 0.45]
        for m in self.motes:
            m[0] = (m[0] + m[2] * dt) % 580
            m[1] += m[3] * dt
            if m[1] < 122:
                m[0], m[1] = random.uniform(20, 560), 480
        self.toast = (self.toast[0], max(0, self.toast[1] - dt))
        self.hint_check()
        self.audio_tick(dt)
        if self.t - self.saved_at > 10:
            self.saved_at = self.t
            if self.cfg["autosave"]:
                self.save()

    def end_fight(self, res):
        S = self.S
        won = res == "win"
        S["stats"]["won" if won else "lost"] += 1
        self.drain(25, -20 if won else 20, 20)      # a fight is tiring and hungry work
        if won:
            prize = self.prize(self.fight.idx)
            S["cash"] += prize
            if self.fight.idx == S["wins"]:
                S["wins"] += 1
                self.banner = (f"VICTORY! Prize ${fmt(prize)}.  SP gains now x{self.sp_mult():.2f}", 4.5)
                self.snd("jingle")
                if S["wins"] >= len(OPP):
                    if not S["finish_s"]:
                        S["finish_s"] = S["play_s"]               # the clock stops for the record when you win
                    self.mode = "ending"
                    self.save()
                    return
            else:
                self.banner = (f"Rematch won! Prize ${fmt(prize)}", 3.0)
        else:
            self.banner = ("Knocked out. Rest up, eat, and come back!", 4.0)
        self.mode = "train"
        self.advance(1.0)
        self.save()

    # ----------------------------------------------------------- drawing: train
    # ----------------------------------------------------------- modern drawing helpers
    def card(self, rect, top, bot, radius=10, border=None, shadow=True, hover=False, lift=0):
        s, r = self.screen, pygame.Rect(rect)
        if hover:
            top, bot = mix(top, (255, 255, 255), 0.12), mix(bot, (255, 255, 255), 0.08)
        r.y -= lift
        if shadow:
            s.blit(soft_shadow(r.w, r.h, radius), (r.x - 8, r.y - 8 + 4))
        s.blit(vgrad(r.w, r.h, top, bot, radius), r.topleft)
        pygame.draw.line(s, mix(top, (255, 255, 255), 0.28), (r.x + radius, r.y + 1), (r.right - radius, r.y + 1))
        if border:
            pygame.draw.rect(s, border, r, 1, border_radius=radius)
        return r

    def ftext(self, text, size, color, pos, anchor="center", alpha=255, outline=True):
        """Bold text with a dark outline, optional fade. Used for floating numbers and big callouts."""
        f = self.font(size, True)
        if self.view[2] > 1.02:
            w, h = f.size(text)
            self.tq.append((text, size, color, pos, anchor, True, False, alpha, outline))
            return
        img = f.render(text, True, color)
        if outline:
            dark = f.render(text, True, (10, 12, 22))
            out = pygame.Surface((img.get_width() + 4, img.get_height() + 4), pygame.SRCALPHA)
            for dx, dy in ((0, 2), (4, 2), (2, 0), (2, 4), (0, 0), (4, 4), (0, 4), (4, 0)):
                out.blit(dark, (dx, dy))
            out.blit(img, (2, 2))
            img = out
        if alpha < 255:
            img.set_alpha(alpha)
        r = img.get_rect()
        setattr(r, anchor, pos)
        self.screen.blit(img, r)

    def icon(self, kind, cx, cy, col, cut):
        s = self.screen
        if kind == "sleep":
            aa_circle(s, cx, cy, 9, col)
            aa_circle(s, cx + 5, cy - 4, 8, cut)
        elif kind == "eat":
            aa_circle(s, cx - 4, cy + 2, 7, col)
            aa_circle(s, cx + 4, cy + 2, 7, col)
            pygame.draw.line(s, col, (cx, cy - 4), (cx + 2, cy - 10), 2)
            aa_poly(s, [(cx + 2, cy - 8), (cx + 9, cy - 11), (cx + 6, cy - 5)], col)
        elif kind == "relax":
            aa_circle(s, cx - 4, cy - 3, 6, col)
            aa_circle(s, cx + 4, cy - 3, 6, col)
            aa_poly(s, [(cx - 9, cy - 1), (cx + 9, cy - 1), (cx, cy + 10)], col)
        elif kind == "study":
            aa_poly(s, [(cx - 11, cy - 7), (cx, cy - 4), (cx, cy + 8), (cx - 11, cy + 5)], col)
            aa_poly(s, [(cx + 11, cy - 7), (cx, cy - 4), (cx, cy + 8), (cx + 11, cy + 5)], mix(col, cut, 0.25))
        elif kind == "work":
            pygame.draw.rect(s, col, (cx - 11, cy - 4, 22, 14), border_radius=3)
            pygame.draw.rect(s, col, (cx - 5, cy - 10, 10, 8), 2, border_radius=2)
            pygame.draw.line(s, cut, (cx - 11, cy + 2), (cx + 11, cy + 2), 1)

    def draw_clock_icon(self, x, y, h):
        s = self.screen
        if 6 <= h < 18:                                   # sun
            aa_circle(s, x, y, 7, (255, 206, 84))
            for k in range(8):
                a = k * math.pi / 4 + self.t * 0.4
                pygame.draw.line(s, (255, 206, 84), (x + math.cos(a) * 10, y + math.sin(a) * 10), (x + math.cos(a) * 13, y + math.sin(a) * 13), 2)
        else:                                             # moon
            aa_circle(s, x, y, 8, (214, 224, 255))
            aa_circle(s, x + 4, y - 3, 7, (14, 18, 36))

    def bag_rect(self):
        return pygame.Rect(205, 150, 150, 280)

    def draw_bag(self):
        s, S = self.screen, self.S
        tier = S["bag"]
        if tier == 6:
            surf = bag_surface(6, self.t)
        else:
            if tier not in self.bag_cache:
                self.bag_cache[tier] = bag_surface(tier)
            surf = self.bag_cache[tier]
        sq = clamp(abs(self.bag_v) / 2600.0, 0.0, 0.09)               # squash & stretch when you hit it
        h = int(300 * (1 - sq * 0.6))
        if sq > 0.004:
            surf = pygame.transform.smoothscale(surf, (int(140 * (1 + sq)), h))
        cx = 280 + int(self.bag_ang * 1.4)
        s.blit(soft_shadow(120, 12, 8, 12, 130), (cx - 72, 446))      # ground shadow follows the swing
        if self.combo >= 8 and self.t - self.last_click < 1.2:
            s.blit(glow_dot(130, (255, 140, 60), 0.55 * min(1.0, (self.combo - 8) / 16)), (cx - 130, 330 - 130))
        pivot = pygame.math.Vector2(280, 125)
        rot = pygame.transform.rotate(surf, self.bag_ang)
        off = pygame.math.Vector2(0, h / 2).rotate(-self.bag_ang)
        s.blit(rot, rot.get_rect(center=pivot + off))

    def scene(self, loc):
        s, t, S = self.screen, self.t, self.S
        rnd = random.Random(loc * 31 + 7)

        def glow(x, y, r, col, a):
            g = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            for k in range(4):
                pygame.draw.circle(g, (col[0], col[1], col[2], max(6, a // (k + 2))), (r, r), r - k * r // 4)
            s.blit(g, (x - r, y - r))

        def ring_ropes(x0, x1, ytop, col):
            for i in range(3):
                pygame.draw.line(s, col, (x0, ytop + i * 24), (x1, ytop + i * 24), 4)
            for x in (x0, x1):
                pygame.draw.rect(s, (70, 70, 92), (x - 5, ytop - 14, 10, 96))

        if loc == 0:        # dusty basement
            s.fill((44, 42, 48))
            for x in range(0, 580, 96):
                pygame.draw.line(s, (36, 34, 40), (x, 112), (x, 480), 3)
            for _ in range(7):
                pygame.draw.ellipse(s, (38, 36, 42), (rnd.randint(0, 520), rnd.randint(130, 360), rnd.randint(40, 90), rnd.randint(30, 70)))
            pygame.draw.rect(s, (62, 58, 56), (0, 480, 580, 120))
            for x in range(0, 580, 70):
                pygame.draw.line(s, (50, 46, 44), (x, 480), (x - 20 + rnd.randint(0, 20), 600), 2)
            pygame.draw.rect(s, (92, 92, 98), (0, 40, 580, 18))
            for x in (40, 200, 360, 520):
                pygame.draw.rect(s, (70, 70, 76), (x, 36, 8, 26))
            pygame.draw.rect(s, (92, 92, 98), (60, 40, 16, 240))
            pygame.draw.circle(s, (200, 60, 50), (68, 270), 14, 4)
            pygame.draw.line(s, (200, 60, 50), (54, 270), (82, 270), 3)
            pygame.draw.circle(s, (120, 170, 230), (68, 292 + int((t * 70) % 150)), 3)        # drip
            pygame.draw.rect(s, (20, 26, 44), (400, 150, 120, 56))                              # window
            pygame.draw.rect(s, (90, 70, 50), (400, 150, 120, 56), 4)
            pygame.draw.polygon(s, (70, 76, 60), [(400, 206), (520, 206), (545, 480), (375, 480)])
            for k, (bx, by, bw, bh) in enumerate(((30, 400, 96, 80), (40, 336, 74, 64), (440, 392, 96, 88))):
                pygame.draw.rect(s, (150, 112, 70) if k < 2 else (190, 190, 196), (bx, by, bw, bh))
                pygame.draw.rect(s, (96, 70, 40) if k < 2 else (120, 120, 130), (bx, by, bw, bh), 3)
            pygame.draw.circle(s, (80, 90, 110), (488, 440), 30)                                # washer door
            pygame.draw.circle(s, (130, 150, 180), (488, 440), 22, 3)
            pygame.draw.rect(s, (230, 220, 190), (120, 168, 70, 100))                           # poster
            pygame.draw.rect(s, (60, 50, 40), (120, 168, 70, 100), 3)
            self.txt("CHAMP", 22, (180, 40, 40), (155, 190), "center", True)
            pygame.draw.circle(s, (60, 60, 60), (155, 230), 14)
            fl = 150 + int(30 * math.sin(t * 17) * (1 if int(t * 3) % 5 == 0 else 0.1))
            pygame.draw.line(s, (80, 80, 80), (250, 112), (250, 150), 2)
            glow(250, 160, 70, (255, 230, 150), fl // 2)
            pygame.draw.circle(s, (255, 240, 180), (250, 160), 9)
            pygame.draw.ellipse(s, (90, 36, 36), (180, 462, 200, 26))                           # rug
        elif loc == 1:      # cheapskate gym
            s.fill((62, 82, 68))
            pygame.draw.rect(s, (48, 64, 54), (0, 360, 580, 120))
            for _ in range(9):
                pygame.draw.rect(s, (84, 106, 90), (rnd.randint(0, 540), rnd.randint(120, 340), rnd.randint(14, 40), rnd.randint(8, 24)))
            for x in range(0, 580, 40):
                for y in range(480, 600, 40):
                    pygame.draw.rect(s, (84, 72, 62) if (x // 40 + y // 40) % 2 else (72, 62, 54), (x, y, 40, 40))
            pygame.draw.rect(s, (110, 90, 60), (402, 124, 140, 216), 5)                         # cracked mirror
            pygame.draw.rect(s, (140, 170, 182), (407, 129, 130, 206))
            pygame.draw.lines(s, (80, 100, 110), False, [(440, 129), (462, 200), (432, 262), (478, 335)], 3)
            pygame.draw.lines(s, (80, 100, 110), False, [(462, 200), (520, 230)], 2)
            pygame.draw.rect(s, (110, 70, 40), (20, 392, 160, 10))                              # dumbbell rack
            for x in (30, 170):
                pygame.draw.rect(s, (80, 50, 30), (x, 400, 8, 80))
            for i in range(5):
                x = 36 + i * 28
                pygame.draw.rect(s, (50, 50, 54), (x + 4, 380, 6, 12))
                pygame.draw.circle(s, (40, 40, 44), (x, 386), 9)
                pygame.draw.circle(s, (40, 40, 44), (x + 14, 386), 9)
            pygame.draw.rect(s, (70, 40, 30), (430, 430, 110, 16))                              # bench + bar
            pygame.draw.rect(s, (60, 60, 64), (440, 446, 8, 34))
            pygame.draw.rect(s, (60, 60, 64), (524, 446, 8, 34))
            pygame.draw.line(s, (170, 170, 176), (410, 396), (560, 396), 5)
            for x in (418, 552):
                pygame.draw.circle(s, (30, 30, 34), (x, 396), 20)
            on = int(t * 9) % 13 != 0                                                           # flickering tube
            pygame.draw.rect(s, (230, 240, 220) if on else (110, 116, 108), (60, 126, 150, 8))
            if on:
                glow(135, 140, 80, (220, 235, 210), 60)
            pygame.draw.rect(s, (200, 180, 60), (40, 180, 110, 34), border_radius=4)
            self.txt("NO REFUNDS", 18, (60, 50, 20), (95, 197), "center", True)
            pygame.draw.circle(s, (230, 230, 230), (330, 160), 18)
            pygame.draw.circle(s, (60, 60, 60), (330, 160), 18, 3)
            pygame.draw.line(s, (60, 60, 60), (330, 160), (330, 148), 2)
            pygame.draw.line(s, (60, 60, 60), (330, 160), (340, 164), 2)
        elif loc == 2:      # neighbourhood boxing club
            s.fill((112, 52, 44))
            for y in range(112, 400, 24):
                pygame.draw.line(s, (80, 36, 30), (0, y), (580, y), 2)
                for x in range((y // 24 % 2) * 30, 580, 60):
                    pygame.draw.line(s, (80, 36, 30), (x, y), (x, y + 24), 2)
            pygame.draw.rect(s, (74, 48, 34), (0, 400, 580, 80))
            for x in range(0, 580, 48):
                pygame.draw.line(s, (56, 36, 26), (x, 400), (x, 480), 2)
            pygame.draw.rect(s, (120, 86, 56), (0, 480, 580, 120))
            for y in range(480, 600, 22):
                pygame.draw.line(s, (96, 68, 44), (0, y), (580, y), 2)
            ring_ropes(360, 568, 330, (230, 230, 230))
            pygame.draw.polygon(s, (60, 80, 130), [(350, 440), (580, 440), (590, 480), (340, 480)])
            for i in range(11):                                                                  # pennants
                x = i * 56
                pygame.draw.polygon(s, [(230, 190, 60), (60, 140, 90), (200, 60, 60)][i % 3], [(x, 124), (x + 40, 124), (x + 20, 150)])
            pygame.draw.line(s, (200, 200, 200), (0, 124), (580, 124), 2)
            self.txt("BOXING CLUB", 40, (240, 210, 120), (100, 172), "midleft", True)
            for x in (30, 92):                                                                   # hanging bags
                pygame.draw.line(s, (60, 60, 60), (x + 20, 200), (x + 20, 230), 3)
                pygame.draw.rect(s, (46, 30, 28), (x, 230, 40, 120), border_radius=14)
            pygame.draw.rect(s, (70, 50, 40), (20, 380, 150, 12))                                # speed bag platform
            for x in (60, 120):
                pygame.draw.ellipse(s, (170, 50, 40), (x - 12, 392, 24, 32))
        elif loc == 3:      # rooftop ring
            s.fill((14, 16, 40))
            pygame.draw.rect(s, (22, 26, 62), (0, 112, 580, 140))
            for x, y, r in self.stars:
                if y > 100:
                    c = 150 + int(80 * math.sin(t * 2 + x))
                    pygame.draw.circle(s, (c, c, 255), (x, y), r)
            pygame.draw.circle(s, (240, 240, 210), (500, 190), 26)
            pygame.draw.circle(s, (14, 16, 40), (510, 184), 22)
            for i in range(9):
                h = 110 + (i * 53) % 150
                pygame.draw.rect(s, (24, 24, 52), (i * 66, 440 - h, 60, h))
                for wy in range(440 - h + 10, 430, 22):
                    for wx in range(i * 66 + 8, i * 66 + 52, 16):
                        if rnd.random() < 0.45:
                            pygame.draw.rect(s, (240, 210, 110), (wx, wy, 8, 10))
            pygame.draw.rect(s, (20, 20, 44), (30, 250, 50, 40))                                 # water tower
            for x in (36, 70):
                pygame.draw.line(s, (20, 20, 44), (x, 290), (x - 6, 330), 4)
            pygame.draw.line(s, (60, 60, 80), (540, 200), (540, 130), 3)
            if int(t * 1.5) % 2:
                glow(540, 128, 16, (255, 60, 60), 160)
            pygame.draw.rect(s, (92, 66, 56), (0, 440, 580, 40))                                 # parapet
            pygame.draw.rect(s, (110, 80, 66), (0, 436, 580, 8))
            pygame.draw.rect(s, (52, 52, 60), (0, 480, 580, 120))
            for x in range(0, 580, 120):
                pygame.draw.line(s, (200, 200, 210), (x, 560), (x + 60, 560), 4)
            for i in range(13):                                                                  # string lights
                x = i * 48
                y = 130 + int(14 * math.sin(i * 0.9))
                pygame.draw.circle(s, [(255, 200, 80), (255, 110, 110), (120, 220, 255)][i % 3], (x, y), 5)
                glow(x, y, 14, (255, 220, 120), 50)
            ring_ropes(20, 160, 330, (220, 60, 60))
            pygame.draw.rect(s, (70, 78, 90), (400, 370, 120, 80))                               # AC unit
            pygame.draw.circle(s, (40, 44, 52), (440, 410), 22)
        elif loc == 4:      # pro arena
            s.fill((18, 14, 26))
            for i, (x, y, b) in enumerate(self.crowd):
                if x < 580:
                    pygame.draw.circle(s, (b, b // 2, b // 2 + 20), (x, y - 100), 10)
                    if (t * 4 + i * 1.7) % 9 < 0.12:
                        pygame.draw.circle(s, (255, 255, 255), (x, y - 106), 4)
            pygame.draw.rect(s, (40, 30, 50), (0, 480, 580, 120))
            pygame.draw.ellipse(s, (60, 46, 76), (90, 500, 400, 80), 3)
            beam = pygame.Surface((580, 512), pygame.SRCALPHA)
            for k, x in enumerate((110, 290, 470)):
                a = 40 + int(18 * math.sin(t * 1.4 + k))
                pygame.draw.polygon(beam, (255, 255, 210, a), [(x - 6, 112), (x + 6, 112), (x + 100, 480), (x - 100, 480)])
            s.blit(beam, (0, 0))
            pygame.draw.rect(s, (10, 10, 14), (180, 118, 220, 78), border_radius=6)
            pygame.draw.rect(s, (60, 60, 70), (180, 118, 220, 78), 3, border_radius=6)
            self.txt("FIGHT NIGHT", 34, (255, 80, 60) if int(t * 2) % 2 else (255, 190, 80), (290, 144), "center", True)
            self.txt("PEON  vs  ???", 22, (230, 230, 240), (290, 176), "center")
            ring_ropes(400, 570, 340, (200, 60, 60))
            for x in (30, 70):
                pygame.draw.rect(s, (120, 40, 60), (x, 124, 26, 120))
        else:               # dojo
            s.fill((228, 208, 166))
            for x in range(0, 580, 96):
                pygame.draw.rect(s, (110, 76, 48), (x, 112, 6, 368))
                for y in range(112, 480, 46):
                    pygame.draw.line(s, (196, 176, 138), (x + 6, y), (x + 96, y), 1)
            for y in (150, 262, 374):
                pygame.draw.line(s, (110, 76, 48), (0, y), (580, y), 4)
            pygame.draw.rect(s, (90, 62, 40), (0, 440, 580, 40))
            pygame.draw.rect(s, (170, 150, 96), (0, 480, 580, 120))                              # tatami
            for x in range(0, 580, 116):
                pygame.draw.line(s, (120, 104, 64), (x, 480), (x, 600), 3)
            for y in (520, 560):
                pygame.draw.line(s, (120, 104, 64), (0, y), (580, y), 2)
            pygame.draw.rect(s, (240, 232, 214), (40, 160, 64, 180))                             # scroll
            pygame.draw.rect(s, (60, 40, 30), (40, 160, 64, 180), 3)
            self.txt("D", 40, (150, 30, 30), (72, 200), "center", True)
            self.txt("O", 40, (150, 30, 30), (72, 240), "center", True)
            self.txt("J", 40, (150, 30, 30), (72, 280), "center", True)
            self.txt("O", 40, (150, 30, 30), (72, 320), "center", True)
            for x in (180, 420):                                                                  # lanterns
                pygame.draw.line(s, (60, 40, 30), (x, 112), (x, 140), 2)
                glow(x, 165, 46, (255, 170, 80), 90 + int(20 * math.sin(t * 3 + x)))
                pygame.draw.ellipse(s, (200, 50, 40), (x - 18, 140, 36, 50))
            for i in range(3):                                                                    # bokken rack
                pygame.draw.line(s, (120, 80, 50), (470 + i * 14, 470), (500 + i * 14, 340), 5)
            pygame.draw.rect(s, (90, 62, 40), (462, 440, 80, 10))
            pygame.draw.line(s, (110, 76, 48), (440, 118), (570, 150), 5)                        # blossom branch
            for k in range(9):
                pygame.draw.circle(s, (250, 190, 205), (450 + k * 14, 124 + k * 3 + (k % 2) * 8), 7)
            for k in range(6):
                px = (480 + k * 17 + 14 * math.sin(t + k)) % 580
                pygame.draw.circle(s, (250, 190, 205), (int(px), int(150 + (t * 26 + k * 70) % 320)), 3)
            self.txt("DOJO", 48, (150, 40, 40), (290, 116), "midtop", True)
            for i in range(min(S["stu"], 14)):
                x = 40 + (i % 7) * 78 + (i // 7) * 30
                y = 530 + (i // 7) * 40 - 20
                ph = math.sin(t * 6 + i)
                pygame.draw.circle(s, (240, 220, 190), (x, y - 34), 9)
                pygame.draw.line(s, (250, 250, 250), (x, y - 25), (x, y), 6)
                pygame.draw.line(s, (250, 250, 250), (x, y - 20), (x + 14 + ph * 10, y - 22), 4)
        # ---- progress you can SEE: trophies (wins), hanging gloves (glove level), sparring partners (reg)
        for i in range(S["wins"]):
            x = 26 + i * 30
            pygame.draw.rect(s, (230, 190, 60), (x, 504, 14, 7))
            pygame.draw.rect(s, (230, 190, 60), (x + 5, 497, 4, 8))
            pygame.draw.polygon(s, (250, 215, 90), [(x - 3, 480), (x + 17, 480), (x + 13, 497), (x + 1, 497)])
        for i in range(min(S["lvl"] // 2, 6)):
            x = 20 + i * 26
            pygame.draw.line(s, (180, 180, 180), (x, 112), (x, 124), 1)
            pygame.draw.circle(s, (200, 50, 50), (x, 132), 8)
            pygame.draw.circle(s, (200, 50, 50), (x + 10, 134), 8)
        for i in range(min(S["reg"], 5)):
            x, ph = 410 + i * 34, math.sin(t * 7 + i * 2)
            col = (70 + i * 25, 90, 140)
            pygame.draw.circle(s, (230, 200, 170), (x, 482), 8)
            pygame.draw.line(s, col, (x, 490), (x, 512), 6)
            pygame.draw.line(s, col, (x, 496), (x + 12 + ph * 8, 494), 4)

    def draw_meter(self, x, y, k):
        S, s = self.S, self.screen
        v, t = S[k], S["tier"][k]
        tag = "  AUTO" if t >= 3 else "  assist" if t == 2 else ""
        self.txt(NAMES[k].upper() + tag, 18, (200, 210, 232), (x, y), sh=True)
        bar = pygame.Rect(x, y + 17, 170, 18)
        s.blit(vgrad(170, 18, (190, 48, 56), (128, 28, 40), 8), bar.topleft)           # red = used up
        fw = int(166 * v / 100)
        if fw > 2:
            s.blit(vgrad(fw + 4, 18, (110, 232, 150), (42, 168, 92), 8), bar.topleft)  # green = what's left
            gl = pygame.Surface((max(2, fw - 4), 6), pygame.SRCALPHA)
            pygame.draw.rect(gl, (255, 255, 255, 70), (0, 0, gl.get_width(), 6), border_radius=3)
            s.blit(gl, (x + 4, y + 20))
        edge = (255, 120, 120) if (v < 25 and int(self.t * 4) % 2 == 0) else (214, 224, 244)
        pygame.draw.rect(s, edge, bar, 2, border_radius=8)
        self.txt(f"{int(v)}", 16, (255, 255, 255), bar.center, "center", True, sh=True)

    def items(self):
        S, out = self.S, []
        K = self.kn_level()
        if self.tab == 0:
            n = S["loc"] + 1
            if n < len(LOC):
                lock = None if S["sp"] >= LOC_SP[n] else f"Needs {fmt(LOC_SP[n])} SP"
                out.append(("Move to: " + LOC[n][0], f"Punches x{LOC[n][1]} (now x{LOC[S['loc']][1]}), bigger gym", "loc", lock))
            else:
                out.append(("Best training ground", "You own the Dojo", "none", "MAX"))
            b = S["bag"] + 1
            if b < len(BAGS):
                out.append((BAGS[b][0], f"Punches x{BAGS[b][2]} (now x{BAGS[S['bag']][2]}), +{b * 6}% fight dmg", "bag", None))
            else:
                out.append(("Best bag: " + BAGS[S["bag"]][0], "Nothing left to hit", "none", "MAX"))
            cv, lv = self.click_val(), S["lvl"]
            out.append(("Hand Wraps & Gloves", f"Lv {lv}: {fmt(cv)} -> {fmt(cv * ((2 + lv) * 1.1 / (1 + lv)))} per punch", "lvl", None))
            unit = PARTNER_PS[S["loc"]] * HOME[S["home"]][5] * self.sp_mult()
            out.append(("Sparring Partner", f"Lv {S['reg']}  +{fmt(unit)} SP/s each (passive)", "reg", None))
            if S["loc"] >= 5:
                out.append(("Recruit Student", f"{S['stu']} students  +{fmt(unit * STUDENT_MULT)} SP/s, +$0.5/s each", "stu", None))
            else:
                out.append(("Recruit Student", "Unlocks in The Dojo", "stu", "Own Dojo"))
        elif self.tab == 1:
            for k in ("rest", "food", "spirit"):
                t = S["tier"][k]
                if t >= 3:
                    out.append((f"{NAMES[k]}: AUTOMATED", "No longer a concern", "none", "DONE"))
                else:
                    c, nm, d = UP[k][t]
                    out.append((f"[{NAMES[k]}] {nm}", d, "up_" + k, None))
            nxt = f"next {KT[K + 1]}" if K + 1 < len(KT) else "MAX"
            out.append((f"Knowledge Lv {K}", f"{S['kp']:.0f} study hrs  |  +{8 * K + 12 * S['deg']}% SP from study", "none", "STUDY"))
        elif self.tab == 2:
            h = HOME[S["home"]]
            out.append((f"Home: {h[0]}", f"Rent ${fmt(h[2])}/day  sleep x{h[3]}  train x{h[5]}", "none", "CURRENT"))
            n = S["home"] + 1
            if n < len(HOME):
                x = HOME[n]
                out.append((f"Move to: {x[0]}", f"Rent ${fmt(x[2])}/day  sleep x{x[3]}  train x{x[5]}", "home", None))
            else:
                out.append(("Best home: Mansion", "You made it", "none", "MAX"))
            if S["home"] > 0:
                out.append((f"Downsize: {HOME[S['home'] - 1][0]}", f"Rent falls to ${fmt(HOME[S['home'] - 1][2])}/day", "home_down", "FREE"))
            for key, nm, c, d, req in TOOLS:
                if self.has(key):
                    out.append((nm, d, "none", "OWNED"))
                else:
                    out.append((nm, d, "tool_" + key, None if S["home"] >= req else f"Home Lv {req}"))
        elif self.tab == 3:
            for i, (nm, pay, c, dg, o, cl) in enumerate(JOBS):
                sub = f"${fmt(self.wage_hr(i))}/hr  {hour_short(o)}-{hour_short(cl)}"
                if S["jobs"][i]:
                    sub += f"  {JOB_RANKS[self.promo(i)]}"
                if S["jobs"][i]:
                    out.append((nm, sub, "none" if S["job"] == i else f"jobs_{i}", "ACTIVE" if S["job"] == i else "SELECT"))
                else:
                    out.append((nm, sub, f"jobu_{i}", None if S["deg"] >= dg else f"Needs {DEG[dg - 1]}"))
            base = self.gig_base()
            for i, (nm, hrs, ch, mu, fe) in enumerate(GIGS):
                lock = None if self.has("laptop") else "Needs Laptop"
                out.append((f"Freelance: {nm}", f"{int(self.gig_chance(i) * 100)}% win -> ${fmt(base * mu)}  ({hrs}h)", f"gig_{i}", lock))
            inc = S["hus"] * 0.03 * 1.1 ** S["hus"] * (1 + 0.15 * self.sk("biz_side"))
            out.append(("Side Hustle", f"Lv {S['hus']}  earning ${inc:.2f}/s (starts tiny!)", "hus", None))
            sp_inc = 0.001 * sum(PRIZE[:S["wins"]])
            out.append(("Sponsors & Dues", f"+${fmt(sp_inc)}/s sponsors, +${fmt(S['stu'] * 0.5)}/s dues", "none", "INFO"))
        elif self.tab == 4:
            for i, it in enumerate(SHOP):
                out.append((it[0], it[8], f"buy_{i}", None if self.shop_open() else "Closed"))
        else:
            for i, (nm, fee, hrs) in enumerate(EXAMS):
                nm = f"{DEG_SHORT[i]}  +12% SP"
                if S["deg"] > i:
                    out.append((nm, "Passed!  +25% wages, better jobs", "none", "PASSED"))
                elif S["deg"] < i:
                    out.append((nm, f"{hrs}h of study required", "none", "Pass " + EXAMS[i - 1][0].split()[0]))
                else:
                    req = self.exam_req(i)
                    ratio = S["kp"] / req
                    sub = f"{S['kp']:.0f}/{req:.0f}h studied  -  {int(min(1, ratio) ** 2 * 100)}% to pass"
                    if ratio < 0.5:
                        out.append((nm, sub, f"exam_{i}", f"Need {math.ceil(req * 0.5 - S['kp'])}h more"))
                    elif S["fail_day"] == S["day"]:
                        out.append((nm, sub, f"exam_{i}", "Retake tomorrow"))
                    elif not self.exam_open():
                        out.append((nm, sub, f"exam_{i}", "Opens 9AM"))
                    else:
                        out.append((nm, sub, f"exam_{i}", None))
        return out

    def draw_train(self):
        s, S = self.screen, self.S
        mpos = self.mouse()
        self.scene(S["loc"])
        h = S["clock"]
        a = 110 if (h >= 21 or h < 5) else int((h - 19) / 2 * 110) if h >= 19 else int((7 - h) / 2 * 110) if h < 7 else 0
        if a > 0 and self.cfg["night"]:
            ov = pygame.Surface((580, 512), pygame.SRCALPHA)
            ov.fill((8, 8, 50, a))
            s.blit(ov, (0, 0))
        if self.cfg["floaters"]:                                   # drifting dust motes
            for m in self.motes:
                gfxdraw.filled_circle(s, int(m[0]), int(m[1]), int(m[4]), (255, 255, 255, 34 + int(24 * math.sin(self.t + m[5]))))
        glass = vgrad(580, 112, (6, 8, 20), (14, 18, 34))
        glass.set_alpha(205)
        s.blit(glass, (0, 0))
        pygame.draw.line(s, (60, 72, 106), (0, 112), (580, 112))
        self.draw_bag()
        for r_ in self.rings:                                      # impact rings
            k = r_[2] / 0.45
            gfxdraw.aacircle(s, int(r_[0]), int(r_[1]), int(10 + 70 * ease_out(k)), (255, 236, 170, int(200 * (1 - k))))
            gfxdraw.aacircle(s, int(r_[0]), int(r_[1]), int(8 + 70 * ease_out(k)), (255, 190, 90, int(150 * (1 - k))))
        if self.cfg["floaters"]:
            for q in self.sparks:
                s.blit(glow_dot(9, (255, 210, 90), 0.95), (int(q[0]) - 9, int(q[1]) - 9))
        pulse = max(0.0, 1 - (self.t - self.last_click) / 0.14)
        if self.combo >= 3 and self.t - self.last_click < 0.9:
            fade = int(255 * min(1.0, (0.9 - (self.t - self.last_click)) / 0.3))
            self.ftext(f"COMBO x{self.combo}", int(min(46, 24 + self.combo) * (1 + 0.18 * pulse)), (255, 170, 70), (566, 168), "midright", fade)
            self.ftext(f"+{int(min(self.combo, 30) * 3)}% power", 20, (255, 228, 180), (566, 196), "midright", fade, False)
        # fighters ladder
        pygame.draw.line(s, (70, 82, 118), (24, 18), (24 + 7 * 28, 18), 2)
        for i in range(len(OPP)):
            x = 24 + i * 28
            if i < S["wins"]:
                aa_circle(s, x, 18, 9, (72, 208, 124))
                pygame.draw.lines(s, (10, 40, 24), False, [(x - 4, 18), (x - 1, 21), (x + 4, 14)], 2)
            elif i == S["wins"]:
                aa_circle(s, x, 18, 10 + int(1.5 * math.sin(self.t * 5)), (255, 198, 70))
                aa_circle(s, x, 18, 5, (14, 18, 34))
            else:
                aa_circle(s, x, 18, 8, (40, 48, 74))
        deg = DEG[S["deg"] - 1] if S["deg"] else "no degree"
        self.txt(f"{RANKS[min(S['wins'], len(RANKS) - 1)]}  |  Knowledge Lv {self.kn_level()}  |  {deg}", 20,
                 (236, 241, 252), (20, 33), bold=True, sh=True)
        if S["buff"][1] > 0:
            self.txt(f"{S['bname']}: x{S['buff'][0]} for {S['buff'][1]:.1f}h", 17, (130, 230, 255), (20, 49), sh=True)
        tt = f"Day {S['day']}   {hour_str(h)}"
        self.txt(tt, 28, (255, 255, 255), (566, 8), "topright", True, sh=True)
        self.draw_clock_icon(566 - self.font(28, True).size(tt)[0] - 18, 21, h)
        if self.act == "sleep":
            st, sc = "Sleeping...", (170, 190, 255)
        elif self.act == "study":
            st, sc = f"Studying ({S['kp']:.0f}h logged)", (130, 210, 255)
        elif self.act == "work":
            st, sc = f"{JOB_RANKS[self.promo()]}: ${fmt(self.wage_hr())}/hr", (255, 210, 120)
        elif S["fatigue"]:
            st, sc = "FATIGUED", (255, 150, 60)
        elif S["tier"]["rest"] < 3 and (0 <= h < 2):
            st, sc = "Pass-out at 2:00 AM!", (255, 96, 76)
        elif S["tier"]["rest"] < 3 and h >= 22:
            st, sc = "Getting late - bedtime", (255, 214, 96)
        else:
            j = S["job"]
            st = f"{JOBS[j][0]}: {'OPEN' if self.job_open(j) else 'closed'}"
            sc = (130, 226, 160) if self.job_open(j) else (150, 160, 184)
        self.txt(st, 21, sc, (566, 38), "topright", True, sh=True)
        for i, k in enumerate(("rest", "food", "spirit")):
            self.draw_meter(20 + i * 185, 60, k)
        # 24h timeline: 6AM -> 6AM, red tick = 2AM pass-out, green tick = wake-up hour
        for i in range(24):
            hh = (6 + i) % 24
            col = (255, 204, 110) if 8 <= hh < 17 else (246, 150, 96) if (6 <= hh < 8 or 17 <= hh < 20) else (52, 62, 130)
            pygame.draw.rect(s, col, (20 + i * 22.5, 103, 23, 4))
        pygame.draw.line(s, (255, 90, 90), (20 + ((2 - 6) % 24) / 24 * 540, 100), (20 + ((2 - 6) % 24) / 24 * 540, 109), 2)
        pygame.draw.line(s, (90, 255, 150), (20 + ((self.wake_hour() - 6) % 24) / 24 * 540, 100), (20 + ((self.wake_hour() - 6) % 24) / 24 * 540, 109), 2)
        aa_circle(s, 20 + ((h - 6) % 24) / 24 * 540, 105, 5, (255, 255, 255))
        if self.cfg["floaters"]:
            for p in self.pops:
                age = 0.9 - p[3]
                self.ftext(p[0], int(30 * (1 + 0.5 * max(0.0, 1 - age / 0.12))), p[4], (int(p[1]), int(p[2])), "center",
                           int(255 * min(1.0, p[3] / 0.3)))
        e = self.eff()
        hp = pygame.Surface((330, 46), pygame.SRCALPHA)
        pygame.draw.rect(hp, (6, 8, 20, 150), (0, 0, 330, 46), border_radius=12)
        s.blit(hp, (115, 436))
        if not self.act:
            self.txt(f"Hit the {BAGS[S['bag']][0]} (SPACE)  +{fmt(self.click_val() * e)}", 23, (255, 255, 255), (280, 440), "midtop", sh=True)
            self.txt(f"Training efficiency {int(e * 100)}%", 21, (255, 255, 255) if e > 0.7 else (255, 128, 98), (280, 462), "midtop", True, sh=True)
        if self.banner[1] > 0:
            age = self.t - self._b_t0
            al = min(1.0, age / 0.15) * min(1.0, self.banner[1] / 0.35)
            lines = self.wrap(self.banner[0], 22, 540, True)[:2]
            bh = 18 + 22 * len(lines)
            yy = 478 + int(26 * (1 - ease_out(age / 0.28)))
            bp = pygame.Surface((560, bh), pygame.SRCALPHA)
            pygame.draw.rect(bp, (8, 10, 24, int(215 * al)), (0, 0, 560, bh), border_radius=12)
            pygame.draw.rect(bp, (255, 198, 70, int(160 * al)), (0, 0, 560, bh), 1, border_radius=12)
            s.blit(bp, (10, yy))
            for li, line in enumerate(lines):
                self.txt(line, 22, (255, 224, 120), (290, yy + 19 + li * 22), "center", True, alpha=int(255 * al))
        if self.act:
            ov = pygame.Surface((580, 400), pygame.SRCALPHA)
            ov.fill((8, 12, 44, 165) if self.act == "sleep" else (8, 40, 56, 150))
            s.blit(ov, (0, 112))
            title = {"sleep": "Sleeping", "relax": "Relaxing", "study": "Studying", "work": "Working"}[self.act]
            if self.act == "sleep":
                for k in range(3):                                    # drifting Z's
                    ph = (self.t * 0.6 + k / 3) % 1.0
                    self.ftext("Z", int(26 + 22 * ph), (190, 205, 255), (360 + k * 34 + 20 * ph, 300 - 90 * ph), "center", int(255 * (1 - ph)))
            elif self.act == "relax":
                rr = 34 + 14 * math.sin(self.t * 1.6)
                gfxdraw.aacircle(s, 290, 232, int(rr), (170, 230, 255, 200))
                gfxdraw.aacircle(s, 290, 232, int(rr * 1.6), (170, 230, 255, 90))
            elif self.act == "work":
                frac = clamp(self.shift["hours"] / 8.0, 0, 1)
                pygame.draw.rect(s, (30, 44, 74), (160, 388, 260, 12), border_radius=6)
                pygame.draw.rect(s, (255, 190, 80), (160, 388, max(6, int(260 * frac)), 12), border_radius=6)
                self.txt("8-hour shift", 17, (190, 200, 224), (290, 408), "midtop")
            self.ftext(title, 64, (214, 226, 255), (290, 292), "center")
            self.txt(f"Earned ${fmt(self.shift['cash'])} in {self.shift['hours']:.1f}h" if self.act == "work" else "(click the bag or the button to stop)",
                     26 if self.act == "work" else 22, (200, 220, 255), (290, 344), "center", sh=True)
            if self.act == "work":
                j = S["job"]
                nxt_p = "top rank" if self.promo() >= 5 else f"promotion in {PROMO_H - S['jobh'][j] % PROMO_H:.1f}h"
                self.txt(f"{JOB_RANKS[self.promo()]} {JOBS[j][0]}  -  {nxt_p}", 20, (255, 224, 160), (290, 374), "center", sh=True)
        # bottom action buttons
        c, n, _ = self.meal()
        jo = self.job_open(S["job"])
        plan = self.sleep_plan()
        defs = [
            ("sleep", "WAKE UP" if self.act == "sleep" else "SLEEP",
             "AUTO" if S["tier"]["rest"] >= 3 else ("3h nap" if plan[1] else f"until {hour_short(self.wake_hour())}"),
             S["tier"]["rest"] < 3, (72, 110, 235)),
            ("eat", "EAT", "AUTO" if S["tier"]["food"] >= 3 else f"${c}  +{n} food",
             S["tier"]["food"] < 3 and S["cash"] >= c and S["food"] < 97, (46, 170, 110)),
            ("relax", "STOP" if self.act == "relax" else "RELAX", "AUTO" if S["tier"]["spirit"] >= 3 else "restore spirit",
             S["tier"]["spirit"] < 3, (150, 96, 225)),
            ("study", "STOP" if self.act == "study" else "STUDY", f"x{self.study_mult():.1f} credit", True, (36, 150, 200)),
            ("work", "CLOCK OUT" if self.act == "work" else "WORK",
             f"${fmt(self.wage_hr())}/hr" if jo else f"opens {hour_short(JOBS[S['job']][4])}", jo or self.act == "work", (226, 150, 40)),
        ]
        self.act_buttons = []
        for i, (act, label, sub, ok, col) in enumerate(defs):
            r = pygame.Rect(10 + i * 114, 520, 108, 66)
            hov = ok and r.collidepoint(mpos)
            top, bot = (shade(col, 1.18), shade(col, 0.78)) if ok else ((44, 52, 78), (30, 36, 58))
            self.card(r, top, bot, 12, mix(top, (255, 255, 255), 0.3) if ok else (58, 68, 98), hover=hov, lift=2 if hov else 0)
            fg = (255, 255, 255) if ok else (110, 122, 154)
            self.icon(act, r.centerx, r.y + (16 if not hov else 14), fg, mix(top, bot, 0.5))
            self.txt(label, 21, fg, (r.centerx, r.y + 29 - (2 if hov else 0)), "midtop", True, sh=ok)
            self.txt(sub, 16, fg if ok else (96, 108, 140), (r.centerx, r.y + 49 - (2 if hov else 0)), "midtop")
            self.act_buttons.append((r, act))
        # right panel
        s.blit(vgrad(380, 600, (22, 28, 50), (10, 13, 26)), (580, 0))
        pygame.draw.line(s, (70, 82, 118), (580, 0), (580, 600), 2)
        s.blit(glow_dot(40, (255, 102, 66), 0.12), (560, 280))
        spr = self.card((596, 8, 172, 62), (34, 42, 70), (24, 30, 52), 12, (66, 78, 112))
        self.txt("STRENGTH POWER", 15, (143, 156, 188), (spr.x + 12, spr.y + 7))
        self.txt(fmt(self.disp_sp), 36, (255, 198, 70), (spr.x + 12, spr.y + 22), bold=True, sh=True)
        cpr = self.card((776, 8, 164, 62), (34, 42, 70), (24, 30, 52), 12, (66, 78, 112))
        self.txt("CASH", 15, (143, 156, 188), (cpr.x + 12, cpr.y + 7))
        self.txt("$" + fmt(self.disp_cash), 34, (72, 208, 124), (cpr.x + 12, cpr.y + 23), bold=True, sh=True)
        self.txt(f"+{fmt(self.sp_rate() * e)} SP/s    +${fmt(self.cash_ps())}/s    bonus x{self.sp_mult():.2f}",
                 18, (143, 156, 188), (600, 79))
        ind = pygame.Rect(int(self.tab_ind), 104, 57, 28)                 # sliding tab highlight
        for i, (r, name) in enumerate(zip(self.tab_rects, TABS)):
            pygame.draw.rect(s, (36, 43, 66), r, border_radius=14)
        s.blit(vgrad(57, 28, (255, 128, 84), (224, 78, 48), 14), ind.topleft)
        for i, (r, name) in enumerate(zip(self.tab_rects, TABS)):
            on = i == self.tab
            self.txt(name, 18, (255, 255, 255) if on else (130, 143, 176), r.center, "center", True, sh=on)
        self.buttons = []
        its = self.items()
        self.scroll[self.tab] = int(clamp(self.scroll[self.tab], 0, max(0, len(its) - 5)))
        off = self.scroll[self.tab]
        for i, (title, sub, act, lock) in enumerate(its[off:off + 5]):
            r = pygame.Rect(600, 142 + i * 52, 340, 48)
            ok = act != "none" and self.can(act)
            done = lock in ("OWNED", "ACTIVE", "DONE", "PASSED", "CURRENT")
            hov = ok and r.collidepoint(mpos)
            if ok:
                top, bot, fg, bd = (255, 128, 84), (214, 72, 46), (255, 255, 255), (255, 176, 140)
            elif done:
                top, bot, fg, bd = (30, 106, 92), (20, 78, 70), (176, 238, 218), (48, 134, 116)
            else:
                top, bot, fg, bd = (40, 48, 74), (29, 35, 56), (110, 122, 154), (52, 62, 92)
            self.card(r, top, bot, 10, bd, hover=hov, lift=1 if hov else 0)
            self.txt(title, 21, fg, (r.x + 12, r.y + 5), bold=True, sh=ok)
            self.txt(sub, 16, fg if (ok or done) else (96, 108, 140), (r.x + 12, r.y + 28))
            cst = self.cost(act) if act != "none" else None
            if lock:
                self.txt(lock, 18, fg, (r.right - 12, r.y + 7), "topright", True)
            elif cst is not None:
                self.txt("$" + fmt(cst), 21, fg, (r.right - 12, r.y + 6), "topright", True, sh=ok)
            self.buttons.append((r, act))
        if len(its) > 5:
            self.txt(f"scroll for more ({off + 1}-{min(off + 5, len(its))} of {len(its)})", 16, (96, 108, 140), (940, 400), "topright")
        o = OPP[self.opp_idx()]
        ratio = S["sp"] / o["p"]
        odds = ("You're the favorite" if ratio >= 2 else "Even fight" if ratio >= 1
                else "Risky" if ratio >= 0.5 else "Not ready yet")
        r = pygame.Rect(600, 418, 340, 84)
        pl = 0.5 + 0.5 * math.sin(self.t * 4)
        hov = r.collidepoint(mpos)
        self.card(r, (236, 64, 70), (150, 26, 44), 12, mix((255, 120, 110), (255, 220, 150), pl), hover=hov, lift=1 if hov else 0)
        self.txt("FIGHT!", 28, (255, 255, 255), (r.x + 14, r.y + 5), bold=True, sh=True)
        self.txt(f"Prize ${fmt(self.prize(self.opp_idx()))}", 21, (255, 226, 140), (r.right - 14, r.y + 9), "topright", True, sh=True)
        self.txt(o["n"], 24, (255, 238, 220), (r.x + 14, r.y + 33), bold=True, sh=True)
        for k in range(8):                                                    # danger rating
            aa_circle(s, r.right - 20 - (7 - k) * 13, r.y + 41, 4, (255, 214, 120) if k <= self.opp_idx() else (120, 40, 56))
        self.txt(f"Power {fmt(o['p'])}  -  {odds}", 18, (255, 220, 214), (r.x + 14, r.y + 56))
        self.txt(f"Condition {int(min(1.2, e) * 100)}%", 18, (255, 255, 255) if e > 0.7 else (255, 214, 130), (r.right - 14, r.y + 56), "topright")
        self.buttons.append((r, "fight"))
        kr = pygame.Rect(600, 510, 340, 34)
        hov = kr.collidepoint(mpos)
        self.card(kr, (150, 108, 240), (96, 66, 190), 10, (184, 150, 255), hover=hov, lift=1 if hov else 0)
        self.txt(f"SKILL TREE (K)    {sum(S['sk'].values())} levels learned", 20, (255, 255, 255), kr.center, "center", True, sh=True)
        self.buttons.append((kr, "skills"))
        mr = pygame.Rect(294, 6, 100, 26)
        hov = mr.collidepoint(mpos)
        self.card(mr, (52, 62, 94), (36, 44, 70), 13, (84, 98, 138), shadow=False, hover=hov)
        self.txt("MENU (ESC)", 16, (230, 236, 248), mr.center, "center", True)
        self.buttons.append((mr, "menu"))
        self.txt(o["d"], 17, (143, 156, 188), (600, 551))
        self.txt("SPACE train  S sleep  E eat  R relax  Q study  W work  K skills", 15, (96, 108, 140), (600, 575))

    def sk_rect(self, k):
        _, b, t = SKILLS[k][:3]
        return pygame.Rect(22 + b * 133, 100 + t * 72, 122, 58)

    def draw_skills(self):
        s, S = self.screen, self.S
        s.blit(vgrad(W, H, (14, 18, 36), (8, 10, 22)), (0, 0))
        self.txt("SKILL TREE", 42, (255, 198, 70), (24, 10), bold=True)
        self.txt("Spend cash to master your craft. Higher tiers need more Strength Power. Time is paused here.", 19,
                 (143, 156, 188), (24, 54))
        self.txt("CASH  $" + fmt(S["cash"]), 30, (72, 208, 124), (W - 24, 10), "topright", True)
        self.txt("SP  " + fmt(S["sp"]), 26, (255, 198, 70), (W - 24, 42), "topright", True)
        br = pygame.Rect(560, 12, 120, 36)
        self.card(br, (60, 72, 108), (38, 46, 74), 10, (96, 112, 156), hover=br.collidepoint(self.mouse()))
        self.txt("BACK (K)", 22, (255, 255, 255), br.center, "center", True, sh=True)
        mp = self.mouse()
        self.sk_hover = None
        for b, (bn, col) in enumerate(SK_BRANCHES):
            self.txt(bn, 22, col, (22 + b * 133 + 61, 76), "midtop", True)
        for k, (_, b, t, nm, d, mx, req) in SKILLS.items():
            for r, need in req:
                met = self.sk(r) >= need
                pygame.draw.line(s, SK_BRANCHES[b][1] if met else (58, 54, 66), self.sk_rect(r).midbottom,
                                 self.sk_rect(k).midtop, 3 if met else 2)
        for k, (_, b, t, nm, d, mx, req) in SKILLS.items():
            r, col = self.sk_rect(k), SK_BRANCHES[b][1]
            lv, why, cst = self.sk(k), self.sk_reason(k), self.sk_cost(k)
            afford = cst is not None and S["cash"] >= cst
            if lv >= mx:
                bg, border = (70, 58, 20), (255, 198, 70)
            elif why:
                bg, border = (32, 30, 38), (60, 56, 66)
            elif afford:
                bg, border = tuple(c // 3 + 20 for c in col), col
            else:
                bg, border = (40, 36, 44), tuple(c // 2 for c in col)
            self.card(r, shade(bg, 1.35), shade(bg, 0.8), 9, border, shadow=lv > 0 or not why, hover=r.collidepoint(mp) and not (why and lv == 0))
            if afford and not why and lv < mx:
                s.blit(glow_dot(46, col, 0.22), (r.centerx - 46, r.centery - 46))
            locked = bool(why) and lv < mx and lv == 0
            self.txt(nm, 16, (120, 112, 128) if locked else (255, 255, 255), (r.centerx, r.y + 6), "midtop", True)
            for i in range(mx):
                aa_circle(s, r.centerx - (mx - 1) * 6 + i * 12, r.y + 30, 4, col if i < lv else (52, 58, 82))
            label = "MAX" if lv >= mx else "$" + fmt(cst)
            ok = afford and not why
            self.txt(label, 17, (255, 255, 255) if ok else (140, 130, 150), (r.centerx, r.y + 40), "midtop", True)
            if r.collidepoint(mp):
                self.sk_hover = k
        self.card((22, 462, W - 44, 128), (30, 38, 66), (16, 20, 38), 14, (66, 78, 112))
        k = self.sk_hover
        if k:
            _, b, t, nm, d, mx, req = SKILLS[k]
            lv, why, cst = self.sk(k), self.sk_reason(k), self.sk_cost(k)
            self.txt(f"{nm}   (Lv {lv}/{mx})", 30, SK_BRANCHES[b][1], (40, 474), bold=True)
            self.txt(f"{d} per level", 24, (255, 255, 255), (40, 508))
            if lv >= mx:
                self.txt("Maxed out!", 24, (255, 198, 70), (40, 540), bold=True)
            elif why:
                self.txt(why, 24, (255, 120, 90), (40, 540), bold=True)
            else:
                self.txt(f"Click to learn  -  ${fmt(cst)}", 24, (72, 208, 124) if S["cash"] >= cst else (255, 200, 120), (40, 540), bold=True)
            if req:
                self.txt("Requires: " + ", ".join(f"{SKILLS[r][3]} Lv {n}" for r, n in req) + f"   |   Tier {t + 1} needs {fmt(SK_SP[t])} SP",
                         18, (150, 140, 160), (40, 570))
        else:
            self.txt("Hover a skill to see what it does. Click to buy it with cash.", 24, (200, 190, 210), (40, 480))
            self.txt("Lines show prerequisites. Dim skills need an earlier skill or more Strength Power.", 20, (150, 140, 160), (40, 515))
        if self.banner[1] > 0:
            self.txt(self.banner[0], 24, (255, 220, 90), (W // 2, 452), "center", True)

    # ----------------------------------------------------------- drawing: fight
    # ----------------------------------------------------------- drawing: fight (modern)
    def fight_init(self):
        rnd = random.Random(5)
        self.f_crowd = [(rnd.randint(-30, W + 30), r, rnd.uniform(0, 6.28), rnd.randint(0, 40)) for r in range(4) for _ in range(30 - r * 3)]
        self.beam_surf = pygame.Surface((W, H), pygame.SRCALPHA)
        self.opp_surf = pygame.Surface((560, 600), pygame.SRCALPHA)
        vg = pygame.Surface((64, 40), pygame.SRCALPHA)
        for yy in range(40):
            for xx in range(64):
                d = math.hypot((xx - 32) / 32, (yy - 20) / 20)
                vg.set_at((xx, yy), (0, 0, 0, int(clamp((d - 0.55) * 230, 0, 190))))
        self.vignette = pygame.transform.smoothscale(vg, (W, H))
        self.f_ready = True

    def glove_s(self, surf, x, y, r, col, flash=False, alpha=255):
        x, y, r = int(x), int(y), int(r)
        base = (255, 250, 170) if flash else col
        gfxdraw.filled_circle(surf, x, y, r + 2, shade(base, 0.45) + (alpha,))
        gfxdraw.aacircle(surf, x, y, r + 2, shade(base, 0.45) + (alpha,))
        aa_circle(surf, x, y, r, base + (alpha,))
        aa_circle(surf, x + r // 4, y + r // 4, int(r * 0.68), shade(base, 0.82) + (alpha,))
        gfxdraw.filled_ellipse(surf, x - r // 3, y - r // 3, max(2, r // 3), max(2, r // 5), (255, 255, 255, int(alpha * 0.55)))
        gfxdraw.arc(surf, x, y, r - 3, 200, 300, (255, 255, 255, int(alpha * 0.4)))

    def arm_s(self, surf, sx, sy, gx, gy, w0, w1, col):
        dx, dy = gx - sx, gy - sy
        d = math.hypot(dx, dy) or 1
        nx, ny = -dy / d, dx / d
        pts = [(sx + nx * w0 / 2, sy + ny * w0 / 2), (gx + nx * w1 / 2, gy + ny * w1 / 2),
               (gx - nx * w1 / 2, gy - ny * w1 / 2), (sx - nx * w0 / 2, sy - ny * w0 / 2)]
        aa_poly(surf, pts, col + (255,))
        gfxdraw.line(surf, int(pts[1][0]), int(pts[1][1]), int(pts[2][0]), int(pts[2][1]), shade(col, 0.7) + (255,))
        aa_poly(surf, [pts[0], pts[1], (pts[1][0] - nx * w1 * 0.55, pts[1][1] - ny * w1 * 0.55), (pts[0][0] - nx * w0 * 0.55, pts[0][1] - ny * w0 * 0.55)], shade(col, 0.82) + (255,))

    def fight_bg(self, f, ox):
        s, t = self.screen, self.t
        s.blit(vgrad(W, H, (9, 11, 26), (36, 22, 54)), (0, 0))
        e = self.crowd_e
        for x, row, ph, hue in sorted(self.f_crowd, key=lambda c: c[1]):
            yy = 196 + row * 30 + math.sin(t * 3 + ph) * (1.5 + 5 * e)
            xx = x + ox * 0.12 * (row + 1)
            col = (26 + row * 7 + hue // 4, 22 + row * 6, 52 + row * 8 + hue // 3)
            gfxdraw.filled_ellipse(s, int(xx), int(yy + 24), 20, 15, shade(col, 0.8) + (255,))
            aa_circle(s, xx, yy, 9, col)
            gfxdraw.arc(s, int(xx), int(yy), 9, 200, 340, mix(col, (200, 190, 255), 0.45) + (255,))
            if e > 0.55 and (x + row) % 3 == 0:
                pygame.draw.line(s, col, (xx - 12, yy + 14), (xx - 16, yy - 6 - 6 * math.sin(t * 9 + ph)), 4)
            if (t * 3 + ph * 3 + x) % 17 < 0.09:
                aa_circle(s, xx + 3, yy - 8, 4, (255, 255, 255))
        beam = self.beam_surf
        beam.fill((0, 0, 0, 0))
        for k, bx in enumerate((150, 480, 810)):
            sway = math.sin(t * 0.8 + k * 2) * 40
            a = 34 + int(14 * math.sin(t * 1.3 + k))
            pygame.draw.polygon(beam, (255, 236, 200, a), [(bx - 8, 0), (bx + 8, 0), (bx + sway + 190, 470), (bx + sway - 190, 470)])
        s.blit(beam, (0, 0))
        pygame.draw.polygon(s, (58, 48, 100), [(150 + ox * 0.5, 430), (810 + ox * 0.5, 430), (W + 90, H), (-90, H)])
        gfxdraw.ellipse(s, int(480 + ox * 0.6), 515, 250, 46, (120, 108, 190, 255))
        gfxdraw.ellipse(s, int(480 + ox * 0.6), 515, 249, 45, (86, 76, 150, 255))
        pygame.draw.rect(s, (24, 18, 44), (0, 466, W, 12))
        for i, rc in enumerate(((235, 70, 84), (246, 246, 252), (84, 120, 240))):
            y = 330 + i * 42
            x0, x1 = 84 + ox * 0.9, 876 + ox * 0.9
            pygame.draw.line(s, shade(rc, 0.55), (x0, y + 3), (x1, y + 3), 8)
            pygame.draw.line(s, rc, (x0, y), (x1, y), 6)
            pygame.draw.line(s, (255, 255, 255), (x0, y - 2), (x1, y - 2), 1)
        for px in (84 + ox * 0.9, 876 + ox * 0.9):
            s.blit(vgrad(16, 190, (92, 98, 128), (44, 48, 72), 6), (int(px) - 8, 292))
            for i in range(3):
                pygame.draw.rect(s, (200, 50, 70), (int(px) - 10, 322 + i * 42, 20, 14), border_radius=5)

    def draw_opp(self, f):
        o, L, t = f.o, f.o["look"], self.t
        surf = self.opp_surf
        surf.fill((0, 0, 0, 0))
        w, hr, kind = L["w"], L["hr"], L["kind"]
        cx, st = 280, f.ost
        skin = L["skin"] or (150, 158, 172)
        robot = kind == "robot"
        stun = st == "stunned"
        br = math.sin(t * 3) * 3 if st in ("idle", "recover") else 0
        lx = ly = 0.0
        if st == "windup":
            p = clamp(1 - f.ot / f.wdur, 0, 1)
            side = {"hookL": 1, "hookR": -1}.get(f.move, 0)
            lx, ly = side * 16 * p, -9 * p
            if f.feint:
                lx += random.uniform(-1.5, 1.5)
        elif st == "strike":
            ly = 12
        elif st == "recover":
            ly = 8
        elif stun:
            lx, ly = math.sin(t * 10) * 8, 12
        elif st == "idle":
            lx = math.sin(t * 2) * 4
        hx, hy = cx + lx, 195 + ly + br
        # legs / shorts / torso
        for dx in (-0.34, 0.14):
            surf.blit(vgrad(int(w * 0.2), 120, shade(skin, 1.05), shade(skin, 0.7), 6), (int(cx + w * dx), 500))
        gfxdraw.filled_ellipse(surf, int(cx - w * 0.24), 596, int(w * 0.17), 8, (16, 16, 24, 255))
        gfxdraw.filled_ellipse(surf, int(cx + w * 0.24), 596, int(w * 0.17), 8, (16, 16, 24, 255))
        ty = int(252 + br + ly * 0.5)
        surf.blit(vgrad(w - 12, 90, shade(L["pants"], 1.15), shade(L["pants"], 0.7), 12), (cx - w // 2 + 6, ty + 176))
        pygame.draw.rect(surf, mix(L["pants"], (255, 255, 255), 0.5), (cx - w // 2 + 6, ty + 176, w - 12, 9), border_radius=4)
        tc = L["shirt"] or skin
        surf.blit(vgrad(w, 190, shade(tc, 1.2), shade(tc, 0.7), 24), (cx - w // 2, ty))
        gfxdraw.box(surf, pygame.Rect(cx - w // 2 + 4, ty + 10, 9, 150), (255, 255, 255, 40))      # rim light
        gfxdraw.box(surf, pygame.Rect(cx + w // 2 - 20, ty + 10, 14, 160), (0, 0, 0, 55))           # core shadow
        if L["shirt"] is None:
            for dy in (70, 104, 138):
                pygame.draw.line(surf, shade(skin, 0.62), (cx - w * 0.18, ty + dy), (cx + w * 0.18, ty + dy), 2)
            pygame.draw.line(surf, shade(skin, 0.62), (cx, ty + 44), (cx, ty + 160), 2)
            gfxdraw.arc(surf, cx - w // 5, ty + 40, w // 6, 20, 170, shade(skin, 0.62) + (255,))
            gfxdraw.arc(surf, cx + w // 5, ty + 40, w // 6, 10, 160, shade(skin, 0.62) + (255,))
        if kind == "champ":
            pygame.draw.rect(surf, (250, 208, 70), (cx - w // 2, ty + 168, w, 20), border_radius=6)
            aa_circle(surf, cx, ty + 178, 10, (255, 96, 96))
        if kind == "suit":
            aa_poly(surf, [(cx, ty + 10), (cx - 12, ty + 40), (cx, ty + 130), (cx + 12, ty + 40)], (190, 36, 44, 255))
        if kind == "helmet":
            pygame.draw.line(surf, (210, 214, 220), (cx - w // 2 + 16, ty + 8), (cx - w // 2 + 16, ty + 168), 4)
        if robot:
            for rx in (-0.34, 0.34):
                for ry in (30, 88, 146):
                    aa_circle(surf, cx + w * rx, ty + ry, 5, (60, 66, 80, 255))
            pygame.draw.rect(surf, (60, 210, 255), (cx - 26, ty + 62, 52, 32), border_radius=8)
            pygame.draw.rect(surf, (210, 245, 255), (cx - 22, ty + 66, 44, 8), border_radius=4)
        # arms and gloves
        gl, gr = self.opp_gloves(f, cx, w)
        gl, gr = (gl[0] + lx * 0.4, gl[1] + ly * 0.6, gl[2]), (gr[0] + lx * 0.4, gr[1] + ly * 0.6, gr[2])
        sw = 34 if kind == "buff" else 20
        self.arm_s(surf, cx - w // 2 + 8, ty + 26, gl[0], gl[1], sw, sw * 0.8, skin)
        self.arm_s(surf, cx + w // 2 - 8, ty + 26, gr[0], gr[1], sw, sw * 0.8, skin)
        if kind == "buff":
            for sx in (-1, 1):
                aa_circle(surf, cx + sx * (w // 2 + 2), ty + 28, 32, skin + (255,))
                gfxdraw.filled_ellipse(surf, cx + sx * (w // 2 - 6), ty + 18, 10, 6, (255, 255, 255, 45))
        # neck + head
        pygame.draw.rect(surf, shade(skin, 0.78), (hx - hr // 3, hy + hr - 8, hr * 2 // 3, 28), border_radius=6)
        aa_circle(surf, hx, hy, hr, skin + (255,))
        gfxdraw.filled_ellipse(surf, int(hx + hr * 0.45), int(hy + 4), int(hr * 0.5), int(hr * 0.9), shade(skin, 0.82) + (70,))
        gfxdraw.filled_ellipse(surf, int(hx - hr * 0.4), int(hy - hr * 0.45), int(hr * 0.28), int(hr * 0.18), (255, 255, 255, 60))
        ey = hy - 4
        angry = st in ("windup", "strike") or f.phase > 0
        for sx in (-1, 1):
            ex = hx + sx * hr * 0.38
            if robot:
                continue
            if stun:
                pygame.draw.line(surf, (30, 20, 20), (ex - 5, ey - 5), (ex + 5, ey + 5), 3)
                pygame.draw.line(surf, (30, 20, 20), (ex - 5, ey + 5), (ex + 5, ey - 5), 3)
                pygame.draw.line(surf, (50, 30, 30), (ex - 8, ey - 13), (ex + 8, ey - 15), 3)
            else:
                gfxdraw.filled_ellipse(surf, int(ex), int(ey), 7, 5, (248, 248, 252, 255))
                aa_circle(surf, ex - sx * 1, ey + 1, 3, (24, 24, 34, 255))
                if angry:
                    pygame.draw.line(surf, (40, 24, 20), (ex - sx * 9, ey - 10 - 4), (ex + sx * 7, ey - 5), 4)
                else:
                    pygame.draw.line(surf, (60, 40, 30), (ex - 8, ey - 11), (ex + 8, ey - 11), 3)
        mx, my = hx, hy + hr * 0.5
        if stun:
            gfxdraw.filled_ellipse(surf, int(mx), int(my + 2), 8, 6, (90, 20, 30, 255))
        elif st == "strike":
            pygame.draw.rect(surf, (250, 250, 252), (mx - 11, my - 4, 22, 9), border_radius=4)         # mouthguard
        elif not robot:
            pygame.draw.line(surf, (70, 24, 28), (mx - 9, my + 3), (mx + 9, my + (5 if angry else 3)), 3)
        if kind == "tank":
            gfxdraw.arc(surf, int(hx), int(hy), hr + 2, 195, 345, (92, 58, 32, 255))
            gfxdraw.arc(surf, int(hx), int(hy), hr + 4, 195, 345, (92, 58, 32, 255))
            pygame.draw.rect(surf, (92, 58, 32), (hx - hr, hy - hr + 2, hr * 2, 12), border_radius=6)
        elif kind == "bandana":
            pygame.draw.rect(surf, (210, 40, 46), (hx - hr, hy - hr * 0.7, hr * 2, 13), border_radius=4)
            aa_poly(surf, [(hx + hr, hy - hr * 0.7), (hx + hr + 24, hy - hr * 0.45 + math.sin(t * 6) * 3), (hx + hr, hy - hr * 0.25)], (210, 40, 46, 255))
        elif kind == "helmet":
            pygame.draw.rect(surf, (30, 30, 36), (hx - hr - 3, hy - hr - 3, hr * 2 + 6, hr + 8), border_top_left_radius=hr, border_top_right_radius=hr)
            pygame.draw.rect(surf, (20, 20, 26), (hx - hr * 0.8, hy - 14, hr * 1.6, 13), border_radius=4)
            gfxdraw.filled_ellipse(surf, int(hx), int(hy + hr * 0.55), int(hr * 0.7), int(hr * 0.45), (58, 36, 24, 255))
        elif kind == "glasses":
            for sx in (-1, 1):
                gfxdraw.aacircle(surf, int(hx + sx * hr * 0.38), int(ey), 11, (30, 30, 40, 255))
                gfxdraw.aacircle(surf, int(hx + sx * hr * 0.38), int(ey), 10, (30, 30, 40, 255))
            pygame.draw.line(surf, (30, 30, 40), (hx - 6, ey), (hx + 6, ey), 3)
            gfxdraw.arc(surf, int(hx), int(hy), hr + 1, 200, 340, (120, 76, 44, 255))
        elif kind == "suit":
            pygame.draw.rect(surf, (24, 24, 30), (hx - hr * 1.05, hy - hr * 0.82, hr * 2.1, 9), border_radius=4)
            pygame.draw.rect(surf, (24, 24, 30), (hx - hr * 0.62, hy - hr * 1.35, hr * 1.24, hr * 0.62), border_radius=8)
            pygame.draw.rect(surf, (8, 8, 12), (hx - hr * 0.82, ey - 7, hr * 1.64, 13), border_radius=6)
        elif kind == "champ":
            pygame.draw.rect(surf, (250, 208, 70), (hx - hr, hy - hr * 0.62, hr * 2, 9), border_radius=4)
        elif robot:
            surf.blit(vgrad(hr * 2, hr * 2, (150, 158, 172), (92, 98, 112), 12), (hx - hr, hy - hr))
            pygame.draw.rect(surf, (24, 26, 34), (hx - hr * 0.82, ey - 11, hr * 1.64, 22), border_radius=8)
            eye = int(hx + math.sin(t * 3) * hr * 0.5)
            s2 = glow_dot(14, (255, 50, 50), 0.9)
            surf.blit(s2, (eye - 14, int(ey) - 14))
            aa_circle(surf, eye, ey, 6, (255, 90, 90, 255))
            pygame.draw.line(surf, (160, 166, 180), (hx, hy - hr), (hx, hy - hr - 24), 4)
            aa_circle(surf, hx, hy - hr - 26, 6, (255, 70, 70, 255) if int(t * 3) % 2 else (130, 30, 30, 255))
        elif kind == "buff":
            pygame.draw.line(surf, (20, 20, 20), (hx - hr * 0.7, hy + hr * 0.38), (hx + hr * 0.7, hy + hr * 0.38), 5)
        if stun:
            for i in range(3):
                a = t * 5 + i * 2.1
                aa_circle(surf, hx + math.cos(a) * 52, hy - hr - 14 + math.sin(a) * 10, 7, (255, 232, 70, 255))
        # strike trails then gloves
        if st == "strike":
            q = clamp(1 - f.ot / f.STRIKE, 0, 1)
            for k, al in ((0.22, 90), (0.42, 45)):
                gl2, gr2 = self.opp_gloves_at(f, cx, w, clamp(q - k, 0, 1))
                for g, base in ((gl2, gl), (gr2, gr)):
                    if abs(g[0] - base[0]) + abs(g[1] - base[1]) > 6:
                        self.glove_s(surf, g[0] + lx * 0.4, g[1] + ly * 0.6, g[2], L["glove"], False, al)
        flash = f.counter_live() and int(t * 20) % 2 == 0
        for g in (gl, gr):
            self.glove_s(surf, g[0], g[1], g[2], L["glove"], flash)
        if f.hurt > 0:                                            # white hit flash
            surf.fill((70, 70, 70, 0), special_flags=pygame.BLEND_RGB_ADD)

    def opp_gloves_at(self, f, cx, w, q):
        """Glove positions part-way through a strike (for motion trails)."""
        m = f.move
        if m == "hookL":
            return (lerp(cx - w * 0.95, cx + 10, q), lerp(200, 390, q), lerp(32, 80, q)), (cx + w * 0.32, 245, 30)
        if m == "hookR":
            return (cx - w * 0.32, 245, 30), (lerp(cx + w * 0.95, cx - 10, q), lerp(200, 390, q), lerp(32, 80, q))
        if m == "jab":
            return (cx - w * 0.32, 245, 30), (lerp(cx + w * 0.5, cx, q), lerp(320, 400, q), lerp(32, 80, q))
        return ((lerp(cx - w * 0.5, cx - 30, q), lerp(140, 410, q), lerp(34, 88, q)),
                (lerp(cx + w * 0.5, cx + 30, q), lerp(140, 410, q), lerp(34, 88, q)))

    def fight_fx(self, ev):
        f, k = self.fight, ev[0]
        cx = W // 2 + f.ox
        if k == "punch" and ev[2] > 0:
            big = ev[1] >= 1.5
            self.fx.append(dict(kind="burst", x=cx + random.randint(-30, 30), y=300 + random.randint(-40, 40), age=0.0,
                                life=0.38, col=(255, 226, 140) if big else (255, 255, 255), r=84 if big else 50))
            self.fx.append(dict(kind="num", x=cx + random.randint(-50, 50), y=240, age=0.0, life=0.9, col=(255, 238, 170),
                                val=f"-{max(1, int(ev[2] / f.maxhp * 100))}%", size=40 if big else 30))
            self.hitstop = max(self.hitstop, 0.09 if big else 0.035)
            self.shake_t = max(self.shake_t, 0.14 if big else 0.05)
        elif k == "hurt":
            self.fx.append(dict(kind="burst", x=W // 2, y=470, age=0.0, life=0.4, col=(255, 90, 90), r=90))
            self.fx.append(dict(kind="num", x=170, y=504, age=0.0, life=0.9, col=(255, 110, 110), val=f"-{int(ev[1])}", size=36))
            self.hitstop = max(self.hitstop, 0.07)
            self.shake_t = max(self.shake_t, 0.28)
        elif k == "dodge":
            self.crowd_e = max(self.crowd_e, 0.9)
            self.fx.append(dict(kind="wind", x=W // 2, y=360, age=0.0, life=0.35, col=(170, 230, 255), r=0))
        elif k == "counter":
            self.crowd_e = 1.0
            self.fx.append(dict(kind="ring", x=cx, y=290, age=0.0, life=0.5, col=(255, 214, 90), r=140))
            self.hitstop = max(self.hitstop, 0.1)
            self.shake_t = max(self.shake_t, 0.18)
        elif k == "block":
            self.fx.append(dict(kind="ring", x=W // 2, y=450, age=0.0, life=0.3, col=(140, 190, 255), r=70))
        elif k in ("rage", "win"):
            self.crowd_e = 1.0
            if k == "rage":
                self.fx.append(dict(kind="ring", x=cx, y=300, age=0.0, life=0.7, col=(255, 70, 50), r=200))

    def draw_fx(self):
        s = self.screen
        for e in self.fx:
            k = e["age"] / e["life"]
            if e["kind"] == "burst":
                for a in range(10):
                    ang = a * math.pi / 5 + 0.3
                    r0, r1 = e["r"] * 0.25 * ease_out(k), e["r"] * ease_out(k)
                    pygame.draw.line(s, e["col"], (e["x"] + math.cos(ang) * r0, e["y"] + math.sin(ang) * r0),
                                     (e["x"] + math.cos(ang) * r1, e["y"] + math.sin(ang) * r1), max(1, int(5 * (1 - k))))
                gfxdraw.aacircle(s, int(e["x"]), int(e["y"]), int(e["r"] * 0.7 * ease_out(k)), e["col"] + (int(220 * (1 - k)),))
            elif e["kind"] == "ring":
                gfxdraw.aacircle(s, int(e["x"]), int(e["y"]), int(e["r"] * ease_out(k)), e["col"] + (int(230 * (1 - k)),))
                gfxdraw.aacircle(s, int(e["x"]), int(e["y"]), int(e["r"] * ease_out(k)) - 2, e["col"] + (int(160 * (1 - k)),))
            elif e["kind"] == "wind":
                for i in range(6):
                    yy = 250 + i * 40
                    xx = W // 2 + (-1 if i % 2 else 1) * (160 + 260 * ease_out(k))
                    pygame.draw.line(s, e["col"], (xx, yy), (xx + (-1 if i % 2 else 1) * -90, yy), 2)
            elif e["kind"] == "num":
                self.ftext(e["val"], int(e["size"] * (1 + 0.4 * max(0.0, 1 - e["age"] / 0.1))), e["col"],
                           (int(e["x"]), int(e["y"] - 70 * ease_out(k))), "center", int(255 * (1 - clamp((k - 0.6) / 0.4, 0, 1))))

    def player_hands(self, f):
        s, t = self.screen, self.t
        for side, bx in (("L", W // 2 - 150), ("R", W // 2 + 150)):
            tm = f.pL if side == "L" else f.pR
            sign = -1 if side == "L" else 1
            bob = math.sin(t * 2.2 + (0 if side == "L" else 1.6)) * 5
            by = 566 + bob
            sway = -f.pos * 26
            if f.block:
                gx, gy, gr = W // 2 + sign * 72, 452, 64
            elif tm > 0:
                k = math.sin(math.pi * (1 - tm / 0.18))
                gx, gy, gr = lerp(bx, W // 2 + sign * 40, k), lerp(by, 322, k), lerp(78, 50, k)
                for j in (1, 2, 3):
                    kk = max(0.0, k - j * 0.15)
                    gfxdraw.filled_circle(s, int(lerp(bx, W // 2 + sign * 40, kk)), int(lerp(by, 322, kk)), int(lerp(78, 50, kk)), (255, 255, 255, 26))
            else:
                gx, gy, gr = bx + sway, by, 78
            self.arm_s(s, bx + sign * 40, 640, gx, gy + 20, 96, 60, (216, 164, 128))
            self.glove_s(s, gx, gy, gr, (226, 44, 56))
            pygame.draw.rect(s, (245, 245, 250), (int(gx - gr * 0.55), int(gy + gr * 0.7), int(gr * 1.1), 10), border_radius=4)
        if f.block:
            gfxdraw.arc(s, W // 2, 452, 130, 200, 340, (140, 200, 255, 160))
            gfxdraw.arc(s, W // 2, 452, 134, 200, 340, (140, 200, 255, 80))

    def draw_fight_hud(self, f):
        s, t = self.screen, self.t
        o = f.o
        pr = self.card((16, 12, 430, 76), (30, 36, 62), (18, 22, 40), 14, (66, 78, 112))
        self.txt(f"ROUND {f.idx + 1}", 15, (143, 156, 188), (pr.x + 16, pr.y + 8))
        self.txt(o["n"], 28, (255, 255, 255), (pr.x + 16, pr.y + 22), bold=True, sh=True)
        if f.phase:
            self.ftext("ENRAGED" if f.phase == 1 else "FINAL FURY", 18, (255, 96, 76), (pr.right - 16, pr.y + 18), "midright", 255, False)
        bx, by, bw = pr.x + 16, pr.y + 54, 398
        pygame.draw.rect(s, (28, 16, 28), (bx, by, bw, 14), border_radius=7)
        lag = max(f.lag, f.hp)
        if lag > 0:
            pygame.draw.rect(s, (255, 244, 220), (bx, by, int(bw * lag / f.maxhp), 14), border_radius=7)    # damage trail
        if f.hp > 0:
            s.blit(vgrad(max(8, int(bw * f.hp / f.maxhp)), 14, (255, 120, 90), (212, 42, 60), 7), (bx, by))
        for fr in ((0.5 if f.idx >= 2 else None), (0.25 if f.idx >= 5 else None)):
            if fr:
                pygame.draw.line(s, (255, 255, 255), (bx + bw * fr, by - 2), (bx + bw * fr, by + 16), 2)
        pygame.draw.rect(s, (230, 236, 248), (bx, by, bw, 14), 1, border_radius=7)
        pp = self.card((16, 508, 316, 78), (30, 36, 62), (18, 22, 40), 14, (66, 78, 112))
        self.txt("YOU", 15, (143, 156, 188), (pp.x + 16, pp.y + 8))
        hpf = f.php / f.maxphp
        ox2, oy2, ow = pp.x + 16, pp.y + 26, 284
        pygame.draw.rect(s, (16, 36, 26), (ox2, oy2, ow, 16), border_radius=8)
        if hpf > 0:
            col = ((84, 232, 150), (38, 170, 96)) if hpf > 0.3 else ((255, 120, 90), (212, 42, 60))
            s.blit(vgrad(max(8, int(ow * hpf)), 16, col[0], col[1], 8), (ox2, oy2))
        edge = (255, 120, 120) if (hpf < 0.3 and int(t * 5) % 2 == 0) else (230, 236, 248)
        pygame.draw.rect(s, edge, (ox2, oy2, ow, 16), 1, border_radius=8)
        pygame.draw.rect(s, (16, 22, 44), (ox2, oy2 + 24, ow, 9), border_radius=4)
        sc = (255, 214, 90) if f.stam >= 10 else (255, 96, 86)
        pygame.draw.rect(s, sc, (ox2, oy2 + 24, int(ow * f.stam / 100), 9), border_radius=4)
        self.txt("STAMINA", 13, (143, 156, 188), (ox2 + ow, oy2 + 22), "topright")
        if f.rattled > 0 or f.hitstun > 0:
            self.txt("OFF BALANCE", 14, (255, 150, 110), (pp.right - 16, pp.y + 8), "topright", True)
        hint = self.card((W - 372, 14, 356, 30), (30, 36, 62), (18, 22, 40), 15, (66, 78, 112), shadow=False)
        self.txt("<- ->  dodge     DOWN  block     Z  X  punch", 16, (200, 210, 232), hint.center, "center", True)
        if f.msg_t > 0:
            sc2 = 1 + 0.5 * max(0.0, 1 - (0.9 - f.msg_t) / 0.12)
            col = (255, 214, 90) if f.msg in ("COUNTER!", "OPEN!") else (140, 226, 255) if f.msg in ("DODGE!", "BLOCKED") else (255, 110, 96)
            self.ftext(f.msg, int(54 * sc2), col, (W // 2, 118), "center", int(255 * min(1.0, f.msg_t / 0.25)))
        if f.mode == "intro":
            k = clamp(1 - f.t / 1.6, 0, 1)
            dim = pygame.Surface((W, H), pygame.SRCALPHA)
            dim.fill((0, 0, 0, int(150 * (1 - clamp((k - 0.6) / 0.4, 0, 1)))))
            s.blit(dim, (0, 0))
            slide = int(220 * (1 - ease_out(k / 0.35)))
            self.ftext(f"ROUND {f.idx + 1}", 30, (255, 214, 90), (W // 2 - slide, 190), "center", 255, False)
            self.ftext(o["n"].upper(), 64, (255, 255, 255), (W // 2 + slide, 250), "center")
            self.txt(o["d"], 24, (210, 220, 240), (W // 2, 304), "center", sh=True)
            word = "READY?" if f.t > 0.6 else "FIGHT!"
            pop = 1 + 0.6 * max(0.0, 1 - ((0.6 - f.t) / 0.15 if f.t <= 0.6 else 1))
            self.ftext(word, int(96 * pop), (255, 255, 255) if word == "READY?" else (255, 120, 90), (W // 2, 400), "center")
        elif f.mode == "end":
            k = clamp(1 - f.t / 2.4, 0, 1)
            bar = int(46 * ease_out(k / 0.2))
            pygame.draw.rect(s, (0, 0, 0), (0, 0, W, bar))
            pygame.draw.rect(s, (0, 0, 0), (0, H - bar, W, bar))
            win = f.result == "win"
            self.ftext("K.O.!" if win else "YOU WERE K.O.'d", int(130 * (1 + 0.3 * max(0.0, 1 - k / 0.12))),
                       (255, 214, 90) if win else (255, 100, 90), (W // 2, 270), "center", int(255 * ease_out(k / 0.15)))

    def draw_fight(self):
        s, f = self.screen, self.fight
        if not getattr(self, "f_ready", False):
            self.fight_init()
        ox = f.ox
        self.fight_bg(f, ox)
        if f.phase:
            s.blit(glow_dot(260, (255, 50, 36), 0.2 + 0.08 * math.sin(self.t * 6)), (int(W // 2 + ox) - 260, 300 - 260))
        cx = W // 2 + ox
        s.blit(soft_shadow(300, 22, 11, 16, 150), (int(cx) - 166, 500))
        self.draw_opp(f)
        surf = self.opp_surf
        px, py, ang = cx - 280, 0, 0.0
        if f.hurt > 0:
            px += random.uniform(-6, 6) * (1 if self.cfg["shake"] else 0)
            py -= 4
        if f.mode == "end" and f.result == "win":                      # the knockout: he falls
            k = ease_out(clamp(1 - f.t / 2.4, 0, 1) / 0.7)
            ang, py = -38 * k, 120 * k
            surf = pygame.transform.rotozoom(surf, ang, 1.0)
            r = surf.get_rect(center=(int(cx), 330 + int(py)))
            surf.set_alpha(int(255 * (1 - clamp((1 - f.t / 2.4 - 0.7) / 0.3, 0, 1) * 0.6)))
            s.blit(surf, r)
        else:
            s.blit(surf, (int(px), int(py)))
        if f.ost == "windup" and not (f.mode == "end"):
            tx = {"hookL": cx - 160, "hookR": cx + 160}.get(f.move, cx)
            ty = 118 + math.sin(self.t * 18) * 3
            live = f.counter_live()
            col = (255, 214, 90) if live else (255, 86, 70)
            aa_circle(s, tx, ty, 26, col)
            aa_circle(s, tx, ty, 21, (24, 14, 20))
            self.txt("!!" if f.move == "heavy" else "!", 34, col, (tx, ty), "center", True)
        self.draw_fx()
        self.player_hands(f)
        s.blit(self.vignette, (0, 0))
        if f.flash > 0:
            ov = pygame.Surface((W, H), pygame.SRCALPHA)
            ov.fill((255, 20, 20, int(150 * f.flash / 0.25)))
            s.blit(ov, (0, 0))
        self.draw_fight_hud(f)

    def opp_gloves(self, f, cx, w):
        gl0, gr0 = (cx - w * 0.32, 245, 30), (cx + w * 0.32, 245, 30)
        sw = math.sin(self.t * 4) * 5
        gl, gr = (gl0[0], gl0[1] + sw, 30), (gr0[0], gr0[1] - sw, 30)
        m, st = f.move, f.ost
        if st == "windup":
            p = 1 - f.ot / f.wdur
            if m == "hookL":
                gl = (lerp(gl0[0], cx - w * 0.95, p), lerp(245, 200, p), 32)
            elif m == "hookR":
                gr = (lerp(gr0[0], cx + w * 0.95, p), lerp(245, 200, p), 32)
            elif m == "jab":
                gr = (lerp(gr0[0], cx + w * 0.5, p), lerp(245, 320, p), 32)
            else:
                gl = (lerp(gl0[0], cx - w * 0.5, p), lerp(245, 140, p), 34)
                gr = (lerp(gr0[0], cx + w * 0.5, p), lerp(245, 140, p), 34)
        elif st == "strike":
            q = clamp(1 - f.ot / f.STRIKE, 0, 1)
            if m == "hookL":
                gl = (lerp(cx - w * 0.95, cx + 10, q), lerp(200, 390, q), lerp(32, 80, q))
            elif m == "hookR":
                gr = (lerp(cx + w * 0.95, cx - 10, q), lerp(200, 390, q), lerp(32, 80, q))
            elif m == "jab":
                gr = (lerp(cx + w * 0.5, cx, q), lerp(320, 400, q), lerp(32, 80, q))
            else:
                gl = (lerp(cx - w * 0.5, cx - 30, q), lerp(140, 410, q), lerp(34, 88, q))
                gr = (lerp(cx + w * 0.5, cx + 30, q), lerp(140, 410, q), lerp(34, 88, q))
        elif st == "recover":
            gl, gr = (cx - w * 0.55, 400, 30), (cx + w * 0.55, 400, 30)
        elif st == "stunned":
            gl, gr = (cx - w * 0.6, 430 + sw, 30), (cx + w * 0.6, 430 - sw, 30)
        return gl, gr

    def draw_ending(self):
        s, S = self.screen, self.S
        st = S["stats"]
        s.blit(vgrad(W, H, (12, 14, 34), (44, 24, 64)), (0, 0))
        s.blit(glow_dot(320, (255, 200, 90), 0.28), (W // 2 - 320, -120))
        cols = ((255, 198, 70), (255, 102, 66), (72, 208, 124), (124, 150, 255), (255, 255, 255))
        for i in range(70):                                              # confetti
            x = (i * 137 + math.sin(self.t * 0.8 + i) * 30 + self.t * 6 * (1 + i % 3)) % W
            y = (self.t * 55 * (0.6 + (i % 5) * 0.2) + i * 53) % (H + 20) - 10
            pygame.draw.rect(s, cols[i % 5], (int(x), int(y), 6, 10 if i % 2 else 6))
        self.ftext("CHAMPION OF THE WORLD", 70 + int(2 * math.sin(self.t * 2)), (255, 210, 90), (W // 2, 78), "center")
        self.txt("You went from your mom's basement to the man who beat the machine.", 26, (222, 230, 250), (W // 2, 128), "center", sh=True)
        hero = self.card((W // 2 - 260, 160, 520, 104), (60, 52, 120), (32, 26, 74), 20, (160, 140, 255))
        self.txt("TOTAL PLAY TIME", 18, (176, 186, 228), (W // 2, hero.y + 12), "center")
        self.txt(hms(S["finish_s"] or S["play_s"]), 58, (255, 255, 255), (W // 2, hero.y + 62), "center", True, sh=True)
        deg = DEG[S["deg"] - 1] if S["deg"] else "None"
        cards = [("In-game days", S["day"]), ("Fights won", st["won"]), ("Fights lost", st["lost"]), ("Punches thrown", fmt(st["clicks"])),
                 ("Pass-outs", st["passouts"]), ("Degree", deg), ("Home", HOME[S["home"]][0]), ("Skill levels", sum(S["sk"].values()))]
        for i, (lab, val) in enumerate(cards):
            x, y = 70 + (i % 4) * 205, 292 + (i // 4) * 94
            self.card((x, y, 190, 80), (36, 44, 76), (22, 28, 52), 14, (70, 82, 120))
            self.txt(lab, 16, (143, 156, 188), (x + 95, y + 12), "midtop")
            v = str(val)
            self.txt(v, 28 if len(v) < 13 else 21, (255, 255, 255), (x + 95, y + 38), "midtop", True, sh=True)
        self.txt(f"Final Strength Power: {fmt(S['sp'])}", 24, (255, 198, 70), (W // 2, 494), "center", True, sh=True)
        al = 160 + int(80 * math.sin(self.t * 3))
        self.txt("Press any key to keep training (CLANKER-9000 will take a rematch)", 22, (200, 210, 235), (W // 2, 548), "center", True, alpha=al)

    def draw(self):
        m = self.mode
        if m == "train":
            self.draw_train()
        elif m == "fight":
            self.draw_fight()
        elif m == "skills":
            self.draw_skills()
        elif m in ("menu", "settings", "tutorial", "welcome"):
            self.draw_overlay_mode()
        else:
            self.draw_ending()
        if self.cfg["show_fps"]:
            self.txt(f"{self.clock.get_fps():.0f} FPS", 18, (120, 255, 120), (W - 8, H - 6), "bottomright")
        self.present()

    def run(self):
        while True:
            raw = self.clock.tick(self.cfg["fps_cap"]) / 1000
            self.real_dt = min(raw, 1.0)
            dt = min(raw, 0.05)
            for e in pygame.event.get():
                if e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
                    e = pygame.event.Event(e.type, {**e.dict, "pos": self.map_pos(e.pos)})
                self.handle(e)
            self.update(dt)
            self.draw()


if __name__ == "__main__":
    Game().run()
