#!/usr/bin/env python3
"""Entry program for the make.fun news-image-20261205 bounty.

The repository holds entry.png, a 1024x1024 JPEG front page that sums up
Saturday 5 December 2026 in six stories. This program proves the file is
the image it claims to be, then delivers it to $MAKEFUN_OUTPUT_DIR.

What it checks, in order:
  * the file is a whole JPEG (starts with SOI, ends with EOI);
  * it is at most 1024 by 1024 pixels and at most 1 MiB;
  * it carries exactly one JPEG COM segment, and that segment is the
    alt text below, character for character;
  * the copy written to the output directory reads back byte-identical.

Only the standard library is used. No network, no clock, no randomness:
running the program twice writes the same bytes twice.
"""

import hashlib
import os
import struct
import sys

# The alt text embedded in entry.png as its single COM segment. The line
# breaks below are only for readability; the joined value is what counts.
ALT_TEXT = (
    "THE WORLD TODAY - Saturday 5 December 2026. Six stories. 1. USA "
    "JUSTICE - The Supreme Court clears the way for the firing-squad "
    "execution of Nidal Hasan, set for 1pm CT today at Fort Hood, Texas: "
    "the first US military execution since 1961 and the first by firing "
    "squad since World War II. Hasan killed 13 people in the 2009 Fort "
    "Hood attack. Sources: USA Today, Reuters. 2. USA MARKETS - Bitcoin "
    "crashes below $50,000 on Friday, down 7.4 percent to $49,752, its "
    "lowest since January 2024, capping an 18.5 percent weekly rout, the "
    "worst week since the FTX collapse in November 2022, as AI fears shake "
    "confidence in crypto encryption. Source: Wall Street Journal. "
    "3. RUSSIA ACCIDENT - A blast kills five at Russia's main "
    "nuclear-weapons research centre in Sarov: a gunpowder charge "
    "self-detonated on Thursday evening at a conventional munitions "
    "facility; officials say no radiation leaked and the fire was "
    "contained. Announced Friday. Sources: Wall Street Journal, CNN. "
    "4. LEBANON UNREST - A grenade and gunfire wound three Lebanese "
    "soldiers on Beirut's airport road during Hezbollah protests on "
    "Thursday night; the army confirms it on Friday and opens an inquiry, "
    "as Hezbollah calls a Friday of Rage. Source: Al Jazeera. 5. INDIA "
    "ECONOMY - India's central bank raises its repo rate by 50 basis "
    "points to 6.00 percent on Friday, the biggest hike since September "
    "2022, as October inflation of 6.1 percent tops its tolerance band. "
    "Sources: Wall Street Journal, RBI. 6. SWITZERLAND SPORT - Chess: World "
    "Championship Game 9 ends in a 41-move draw on Friday in Geneva; "
    "challenger Javokhir Sindarov leads defending champion Gukesh "
    "Dommaraju 5.5 to 3.5 with five games left and needs two more points "
    "for the title. Today is a rest day; Game 10 is Sunday. Source: "
    "Chess.com."
)

MAX_BYTES = 1024 * 1024
MAX_SIDE = 1024

_HERE = os.path.dirname(os.path.abspath(__file__))
_SOURCE = os.path.join(_HERE, "entry.png")


class EntryProblem(Exception):
    """Raised when the entry image fails any validation step."""


def _walk_segments(blob):
    """Scan the JPEG markers up to SOS and report what was found.

    Raises EntryProblem on a malformed structure. Returns the SOF
    dimensions and the COM text found along the way.
    """
    if len(blob) < 4 or blob[0:2] != b"\xff\xd8":
        raise EntryProblem("missing SOI marker: not a JPEG")
    if blob[-2:] != b"\xff\xd9":
        raise EntryProblem("missing EOI marker: not a whole JPEG")
    dims = None
    comment = None
    pos = 2
    while pos + 4 <= len(blob):
        if blob[pos] != 0xFF:
            raise EntryProblem("bad marker at offset %d" % pos)
        marker = blob[pos + 1]
        if marker == 0xDA:  # start of scan: entropy data follows
            break
        if marker == 0x01 or 0xD0 <= marker <= 0xD9:
            pos += 2
            continue
        size = struct.unpack(">H", blob[pos + 2:pos + 4])[0]
        if size < 2 or pos + 2 + size > len(blob):
            raise EntryProblem("truncated segment at offset %d" % pos)
        payload = blob[pos + 4:pos + 2 + size]
        if marker == 0xFE:  # COM
            if comment is not None:
                raise EntryProblem("more than one COM segment")
            comment = payload.decode("ascii", "strict")
        elif marker in (0xC0, 0xC1, 0xC2):  # SOF: image dimensions
            height, width = struct.unpack(">HH", payload[1:5])
            dims = (width, height)
        pos += 2 + size
    else:
        raise EntryProblem("no SOS marker found")
    if dims is None:
        raise EntryProblem("no SOF segment found")
    return dims, comment


def _validate(blob):
    """Run every gate on the raw entry bytes. Returns (width, height)."""
    if len(blob) > MAX_BYTES:
        raise EntryProblem(
            "entry.png is %d bytes, over the 1 MiB limit" % len(blob))
    dims, comment = _walk_segments(blob)
    width, height = dims
    if width > MAX_SIDE or height > MAX_SIDE:
        raise EntryProblem(
            "dimensions %dx%d exceed 1024x1024" % (width, height))
    if comment is None:
        raise EntryProblem("no COM segment: alt text is missing")
    if comment != ALT_TEXT:
        raise EntryProblem(
            "COM alt text differs from ALT_TEXT (%d chars read, "
            "%d expected)" % (len(comment), len(ALT_TEXT)))
    return dims


def _deliver(blob):
    """Write the validated bytes out and prove the copy is identical."""
    target = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if not target:
        raise EntryProblem("MAKEFUN_OUTPUT_DIR is not set")
    os.makedirs(target, exist_ok=True)
    path = os.path.join(target, "entry.png")
    with open(path, "wb") as handle:
        handle.write(blob)
    with open(path, "rb") as handle:
        back = handle.read()
    if back != blob:
        raise EntryProblem("written output differs from validated input")
    return path


def run():
    with open(_SOURCE, "rb") as handle:
        blob = handle.read()
    width, height = _validate(blob)
    _deliver(blob)
    print("entry.png: %dx%d, %d bytes, sha256 %s"
          % (width, height, len(blob), hashlib.sha256(blob).hexdigest()))
    print("alt text verified (%d chars); output byte-identical"
          % len(ALT_TEXT))


if __name__ == "__main__":
    try:
        run()
    except EntryProblem as problem:
        print("ERROR: " + str(problem), file=sys.stderr)
        sys.exit(1)
    except (OSError, UnicodeDecodeError, struct.error) as problem:
        print("ERROR: " + str(problem), file=sys.stderr)
        sys.exit(1)
