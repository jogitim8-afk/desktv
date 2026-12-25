"""Sparky's little films. Each is draw(pen, t, length) for a time t within the scene."""
import datetime
import math
import random

from .draw import H, INK, ORANGE, W, WHITE, star
from .sparky import blink, bubble, drop, ease, spark_stars, sparky

GROUND = 204
YELLOW = (255, 214, 70)


def room(pen, wall, floor, ground=GROUND - 8):
    pen.rect((-5, -5, W + 5, H + 5), wall)
    pen.rect((-5, ground, W + 5, H + 5), floor)
    pen.line([(-5, ground), (W + 5, ground)], INK, 2.5)


def shadow(pen, x, ground, r, colour):
    pen.ellipse(x, ground + 3, r, r * 0.17, colour)


def typing(pen, t, length):
    room(pen, (108, 190, 186), (196, 140, 100))
    pen.rect((214, 30, 290, 98), (46, 74, 120), INK, 3, 4)            # a window
    pen.ellipse(273, 48, 9, 9, (250, 236, 170))
    pen.line([(252, 30), (252, 98)], INK, 2.5)
    done = t > length - 2.8
    key = int(t * 10) % 2
    jit = 0 if done else key * 2
    hands = None if done else ((112, 172 + jit * 5), (208, 182 - jit * 5))
    sparky(pen, 160, 196 + jit, 46, squash=0.04 * jit, lift=8 if done else 0,
           eyes="wide" if done else ("closed" if blink(t) else "open"),
           mouth="open" if done else "flat", look=(0, 0.9), hands=hands)
    pen.rect((40, 190, 280, 204), (146, 92, 70), INK, 3, 4)           # desk
    for x in (58, 262):
        pen.line([(x, 204), (x, 236)], INK, 9)
    pen.poly([(124, 160), (196, 160), (190, 192), (130, 192)], (92, 98, 120), INK, 3)  # laptop
    pen.ellipse(160, 175, 6, 6, ORANGE if key else YELLOW)
    pen.rect((118, 188, 202, 194), (140, 146, 168), INK, 2.5, 2)
    pen.rect((230, 168, 250, 190), (232, 92, 88), INK, 2.5, 3)        # mug
    pen.arc(251, 178, 7, 7, 270, 90, INK, 2.5)
    if done:
        bubble(pen, 92, 48, "it works?!", 20, (122, 100))
        for i in range(10):
            a = i / 10 * math.tau
            d = 62 + (t * 40) % 20
            pen.line([(160 + math.cos(a) * d, 136 + math.sin(a) * d * 0.8),
                      (160 + math.cos(a) * (d + 9), 136 + math.sin(a) * (d + 9) * 0.8)],
                     YELLOW, 4)
    else:
        for i, sign in enumerate(("{ }", ";", "< />", "( )", "=>")):
            u = (t * 0.8 + i * 0.2) % 1
            side = -1 if i % 2 else 1
            pen.text((160 + side * (50 + u * 60 + i * 4), 140 - u * 110), sign,
                     int(17 + 9 * (1 - u)), WHITE, stroke_width=2, stroke_fill=INK)
        drop(pen, 206, 108 + (t * 30) % 22)


