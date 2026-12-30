"""Карточки 1080x1080. Номер выпуска меняет палитру, макеты, обложку и концовку."""
import io
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

FONT = str(Path(__file__).parent / "font.ttf")
S = 1080
WHITE = (250, 250, 250)
PALETTES = [  # акцент, тёмный, светлый
    ((214, 255, 32), (8, 8, 10), (250, 250, 250)),    # лайм
    ((255, 122, 0), (20, 14, 10), (248, 240, 228)),   # оранжевый
    ((0, 229, 255), (8, 14, 38), (235, 248, 255)),    # неон
    ((255, 58, 48), (18, 18, 18), (246, 238, 228)),   # красный журнал
    ((255, 209, 0), (38, 18, 64), (255, 247, 214)),   # золото и фиолет
    ((255, 60, 172), (16, 8, 30), (255, 236, 248)),   # розовый синтвейв
]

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
    while size >= smallest:
        f = font(size)
        lines = wrap(draw, text, f, width)
        if len(lines) <= max_lines and all(draw.textlength(x, font=f) <= width for x in lines):
            return f, lines
        size -= 4
    f = font(smallest)
    lines = wrap(draw, text, f, width)[:max_lines] or [""]
    while draw.textlength(lines[-1] + "…", font=f) > width and len(lines[-1]) > 1:
        lines[-1] = lines[-1][:-1]
    lines[-1] = lines[-1].rstrip(" ,.:") + "…"
    return f, lines

