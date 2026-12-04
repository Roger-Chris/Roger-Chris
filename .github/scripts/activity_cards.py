"""Render a compact, responsive grid of public GitHub activity cards."""
from html import escape
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ASSETS = Path(__file__).resolve().parents[2] / "assets"
SURFACE = "#252427"
BORDER = "#59473b"
TEXT = "#f9e8d5"
AMBER = "#ffb65f"
TRACK = "#3c3330"
TITLE = ImageFont.load_default(size=21)
LABEL = ImageFont.load_default(size=16)
VALUE = ImageFont.load_default(size=19)


def panel(draw, box, title):
    left, top, right, bottom = box
    draw.rounded_rectangle((left, top, right - 1, bottom - 1), radius=11, fill=SURFACE, outline=BORDER)
    draw.text((left + 15, top + 21), title, font=TITLE, fill=TEXT, anchor="lm")
    draw.line((left + 15, top + 39, right - 15, top + 39), fill=BORDER)


def metrics(draw, box, title, items):
    panel(draw, box, title)
    left, top, right, _ = box
    for index, (label, count) in enumerate(items):
        y = top + 58 + index * 24
        draw.text((left + 15, y), label, font=LABEL, fill=TEXT, anchor="lm")
        draw.text((right - 15, y), f"{count:,}", font=VALUE, fill=AMBER, anchor="rm")


def language_chart(draw, box, languages):
    panel(draw, box, "Languages")
    left, top, right, _ = box
    if not languages:
        draw.text((left + 15, top + 58), "No languages reported", font=LABEL, fill=TEXT, anchor="lm")
        return

    largest = languages[0][1]
    names_width = max(LABEL.getlength(language) for language, _ in languages)
    bar_start = min(round(left + 27 + names_width), right - 77)
    bar_end = right - 45
    for index, (language, count) in enumerate(languages):
        y = top + 58 + index * 24
        font = LABEL
        if LABEL.getlength(language) > bar_start - left - 23:
            size = max(10, round(16 * (bar_start - left - 26) / LABEL.getlength(language)))
            font = ImageFont.load_default(size=size)
        draw.text((left + 15, y), language, font=font, fill=TEXT, anchor="lm")
        draw.rounded_rectangle((bar_start, y - 3, bar_end, y + 3), radius=3, fill=TRACK)
        filled = max(6, round((bar_end - bar_start) * count / largest))
        draw.rounded_rectangle((bar_start, y - 3, bar_start + filled, y + 3), radius=3, fill=AMBER)
        draw.text((right - 15, y), str(count), font=LABEL, fill=TEXT, anchor="rm")


def render_activity(stats, languages, recent):
    gap = 10
    chart_height = max(116, 50 + 24 * len(languages))
    short_recent = (recent[0], ("Pull requests", recent[1][1]))

    top_height = 128
    chart_top = top_height + gap
    for width, filename in ((744, "activity-cards.png"), (440, "activity-cards-mobile.png")):
        column = (width - gap) // 2
        image = Image.new("RGBA", (width, chart_top + chart_height))
        draw = ImageDraw.Draw(image)
        metrics(draw, (0, 0, column, top_height), "Stats", stats)
        metrics(draw, (column + gap, 0, width, top_height), "Last 60 days", short_recent)
        language_chart(draw, (0, chart_top, width, image.height), languages)
        image.save(ASSETS / filename, optimize=True)

    all_time = "; ".join(f"{count:,} {label.lower()}" for label, count in stats)
    recent_counts = "; ".join(f"{count:,} {label.lower()}" for label, count in recent)
    language_counts = ", ".join(f"{language} ({count})" for language, count in languages)
    alt = escape(
        f"Stats: {all_time}. Last 60 days: {recent_counts}. "
        f"Languages by repository: {language_counts or 'none reported'}.", quote=True,
    )
    return (
        '<picture>\n'
        f'  <source media="(max-width: 640px)" srcset="./assets/activity-cards-mobile.png">\n'
        f'  <img src="./assets/activity-cards.png" alt="{alt}">\n'
        '</picture>'
    )