def coffee(pen, t, length):
    room(pen, (247, 204, 150), (170, 108, 92))
    zoom = 3.8
    if t < zoom:
        sip = t % 1.8 > 1.0
        cup = (146, 160) if sip else (190, 180)
        sparky(pen, 150, GROUND, 46, squash=0.02 * math.sin(t * 3),
               eyes="closed" if sip else "sleepy", mouth="o" if sip else "flat",
               hands=((104, 178), cup))
        x, y = cup
        pen.rect((x - 15, y - 14, x + 15, y + 14), (72, 168, 176), INK, 3, 4)
        pen.arc(x + 16, y, 8, 8, 270, 90, INK, 3)
        pen.ellipse(x, y - 14, 12, 3, (120, 74, 50), INK, 1.5)
        for i in range(3):
            u = (t * 0.7 + i / 3) % 1
            pen.line([(x - 8 + i * 8 + math.sin(u * 9 + k) * 3, y - 20 - u * 30 - k * 6)
                      for k in range(3)], WHITE, 3)
    elif t < zoom + 1.0:  # it kicks in
        shake = (int(t * 10) % 2) * 6 - 3
        sparky(pen, 150 + shake, GROUND, 46, squash=0.14 * (1 if shake > 0 else -1),
               eyes="wide", mouth="wavy", turn=t * 2)
        bubble(pen, 160, 40, "!!!", 26)
    elif t < length - 2.6:
        u = (t - zoom - 1.0) * 0.9
        side = 1 if int(u) % 2 == 0 else -1
        x = 160 + side * ease(-210, 210, u % 1) if int(u) < 99 else 160
        high = int(u) % 3 == 2
        lift = math.sin((u % 1) * math.pi) * (96 if high else 4)
        for i in range(5):
            y = 118 + i * 17 - lift
            tail = x - side * (48 + i * 9 % 25)
            pen.line([(tail, y), (tail - side * (34 + i * 13 % 30), y)], WHITE, 4)
        for i in range(3):
            pen.ellipse(x - side * (40 + i * 24), GROUND - 6 - i * 3, 11 - i * 2, 9 - i * 2,
                        (232, 214, 196), INK)
        step = int(t * 10) % 2
        sparky(pen, x, GROUND, 40, lift=lift + step * 4, squash=-0.12 + step * 0.1,
               eyes="wide", mouth="open", look=(side, 0),
               feet=((x - 24 * side, GROUND - lift - step * 14),
                     (x + 18 * side, GROUND - lift - (1 - step) * 14)),
               hands=((x - 54, 130 - lift + step * 26), (x + 54, 156 - lift - step * 26)))
    else:
        breath = math.sin(t * 9)
        sparky(pen, 160, GROUND, 46, squash=0.1 + 0.06 * breath, eyes="closed", mouth="open")
        for i in range(2):
            drop(pen, 104 + i * 112, 110 + (t * 40 + i * 20) % 36)
        bubble(pen, 160, 42, "one more cup?", 18, (170, 90))


def beetle(pen, x, y, size, facing, t):
    for i in range(3):
        kick = math.sin(t * 30 + i * 2) * size * 0.25
        for side in (-1, 1):
            bx = x + (i - 1) * size * 0.55
            pen.line([(bx, y), (bx + kick * side, y + size * 0.75)], INK, max(2, size * 0.12))
    pen.ellipse(x, y - size * 0.1, size, size * 0.65, (96, 176, 82), INK, 2.5)
    pen.line([(x, y - size * 0.74), (x, y + size * 0.5)], INK, 2)
    hx = x + facing * size
    pen.ellipse(hx, y, size * 0.42, size * 0.42, (70, 130, 64), INK, 2.5)
    pen.ellipse(hx + facing * size * 0.12, y - size * 0.12, size * 0.17, size * 0.17, WHITE)
    pen.ellipse(hx + facing * size * 0.17, y - size * 0.12, size * 0.08, size * 0.08, INK)
    for a in (0.5, 1.0):
        pen.line([(hx, y - size * 0.3), (hx + facing * size * a * 0.6, y - size * (1.3 - a * 0.2))],
                 INK, 2)


