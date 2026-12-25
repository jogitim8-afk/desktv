# Desk TV

The ESP32 desk screen as a tiny cartoon TV. This computer draws every picture and
sends it over USB.

- **Video** in the browser: shown as a hand-drawn cartoon.
- **Music**: the album cover with a spinning record.
- **Nothing playing**: Sparky, a little orange spark, gets up to things.

## Start

**Linux:** `agent/install_linux.sh`

**Windows:** install Python (3.10 to 3.14) from python.org, then in PowerShell, in this folder:

    powershell -ExecutionPolicy Bypass -File agent\install_windows.ps1

Both start it now and at every login. Then load the browser extension from `extension/`
(its README has the steps) and plug the board in.
If you left the Desk TV screen, open its tile on the board's menu to come back.

The DeskDash agent uses the same USB port, so only one of the two can run. Linux:
`systemctl --user stop deskdash-agent`. Windows: the installer offers to turn it off; to
get it back, delete `Desk TV Agent.lnk` and rename `DeskDash Agent.lnk.off` to
`DeskDash Agent.lnk` in the Startup folder (Win+R, `shell:startup`), then sign in again.

## Buttons

| Where | Tap |
|---|---|
| Video | left: back 10 s, middle: play/pause, right: forward 10 s |
| Music | the three buttons, or the cover for play/pause |
| Sparky | next scene |
| BOOT, on video | Cartoon 12, Cartoon 8, whole picture, plain |
| BOOT, on music | album cover or big record |
| BOOT held | back to the menu |

Netflix and other protected videos give no picture, so you get a popcorn card.

## Your own animations

Put `.gif` or `.webp` files in `gifs/`. They take about every other turn.

## Settings (`agent/settings.json`, restart after changing)

- `baud`: top speed. If it fails the agent steps down and remembers. To try the
  top speed again, delete `~/.cache/desktv-state.json`.
- `light`: brightness, 1-255. A quarter of it from 23:00 to 7:00 when idle.
- `cartoon_fps`: 12 (smooth), 8 or 6 (choppier).
- `video_mode`: `cartoon-fill`, `cartoon-fit` or `plain-fill`.
- `wobble`: the hand-drawn line shake.
- `music`, `gif_dir`, `port` (empty = find the board), `http_port`.

Log: `~/.cache/desktv.log` (never holds titles or addresses).

The board needs the start-up menu with the Desk TV tile. Its side of the USB link is
described in `PROTOCOL.md`.

## Checking it without the board

    agent/.venv/bin/python tools/test.py    # everything, over a pretend board
    agent/.venv/bin/python tools/demo.py    # contact sheets in build/ (needs ffmpeg)
