#!/usr/bin/env python3
"""
PEON TO CHAMP  -  a 2D boxing incremental with Punch-Out style fights.

Setup:   pip install pygame
Run:     python peon_to_champ.py

TRAINING (clicker)         FIGHTING (Punch-Out style, you see from behind)
  Click the bag / SPACE      LEFT / RIGHT (or A / D)  dodge  (dodge AWAY from the punch)
  Click shop buttons         DOWN (or S) hold          block (reduces damage)
                             Z / X (or J / K)          left / right punch
                             ESC                       give up
Watch for the "!" tell. Punch in the last instant of a wind-up for a COUNTER (stun).
Punch right after an enemy whiffs for full damage.
"""
import json
import math
import os
import random
import sys

import pygame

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
LOC = [  # name, passive SP/sec, cost
    ("Dusty Basement", 0.5, 0),
    ("Cheapskate Gym", 4, 300),
    ("Neighborhood Boxing Gym", 30, 2500),
    ("Rooftop Ring", 200, 20000),
    ("Pro Arena", 1500, 150000),
    ("The Dojo", 10000, 1200000),
]
STUDENT_PS = 600
RANKS = ["Peon", "Rookie", "Scrapper", "Brawler", "Contender", "Veteran",
         "Ring Legend", "Champ", "Machine Breaker"]