def bug_chase(pen, t, length):
    room(pen, (158, 205, 240), (120, 178, 96))
    for x in (50, 190, 290):
        pen.ellipse(x, GROUND - 8, 40, 24, (100, 160, 86), INK, 2.5)
    pen.rect((-5, GROUND - 8, W + 5, H + 5), (120, 178, 96))
    pen.line([(-5, GROUND - 8), (W + 5, GROUND - 8)], INK, 2.5)
    stomp, hit = 5.2, 6.2
    step = int(t * 10) % 2
    if t < stomp:
        going = 1 if t < 2.7 else -1
        u = t / 2.7 if t < 2.7 else (t - 2.7) / 2.5
        x = -60 + 500 * u if going == 1 else 370 - 290 * u
        sparky(pen, x, GROUND, 36, lift=step * 7, squash=step * 0.1 - 0.05, eyes="wide",
               mouth="open", look=(-going, 0),
               hands=((x - 30, 110 + step * 20), (x + 30, 130 - step * 20)),
               feet=((x - 20 + step * 26, GROUND - step * 12),
                     (x + 20 - step * 26, GROUND - (1 - step) * 12)))
        beetle(pen, x - going * 100, GROUND - 16, 22, going, t)
        if t > 0.8:
            bubble(pen, x, 52, "AAAH!", 20, (x, 90))
    elif t < hit:
        u = (t - stomp) / (hit - stomp)
        x = ease(80, 190, u)
        beetle(pen, 190, GROUND - 16, 22, -1, 0)
        sparky(pen, x, GROUND, 38, lift=math.sin(u * math.pi * 0.8) * 100 + u * 8,
               squash=-0.2, eyes="angry", mouth="open", turn=u * math.tau)
    elif t < length - 3.2:
        pen.poly(star(190, GROUND - 4, 62, 11, 0.5, sx=1.3, sy=0.4), (96, 176, 82), INK, 2.5)
        squash = max(0.0, 0.45 - (t - hit) * 0.7) * math.cos((t - hit) * 18)
        sparky(pen, 190, GROUND - 4, 42, squash=squash, eyes="happy", mouth="open")
        bubble(pen, 92, 66, "SQUASH!", 22, (140, 118))
    else:
        u = t - (length - 3.2)
        pen.poly(star(190, GROUND - 2, 30, 11, 0.5, sy=0.3), (96, 176, 82), INK, 2)
        for i, side in enumerate((-1, 1)):
            beetle(pen, 190 + side * min(110, u * 90), GROUND - 10, 11, side, t + i)
        sparky(pen, 190, GROUND - 6, 42, eyes="closed" if u > 1.8 else "open",
               mouth="flat", look=(math.sin(u * 3), 0.6))
        bubble(pen, 160, 44, "1 bug fixed, 2 new ones", 17, (184, 92))


def dance(pen, t, length):
    beat = t * 2.0
    hop = abs(math.sin(beat * math.pi))
    pen.rect((-5, -5, W + 5, H + 5), (62, 38, 92))
    colours = ((236, 90, 140), (80, 190, 220), (255, 200, 70), (130, 210, 120))
    for i in range(12):  # spotlights
        x = (i * 61 + 30) % W
        if (i + int(beat)) % 3 == 0:
            pen.ellipse(x, 24 + i * 37 % 90, 5, 5, colours[i % 4])
    for row in range(2):
        for col in range(-1, 9):
            x = col * 42 + row * 14 - 4
            lit = (col + row * 2 + int(beat)) % 4
            pen.poly([(x + 10, 188 + row * 26), (x + 52, 188 + row * 26),
                      (x + 40, 214 + row * 28), (x - 2, 214 + row * 28)],
                     colours[lit] if lit < 2 else (96, 62, 128), INK, 2)
    move = int(beat) % 4
    lean = (-14, 14, -6, 6)[move]
    x = 160 + lean
    hands = (((x - 66, 80), (x + 52, 170)), ((x - 52, 170), (x + 66, 80)),
             ((x - 62, 86), (x + 62, 86)), ((x - 30, 168), (x + 30, 168)))[move]
    cx, cy = sparky(pen, x, 206, 48, lift=hop * 16, squash=0.16 - hop * 0.24,
                    eyes="happy" if move != 2 else "closed", mouth="open", hands=hands,
                    feet=((x - 30 - (move == 0) * 20, 206 - (move == 0) * 18),
                          (x + 30 + (move == 1) * 20, 206 - (move == 1) * 18)),
                    turn=lean / 100)
    pen.arc(cx, cy - 6, 50, 52, 190, 350, INK, 9)               # headphones
    pen.arc(cx, cy - 6, 50, 52, 190, 350, (190, 196, 214), 4)
    for side in (-1, 1):
        pen.rect((cx + side * 48 - 10, cy - 24, cx + side * 48 + 10, cy + 10),
                 (236, 90, 140), INK, 3, 8)
    for i in range(4):
        u = (t * 0.45 + i / 4) % 1
        nx = 40 + i % 2 * 228 + math.sin(u * 8 + i) * 14
        ny = 170 - u * 140
        pen.ellipse(nx, ny, 7, 5.5, colours[i], INK, 2)
        pen.line([(nx + 6, ny), (nx + 6, ny - 20), (nx + 14, ny - 13)], colours[i], 3.5)


