#!/usr/bin/env python3
"""Build-time renderer for the news-image-20261206 entry.

Draws a one-page newspaper front page summing up the world news of
Sunday 6 December 2026 and writes it as a deterministic 1024x1024 PNG
called ``entry.png`` next to this file.

This file runs ONLY at build time (on the author's machine, where Pillow
is available). The grader never runs it: ``main.py`` is stdlib-only and
just copies ``entry.png`` to ``$MAKEFUN_OUTPUT_DIR``.

Determinism: fixed facts below, fixed fonts, fixed layout, no network,
no randomness, no timestamps in the PNG. Running it twice produces a
byte-identical file.
"""

import hashlib
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "entry.png"

W = H = 1024
MARGIN = 34
GAP = 11
TOP = 22
BOTTOM = 16

PAPER = (247, 243, 234)
CARD = (255, 253, 247)
INK = (20, 20, 20)
RED = (163, 18, 18)
GREY = (107, 101, 90)
BORDER = (207, 199, 180)
TINT = (243, 233, 216)

SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# The six verified stories of 6 December 2026.
STORIES = [
    {
        "kicker": "UNITED STATES  \u00b7  JUSTICE",
        "headline": "Fort Hood gunman executed by firing squad",
        "body": (
            "Former US Army Maj. Nidal Malik Hasan was executed by firing "
            "squad on Saturday at Fort Hood, Texas \u2014 the same base "
            "where he killed 13 people and wounded more than 30 in a 2009 "
            "shooting. The Army said he was pronounced dead at 1:17 p.m. "
            "local time."
        ),
        "highlight": (
            "First US military execution since 1961 \u2014 and the first "
            "by firing squad since 1945."
        ),
        "lead": True,
    },
    {
        "kicker": "PAKISTAN  \u00b7  SECURITY",
        "headline": "Eight hostages killed in attack on Pakistan mine",
        "body": (
            "Balochistan Liberation Front militants stormed the Reko Diq "
            "copper-and-gold mine, seizing around 30 workers. Security "
            "forces killed all seven gunmen, but eight hostages \u2014 five "
            "Pakistanis, two South Africans and one Australian \u2014 were "
            "executed."
        ),
        "highlight": "About 950 people were rescued from the camp.",
        "lead": False,
    },
    {
        "kicker": "CHINA  \u00b7  DISASTER",
        "headline": "Tunnel fire in China kills 26",
        "body": (
            "A truck caught fire inside the Jikeng Tunnel on the "
            "Shenyang\u2013Haikou Expressway in Fujian province late on "
            "Friday, filling the 2.4 km tunnel with thick smoke. "
            "Twenty-six people died \u2014 most of them passengers on a "
            "bus trapped behind the truck."
        ),
        "highlight": "The world\u2019s deadliest road tunnel fire in years.",
        "lead": False,
    },
    {
        "kicker": "UKRAINE  \u00b7  WAR",
        "headline": "MI6 chief: 600,000 Russian troops killed",
        "body": (
            "More than 600,000 Russian troops have been killed in Ukraine "
            "since the full-scale invasion, MI6 chief Blaise Metreweli "
            "said on Saturday at the Doha Forum. She put total Russian "
            "casualties above 1.6 million, with about 50,000 killed or "
            "wounded each month."
        ),
        "highlight": "Russia took just over 0.3% of Ukrainian land this year.",
        "lead": False,
    },
    {
        "kicker": "GULF  \u00b7  CONFLICT",
        "headline": "US F-16 down near Hormuz; pilot rescued by drone boat",
        "body": (
            "A US Air Force F-16 went down near the Strait of Hormuz on "
            "Friday. The pilot ejected off the coast of Oman and was "
            "pulled from the water by an uncrewed US Navy drone boat, in "
            "good condition. The cause is under investigation."
        ),
        "highlight": "A US official said a missile likely brought it down.",
        "lead": False,
    },
    {
        "kicker": "ECONOMY  \u00b7  UNITED STATES",
        "headline": "US jobs shock: 6,000 lost in November",
        "body": (
            "US employers cut 6,000 jobs in November, the Bureau of Labor "
            "Statistics reported on Friday \u2014 far below the roughly "
            "86,000 gain economists expected. The unemployment rate still "
            "edged down to 4.0%, largely because 178,000 people left the "
            "workforce altogether."
        ),
        "highlight": (
            "September and October payrolls were revised down by 78,000 "
            "combined."
        ),
        "lead": False,
    },
]

ALSO = (
    "Trump names UN ambassador Mike Waltz as White House press secretary, "
    "starting 1 January \u00b7 Former Trump adviser John Bolton jailed for "
    "six months over mishandling classified material."
)

