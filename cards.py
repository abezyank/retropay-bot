"""Карточки 1080x1080 из настоящих картинок игр. Шесть разных стилей."""
import io
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

FONT = str(Path(__file__).parent / "font.ttf")
S = 1080
BLACK, WHITE, LIME, ORANGE = (8, 8, 10), (250, 250, 250), (176, 255, 0), (255, 122, 0)
STYLES = [  # название, акцент, цвет панели, цвет текста
    ("cinematic", ORANGE, BLACK, WHITE), ("dark", WHITE, (14, 14, 18), WHITE),
    ("neon", LIME, BLACK, WHITE), ("editorial", ORANGE, WHITE, BLACK),
    ("retro", ORANGE, (24, 12, 4), WHITE), ("ultra", LIME, BLACK, WHITE)]

def font(size):
    return ImageFont.truetype(FONT, size)

def wrap(draw, text, f, width):
    lines, line = [], ""
    for word in text.split():
        test = (line + " " + word).strip()
        if draw.textlength(test, font=f) <= width or not line:
            line = test
        else:
            lines.append(line)
            line = word
    return lines + [line] if line else lines

def fit(draw, text, width, max_lines, size, smallest):
    """Крупнейший шрифт, при котором текст помещается; иначе обрезаем по словам."""
    while size >= smallest:
        f = font(size)
        lines = wrap(draw, text, f, width)
        if len(lines) <= max_lines and all(draw.textlength(x, font=f) <= width for x in lines):
            return f, lines
        size -= 4
    f = font(smallest)
    lines = wrap(draw, text, f, width)[:max_lines]
    lines[-1] = lines[-1].rstrip(" ,.:") + "…"
    return f, lines

def background(data, height):
    """Картинка целиком на размытой копии: ничего важного не обрезается."""
    art = Image.open(io.BytesIO(data)).convert("RGB")
    back = ImageOps.fit(art, (S, S)).filter(ImageFilter.GaussianBlur(28))
    back = ImageEnhance.Brightness(back).enhance(0.45)
    if 0.9 <= art.width / art.height <= 2.0:
        front = ImageOps.fit(art, (S, height), centering=(0.5, 0.35))
        top = 0
    else:
        front = ImageOps.contain(art, (S, height))
        top = (height - front.height) // 2
    front = ImageEnhance.Contrast(ImageEnhance.Sharpness(front).enhance(1.3)).enhance(1.08)
    back.paste(front, ((S - front.width) // 2, top))
    return back

def render(n, data, headline, subtitle, cta):
    name, accent, panel, ink = STYLES[n % len(STYLES)]
    img = background(data, 700).convert("RGBA")
    layer = Image.new("RGBA", (S, S))
    d = ImageDraw.Draw(layer)
    top = 610
    if name in ("cinematic", "neon", "ultra"):  # плавный переход в тёмный низ
        for y in range(440, S):
            d.line([(0, y), (S, y)], fill=panel + (min(250, int((y - 440) * 1.15)),))
    elif name == "editorial":
        d.rectangle([0, top, S, S], fill=panel + (255,))
        d.rectangle([60, top - 8, 360, top + 8], fill=accent + (255,))
    elif name == "dark":
        d.rectangle([36, top, S - 36, S - 36], fill=panel + (238,))
        d.rectangle([24, 24, S - 24, S - 24], outline=(255, 255, 255, 170), width=2)
    else:  # retro
        d.rectangle([0, top, S, S], fill=panel + (245,))
        for i, color in enumerate((ORANGE, LIME, WHITE)):
            d.rectangle([0, top + i * 12, S, top + i * 12 + 7], fill=color + (255,))
        for y in range(0, top, 6):
            d.line([(0, y), (S, y)], fill=(0, 0, 0, 45))
    if name == "cinematic":
        d.rectangle([0, 0, S, 22], fill=BLACK + (255,))
    if name == "neon":
        d.rectangle([14, 14, S - 14, S - 14], outline=accent + (255,), width=6)
    img = Image.alpha_composite(img, layer)
    d = ImageDraw.Draw(img)

    logo = font(30)
    w = d.textlength("RETROPAY NEWS", font=logo)
    d.rounded_rectangle([48, 46, 48 + w + 40, 108], 10, fill=BLACK)
    d.text((68, 60), "RETROPAY NEWS", font=logo, fill=accent)

    num = str(n + 1)
    d.ellipse([S - 140, 40, S - 48, 132], fill=accent)
    d.text((S - 94, 86), num, font=font(50), fill=BLACK, anchor="mm")

    y = 650
    head, lines = fit(d, headline.upper(), 950, 3, 70, 44)
    for line in lines:
        d.text((64, y), line, font=head, fill=ink)
        y += int(head.size * 1.13)
    sub, lines = fit(d, subtitle, 950, 2, 32, 26)
    y += 10
    for line in lines:
        d.text((64, y), line, font=sub, fill=ink if name == "editorial" else accent)
        y += int(sub.size * 1.25)

    d.rectangle([64, 978, 1016, 981], fill=accent)
    small = font(27)
    d.text((64, 1000), cta, font=small, fill=ink)
    tg = "Telegram: @ReTroPayNews"
    d.text((1016 - d.textlength(tg, font=small), 1000), tg, font=small, fill=ink)
    out = io.BytesIO()
    img.convert("RGB").save(out, "PNG")
    return out.getvalue()

def _slide(data, accent, lines, sub, bottom):
    """Крупный текст по центру поверх затемнённой картинки (обложка и концовка)."""
    img = ImageOps.fit(Image.open(io.BytesIO(data)).convert("RGB"), (S, S))
    img = ImageEnhance.Brightness(img.filter(ImageFilter.GaussianBlur(5))).enhance(0.35)
    d = ImageDraw.Draw(img)
    d.rectangle([24, 24, S - 24, S - 24], outline=accent, width=8)

    def center(text, y, f, fill):
        d.text(((S - d.textlength(text, font=f)) / 2, y), text, font=f, fill=fill)

    center("RETROPAY NEWS", 80, font(38), accent)
    y = 280
    for n, line in enumerate(lines):
        f, _ = fit(d, line, 960, 1, 130, 50)
        center(line, y, f, accent if n == 0 else WHITE)
        y += int(f.size * 1.2)
    center(sub, max(y + 50, 760), fit(d, sub, 940, 1, 46, 28)[0], WHITE)
    d.rounded_rectangle([200, 880, S - 200, 970], 20, fill=accent)
    center(bottom, 902, fit(d, bottom, 640, 1, 36, 24)[0], BLACK)
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()

def cover(data):
    return _slide(data, LIME, ["6", "НОВОСТЕЙ,", "ПОКА ТЫ ИГРАЛ"], "Какую из них ты пропустил?", "ЛИСТАЙ →")

def ending(data):
    return _slide(data, ORANGE, ["КАКУЮ", "ЖДЁШЬ?", "ПИШИ ЦИФРУ 1–6"],
                  "Продолжение в нашем Telegram", "@ReTroPayNews")