def semicolon(pen, x, y, size, colour=YELLOW):
    for dx, dy, r in ((0, -size * 0.55, size * 0.25), (0, size * 0.2, size * 0.27)):
        pen.ellipse(x + dx, y + dy, r, r, colour, INK, 3)
    pen.poly([(x + size * 0.27, y + size * 0.22), (x + size * 0.12, y + size * 0.6),
              (x - size * 0.22, y + size * 0.82), (x - size * 0.02, y + size * 0.42)],
             colour, INK, 2.5)


def fishing(pen, t, length):
    bite, out = length - 5.0, length - 3.2
    room(pen, (255, 190, 148), (74, 140, 190), 176)
    pen.ellipse(250, 176, 40, 40, (255, 232, 150))
    pen.rect((-5, 176, W + 5, H + 5), (74, 140, 190))
    pen.line([(-5, 176), (W + 5, 176)], INK, 2.5)
    for i in range(12):
        x = (i * 73 + t * 14) % 340 - 10
        y = 188 + i * 29 % 48
        pen.arc(x, y, 12, 5, 200, 340, (176, 220, 240), 2.5)
    pen.rect((-5, 166, 122, 182), (150, 100, 70), INK, 3, 3)          # the dock
    for x in (20, 100):
        pen.rect((x - 6, 182, x + 6, 225), (112, 74, 56), INK, 2.5)
    pulling = bite <= t < out
    caught = t >= out
    tip = (176, 62) if not pulling else (188, 92 + (int(t * 10) % 2) * 8)
    if caught:
        tip = (150, 34)
    hand = (112, 130 if pulling or caught else 138)
    cx, cy = sparky(pen, 70, 168, 36, squash=-0.1 if pulling else 0.02 * math.sin(t * 2),
                    eyes="angry" if pulling else "happy" if caught
                    else "closed" if blink(t) else "open",
                    mouth="flat" if pulling else "open" if caught else "smile",
                    look=(0.8, 0.5), hands=((88, 142), hand), feet=((80, 176), (108, 174)))
    pen.line([(96, 144), hand, tip], (110, 70, 44), 4.5)
    if not caught:
        bob = 190 + math.sin(t * 4) * 2 + (8 if pulling and int(t * 8) % 2 else 0)
        pen.line([tip, (216, bob)], INK, 1.5)
        pen.ellipse(216, bob, 6, 6, (232, 70, 66), INK, 2)
        if pulling:
            bubble(pen, 224, 130, "!", 28, (218, 168))
            for side in (-1, 1):
                drop(pen, 216 + side * 18, bob - 6)
    else:
        u = ease(0, 1, (t - out) / 0.8)
        x, y = 216 - u * 22, 200 - u * 100
        pen.line([tip, (x, y - 26)], INK, 1.5)
        semicolon(pen, x, y, 46)
        if t - out > 0.9:
            for i in range(6):
                a = i / 6 * math.tau + t
                pen.poly(star(x + math.cos(a) * 46, y + math.sin(a) * 46, 7, 4, 0.6), WHITE,
                         INK, 1.5)
            bubble(pen, 160, 24, "found the missing semicolon", 16)


