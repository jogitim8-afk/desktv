# How the parts of Desk TV talk

Chrome extension --HTTP on this computer--> agent (Python) --USB serial--> board (tile 6 of the start-up menu)

The agent draws every picture. The board only shows JPEGs and reports touches.

## 1. Agent <-> board

Other programs on the board react to single serial letters (r clears scores in some games), so **the agent sends nothing until it has read a line that invites it**.

At 115200 baud, text lines from the board:
- `menu ready, chosen <name>, touch <...>, reset <why>, cast 1`: the menu is open and accepts a cast
- `cast wanted`: the user opened the Desk TV tile; repeated every second while it waits

Start: agent sends `\n@cast <baud>\n` (the first newline ends what may be left of a picture). The board answers `cast ok <baud>\n`, flushes, and switches speed. The agent switches after reading that line, waits 50 ms, and sends PING. `<why>` is the chip's reset reason: 1 = RESET pressed or plugged in, 3 = restarted by itself, 4-7 = crash, 9 = low power. After a crash or low power the line is repeated for 10 s, as the agent may still listen at the cast speed. After "no ok" the agent then: 1 stays quiet, 3 asks again at a lower speed, others ask again at the same speed.

With no valid packet for 5 s the board restarts into the menu (115200 again).
A refused speed gets `cast no\n`. Allowed: 460800, 921600, 1000000, 1500000, 2000000.

In the menu a tile key (`1`-`6`) counts only if nothing else arrives within 30 ms, so the rest of a broken-off picture cannot open a tile. The agent also writes in 512-byte pieces and stops between them when a cast ends.

Opening the USB port restarts the board. The agent auto-starts a cast only on the first `menu ready` after it opened the port (= just plugged in, or the agent just started). Every later `menu ready` means the user went back to the menu: do nothing until `cast wanted`.
The agent keeps the port open the whole time, and stays silent while other programs run.

Packets, agent to board, little-endian:
`'D' 'C' | type u8 | seq u8 | length u32 | crc32 of payload u32 (zlib) | payload`
- 1 PING: empty. Send at least once a second when nothing else is sent
- 2 IMAGE: `x u16, y u16, w u16, h u16`, then a baseline JPEG (4:2:0 or 4:4:4) of exactly w x h; must lie inside 320x240. JPEG at most 30000 bytes
- 3 LIGHT: brightness u8
- 4 EXIT: back to the menu

Board to agent, text lines at the cast speed:
- `ok <seq> <microseconds to decode and show>`: after every good packet, when it is done with it
- `bad <seq> <reason>`: damaged packet (`sync` = its first bytes were lost); the board finds the next `DC` by itself
- `tap <x> <y>`: finger lifted within 600 ms
- `hold <x> <y>`: finger held 600 ms, sent once
- `boot`: BOOT tapped
- `bye`: BOOT held 600 ms; the board then restarts into the menu
The agent may have 2 packets waiting for `ok`, never more. The board holds two image buffers, so it receives one while it shows the other.

## 2. Extension <-> agent

Agent listens on `127.0.0.1:47800` only. Every request needs the header `X-DeskTV: 1` (websites can't add it without permission, and the agent never gives it: no CORS headers, OPTIONS is refused).
- `POST /state`, JSON, on every change and once a second while a video exists:
  `{"playing":bool,"title":str,"episode":str,"site":str,"pos":sec,"dur":sec,"protected":bool}`. `protected` = the browser won't give the picture (copy-protected, like Netflix). `title` is the show or film, `episode` like `S1 E3 · Name` or empty (Netflix only). `{"gone":true}` when the video is closed
- `POST /frame`, a JPEG of the current picture, shape kept, at most 426x240
Both answer `{"want":bool,"fps":number,"cmds":[...]}`. Send frames only while `want` is true, at `fps`. Commands: `playpause`, `back` (10 s), `forward` (10 s).
