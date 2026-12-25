#!/usr/bin/env python3
"""Contact sheets of every screen in ~/desktv/build/, plus size and speed figures.

Usage: ../agent/.venv/bin/python demo.py [idle|video|music|card]
"""
import datetime
import io
import math
import random
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "agent"))

from PIL import Image, ImageDraw  # noqa: E402

from desktv import idle, music, scenes, text, video  # noqa: E402
from desktv.draw import H, W, Pen, badge  # noqa: E402
from desktv.encoder import Encoder, jpeg  # noqa: E402

BUILD = ROOT / "build"
BAUD = 2000000


def sheet(name, rows, scale=1):
    """rows: [(label, [images])]"""
    cols = max(len(r[1]) for r in rows)
    out = Image.new("RGB", (cols * (W + 4) * scale, len(rows) * (H + 20) * scale), (90, 90, 90))
    for j, (label, images) in enumerate(rows):
        text.draw(out, (4, j * (H + 20) * scale + 3), label, 14, (255, 255, 255))
        for i, image in enumerate(images):
            out.paste(image.resize((W * scale, H * scale)),
                      (i * (W + 4) * scale, (j * (H + 20) + 18) * scale))
    out.save(BUILD / f"{name}.png")
    print("sheet", BUILD / f"{name}.png")


def figures(label, frames, fps):
    """What the encoder sends for these frames, and what two line speeds could carry."""
    encoder, sizes, total = Encoder(), [], []
    for i, frame in enumerate(frames):
        parts = encoder.encode(frame, BAUD, fps)
        if i and parts:
            sizes += [len(p[4]) for p in parts]
        if i:
            total.append(sum(len(p[4]) + 20 for p in parts))
    average = sum(total) / len(total)
    largest = max(sizes, default=0)
    print(f"{label:28} avg {average:7.0f} B/frame, largest JPEG {largest:6} B, "
          f"quality {encoder.quality}: line allows {92160 / max(average, 1):5.1f} fps at 921600, "
          f"{200000 / max(average, 1):5.1f} at 2000000 (wanted {fps})")


def idle_sheets():
    for n, chunk in enumerate((list(scenes.ALL)[:6], list(scenes.ALL)[6:])):
        rows = []
        for name in chunk:
            draw, length = scenes.ALL[name]
            images, took = [], []
            for part in (0.12, 0.36, 0.55, 0.74, 0.93):
                start = time.perf_counter()
                pen = Pen()
                draw(pen, round(length * part, 1), length)
                images.append(pen.finish())
                took.append(time.perf_counter() - start)
            rows.append((f"{name}  ({1000 * sum(took) / len(took):.0f} ms)", images))
        sheet(f"idle{n + 1}", rows)
    for name, (draw, length) in scenes.ALL.items():
        frames = []
        for i in range(int(length * idle.FPS)):
            pen = Pen()
            draw(pen, i / idle.FPS, length)
            frames.append(pen.finish())
        figures(f"idle: {name}", frames, idle.FPS)


def fake_art():
    pen = Pen((30, 60, 110))
    pen.ellipse(160, 150, 110, 110, (250, 170, 60))
    for i in range(5):
        pen.rect((0, 160 + i * 18, 320, 168 + i * 18), (30, 60, 110))
    return pen.finish().crop((40, 0, 280, 240))


def music_sheet():
    rows = []
    tracks = [
        ("with art", {"title": "Midnight Drive", "artist": "The Placeholders",
                      "album": "City Lights After Dark", "art": fake_art()}),
        ("no art, long title", {"title": "A very long song title that certainly does not fit on "
                                         "two lines of a small screen (Remastered)",
                                "artist": "Some Band & Friends feat. Somebody", "art": None}),
        ("other scripts", {"title": "夜に駆ける — Привет, مرحبا", "artist": "YOASOBI · नमस्ते 🎵",
                           "art": None}),
    ]
    for label, track in tracks:
        screen = music.MusicScreen(lambda cmd: None)
        info = {"pos": 83, "dur": 215, "playing": True, "at": 0, **track}
        screen.show(info)
        screen._since = 0
        frames = [screen.render(i / 12) for i in range(48)]
        figures(f"music: {label}", frames, 12)
        images = [frames[0], frames[7], screen.render(6.0)]
        screen.on_tap(266, 220, 6.0)
        images.append(screen.render(6.05))
        screen.show({**info, "playing": False})
        images.append(screen.render(7.0))
        rows.append((label, images))
    sheet("music", rows)


def card_sheet():
    screen = video.VideoScreen(None, {"video_mode": "cartoon-fill", "cartoon_fps": 12,
                                      "wobble": True})
    info = {"title": "Stranger Things: Chapter One", "site": "netflix.com", "pos": 754,
            "dur": 2880, "playing": True}
    card = screen.title_card
    frames = [card.render(i / 8, info) for i in range(32)]
    figures("protected card", frames, 8)
    paused = card.render(1, {**info, "playing": False, "title": "Неизвестный фильм 映画"})
    icons = frames[9].copy()
    badge(icons, "", 54, 120, 34, "-10")
    badge(icons, "play", 160, 120, 34)
    badge(icons, "", 266, 120, 34, "+10")
    sheet("card", [("protected video", [frames[0], frames[5], frames[13], paused, icons])])