ALL = ["jab", "hookL", "hookR"]
OPP = [
    dict(n="Street Scrapper", d="Picks fights outside corner stores.", p=100, atk=8,
         wind=0.95, idle=(0.9, 1.5), moves=ALL, combo=0.0,
         look=dict(kind="tank", skin=(224, 172, 125), shirt=(190, 190, 190), pants=(60, 70, 110),
                   glove=(200, 50, 50), w=110, hr=40)),
    dict(n="Alley Gang Thug", d="Brought three friends. You face one.", p=600, atk=10,
         wind=0.85, idle=(0.8, 1.3), moves=ALL, combo=0.15,
         look=dict(kind="bandana", skin=(170, 120, 85), shirt=(90, 40, 120), pants=(30, 30, 40),
                   glove=(40, 40, 40), w=120, hr=42)),
    dict(n="Biker Brute", d="Leather vest, chain wallet, bad attitude.", p=3500, atk=13,
         wind=0.75, idle=(0.8, 1.2), moves=ALL + ["heavy"], combo=0.2,
         look=dict(kind="helmet", skin=(210, 160, 120), shirt=(28, 28, 28), pants=(45, 50, 70),
                   glove=(30, 30, 30), w=150, hr=44)),
    dict(n="Scrawny Eddie", d="Looks like an underdog. Hits like a truck.", p=18000, atk=15,
         wind=0.6, idle=(0.5, 1.0), moves=ALL, combo=0.35,
         look=dict(kind="glasses", skin=(240, 200, 170), shirt=(230, 230, 230), pants=(120, 120, 140),
                   glove=(60, 120, 200), w=80, hr=36)),
    dict(n="Mountain Marcus", d="Every muscle has its own muscle.", p=90000, atk=18,
         wind=0.65, idle=(0.7, 1.1), moves=ALL + ["heavy"], combo=0.2,
         look=dict(kind="buff", skin=(200, 140, 100), shirt=None, pants=(200, 60, 40),
                   glove=(240, 240, 240), w=190, hr=40)),
    dict(n="The Gang Boss", d="Nobody has ever seen him lose.", p=450000, atk=20,
         wind=0.55, idle=(0.6, 1.0), moves=ALL + ["heavy"], combo=0.35,
         look=dict(kind="suit", skin=(210, 160, 120), shirt=(30, 30, 40), pants=(30, 30, 40),
                   glove=(20, 20, 20), w=140, hr=42)),
    dict(n="Reigning Champ", d="Undefeated for twelve years.", p=2500000, atk=23,
         wind=0.5, idle=(0.5, 0.9), moves=ALL + ["heavy"], combo=0.4,
         look=dict(kind="champ", skin=(160, 110, 80), shirt=None, pants=(230, 190, 50),
                   glove=(230, 190, 50), w=150, hr=42)),
    dict(n="CLANKER-9000", d="Calculates your every move. No mercy.", p=15000000, atk=28,
         wind=0.42, idle=(0.4, 0.8), moves=ALL + ["heavy"], combo=0.5,
         look=dict(kind="robot", skin=None, shirt=(120, 125, 135), pants=(80, 85, 95),
                   glove=(200, 40, 40), w=170, hr=44)),
]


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
class Fight:
    STRIKE = 0.22

    def __init__(self, idx, sp):
        self.idx = idx
        self.o = OPP[idx]
        r = max(sp, 1) / self.o["p"]
        self.r = r
        self.dealt = 7 * clamp(math.sqrt(r), 0.4, 2.5)
        self.taken = self.o["atk"] * clamp(1 / math.sqrt(r), 0.55, 1.9)
        self.maxhp = 100 + 12 * idx
        self.hp = self.maxhp
        self.php = 100.0
        self.mode = "intro"       # intro / fight / end
        self.t = 1.6
        self.result = None
        self.ost = "idle"         # idle / windup / strike / recover / stunned
        self.ot = random.uniform(*self.o["idle"]) + 0.5
        self.move = "jab"
        self.wdur = 1.0
        self.checked = False
        self.combo = 0
        self.pos = 0
        self.dodge_t = 0.0
        self.dodge_cd = 0.0
        self.block = False
        self.cool = 0.0
        self.pL = 0.0
        self.pR = 0.0
        self.ox = 0.0
        self.msg = ""
        self.msg_t = 0.0
        self.hurt = 0.0           # opponent hit-flash
        self.flash = 0.0          # player hit-flash
        self.anim = 0.0

    # --- helpers
    def say(self, text, t=0.7):
        self.msg, self.msg_t = text, t

    def counter_window(self):
        return min(0.28, self.wdur * 0.55)

    def start_windup(self, fast=False):
        self.move = random.choice(self.o["moves"])
        self.wdur = self.o["wind"] * (1.3 if self.move == "heavy" else 1.0) * (0.8 if fast else 1.0)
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
        if self.dodge_t <= 0 and self.dodge_cd <= 0 and not self.block:
            self.pos, self.dodge_t = d, 0.4

    def punch(self, side):
        if self.cool > 0 or self.pos != 0 or self.block:
            return
        self.cool = 0.28
        if side == "L":
            self.pL = 0.18
        else:
            self.pR = 0.18
        mult = {"idle": 0.25, "windup": 0.4, "strike": 0.3, "recover": 1.0, "stunned": 1.8}[self.ost]
        if self.ost == "windup" and self.ot <= self.counter_window():
            mult = 2.2
            self.ost, self.ot = "stunned", 1.3
            self.say("COUNTER!", 0.9)
        elif mult >= 1.0:
            self.say("OPEN!" if self.ost == "recover" else "STUNNED!", 0.5)
        self.hp -= self.dealt * mult
        self.hurt = 0.15
        if self.hp <= 0:
            self.hp = 0
            self.finish("win")

    def finish(self, res):
        self.mode, self.result, self.t = "end", res, 2.4

    # --- update
    def update(self, dt, block_held):
        self.anim += dt
        self.msg_t = max(0, self.msg_t - dt)
        self.hurt = max(0, self.hurt - dt)
        self.flash = max(0, self.flash - dt)
        self.pL = max(0, self.pL - dt)
        self.pR = max(0, self.pR - dt)
        target = -self.pos * 80
        self.ox += (target - self.ox) * min(1, dt * 14)

        if self.mode == "intro":
            self.t -= dt
            if self.t <= 0:
                self.mode = "fight"
            return None
        if self.mode == "end":
            self.t -= dt
            return self.result if self.t <= 0 else None

        self.block = bool(block_held) and self.dodge_t <= 0
        self.cool = max(0, self.cool - dt)
        self.dodge_cd = max(0, self.dodge_cd - dt)
        if self.dodge_t > 0:
            self.dodge_t -= dt
            if self.dodge_t <= 0:
                self.pos, self.dodge_cd = 0, 0.12

        self.ot -= dt
        if self.ost == "idle" and self.ot <= 0:
            self.start_windup()
        elif self.ost == "windup" and self.ot <= 0:
            self.ost, self.ot, self.checked = "strike", self.STRIKE, False
        elif self.ost == "strike":
            if not self.checked and self.ot <= self.STRIKE / 2:
                self.checked = True
                self.resolve_hit()
                if self.mode == "end":
                    return None
            if self.ot <= 0:
                if self.combo > 0:
                    self.combo -= 1
                    self.start_windup(fast=True)
                else:
                    self.ost, self.ot = "recover", 0.7
        elif self.ost in ("recover", "stunned") and self.ot <= 0:
            self.ost, self.ot = "idle", random.uniform(*self.o["idle"])
        return None

    def resolve_hit(self):
        m, p = self.move, self.pos
        evaded = (m == "hookL" and p == 1) or (m == "hookR" and p == -1) or (m in ("jab", "heavy") and p != 0)
        if evaded:
            self.say("DODGE!", 0.5)
            self.combo = 0
            self.ost, self.ot = "recover", 1.0
            return
        dmg = self.taken * {"jab": 0.8, "hookL": 1.0, "hookR": 1.0, "heavy": 1.7}[m]
        if self.block:
            dmg *= 0.5 if m == "heavy" else 0.25
            self.say("BLOCKED", 0.4)
        else:
            self.flash = 0.25
        self.php -= dmg
        if self.php <= 0:
            self.php = 0
            self.finish("lose")
        else:
            if random.random() < self.o["combo"]:
                self.combo = 1
            else:
                self.combo = 0