def text_block(d, text, x, y, width, max_lines, size, color, center=False):
    f, lines = fit(d, text, width, max_lines, size, max(20, size // 2))
    for line in lines:
        d.text((x + width / 2, y) if center else (x, y), line, font=f, fill=color, anchor="ma" if center else "la")
        y += int(f.size * 1.15)
    return y

def big(img, text, x, y, width, height, color, stretch=1.0, center=False):
    """Высокий плотный заголовок в заданном прямоугольнике."""
    f = font(200)
    box = ImageDraw.Draw(img).textbbox((0, 0), text, font=f)
    mask = Image.new("L", (box[2] - box[0], box[3] - box[1]))
    ImageDraw.Draw(mask).text((-box[0], -box[1]), text, font=f, fill=255)
    w = min(width, int(mask.width * height / mask.height * stretch))
    img.paste(Image.new("RGB", (w, height), color), (x + (width - w) // 2 if center else x, y),
              mask.resize((w, height), Image.LANCZOS))

def chip(d, x, y, text, fill, ink, size):
    f = font(size)
    w, h = d.textlength(text, font=f) + 40, size + 26
    d.polygon([(x + 12, y), (x + w + 12, y), (x + w, y + h), (x, y + h)], fill=fill)
    d.text((x + 26, y + h / 2), text, font=f, fill=ink, anchor="lm")

def art(data, w, h):
    return ImageOps.fit(Image.open(io.BytesIO(data)).convert("RGB"), (w, h), centering=(0.5, 0.3))

def dim(data, level, blur=6):
    return ImageEnhance.Brightness(art(data, S, S).filter(ImageFilter.GaussianBlur(blur))).enhance(level)

def save(img):
    out = io.BytesIO()
    img.convert("RGB").save(out, "PNG")
    return out.getvalue()

W, H = 1080, 1920
RED, GOLD, DARK = (228, 30, 62), (255, 200, 66), (10, 10, 16)
ACCENTS = [GOLD, (72, 219, 251), (184, 140, 255), (80, 236, 160), (255, 122, 0), (214, 255, 32)]

def jpg(img):
    out = io.BytesIO()
    img.convert("RGB").save(out, "JPEG", quality=92)
    return out.getvalue()

def mark(data):
    """Отпечаток картинки, чтобы не ставить одну и ту же дважды."""
    px = list(Image.open(io.BytesIO(data)).convert("L").resize((9, 8)).getdata())
    return sum(1 << i for i, (y, x) in enumerate((y, x) for y in range(8) for x in range(8)) if px[y * 9 + x] > px[y * 9 + x + 1])

def distinct(data, seen):
    try:
        m = mark(data)
    except OSError:
        return False
    if any(bin(m ^ s).count("1") <= 4 for s in seen):
        return False
    seen.append(m)
    return True

def blurred(data, level=0.35):
    return ImageEnhance.Brightness(art(data, W, H).filter(ImageFilter.GaussianBlur(20))).enhance(level)

def fade(img, start, end, color=DARK):
    layer = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(layer)
    for y in range(start, img.height):
        d.line([(0, y), (W, y)], fill=color + (min(250, int(250 * (y - start) / max(end - start, 1))),))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")

def badge(d, x, y, text, fill, ink, size, right=False):
    f = font(size)
    w = d.textlength(text, font=f) + 44
    x = x - w if right else x
    d.rounded_rectangle([x, y, x + w, y + size + 34], 16, fill=fill)
    d.text((x + 22, y + (size + 34) / 2), text, font=f, fill=ink, anchor="lm")

def lines_at(d, text, y, size, color, max_lines=3, width=960, x=60):
    f, rows = fit(d, text, width, max_lines, size, size // 2)
    for row in rows:
        d.text((x + width / 2, y), row, font=f, fill=color, anchor="ma", stroke_width=3, stroke_fill=DARK)
        y += int(f.size * 1.16)
    return y

def cover(arts, tags, headline, teaser, theme=0):
    acc = ACCENTS[theme % len(ACCENTS)]
    img = Image.new("RGB", (W, H), DARK)
    img.paste(art(arts[0], W, 1120), (0, 0))
    img = fade(img, 640, 1100)
    d = ImageDraw.Draw(img)
    badge(d, 50, 150, "АКТУАЛОЧКА ПОДЪЕХАЛА", RED, WHITE, 50)
    badge(d, 50, 250, "СВЕЖИЕ ИГРОВЫЕ НОВОСТИ", GOLD, DARK, 34)
    badge(d, W - 50, 345, f"НОВОСТЕЙ: {len(arts)}", WHITE, DARK, 32, right=True)
    words = headline.upper().split()
    cut = max(1, len(words) // 2)
    y = lines_at(d, " ".join(words[:cut]), 870, 112, WHITE, 2)
    y = lines_at(d, " ".join(words[cut:]), y, 112, acc, 2)
    lines_at(d, teaser, max(y + 15, 1180), 40, WHITE, 1)
    rest = list(zip(arts[1:5], tags[1:5]))
    for n, (data, tag) in enumerate(rest):
        x, y = 50 + (n % 2) * 500, 1260 + (n // 2) * 210
        color = ACCENTS[(theme + n) % len(ACCENTS)]
        img.paste(art(data, 480, 190), (x, y))
        d = ImageDraw.Draw(img)
        d.rectangle([x, y, x + 480, y + 190], outline=color, width=5)
        f, rows = fit(d, tag.upper(), 420, 1, 32, 20)
        badge(d, x + 14, y + 120, rows[0], color, DARK, f.size)
    d.rounded_rectangle([24, 90, W - 24, 1720], 36, outline=acc, width=4)
    return jpg(img)

def render(n, data, headline, subtitle, cta, theme=0):
    acc = ACCENTS[(theme + n) % len(ACCENTS)]
    style = (theme + n) % 3
    wide = art(data, W, 760)
    if style == 0:  # картинка сверху, переход в тёмный низ
        img = blurred(data)
        img.paste(art(data, W, 1100), (0, 0))
        img = fade(img, 760, 1100)
        top = 1130
    elif style == 1:  # кадр в рамке на размытом фоне
        img = blurred(data)
        img.paste(art(data, 980, 700), (50, 330))
        ImageDraw.Draw(img).rounded_rectangle([42, 322, 1038, 1038], 18, outline=acc, width=8)
        top = 1110
    else:  # заголовок сверху, кадр в середине
        img = blurred(data, 0.25)
        img.paste(wide, (0, 690))
        ImageDraw.Draw(img).rectangle([0, 674, W, 690], fill=acc)
        top = 300
    d = ImageDraw.Draw(img)
    badge(d, 50, 150, "RETROPAY NEWS", DARK, acc, 34)
    badge(d, W - 50, 150, str(n + 1), acc, DARK, 44, right=True)
    y = lines_at(d, headline.upper(), top, 76, WHITE, 3 if style == 2 else 4)
    if style == 2:
        y = 1500
    lines_at(d, subtitle, y + 30, 42, acc, 3)
    badge(d, 50, 1720, "@ReTroPayNews", acc, DARK, 30)
    return jpg(img)

def ending(question, theme=0, data=None, holidays=False):
    img = blurred(data, 0.28) if data else Image.new("RGB", (W, H), DARK)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([30, 90, W - 30, 1780], 36, outline=GOLD, width=4)
    d.ellipse([400, 260, 680, 540], fill=(41, 169, 235), outline=GOLD, width=8)
    d.polygon([(452, 398), (628, 328), (598, 478), (548, 440), (520, 470), (514, 420)], fill=WHITE)
    d.line([(514, 420), (590, 362)], fill=(41, 169, 235), width=8)
    lines_at(d, "ЭТО ЕЩЁ", 620, 130, WHITE, 1)
    lines_at(d, "НЕ ВСЁ...", 780, 130, GOLD, 1)
    lines_at(d, "Больше игровых новостей — в нашем Telegram", 990, 52, WHITE, 2)
    d.rounded_rectangle([130, 1180, 950, 1340], 26, fill=GOLD)
    f, rows = fit(d, "@ReTroPayNews", 760, 1, 76, 40)
    d.text((540, 1260), rows[0], font=f, fill=DARK, anchor="mm")
    lines_at(d, "Найди в поиске Telegram и подписывайся", 1400, 40, WHITE, 2)
    lines_at(d, question, 1540, 40, GOLD, 2)
    if holidays:
        lines_at(d, "С наступающими праздниками!", 1680, 34, WHITE, 1)
    return jpg(img)