def juggle(pen, t, length):
    room(pen, (236, 130, 130), (240, 196, 120))
    for i in range(8):  # circus tent
        pen.poly([(160, -40), (i * 48 - 30, 196), (i * 48 - 6, 196)], (244, 156, 140))
    pen.line([(-5, 196), (W + 5, 196)], INK, 2.5)
    pen.ellipse(160, 206, 78, 14, (90, 150, 220), INK, 3)
    oops = t > length - 3.0
    signs = (("{", (126, 214, 130)), ("}", (110, 196, 240)), ("[ ]", YELLOW),
             ("( )", (220, 150, 240)))
    phase = t * 1.25
    if not oops:
        toss = math.sin(phase * math.tau)
        sparky(pen, 160, 205, 44, squash=0.05 * abs(toss), eyes="open", mouth="smile",
               look=(math.sin(phase * math.pi), -0.9),
               hands=((96, 156 - max(0, toss) * 18), (224, 156 - max(0, -toss) * 18)))
        for i, (sign, colour) in enumerate(signs):
            u = (phase / 2 + i / 4) % 1
            if u < 0.75:  # in the air
                v = u / 0.75
                x, y = 100 + 120 * v, 148 - math.sin(v * math.pi) * 118
            else:         # passed back underneath
                v = (u - 0.75) / 0.25
                x, y = 220 - 120 * v, 154 + math.sin(v * math.pi) * 14
            pen.text((x, y - 18), sign, 34, colour, stroke_width=3, stroke_fill=INK)
    else:
        u = t - (length - 3.0)
        fall = min(1.0, u / 0.45)
        squash = 0.0 if fall < 1 else max(0.08, 0.4 - (u - 0.45))
        cx, cy = sparky(pen, 160, 205, 44, squash=squash,
                        eyes="open" if fall < 1 else "closed",
                        mouth="o" if fall < 1 else "wavy", look=(0, -1))
        for i, (sign, colour) in enumerate(signs):
            x = (58, 160, 238, 268)[i]
            end = cy - 74 if i == 1 else 172
            pen.text((x, ease(30, end, fall)), sign, 34, colour, stroke_width=3,
                     stroke_fill=INK)
        if fall >= 1:
            spark_stars(pen, cx, cy - 40, t)
            bubble(pen, 160, 30, "SyntaxError", 22)


def duck(pen, t, length):
    room(pen, (176, 214, 168), (150, 116, 148))
    idea, quack = length - 4.6, length - 2.0
    pen.rect((204, 164, 276, 200), (188, 134, 92), INK, 3, 4)
    bob = 6 if t > quack else 0
    pen.poly([(264, 146 - bob), (286, 128 - bob), (280, 156)], (250, 206, 52), INK, 3)
    pen.ellipse(244, 148, 34, 21, (255, 218, 64), INK, 3)
    pen.ellipse(226, 118 - bob, 21, 20, (255, 218, 64), INK, 3)
    pen.poly([(208, 116 - bob), (186, 124 - bob), (210, 130 - bob)], (244, 134, 50), INK, 2.5)
    pen.ellipse(222, 112 - bob, 3.5, 4, INK)
    pen.arc(250, 146, 16, 10, 0, 160, INK, 2.5)
    talking = t < idea
    wave = math.sin(t * 7) * 14
    cx, cy = sparky(pen, 84, GROUND, 42, squash=0.04 * math.sin(t * 7) if talking else 0,
                    eyes="wide" if idea <= t < quack else "closed" if blink(t) else "open",
                    mouth=("open" if int(t * 6) % 2 else "o") if talking else "open",
                    look=(1, 0),
                    hands=((40, 176), (148, 148 + wave)) if talking else
                          ((40, 130), (130, 130)) if t < quack else None)
    if talking:
        lines = ("so the loop runs...", "and THEN it prints...", "but the list is empty?")
        bubble(pen, 118, 46, lines[min(2, int(t / idea * 3))], 17, (100, 90))
    elif t < quack:
        pen.ellipse(84, 40, 22, 22, YELLOW, INK, 3)
        pen.rect((75, 58, 93, 74), (170, 176, 190), INK, 2.5, 3)
        for i in range(7):
            a = math.pi * (0.9 + i * 0.2)
            pen.line([(84 + math.cos(a) * 29, 40 + math.sin(a) * 29),
                      (84 + math.cos(a) * 39, 40 + math.sin(a) * 39)], WHITE, 3.5)
        bubble(pen, 210, 40, "oh! a typo!", 19)
    else:
        bubble(pen, 232, 54, "quack.", 19, (222, 88))


