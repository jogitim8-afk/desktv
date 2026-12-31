# How the parts of Desk TV talk

Chrome extension --HTTP on this computer--> agent (Python) --USB serial--> board (tile 6 of the start-up menu)

The agent draws every picture. The board only shows JPEGs and reports touches.

## 1. Agent <-> board

Other programs on the board react to single serial letters (r clears scores in some games), so **the agent sends nothing until it has read a line that invites it**.

At 115200 baud, text lines from the board:
- `menu ready, chosen <name>, touch <...>, reset <why>, cast 1`: the menu is open and accepts a cast
- `cast wanted`: the user opened the Desk TV tile; repeated every second while it waits

Start: agent sends `\n@cast <baud>\n` (the first newline ends what may be left of a picture). The board answers `cast ok <baud>\n`, flushes, and switches speed. The agent switches after reading that line, waits 50 ms, and sends PING. `<why>` is the chip's reset reason: 1 = RESET pressed or plugged in, 3 = restarted by itself, 4-7 = crash, 9 = low power. After a crash or low power the line is repeated for 10 s, as the agent may still listen at the cast speed. After "no ok" the agent then: 1 stays quiet, 3 asks again, others ask again at the same speed. It asks for a lower speed only if packets came garbled, the speed never worked (fewer than 20 `ok`), or a cast that worked went silent for the third time in 10 minutes: one silence only means that the computer stood still.

With no valid packet for 5 s the board restarts into the menu (115200 again).
A refused speed gets `cast no\n`. Allowed: 460800, 921600, 1000000, 1500000, 2000000.

In the menu a tile key (`1`-`6`) counts only if nothing else arrives within 30 ms, so the rest of a broken-off picture cannot open a tile. The agent also stops writing when a cast ends: on Linux between pieces of 512 bytes, on Windows by cutting off the write (there a whole packet goes to the driver at once, so a busy computer leaves no gap in it).

Opening the USB port restarts the board. The agent auto-starts a cast only on the first `menu ready` after it opened the port (= just plugged in, or the agent just started). Every later `menu ready` means the user went back to the menu: do nothing until `cast wanted`.
The agent keeps the port open the whole time, and stays silent while other programs run.

Packets, agent to board, little-endian:
`'D' 'C' | type u8 | seq u8 | length u32 | crc32 of payload u32 (zlib) | payload`
- 1 PING: empty. Send at least once a second when nothing else is sent
- 2 IMAGE: `x u16, y u16, w u16, h u16`, then a baseline JPEG (4:2:0 or 4:4:4) of exactly w x h; must lie inside 320x240. JPEG at most 30000 bytes
- 3 LIGHT: brightness u8
- 4 EXIT: back to the menu

Only if the board answered `cast ok <baud> films`:
- 5 CREATE: `size u32`, then the film's name (a-z, 0-9, _): a new file on the memory card
- 6 DATA: the next bytes of it, at most 30008
- 7 FINISH: one byte; the file is complete and replaces the old one of that name
- 8 PLAY: a film's name. The board plays it until its end, the next PLAY or the next IMAGE
- 9 LIST: one byte. Answer: `card ok <MB>` or `card none <error>`, a line `film <name> <pictures/s> <pictures> <stamp>` for each, then `ok`

Board to agent, text lines at the cast speed:
- `ok <seq> <microseconds to decode and show>`: after every good packet, when it is done with it
- `bad <seq> <reason>`: damaged packet (`sync` = its first bytes were lost); the board finds the next `DC` by itself
- `bad <seq> film|card|memory`: understood, but the board can't do it
- `done <n>`: a film has ended; n pictures came late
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

## 3. Film files

`/desktv/<name>.film` on the card, made by `agent/desktv/clips.py`, little-endian, everything in sectors of 512 bytes.
First sector: `'CLWD' | version u16 = 1 | pictures/s u16 | pictures u32 | bytes of picture 0 u32 | stamp u32 | flags u32` (1 = shown without a computer).
Each picture starts on a sector: `bytes of the next picture u32 (0 = last) | parts u8 | 3 zeros`, then for each part (0-2) `x, y, w, h u16 | length u32 | JPEG`. At most 20480 bytes. The first part is decoded by core 1, the second by core 0.
