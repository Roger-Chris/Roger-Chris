"""Render the profile's public activity cards as PNGs."""
from html import escape
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ASSETS = Path(__file__).resolve().parents[2] / "assets"
WIDTH = 744
BACKGROUND = "#1c1d20"
SURFACE = "#252427"
BORDER = "#59473b"
TEXT = "#f9e8d5"
MUTED = "#d0b9a5"
AMBER = "#ffb65f"
TRACK = "#3c3330"


def card(height):
    image = Image.new("RGB", (WIDTH, height), BACKGROUND)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((1, 1, WIDTH - 2, height - 2), radius=14, fill=SURFACE, outline=BORDER, width=2)
    return image, draw


def metrics(items):
    image, draw = card(146)
    label_font = ImageFont.load_default(size=25)
    value_font = ImageFont.load_default(size=52)
    column_width = (WIDTH - 48) / len(items)
    for index, (label, value) in enumerate(items):
        x = round(24 + column_width * index)
        if index:
            draw.line((x, 24, x, 122), fill=BORDER, width=2)
        draw.rectangle((x + 15, 27, x + 36, 29), fill=AMBER)
        draw.text((x + 15, 39), f"{value:,}", font=value_font, fill=AMBER, stroke_width=1, anchor="lt")
        draw.text((x + 15, 101), label, font=label_font, fill=TEXT, anchor="lt")
    return image


def language_chart(languages):
    image, draw = card(max(100, 38 + 46 * len(languages)))
    font = ImageFont.load_default(size=26)
    if not languages:
        draw.text((26, 36), "No languages reported yet", font=font, fill=TEXT, anchor="lt")
        return image

    maximum = languages[0][1]
    for index, (language, count) in enumerate(languages):
        y = 39 + 46 * index
        draw.text((26, y), language, font=font, fill=TEXT, anchor="lm")
        draw.rounded_rectangle((250, y - 7, 658, y + 7), radius=7, fill=TRACK)
        filled = max(14, round(408 * count / maximum))
        draw.rounded_rectangle((250, y - 7, 250 + filled, y + 7), radius=7, fill=AMBER)
        draw.text((714, y), str(count), font=font, fill=MUTED, anchor="rm")
    return image


def render_activity(stats, languages, recent):
    captions = (
        "Public GitHub activity: " + "; ".join(f"{count:,} {label.lower()}" for label, count in stats),
        "Repositories by primary language: " + ", ".join(
            f"{language} ({count})" for language, count in languages
        ) if languages else "No languages reported yet",
        "Last 60 days: " + "; ".join(f"{count:,} {label}" for label, count in recent),
    )
    cards = (
        ("Stats", "activity-stats", metrics(stats), captions[0]),
        ("Languages", "activity-languages", language_chart(languages), captions[1]),
        ("Last 60 days", "activity-recent", metrics(recent), captions[2]),
    )
    sections = []
    for heading, name, image, alt in cards:
        image.save(ASSETS / f"{name}.png", optimize=True)
        sections.append(
            f'### {heading}\n\n<img src="./assets/{name}.png" width="{WIDTH}" height="{image.height}" alt="{escape(alt, quote=True)}">'
        )
    return "\n\n".join(sections)