def balloon(pen, t, length):
    room(pen, (150, 200, 244), (112, 180, 100))
    for i in range(3):
        x = (i * 130 + t * 12) % 400 - 40
        for dx, dy, r in ((0, 0, 20), (22, 4, 15), (-22, 6, 14)):
            pen.ellipse(x + dx, 40 + i * 24 + dy, r, r * 0.7, WHITE)
    blow, fly, pop, land = 3.6, 3.6, length - 3.0, length - 2.4
    size = ease(8, 44, t / blow) + (math.sin(t * 9) * 2 if t < blow else 0)
    if t < blow:
        puff = math.sin(t * 6) > 0
        cx, cy = sparky(pen, 112, GROUND, 40, squash=-0.08 if puff else 0.1,
                        eyes="closed" if puff else "open", mouth="o", look=(1, 0),
                        hands=((76, 178), (150, 164)))
        bx, by = 154 + size, cy + 8 - size * 0.4
        pen.line([(146, cy + 12), (bx - size * 0.8, by + size * 0.3)], INK, 3)
        pen.ellipse(bx, by, size, size * 1.1, (236, 80, 100), INK, 3)
        pen.ellipse(bx - size * 0.35, by - size * 0.45, size * 0.18, size * 0.26, (255, 178, 184))
    elif t < pop:
        u = (t - fly) / (pop - fly)
        x = 112 + u * 70 + math.sin(t * 2.2) * 14
        lift = ease(0, 58, u * 1.1)
        by = 86 - lift
        pen.line([(x, by + 34), (x, 128 - lift)], INK, 2)
        pen.ellipse(x, by, 30, 34, (236, 80, 100), INK, 3)
        pen.ellipse(x - 10, by - 14, 6, 9, (255, 178, 184))
        sparky(pen, x, GROUND, 34, lift=lift, eyes="happy" if u < 0.7 else "wide",
               mouth="open" if u < 0.7 else "o", look=(0, 1),
               hands=((x - 40, 180 - lift), (x, 128 - lift)),
               feet=((x - 14 + math.sin(t * 5) * 8, GROUND - lift + 6),
                     (x + 14 + math.sin(t * 5) * 8, GROUND - lift + 6)))
    elif t < land:
        u = (t - pop) / (land - pop)
        x = 182
        pen.poly(star(x, 34, 34 + u * 20, 12, 0.55), WHITE, INK, 3)
        sparky(pen, x, GROUND, 34, lift=58 * (1 - u * u), squash=-0.25, eyes="wide",
               mouth="o", hands=((x - 40, 70 + u * 80), (x + 40, 70 + u * 80)))
        pen.text((x + 82, 38), "POP!", 36, WHITE, stroke_width=3, stroke_fill=INK)
    else:
        u = t - land
        squash = 0.5 * math.cos(u * 14) * max(0, 1 - u * 1.4) + 0.06
        cx, cy = sparky(pen, 182, GROUND, 40, squash=squash,
                        eyes="closed" if u < 1.2 else "open",
                        mouth="wavy" if u < 1.2 else "smile")
        spark_stars(pen, cx, cy - 40, t)
        if u > 1.0:
            bubble(pen, 90, 92, "again!", 20, (140, 130))