FOOTER = (
    "Sources: Associated Press \u00b7 Reuters \u00b7 Xinhua / CCTV \u00b7 CBS "
    "News \u00b7 US Bureau of Labor Statistics \u00b7 US Central Command "
    "\u2014 All facts checked on 6 December 2026."
)
FOOTER_2 = (
    "Rendered deterministically from the facts in render.py \u2014 no "
    "network, no live data at render time."
)


def load_font(path, size):
    try:
        return ImageFont.truetype(path, max(8, int(size)))
    except OSError:
        return ImageFont.load_default()


def fonts_for(scale):
    def f(path, size):
        return load_font(path, size * scale)

    return {
        "title": f(SERIF_B, 56),
        "date": f(SANS_B, 21),
        "sub": f(SANS, 17),
        "kicker": f(SANS_B, 14),
        "head_lead": f(SERIF_B, 36),
        "head_card": f(SERIF_B, 25),
        "head_jobs": f(SERIF_B, 31),
        "body_lead": f(SANS, 18),
        "body": f(SANS, 16),
        "hi": f(SANS_B, 16),
        "also_label": f(SANS_B, 14),
        "also": f(SANS, 15),
        "foot": f(SANS, 13),
    }


def lh(font, mult=1.26):
    return max(10, round(font.size * mult))


def wrap(draw, text, font, max_w):
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def text_h(draw, text, font):
    # Anchor "lt": y is the top of the text bounding box, so the height
    # is exactly the bbox height and the next element can follow it
    # without overlapping the glyphs.
    box = draw.textbbox((0, 0), text, font=font, anchor="lt")
    return box[3] - box[1]


def draw_centered(draw, y, text, font, fill):
    w = draw.textlength(text, font=font)
    draw.text(((W - w) / 2, y), text, font=font, fill=fill, anchor="lt")
    return y + text_h(draw, text, font)


def measure_card(draw, fonts, story, width, jobs=False):
    pad = 13
    inner = width - 2 * pad
    head_font = fonts["head_jobs"] if jobs else (
        fonts["head_lead"] if story["lead"] else fonts["head_card"])
    body_font = fonts["body_lead"] if story["lead"] else fonts["body"]
    head_lines = wrap(draw, story["headline"], head_font, inner)
    body_lines = wrap(draw, story["body"], body_font, inner)
    hi_lines = wrap(draw, story["highlight"], fonts["hi"], inner - 16)
    h = pad
    h += lh(fonts["kicker"]) + 8          # kicker chip
    h += 6
    h += len(head_lines) * lh(head_font, 1.14)
    h += 6
    h += 1                                # rule
    h += 7
    h += len(body_lines) * lh(body_font)
    h += 7
    if story["lead"] or jobs:
        h += len(hi_lines) * lh(fonts["hi"]) + 16   # tinted box
    else:
        h += len(hi_lines) * lh(fonts["hi"])
    h += pad
    return {
        "height": h,
        "head_lines": head_lines,
        "body_lines": body_lines,
        "hi_lines": hi_lines,
        "head_font": head_font,
        "body_font": body_font,
        "pad": pad,
        "inner": inner,
    }


def draw_card(draw, fonts, x, y, width, story, height=None, jobs=False):
    m = measure_card(draw, fonts, story, width, jobs=jobs)
    total = height if height is not None else m["height"]
    draw.rounded_rectangle(
        [x, y, x + width - 1, y + total - 1],
        radius=10, fill=CARD, outline=BORDER, width=1)
    cy = y + m["pad"]
    # Kicker chip: black rounded rect, white bold text.
    chip_font = fonts["kicker"]
    chip_w = draw.textlength(story["kicker"], font=chip_font) + 20
    chip_h = lh(chip_font) + 8
    draw.rounded_rectangle(
        [x + m["pad"], cy, x + m["pad"] + chip_w - 1, cy + chip_h - 1],
        radius=5, fill=INK)
    draw.text((x + m["pad"] + 10, cy + 4), story["kicker"],
              font=chip_font, fill=(255, 255, 255))
    cy += chip_h + 6
    # Headline.
    for line in m["head_lines"]:
        draw.text((x + m["pad"], cy), line, font=m["head_font"], fill=INK)
        cy += lh(m["head_font"], 1.14)
    cy += 6
    draw.line([(x + m["pad"], cy), (x + m["pad"] + m["inner"], cy)],
              fill=BORDER, width=1)
    cy += 8
    # Body.
    for line in m["body_lines"]:
        draw.text((x + m["pad"], cy), line, font=m["body_font"], fill=INK)
        cy += lh(m["body_font"])
    cy += 7
    # Highlight: tinted box for lead/jobs, plain red bold otherwise.
    if story["lead"] or jobs:
        box_h = len(m["hi_lines"]) * lh(fonts["hi"]) + 16
        draw.rounded_rectangle(
            [x + m["pad"], cy, x + m["pad"] + m["inner"], cy + box_h - 1],
            radius=7, fill=TINT)
        hy = cy + 8
        for line in m["hi_lines"]:
            draw.text((x + m["pad"] + 8, hy), line,
                      font=fonts["hi"], fill=RED)
            hy += lh(fonts["hi"])
    else:
        for line in m["hi_lines"]:
            draw.text((x + m["pad"], cy), line, font=fonts["hi"], fill=RED)
            cy += lh(fonts["hi"])
    return y + total


