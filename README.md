# Desk TV

The ESP32 desk screen as a tiny TV. This computer draws every picture and
sends it over USB.

- **Video** in the browser: shown full screen.
- **Music**: the album cover with its record, and Clawd listening along.
- **Nothing playing**: short films with Clawd, the orange pet of Claude Code.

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
| Clawd | next film |
| BOOT, on music | album cover or record player |
| BOOT held | back to the menu |

Netflix and other protected videos give no picture, so you get a small cinema with
the show's name on its screen.

## Clawd without a computer

The board plays the films from a memory card (FAT32 or exFAT; other files on it are left alone), at
30 pictures a second. With a computer it does the same, and the agent only says which film.
Stop the agent, then record the films and put them on the card in the board:

    agent/.venv/bin/python tools/card.py

Run it again after changing a film. The clock film needs the computer's time, so it is not on the card.

## Your own animations

Put `.gif` or `.webp` files in `gifs/`. They take about every other turn.

## Clawd's films

Each file in `agent/desktv/films/` is one film: `LENGTH` in seconds and `draw(t, length)`,
which returns the picture at that moment. `films/__init__.py` lists them. They are made with
`stage.py` (layers, light, glow, shadows) and `clawd.py` (the character and his poses).

    agent/.venv/bin/python tools/look.py coffee sheet 3 4    # the whole film at a glance
    agent/.venv/bin/python tools/look.py coffee strip 5 16   # 16 pictures from second 5
    agent/.venv/bin/python tools/look.py all figures         # drawing time and size

Pictures land in `build/look/`, with the colours and compression of the real screen.
The board's own waiting screen comes from `tools/waiting.py`; build the menu after changing it.

## Settings (`agent/settings.json`, restart after changing)

- `baud`: top speed. If it fails the agent steps down, and tries the top speed again
  after a day. To try it sooner, delete `~/.cache/desktv-state.json`.
- `light`: brightness, 1-255. A quarter of it from 23:00 to 7:00 when idle.
- `music`, `gif_dir`, `port` (empty = find the board), `http_port`.

Log: `~/.cache/desktv.log` (never holds titles or addresses).

The board needs the start-up menu with the Desk TV tile. Its side of the USB link is
described in `PROTOCOL.md`.

## Checking it without the board

    agent/.venv/bin/python tools/test.py    # everything, over a pretend board
    agent/.venv/bin/python tools/demo.py    # music, video and cards in build/ (needs ffmpeg)

## License

MIT, see `LICENSE`. The Outfit font (`agent/desktv/outfit.ttf`) has its own license, the SIL Open Font License: `agent/desktv/outfit-OFL.txt`.
