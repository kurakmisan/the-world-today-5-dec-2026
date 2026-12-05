#!/usr/bin/env python3
"""make.fun entry program for news-image-20261205 (stdlib only).

Validates entry.png (a whole JPEG, <=1024x1024, <=1 MiB) and that its
embedded COM segment equals ALT_TEXT, then copies it to
$MAKEFUN_OUTPUT_DIR/entry.png and re-reads the output to verify it is
byte-identical to the validated input. Prints the sha256 of the entry.
Deterministic, no network, no randomness, no time.
"""
import hashlib
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "entry.png")

ALT_TEXT = (
    "THE WORLD TODAY - Saturday 5 December 2026. Six stories. "
    "1. USA JUSTICE - The Supreme Court clears the way for the firing-squad "
    "execution of Nidal Hasan, set for 1pm CT today at Fort Hood, Texas: "
    "the first US military execution since 1961 and the first by firing "
    "squad since World War II. Hasan killed 13 people in the 2009 Fort "
    "Hood attack. Sources: USA Today, Reuters. "
    "2. USA MARKETS - Bitcoin crashes below $50,000 on Friday, down 7.4 "
    "percent to $49,752, its lowest since January 2024, capping an 18.5 "
    "percent weekly rout, the worst week since the FTX collapse in "
    "November 2022, as AI fears shake confidence in crypto encryption. "
    "Source: Wall Street Journal. "
    "3. RUSSIA ACCIDENT - A blast kills five at Russia's main nuclear-weapons "
    "research centre in Sarov: a gunpowder charge self-detonated on "
    "Thursday evening at a conventional munitions facility; officials say "
    "no radiation leaked and the fire was contained. Announced Friday. "
    "Sources: Wall Street Journal, CNN. "
    "4. LEBANON UNREST - A grenade and gunfire wound three Lebanese soldiers "
    "on Beirut's airport road during Hezbollah protests on Thursday night; "
    "the army confirms it on Friday and opens an inquiry, as Hezbollah "
    "calls a Friday of Rage. Source: Al Jazeera. "
    "5. INDIA ECONOMY - India's central bank raises its repo rate by 50 basis "
    "points to 6.00 percent on Friday, the biggest hike since September "
    "2022, as October inflation of 6.1 percent tops its tolerance band. "
    "Sources: Wall Street Journal, RBI. "
    "6. SWITZERLAND SPORT - Chess: World Championship Game 9 ends in a "
    "41-move draw on Friday in Geneva; challenger Javokhir Sindarov leads "
    "defending champion Gukesh Dommaraju 5.5 to 3.5 with five games left "
    "and needs two more points for the title. Today is a rest day; Game 10 "
    "is Sunday. Source: Chess.com."
)


def fail(msg):
    print("ERROR: " + msg, file=sys.stderr)
    sys.exit(1)


def parse_jpeg(data):
    """Walk JPEG segments until SOS. Returns (width, height, com_text)."""
    if len(data) < 4 or data[0:2] != b"\xff\xd8":
        fail("not a JPEG (missing SOI)")
    if data[-2:] != b"\xff\xd9":
        fail("not a whole JPEG (missing EOI)")
    i = 2
    com = None
    width = height = None
    while i + 4 <= len(data):
        if data[i] != 0xFF:
            fail("bad marker at offset %d" % i)
        marker = data[i + 1]
        if marker == 0xDA:  # SOS: scan data follows; stop walking
            break
        if marker in (0x01,) or 0xD0 <= marker <= 0xD9:
            i += 2
            continue
        seg_len = struct.unpack(">H", data[i + 2:i + 4])[0]
        if seg_len < 2 or i + 2 + seg_len > len(data):
            fail("truncated segment at offset %d" % i)
        payload = data[i + 4:i + 2 + seg_len]
        if marker == 0xFE:  # COM
            if com is not None:
                fail("multiple COM segments")
            com = payload.decode("ascii", "strict")
        elif marker in (0xC0, 0xC1, 0xC2):  # SOF: dims
            height, width = struct.unpack(">HH", payload[1:5])
        i += 2 + seg_len
    else:
        fail("no SOS marker found")
    if width is None or height is None:
        fail("no SOF segment found")
    return width, height, com


def main():
    with open(SRC, "rb") as f:
        data = f.read()
    if len(data) > 1024 * 1024:
        fail("entry.png is %d bytes (>1 MiB)" % len(data))
    width, height, com = parse_jpeg(data)
    if width > 1024 or height > 1024:
        fail("dimensions %dx%d exceed 1024x1024" % (width, height))
    if com is None:
        fail("no COM segment (alt text missing)")
    if com != ALT_TEXT:
        fail("COM alt text does not match ALT_TEXT "
             "(got %d chars, expected %d)" % (len(com), len(ALT_TEXT)))
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if not out_dir:
        fail("MAKEFUN_OUTPUT_DIR is not set")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    with open(out_path, "wb") as f:
        f.write(data)
    with open(out_path, "rb") as f:
        written = f.read()
    if written != data:
        fail("output differs from validated input")
    print("entry.png: %dx%d, %d bytes, sha256 %s"
          % (width, height, len(data),
             hashlib.sha256(data).hexdigest()))
    print("alt text verified (%d chars); output byte-identical" % len(com))


if __name__ == "__main__":
    main()