def ffmpeg_clip(folder, source, extra=""):
    """2 s of generated video at 12 fps as JPEG frames of 426x240, like the extension sends."""
    folder.mkdir()
    chain = (extra + "," if extra else "") + "format=yuvj420p"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", source, "-vf", chain,
                    "-t", "2", "-r", "12", "-q:v", "5", str(folder / "%03d.jpg")], check=True)
    return [p.read_bytes() for p in sorted(folder.glob("*.jpg"))]


def portrait_clip():
    """A drawn head with soft shading and noise: faces are where speckle shows."""
    rng = random.Random(3)
    out = []
    for i in range(24):
        shade = Image.radial_gradient("L").resize((640, 640))
        image = Image.composite(Image.new("RGB", (426, 240), (60, 90, 120)),
                                Image.new("RGB", (426, 240), (150, 170, 180)),
                                shade.crop((0, 90, 426, 330)))
        x = 213 + round(math.sin(i / 3) * 12)
        head = Image.new("L", (426, 240), 0)
        ImageDraw.Draw(head).ellipse((x - 62, 34, x + 62, 200), 255)
        skin = Image.composite(Image.new("RGB", (426, 240), (168, 108, 82)),
                               Image.new("RGB", (426, 240), (232, 178, 146)),
                               shade.crop((160 - x + 213, 120, 586 - x + 213, 360)))
        image.paste(skin, (0, 0), head)
        d = ImageDraw.Draw(image)
        d.chord((x - 68, 22, x + 68, 130), 180, 360, (58, 38, 30))
        d.rectangle((x - 50, 196, x + 50, 240), (170, 50, 60))
        for side in (-1, 1):
            d.ellipse((x + side * 27 - 11, 102, x + side * 27 + 11, 116), (245, 240, 235))
            d.ellipse((x + side * 27 - 5, 103, x + side * 27 + 5, 115), (50, 40, 40))
            d.line((x + side * 27 - 14, 92, x + side * 27 + 14, 90), (70, 44, 34), 4)
        d.line((x, 112, x - 7, 144, x + 4, 146), (176, 118, 94), 3)
        d.arc((x - 24, 142, x + 24, 174), 20, 160, (150, 60, 66), 4)
        noise = Image.effect_noise((426, 240), 7).convert("RGB")
        image = Image.blend(image, noise, 0.07 + rng.random() * 0.01)
        data = io.BytesIO()
        image.save(data, "JPEG", quality=70)
        out.append(data.getvalue())
    return out


def video_sheet():
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg is needed for the video test clips")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        clips = {
            "testsrc2": ffmpeg_clip(tmp / "a", "testsrc2=s=426x240:r=12"),
            "mandelbrot": ffmpeg_clip(tmp / "b", "mandelbrot=s=426x240:r=12"),
            "gradients": ffmpeg_clip(tmp / "c", "gradients=s=426x240:r=12:speed=0.03:seed=4"),
            "dark + noise": ffmpeg_clip(
                tmp / "d", "gradients=s=426x240:r=12:speed=0.02:seed=9",
                "eq=brightness=-0.33:contrast=0.7,noise=alls=9:allf=t"),
        }
    clips["face + noise"] = portrait_clip()
    rows, all_times = [], []
    for name, clip in clips.items():
        sources = [video.fill(video.decode(j)) for j in clip]
        times = {}
        for mode in video.MODES:
            screen = video.VideoScreen(None, {"video_mode": mode, "cartoon_fps": 12,
                                              "wobble": True})
            frames, took = [], []
            for data in clip:
                start = time.perf_counter()
                frame = screen._draw_frame(video.decode(data))
                jpeg(frame, 72)
                took.append((time.perf_counter() - start) * 1000)
                frames.append(frame)
            times[mode] = frames
            if mode != "plain-fill":
                all_times += took
                print(f"{name}, {mode}: decode+effect+encode avg {sum(took) / len(took):.1f} ms, "
                      f"max {max(took):.1f} ms")
            figures(f"{name}, {mode}", frames, 12)
        rows.append((f"{name}: before / cartoon fill (two poses) / cartoon fit",
                     [sources[5], times["cartoon-fill"][5], times["cartoon-fill"][9],
                      times["cartoon-fit"][5]]))
    print(f"cartoon frames overall: avg {sum(all_times) / len(all_times):.1f} ms, "
          f"max {max(all_times):.1f} ms")
    sheet("cartoon", rows)
    sheet("cartoon_zoom", [(r[0], r[1][:2]) for r in rows[::2]], scale=2)


if __name__ == "__main__":
    BUILD.mkdir(exist_ok=True)
    wanted = sys.argv[1:] or ["idle", "video", "music", "card"]
    for what in wanted:
        {"idle": idle_sheets, "video": video_sheet, "music": music_sheet,
         "card": card_sheet}[what]()