def draw_masthead(draw, fonts, y):
    y = draw_centered(draw, y, "THE WORLD TODAY", fonts["title"], INK)
    y += 8
    draw.line([(MARGIN, y), (W - MARGIN, y)], fill=INK, width=4)
    y += 7
    y = draw_centered(draw, y, "SUNDAY 6 DECEMBER 2026",
                      fonts["date"], RED)
    y += 5
    y = draw_centered(
        draw, y, "Six stories that defined the day  \u00b7  One page, "
        "every fact checked", fonts["sub"], GREY)
    y += 7
    draw.line([(MARGIN, y), (W - MARGIN, y)], fill=INK, width=2)
    return y + 2


def draw_also(draw, fonts, y):
    width = W - 2 * MARGIN
    pad = 16
    inner = width - 2 * pad
    label = "ALSO IN THE NEWS"
    lines = wrap(draw, ALSO, fonts["also"], inner)
    total = pad + lh(fonts["also_label"]) + 6 + len(lines) * lh(fonts["also"]) + pad
    draw.rounded_rectangle(
        [MARGIN, y, MARGIN + width - 1, y + total - 1],
        radius=10, fill=TINT)
    cy = y + pad
    draw.text((MARGIN + pad, cy), label, font=fonts["also_label"], fill=RED)
    cy += lh(fonts["also_label"]) + 6
    for line in lines:
        draw.text((MARGIN + pad, cy), line, font=fonts["also"], fill=INK)
        cy += lh(fonts["also"])
    return y + total


def draw_footer(draw, fonts, y):
    draw.line([(MARGIN, y), (W - MARGIN, y)], fill=BORDER, width=1)
    y += 10
    for text in (FOOTER, FOOTER_2):
        for line in wrap(draw, text, fonts["foot"], W - 2 * MARGIN):
            draw.text((MARGIN, y), line, font=fonts["foot"], fill=GREY)
            y += lh(fonts["foot"], 1.35)
    return y


def build(scale):
    img = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(img)
    fonts = fonts_for(scale)
    y = TOP
    y = draw_masthead(draw, fonts, y)
    y += GAP
    y = draw_card(draw, fonts, MARGIN, y, W - 2 * MARGIN, STORIES[0])
    y += GAP
    col_w = (W - 2 * MARGIN - GAP) // 2
    for pair in ((STORIES[1], STORIES[2]), (STORIES[3], STORIES[4])):
        h_left = measure_card(draw, fonts, pair[0], col_w)["height"]
        h_right = measure_card(draw, fonts, pair[1], col_w)["height"]
        row_h = max(h_left, h_right)
        draw_card(draw, fonts, MARGIN, y, col_w, pair[0], height=row_h)
        draw_card(draw, fonts, MARGIN + col_w + GAP, y, col_w, pair[1],
                  height=row_h)
        y += row_h + GAP
    y = draw_card(draw, fonts, MARGIN, y, W - 2 * MARGIN, STORIES[5],
                  jobs=True)
    y += GAP
    y = draw_also(draw, fonts, y)
    y += GAP
    y = draw_footer(draw, fonts, y)
    return img, y


def main():
    chosen = None
    for step in range(0, 41):
        scale = round(1.00 - 0.01 * step, 2)
        img, used = build(scale)
        if used <= H - BOTTOM:
            chosen = (scale, img, used)
            break
    if chosen is None:
        raise SystemExit("layout does not fit even at scale 0.60")
    scale, img, used = chosen
    img.save(OUT, format="PNG")
    digest = hashlib.sha256(OUT.read_bytes()).hexdigest()
    print(f"scale={scale} used_height={used}/{H} size={img.size} "
          f"bytes={OUT.stat().st_size} sha256={digest}")


if __name__ == "__main__":
    main()
