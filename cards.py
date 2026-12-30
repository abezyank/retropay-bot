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

W, H = 1080, 1080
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
    img.paste(art(arts[0], W, 650), (0, 0))
    img = fade(img, 300, 640)
    d = ImageDraw.Draw(img)
    badge(d, 50, 52, "АКТУАЛОЧКА ПОДЪЕХАЛА", RED, WHITE, 42)
    badge(d, 50, 138, "СВЕЖИЕ ИГРОВЫЕ НОВОСТИ", GOLD, DARK, 30)
    badge(d, W - 50, 138, f"НОВОСТЕЙ: {len(arts)}", WHITE, DARK, 30, right=True)
    words = headline.upper().split()
    cut = max(1, len(words) // 2)
    y = lines_at(d, " ".join(words[:cut]), 415, 90, WHITE, 1)
    lines_at(d, " ".join(words[cut:]), y, 90, acc, 1)
    lines_at(d, teaser, 640, 34, WHITE, 1)
    for n, (data, tag) in enumerate(list(zip(arts[1:5], tags[1:5]))):
        x, y = 50 + (n % 2) * 500, 700 + (n // 2) * 170
        color = ACCENTS[(theme + n) % len(ACCENTS)]
        wide = 980 if n == 2 and len(arts) == 4 else 480  # три плитки: нижняя во всю ширину
        img.paste(art(data, wide, 156), (x, y))
        d = ImageDraw.Draw(img)
        d.rectangle([x, y, x + wide, y + 156], outline=color, width=5)
        f, rows = fit(d, tag.upper(), 420, 1, 28, 18)
        badge(d, x + 12, y + 92, rows[0], color, DARK, f.size)
    d.rounded_rectangle([24, 24, W - 24, H - 24], 36, outline=acc, width=4)
    return jpg(img)

def render(n, data, headline, subtitle, cta, theme=0):
    acc = ACCENTS[(theme + n) % len(ACCENTS)]
    style = (theme + n) % 3
    if style == 0:  # кадр на всю карточку, переход в тёмный низ
        img = fade(art(data, W, H), 400, 860)
        top = 650
    elif style == 1:  # кадр в рамке на размытом фоне
        img = blurred(data)
        img.paste(art(data, 980, 560), (50, 140))
        ImageDraw.Draw(img).rounded_rectangle([42, 132, 1038, 708], 18, outline=acc, width=8)
        top = 750
    else:  # заголовок сверху, кадр снизу
        img = Image.new("RGB", (W, H), DARK)
        img.paste(art(data, W, 680), (0, 400))
        ImageDraw.Draw(img).rectangle([0, 390, W, 400], fill=acc)
        top = 140
    d = ImageDraw.Draw(img)
    badge(d, 50, 40, "RETROPAY NEWS", DARK, acc, 30)
    badge(d, W - 50, 40, str(n + 1), acc, DARK, 38, right=True)
    y = lines_at(d, headline.upper(), top, 62, WHITE, 3 if style != 2 else 2)
    lines_at(d, subtitle, y + 10, 34, acc, 2)
    badge(d, 50, 990, "@ReTroPayNews", acc, DARK, 26)
    return jpg(img)

def ending(question, theme=0, data=None, holidays=False):
    img = blurred(data, 0.28) if data else Image.new("RGB", (W, H), DARK)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([24, 24, W - 24, H - 24], 36, outline=GOLD, width=4)
    d.ellipse([430, 70, 650, 290], fill=(41, 169, 235), outline=GOLD, width=7)
    d.polygon([(472, 181), (608, 125), (584, 243), (546, 213), (524, 237), (519, 198)], fill=WHITE)
    d.line([(519, 198), (578, 152)], fill=(41, 169, 235), width=7)
    lines_at(d, "ЭТО ЕЩЁ", 320, 104, WHITE, 1)
    lines_at(d, "НЕ ВСЁ...", 440, 104, GOLD, 1)
    lines_at(d, "Больше игровых новостей — в нашем Telegram", 590, 40, WHITE, 2)
    d.rounded_rectangle([160, 710, 920, 840], 24, fill=GOLD)
    f, rows = fit(d, "@ReTroPayNews", 700, 1, 66, 36)
    d.text((540, 775), rows[0], font=f, fill=DARK, anchor="mm")
    lines_at(d, "Найди в поиске Telegram и подписывайся", 875, 34, WHITE, 1)
    lines_at(d, question, 935, 32, GOLD, 1)
    if holidays:
        lines_at(d, "С наступающими праздниками!", 995, 28, WHITE, 1)
    return jpg(img)

def vertical(square):
    """Карточка в кадре 9:16: сама целиком, сверху и снизу размытый фон под кнопки TikTok."""
    back = ImageEnhance.Brightness(art(square, 1080, 1920).filter(ImageFilter.GaussianBlur(30))).enhance(0.35)
    back.paste(Image.open(io.BytesIO(square)).convert("RGB"), (0, 360))
    return jpg(back)