# ----------------------------------------------------------------- the game
class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((W, H))
        pygame.display.set_caption("Peon to Champ")
        self.clock = pygame.time.Clock()
        self.fonts = {}
        self.S = dict(sp=0.0, lvl=0, reg=0, loc=0, stu=0, wins=0)
        self.load()
        self.mode = "train"       # train / fight / ending
        self.fight = None
        self.pops = []
        self.bag_ang = 0.0
        self.bag_v = 0.0
        self.t = 0.0
        self.banner = ("", 0.0)
        self.buttons = []
        rnd = random.Random(7)
        self.stars = [(rnd.randint(0, 580), rnd.randint(0, 230), rnd.randint(1, 2)) for _ in range(60)]
        self.crowd = [(rnd.randint(0, W), 250 + r * 26 + rnd.randint(-4, 4), rnd.randint(40, 110))
                      for r in range(5) for _ in range(34)]
        self.saved_at = 0.0

    # --- save / load
    def load(self):
        try:
            with open(SAVE) as f:
                self.S.update(json.load(f))
        except Exception:
            pass

    def save(self):
        try:
            with open(SAVE, "w") as f:
                json.dump(self.S, f)
        except Exception:
            pass

    # --- numbers
    def mult(self):
        return 1.15 ** self.S["wins"]

    def click_val(self):
        return math.floor(1.12 ** self.S["lvl"] * (1 + self.S["lvl"] * 0.5)) * self.mult()

    def passive(self):
        S = self.S
        return (LOC[S["loc"]][1] + S["stu"] * STUDENT_PS) * (1 + 0.1 * S["reg"]) * self.mult()

    def costs(self):
        S = self.S
        return dict(lvl=math.floor(15 * 1.35 ** S["lvl"]), reg=math.floor(100 * 1.6 ** S["reg"]),
                    stu=math.floor(30000 * 1.15 ** S["stu"]),
                    loc=LOC[S["loc"] + 1][2] if S["loc"] + 1 < len(LOC) else None)

    def opp_idx(self):
        return min(self.S["wins"], len(OPP) - 1)

    # --- text helper
    def txt(self, s, size, color, pos, anchor="topleft", bold=False):
        key = (size, bold)
        if key not in self.fonts:
            f = pygame.font.Font(None, size)
            f.set_bold(bold)
            self.fonts[key] = f
        img = self.fonts[key].render(s, True, color)
        r = img.get_rect()
        setattr(r, anchor, pos)
        self.screen.blit(img, r)
        return r

    # --- events
    def click_bag(self, pos=None):
        v = self.click_val()
        self.S["sp"] += v
        self.bag_v += random.choice((-1, 1)) * 230
        x, y = pos if pos else (280, 330)
        self.pops.append([f"+{fmt(v)}", x + random.randint(-20, 20), y - 20, 0.9])

    def handle(self, e):
        if e.type == pygame.QUIT:
            self.save()
            pygame.quit()
            sys.exit()
        if self.mode == "train":
            if e.type == pygame.KEYDOWN and e.key == pygame.K_SPACE:
                self.click_bag()
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if self.bag_rect().collidepoint(e.pos):
                    self.click_bag(e.pos)
                for rect, act in self.buttons:
                    if rect.collidepoint(e.pos):
                        self.do(act)
        elif self.mode == "fight":
            if e.type == pygame.KEYDOWN:
                self.fight.key(e.key)
        elif self.mode == "ending":
            if e.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                self.mode = "train"

    def do(self, act):
        S, c = self.S, self.costs()
        if act == "fight":
            self.fight = Fight(self.opp_idx(), S["sp"])
            self.mode = "fight"
            return
        cost = c.get(act)
        if cost is None or S["sp"] < cost:
            return
        S["sp"] -= cost
        if act == "loc":
            S["loc"] += 1
        else:
            S[act] += 1
        self.save()

    # --- update
    def update(self, dt):
        self.t += dt
        self.S["sp"] += self.passive() * dt
        self.banner = (self.banner[0], max(0, self.banner[1] - dt))
        self.bag_v += (-60 * self.bag_ang - 4 * self.bag_v) * dt
        self.bag_ang += self.bag_v * dt
        for p in self.pops:
            p[2] -= 60 * dt
            p[3] -= dt
        self.pops = [p for p in self.pops if p[3] > 0]
        if self.mode == "fight":
            held = pygame.key.get_pressed()
            blk = held[pygame.K_DOWN] or held[pygame.K_s]
            res = self.fight.update(dt, blk)
            if res:
                self.end_fight(res)
        if self.t - self.saved_at > 5:
            self.saved_at = self.t
            self.save()

    def end_fight(self, res):
        S = self.S
        if res == "win":
            if self.fight.idx == S["wins"]:
                S["wins"] += 1
                self.banner = (f"VICTORY over {self.fight.o['n']}!  All gains now x{self.mult():.2f}", 4.0)
                if S["wins"] >= len(OPP):
                    self.mode = "ending"
                    self.save()
                    return
            else:
                self.banner = ("Rematch won!", 3.0)
        else:
            self.banner = ("You got knocked out. Train up and come back!", 4.0)
        self.mode = "train"
        self.save()

    # ----------------------------------------------------------- drawing: train
    def bag_rect(self):
        return pygame.Rect(205, 150, 150, 330)

    def draw_bag(self):
        pivot = pygame.math.Vector2(280, 90)
        surf = pygame.Surface((140, 300), pygame.SRCALPHA)
        pygame.draw.line(surf, (150, 150, 150), (70, 0), (70, 90), 4)
        pygame.draw.rect(surf, (190, 60, 35), (15, 90, 110, 190), border_radius=34)
        pygame.draw.rect(surf, (225, 95, 60), (28, 100, 24, 165), border_radius=12)
        pygame.draw.rect(surf, (110, 28, 14), (15, 90, 110, 190), 4, border_radius=34)
        pygame.draw.rect(surf, (110, 28, 14), (15, 150, 110, 8))
        pygame.draw.rect(surf, (110, 28, 14), (15, 215, 110, 8))
        rot = pygame.transform.rotate(surf, self.bag_ang)
        off = pygame.math.Vector2(0, 150).rotate(-self.bag_ang)
        self.screen.blit(rot, rot.get_rect(center=pivot + off))

    def scene(self, loc):
        s, t = self.screen, self.t
        if loc == 0:  # basement
            s.fill((40, 38, 42))
            pygame.draw.rect(s, (58, 54, 52), (0, 480, 580, 120))
            pygame.draw.rect(s, (92, 92, 98), (0, 40, 580, 18))
            pygame.draw.rect(s, (92, 92, 98), (60, 40, 16, 200))
            pygame.draw.line(s, (80, 80, 80), (440, 58), (440, 110), 2)
            pygame.draw.circle(s, (120, 105, 60), (440, 120), 38)
            pygame.draw.circle(s, (250, 230, 150), (440, 120), 14)
        elif loc == 1:  # cheapskate gym
            s.fill((62, 82, 68))
            pygame.draw.rect(s, (84, 72, 60), (0, 480, 580, 120))
            pygame.draw.rect(s, (140, 170, 180), (400, 110, 130, 220))
            pygame.draw.lines(s, (70, 90, 100), False, [(440, 110), (460, 200), (430, 260), (470, 330)], 3)
            for i in range(3):
                pygame.draw.rect(s, (60, 60, 60), (30 + i * 50, 450, 36, 10))
                pygame.draw.circle(s, (40, 40, 40), (30 + i * 50, 455), 14)
                pygame.draw.circle(s, (40, 40, 40), (66 + i * 50, 455), 14)
            self.txt("GYM", 40, (200, 180, 80), (60, 60), bold=True)
        elif loc == 2:  # boxing gym
            s.fill((112, 52, 44))
            for y in range(0, 480, 24):
                pygame.draw.line(s, (80, 36, 30), (0, y), (580, y), 2)
                for x in range((y // 24 % 2) * 30, 580, 60):
                    pygame.draw.line(s, (80, 36, 30), (x, y), (x, y + 24), 2)
            pygame.draw.rect(s, (70, 60, 56), (0, 480, 580, 120))
            for i in range(3):
                pygame.draw.line(s, (230, 230, 230), (30, 390 + i * 26), (170, 380 + i * 26), 4)
            self.txt("BOXING CLUB", 40, (240, 210, 120), (330, 50), bold=True)
        elif loc == 3:  # rooftop
            s.fill((14, 16, 40))
            for x, y, r in self.stars:
                pygame.draw.circle(s, (230, 230, 255), (x, y), r)
            for i in range(9):
                h = 90 + (i * 53) % 130
                pygame.draw.rect(s, (24, 24, 52), (i * 66, 480 - h, 60, h))
            pygame.draw.rect(s, (50, 50, 56), (0, 480, 580, 120))
            for i in range(3):
                pygame.draw.line(s, (220, 60, 60), (20, 400 + i * 22), (160, 390 + i * 22), 4)
        elif loc == 4:  # pro arena
            s.fill((18, 14, 26))
            for x, y, b in self.crowd:
                if x < 580:
                    pygame.draw.circle(s, (b, b // 2, b // 2), (x, y - 100), 10)
            pygame.draw.rect(s, (40, 30, 50), (0, 480, 580, 120))
            for x in (120, 440):
                pygame.draw.polygon(s, (60, 60, 50), [(x, 0), (x - 90, 480), (x + 90, 480)])
        else:  # dojo
            s.fill((224, 202, 160))
            for x in range(0, 580, 96):
                pygame.draw.rect(s, (120, 80, 50), (x, 0, 6, 480))
            for y in (120, 240, 360):
                pygame.draw.line(s, (120, 80, 50), (0, y), (580, y), 4)
            pygame.draw.rect(s, (160, 110, 70), (0, 480, 580, 120))
            for y in range(480, 600, 24):
                pygame.draw.line(s, (130, 86, 52), (0, y), (580, y), 2)
            self.txt("DOJO", 48, (150, 40, 40), (400, 40), bold=True)
            n = min(self.S["stu"], 14)
            for i in range(n):
                x = 40 + (i % 7) * 78 + (i // 7) * 30
                y = 530 + (i // 7) * 40 - 20
                ph = math.sin(t * 6 + i)
                pygame.draw.circle(s, (240, 220, 190), (x, y - 34), 9)
                pygame.draw.line(s, (250, 250, 250), (x, y - 25), (x, y), 6)
                pygame.draw.line(s, (250, 250, 250), (x, y - 20), (x + 14 + ph * 10, y - 22), 4)

    def draw_train(self):
        s, S = self.screen, self.S
        self.scene(S["loc"])
        self.draw_bag()
        for p in self.pops:
            self.txt(p[0], 34, (255, 210, 60), (int(p[1]), int(p[2])), "center", True)
        # ladder
        for i, o in enumerate(OPP):
            col = (88, 194, 107) if i < S["wins"] else (255, 210, 60) if i == S["wins"] else (70, 70, 70)
            pygame.draw.circle(s, col, (24 + i * 28, 24), 11)
        self.txt("Rank: " + RANKS[min(S["wins"], len(RANKS) - 1)], 30, (255, 255, 255), (20, 46), bold=True)
        self.txt("Click the bag (or SPACE)  +" + fmt(self.click_val()), 26, (255, 255, 255), (280, 500), "midtop")
        self.txt(LOC[S["loc"]][0], 26, (255, 255, 255), (20, 570))
        if self.banner[1] > 0:
            self.txt(self.banner[0], 30, (255, 220, 90), (290, 96), "center", True)
        # panel
        pygame.draw.rect(s, (24, 20, 18), (580, 0, 380, 600))
        pygame.draw.line(s, (80, 66, 56), (580, 0), (580, 600), 2)
        self.txt("STRENGTH POINTS", 22, (162, 145, 127), (600, 14))
        self.txt(fmt(S["sp"]), 52, (242, 182, 50), (600, 34), bold=True)
        self.txt(f"{fmt(self.passive())}/sec   fight bonus x{self.mult():.2f}", 24, (162, 145, 127), (600, 88))
        c = self.costs()
        items = []
        nxt = S["loc"] + 1
        if nxt < len(LOC):
            items.append(("Move to: " + LOC[nxt][0], f"+{fmt(LOC[nxt][1])} SP/sec", c["loc"], "loc"))
        else:
            items.append(("Best training ground", "You own the Dojo", None, "none"))
        items.append(("Hand Wraps & Gloves", f"Lv {S['lvl']}  stronger punches", c["lvl"], "lvl"))
        items.append(("Training Regimen", f"Lv {S['reg']}  +10% passive each", c["reg"], "reg"))
        if S["loc"] >= 5:
            items.append(("Recruit Student", f"{S['stu']} in dojo  +{STUDENT_PS}/sec each", c["stu"], "stu"))
        else:
            items.append(("Recruit Student", "Unlocks in The Dojo", None, "none"))
        self.buttons = []
        for i, (title, sub, cost, act) in enumerate(items):
            r = pygame.Rect(600, 122 + i * 70, 340, 62)
            ok = cost is not None and S["sp"] >= cost
            pygame.draw.rect(s, (232, 80, 47) if ok else (58, 49, 43), r, border_radius=8)
            fg = (255, 255, 255) if ok else (125, 111, 98)
            self.txt(title, 26, fg, (r.x + 12, r.y + 8), bold=True)
            self.txt(sub, 21, fg, (r.x + 12, r.y + 36))
            self.txt(fmt(cost) if cost is not None else "--", 26, fg, (r.right - 12, r.y + 8), "topright", True)
            self.buttons.append((r, act))
        o = OPP[self.opp_idx()]
        ratio = S["sp"] / o["p"]
        odds = ("You're the favorite" if ratio >= 2 else "Even fight" if ratio >= 1
                else "Risky" if ratio >= 0.5 else "Not ready yet")
        r = pygame.Rect(600, 412, 340, 112)
        pulse = 180 + int(50 * math.sin(self.t * 4))
        pygame.draw.rect(s, (pulse, 40, 30), r, border_radius=10)
        self.txt("FIGHT!", 34, (255, 255, 255), (r.x + 14, r.y + 8), bold=True)
        self.txt(o["n"], 28, (255, 235, 200), (r.x + 14, r.y + 44), bold=True)
        self.txt(f"Power {fmt(o['p'])}  -  {odds}", 22, (255, 220, 200), (r.x + 14, r.y + 76))
        self.buttons.append((r, "fight"))
        self.txt(o["d"], 20, (162, 145, 127), (600, 536))

    # ----------------------------------------------------------- drawing: fight
    def draw_glove(self, x, y, r, col, flash=False):
        s = self.screen
        pygame.draw.circle(s, (255, 255, 120) if flash else col, (int(x), int(y)), int(r))
        pygame.draw.circle(s, (20, 20, 20), (int(x), int(y)), int(r), 3)
        pygame.draw.circle(s, (255, 255, 255), (int(x - r * 0.3), int(y - r * 0.3)), max(2, int(r * 0.2)))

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

    def draw_opp(self, f, ox):
        s, o = self.screen, f.o
        L = o["look"]
        w, hr, kind = L["w"], L["hr"], L["kind"]
        cx = W // 2 + ox
        if f.hurt > 0:
            cx += random.randint(-6, 6)
        skin = L["skin"] or (150, 155, 165)
        robot = kind == "robot"
        stun = f.ost == "stunned"
        hy = 195 + (14 if stun else 0)
        hx = cx + (math.sin(self.t * 9) * 8 if stun else 0)
        # legs, shorts, torso
        for dx in (-0.32, 0.12):
            pygame.draw.rect(s, skin, (cx + w * dx, 500, w * 0.2, 80))
        pygame.draw.rect(s, L["pants"], (cx - w / 2 + 6, 428, w - 12, 82), border_radius=10)
        pygame.draw.rect(s, L["shirt"] or skin, (cx - w / 2, 250, w, 190), border_radius=22)
        if L["shirt"] is None:
            for dy in (300, 340, 380):
                pygame.draw.line(s, (0, 0, 0), (cx - w * 0.2, dy), (cx + w * 0.2, dy), 2)
            pygame.draw.line(s, (0, 0, 0), (cx, 280), (cx, 420), 2)
        if kind == "champ":
            pygame.draw.rect(s, (240, 200, 60), (cx - w / 2, 425, w, 22))
            pygame.draw.circle(s, (255, 90, 90), (int(cx), 436), 9)
        if kind == "suit":
            pygame.draw.polygon(s, (170, 30, 30), [(cx, 262), (cx - 10, 290), (cx, 380), (cx + 10, 290)])
        if kind == "helmet":
            pygame.draw.line(s, (200, 200, 200), (cx - w / 2 + 14, 260), (cx - w / 2 + 14, 420), 4)
        if robot:
            for rx in (-0.35, 0.35):
                for ry in (280, 340, 400):
                    pygame.draw.circle(s, (60, 62, 70), (int(cx + w * rx), ry), 5)
            pygame.draw.rect(s, (60, 200, 255), (cx - 24, 320, 48, 28), border_radius=6)
        # gloves + arms
        gl, gr = self.opp_gloves(f, cx, w)
        armcol = skin
        for sh, g in (((cx - w / 2 + 6, 278), gl), ((cx + w / 2 - 6, 278), gr)):
            pygame.draw.line(s, armcol, sh, (g[0], g[1]), 20 if kind != "buff" else 34)
        if kind == "buff":
            for sx in (-1, 1):
                pygame.draw.circle(s, skin, (int(cx + sx * (w / 2 + 4)), 285), 30)
        # head
        pygame.draw.circle(s, skin, (int(hx), hy), hr)
        ey = hy - 4
        for sx in (-1, 1):
            ex = hx + sx * hr * 0.38
            if stun:
                pygame.draw.line(s, (0, 0, 0), (ex - 5, ey - 5), (ex + 5, ey + 5), 3)
                pygame.draw.line(s, (0, 0, 0), (ex - 5, ey + 5), (ex + 5, ey - 5), 3)
            elif not robot:
                pygame.draw.circle(s, (20, 20, 20), (int(ex), ey), 4)
        mouth = pygame.Rect(hx - 10, hy + hr * 0.45, 20, 10)
        if stun:
            pygame.draw.ellipse(s, (60, 10, 10), mouth)
        elif not robot:
            pygame.draw.line(s, (60, 20, 20), (mouth.x, mouth.y + 4), (mouth.right, mouth.y + 4), 3)
        if kind == "tank":
            pygame.draw.arc(s, (90, 55, 30), (hx - hr, hy - hr, hr * 2, hr * 2), 0.2, 2.9, 14)
        elif kind == "bandana":
            pygame.draw.rect(s, (200, 40, 40), (hx - hr, hy - hr * 0.7, hr * 2, 12))
            pygame.draw.polygon(s, (200, 40, 40), [(hx + hr, hy - hr * 0.7), (hx + hr + 22, hy - hr * 0.5), (hx + hr, hy - hr * 0.3)])
        elif kind == "helmet":
            pygame.draw.arc(s, (25, 25, 25), (hx - hr - 4, hy - hr - 4, hr * 2 + 8, hr * 2 + 8), 0, math.pi, 18)
            pygame.draw.rect(s, (30, 30, 30), (hx - hr * 0.8, hy - 14, hr * 1.6, 12))
            pygame.draw.arc(s, (50, 30, 20), (hx - hr * 0.7, hy, hr * 1.4, hr), math.pi, 2 * math.pi, 12)
        elif kind == "glasses":
            for sx in (-1, 1):
                pygame.draw.circle(s, (30, 30, 30), (int(hx + sx * hr * 0.38), ey), 11, 3)
            pygame.draw.line(s, (30, 30, 30), (hx - 6, ey), (hx + 6, ey), 3)
            pygame.draw.arc(s, (110, 70, 40), (hx - hr, hy - hr, hr * 2, hr * 2), 0.5, 2.7, 6)
        elif kind == "suit":
            pygame.draw.rect(s, (25, 25, 30), (hx - hr * 0.95, hy - hr * 0.8, hr * 1.9, 8))
            pygame.draw.rect(s, (25, 25, 30), (hx - hr * 0.6, hy - hr * 1.3, hr * 1.2, hr * 0.6))
            pygame.draw.rect(s, (10, 10, 10), (hx - hr * 0.8, ey - 6, hr * 1.6, 12))
        elif kind == "champ":
            pygame.draw.rect(s, (240, 200, 60), (hx - hr, hy - hr * 0.6, hr * 2, 8))
        elif robot:
            pygame.draw.rect(s, (120, 125, 135), (hx - hr, hy - hr, hr * 2, hr * 2), border_radius=8)
            pygame.draw.rect(s, (30, 30, 36), (hx - hr * 0.8, ey - 10, hr * 1.6, 20), border_radius=6)
            pygame.draw.circle(s, (255, 40, 40), (int(hx + math.sin(self.t * 3) * hr * 0.5), ey), 8)
            pygame.draw.line(s, (150, 150, 150), (hx, hy - hr), (hx, hy - hr - 22), 4)
            pygame.draw.circle(s, (255, 60, 60), (int(hx), hy - hr - 24), 6)
        elif kind == "buff":
            pygame.draw.rect(s, (30, 30, 30), (hx - hr * 0.7, hy + hr * 0.3, hr * 1.4, 6))
        # stun stars
        if stun:
            for i in range(3):
                a = self.t * 5 + i * 2.1
                pygame.draw.circle(s, (255, 230, 60), (int(hx + math.cos(a) * 50), int(hy - hr - 14 + math.sin(a) * 10)), 7)
        # gloves on top
        flash = f.ost == "windup" and f.ot <= f.counter_window() and int(self.t * 20) % 2 == 0
        for g in (gl, gr):
            self.draw_glove(g[0], g[1], g[2], L["glove"], flash)
        # telegraph "!"
        if f.ost == "windup":
            tx = {"hookL": cx - w * 0.95, "hookR": cx + w * 0.95}.get(f.move, cx)
            self.txt("!!" if f.move == "heavy" else "!", 70, (255, 60, 40), (tx, 100), "center", True)

    def draw_fight(self):
        s, f = self.screen, self.fight
        ox = f.ox
        s.fill((16, 12, 22))
        for x, y, b in self.crowd:
            pygame.draw.circle(s, (b // 2, b // 3, b), (int(x + ox * 0.3), y - 60), 11)
        pygame.draw.rect(s, (70, 40, 40), (0, 470, W, 130))
        pygame.draw.polygon(s, (60, 50, 90), [(0, 600), (W, 600), (W - 120, 430), (120, 430)])
        for i in range(3):
            y = 300 + i * 40
            pygame.draw.line(s, (220, 60, 60), (60 + ox, y), (W - 60 + ox, y), 6)
        for x in (60, W - 60):
            pygame.draw.rect(s, (50, 50, 70), (x + ox - 6, 280, 12, 170))
        self.draw_opp(f, ox)
        # player gloves
        base = (W // 2 - 150, 560), (W // 2 + 150, 560)
        for side, (bx, by) in zip("LR", base):
            t = f.pL if side == "L" else f.pR
            if f.block:
                gx, gy, gr = W // 2 + (-70 if side == "L" else 70), 450, 62
            elif t > 0:
                k = math.sin(math.pi * (1 - t / 0.18))
                tx = W // 2 + (-40 if side == "L" else 40)
                gx, gy, gr = lerp(bx, tx, k), lerp(by, 320, k), lerp(78, 48, k)
            else:
                gx, gy, gr = bx, by, 78
            pygame.draw.line(s, (220, 170, 130), (bx, 620), (gx, gy), 36)
            self.draw_glove(gx, gy, gr, (220, 40, 40))
        if f.flash > 0:
            ov = pygame.Surface((W, H), pygame.SRCALPHA)
            ov.fill((255, 0, 0, int(160 * f.flash / 0.25)))
            s.blit(ov, (0, 0))
        # HUD
        self.txt(f.o["n"], 30, (255, 255, 255), (20, 12), bold=True)
        pygame.draw.rect(s, (60, 20, 20), (20, 44, 360, 18))
        pygame.draw.rect(s, (230, 70, 50), (20, 44, 360 * f.hp / f.maxhp, 18))
        self.txt("YOU", 30, (255, 255, 255), (20, 552), bold=True)
        pygame.draw.rect(s, (20, 50, 20), (80, 556, 300, 18))
        pygame.draw.rect(s, (88, 194, 107), (80, 556, 300 * f.php / 100, 18))
        hint = "<- -> dodge   DOWN block   Z / X punch   ESC quit"
        self.txt(hint, 22, (190, 180, 170), (W - 14, 14), "topright")
        if f.msg_t > 0:
            self.txt(f.msg, 56, (255, 230, 80), (W // 2, 70), "center", True)
        if f.mode == "intro":
            self.txt("READY?" if f.t > 0.6 else "FIGHT!", 110, (255, 255, 255), (W // 2, 300), "center", True)
        elif f.mode == "end":
            txt = "K.O.!" if f.result == "win" else "YOU WERE K.O.'d"
            self.txt(txt, 120, (255, 80, 60), (W // 2, 300), "center", True)

    def draw_ending(self):
        s = self.screen
        s.fill((10, 8, 14))
        self.txt("CHAMPION OF THE WORLD", 76, (242, 182, 50), (W // 2, 200), "center", True)
        self.txt("You went from basement peon to the man who beat the machine.", 32, (255, 255, 255), (W // 2, 290), "center")
        self.txt(f"Final strength: {fmt(self.S['sp'])} SP", 30, (162, 145, 127), (W // 2, 340), "center")
        self.txt("Press any key to keep training (CLANKER-9000 will take a rematch)", 24, (162, 145, 127), (W // 2, 420), "center")

    def draw(self):
        if self.mode == "train":
            self.draw_train()
        elif self.mode == "fight":
            self.draw_fight()
        else:
            self.draw_ending()
        pygame.display.flip()

    def run(self):
        while True:
            dt = min(self.clock.tick(FPS) / 1000, 0.05)
            for e in pygame.event.get():
                self.handle(e)
            self.update(dt)
            self.draw()


if __name__ == "__main__":
    Game().run()