def sleeping(pen, t, length):
    room(pen, (30, 34, 74), (58, 48, 90))
    rng = random.Random(7)
    for i in range(34):
        x, y = rng.uniform(5, 315), rng.uniform(5, 150)
        size = 1.0 + 1.0 * ((i + int(t * 2)) % 5 == 0)
        pen.ellipse(x, y, size, size, (232, 232, 200))
    pen.ellipse(258, 52, 28, 28, (250, 236, 170), INK, 2)
    pen.ellipse(246, 44, 24, 24, (30, 34, 74))
    breath = math.sin(t * 2.1)
    peek = length * 0.55 < t < length * 0.55 + 1.3
    cx, cy = sparky(pen, 140, 208, 48, squash=0.14 + 0.07 * breath, eyes="closed",
                    mouth="o" if breath > 0.2 else "smile", hands=((88, 196), (192, 196)),
                    feet=((104, 208), (176, 208)))
    if peek:
        ex, ey = cx + 13, cy - 6
        pen.ellipse(ex, ey, 9, 10, WHITE, INK, 2)
        pen.ellipse(ex + 2, ey + 1, 4, 5, INK)
    top = cy - 34
    tip = top + breath * 3
    pen.poly([(cx - 34, top), (cx - 20, top - 22), (cx + 4, top - 33), (cx + 34, top - 26),
              (cx + 62, tip + 2), (cx + 50, tip + 4), (cx + 36, top - 8), (cx + 30, top)],
             (108, 140, 232), INK, 3)                                       # nightcap
    pen.rect((cx - 39, top - 5, cx + 35, top + 9), WHITE, INK, 2.5, 7)
    pen.ellipse(cx + 58, tip + 9, 10, 10, WHITE, INK, 2.5)
    for i in range(3):
        u = (t * 0.33 + i / 3) % 1
        pen.text((186 + u * 46 + math.sin(u * 7) * 7, 112 - u * 90), "Z", int(14 + u * 20),
                 WHITE, stroke_width=2, stroke_fill=INK)


def needs_you(pen, t, length):
    step = int(t * 5)
    room(pen, (255, 206, 84) if step % 2 else (255, 190, 76), (212, 130, 82))
    wave = math.sin(t * 11)
    hop = abs(math.sin(t * 5))
    sparky(pen, 160, 214, 46, lift=hop * 14, squash=0.1 - hop * 0.18, eyes="wide",
           mouth="open", hands=((100 - wave * 12, 98), (220 + wave * 12, 98)))
    pen.rect((14, 10, 306, 54), WHITE, INK, 4, 14)
    pen.text((160, 21), "CLAUDE NEEDS YOU", 28, INK)
    for x in (44, 276):
        pen.text((x, 110 + (step % 2) * 8), "!", 56, (232, 70, 66), stroke_width=3,
                 stroke_fill=INK)


def clock(pen, t, length, now=None):
    now = now or datetime.datetime.now()
    night = now.hour >= 23 or now.hour < 7
    room(pen, (34, 38, 78) if night else (84, 170, 178), (58, 48, 90) if night
         else (206, 150, 104), 212)
    pen.rect((22, 24, 298, 134), (255, 246, 226), INK, 4, 22)
    colon = ":" if int(t * 2) % 2 == 0 else " "
    pen.text((92, 36), f"{now.hour:02}", 90, INK)
    pen.text((160, 30), colon, 90, ORANGE)
    pen.text((228, 36), f"{now.minute:02}", 90, INK)
    pen.text((160, 144), f"{now:%A} {now.day} {now:%B}", 20, WHITE, stroke_width=2,
             stroke_fill=INK)
    rise = ease(0, 1, t / 1.2)
    x = 160 + math.sin(t * 0.7) * 90
    sparky(pen, x, 232 + (1 - rise) * 60, 24, eyes="closed" if blink(t, 2.3) else "open",
           mouth="smile", look=(math.cos(t * 0.7), -0.6),
           squash=0.05 * math.sin(t * 4))


# name -> (drawing, seconds)
DAY = {
    "typing": (typing, 10.0), "coffee": (coffee, 12.0), "bug chase": (bug_chase, 11.0),
    "dance": (dance, 10.0), "fishing": (fishing, 12.0), "juggling": (juggle, 10.0),
    "rubber duck": (duck, 12.0), "balloon": (balloon, 11.0),
}
SPECIAL = {"sleeping": (sleeping, 14.0), "needs you": (needs_you, 6.0), "clock": (clock, 8.0)}
ALL = {**DAY, **SPECIAL}
