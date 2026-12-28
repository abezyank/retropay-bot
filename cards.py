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

def footer(d, cta, color, accent, x=56, width=968, y=1030):
    d.text((x, y), cta, font=font(25), fill=color, anchor="lm")
    d.text((x + width, y), "@ReTroPayNews", font=font(27), fill=accent, anchor="rm")

# ---------- карточки новостей: шесть макетов ----------
def card_gradient(data, head, sub, cta, acc, dark, light):
    img = art(data, S, S).convert("RGBA")
    layer = Image.new("RGBA", (S, S))
    d = ImageDraw.Draw(layer)
    for y in range(420, S):
        d.line([(0, y), (S, y)], fill=dark + (min(248, int((y - 420) * 1.1)),))
    img = Image.alpha_composite(img, layer)
    d = ImageDraw.Draw(img)
    y = text_block(d, head.upper(), 56, 700, 968, 3, 66, WHITE)
    text_block(d, sub, 56, y + 10, 968, 2, 32, acc)
    footer(d, cta, WHITE, acc)
    return img

def card_top(data, head, sub, cta, acc, dark, light):
    img = Image.new("RGB", (S, S), acc)
    d = ImageDraw.Draw(img)
    text_block(d, head.upper(), 56, 100, 968, 3, 64, dark)
    img.paste(art(data, S, 640), (0, 360))
    d.rectangle([0, 1000, S, S], fill=dark)
    d.rectangle([0, 920, S, 1000], fill=light)
    text_block(d, sub, 56, 940, 968, 1, 34, dark)
    footer(d, cta, light, acc, y=1040)
    return img

def card_side(data, head, sub, cta, acc, dark, light):
    img = Image.new("RGB", (S, S), dark)
    img.paste(art(data, 640, S), (440, 0))
    d = ImageDraw.Draw(img)
    d.polygon([(440, 0), (540, 0), (440, S)], fill=dark)
    d.rectangle([48, 130, 180, 142], fill=acc)
    y = text_block(d, head.upper(), 48, 180, 390, 7, 54, light)
    text_block(d, sub, 48, min(y + 30, 800), 370, 4, 30, acc)
    d.text((48, 960), cta, font=fit(d, cta, 370, 1, 24, 16)[0], fill=light)
    d.text((48, 1004), "@ReTroPayNews", font=font(30), fill=acc)
    return img

def card_polaroid(data, head, sub, cta, acc, dark, light):
    img = dim(data, 0.35, 24)
    photo = Image.new("RGBA", (920, 890), light + (255,))
    photo.paste(art(data, 872, 600), (24, 24))
    d = ImageDraw.Draw(photo)
    y = text_block(d, head.upper(), 30, 650, 860, 3, 52, dark, center=True)
    text_block(d, sub, 30, y + 8, 860, 1, 28, dark, center=True)
    photo = photo.rotate(-2.5, expand=True, resample=Image.BICUBIC)
    img.paste(photo, ((S - photo.width) // 2, 66), photo)
    d = ImageDraw.Draw(img)
    footer(d, cta, WHITE, acc, y=1050)
    return img

def card_diagonal(data, head, sub, cta, acc, dark, light):
    img = art(data, S, 820)
    base = Image.new("RGB", (S, S), dark)
    base.paste(img, (0, 0))
    d = ImageDraw.Draw(base)
    d.polygon([(0, 700), (S, 570), (S, 610), (0, 740)], fill=acc)
    d.polygon([(0, 740), (S, 610), (S, S), (0, S)], fill=dark)
    y = text_block(d, head.upper(), 56, 750, 968, 3, 58, light)
    text_block(d, sub, 56, y + 6, 968, 1, 30, acc)
    footer(d, cta, light, acc, y=1044)
    return base

def card_window(data, head, sub, cta, acc, dark, light):
    img = art(data, S, S)
    d = ImageDraw.Draw(img)
    d.rectangle([20, 20, S - 20, S - 20], outline=acc, width=10)
    d.rectangle([90, 640, 990, 990], fill=light)
    d.rectangle([108, 658, 990 + 18, 990 + 18], outline=acc, width=8)
    y = text_block(d, head.upper(), 130, 685, 820, 3, 56, dark, center=True)
    text_block(d, sub, 130, y + 12, 820, 2, 28, dark, center=True)
    d.rectangle([90, 1020, 990, 1062], fill=dark)
    footer(d, cta, light, acc, x=110, width=860, y=1041)
    return img

LAYOUTS = [card_gradient, card_top, card_side, card_polaroid, card_diagonal, card_window]

def render(n, data, headline, subtitle, cta, theme=0):
    acc, dark, light = PALETTES[theme % len(PALETTES)]
    layout = LAYOUTS[(n + theme) % len(LAYOUTS)]
    img = layout(data, headline, subtitle, cta, acc, dark, light).convert("RGB")
    d = ImageDraw.Draw(img)
    chip(d, 40, 34, "RETROPAY NEWS", dark, acc, 26)
    d.ellipse([S - 130, 34, S - 46, 118], fill=acc, outline=dark, width=4)
    d.text((S - 88, 76), str(n + 1), font=font(44), fill=dark, anchor="mm")
    return save(img)

# ---------- обложка: четыре варианта ----------
def split(headline):
    words = headline.upper().split()
    if len(words) < 2:
        return [" ".join(words) or "НОВОСТИ"]
    k = min(range(1, len(words)), key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))))
    return [" ".join(words[:k]), " ".join(words[k:])]

def tile(img, data, tag, box, acc, dark):
    x, y, w, h = box
    img.paste(art(data, w, h), (x, y))
    d = ImageDraw.Draw(img)
    f, lines = fit(d, tag.upper(), w - 30, 1, 34, 18)
    d.text((x + w / 2, y + h - 34), lines[0], font=f, fill=acc, anchor="mm", stroke_width=4, stroke_fill=dark)

def headline_panel(img, top, headline, teaser, bg, ink, chip_bg, chip_ink):
    d = ImageDraw.Draw(img)
    d.rectangle([0, top, S, S], fill=bg)
    chip(d, 44, top + 16, "СВЕЖИЕ ИГРОВЫЕ НОВОСТИ", chip_bg, chip_ink, 26)
    lines = split(headline)
    height = (1000 - (top + 86)) // 2 - 12
    y = top + 86
    for line in lines:
        big(img, line, 44, y, 992, height, ink)
        y += height + 12
    text_block(d, teaser, 44, 1022, 992, 1, 32, ink)

def cover(arts, tags, headline, teaser, theme=0):
    acc, dark, light = PALETTES[theme % len(PALETTES)]
    img = Image.new("RGB", (S, S), dark)
    d = ImageDraw.Draw(img)
    style = theme % 4
    if style == 0:  # наклонные полосы
        for n in range(4):
            tile(img, arts[n], tags[n], (n * 270, 112, 270, 608), acc, dark)
        for n in range(1, 4):
            d.line([(n * 270 + 30, 112), (n * 270 - 30, 720)], fill=dark, width=16)
        headline_panel(img, 720, headline, teaser, acc, dark, dark, acc)
    elif style == 1:  # сетка 2x2
        img.paste(light, [0, 0, S, S])
        for n in range(4):
            tile(img, arts[n], tags[n], (44 + (n % 2) * 510, 128 + (n // 2) * 296, 482, 278), WHITE, dark)
        headline_panel(img, 720, headline, teaser, light, dark, acc, dark)
    elif style == 2:  # один крупный и три маленьких
        tile(img, arts[0], tags[0], (0, 112, S, 400), acc, dark)
        for n in range(1, 4):
            tile(img, arts[n], tags[n], ((n - 1) * 364, 524, 352, 196), WHITE, dark)
        headline_panel(img, 720, headline, teaser, dark, light, acc, dark)
    else:  # четыре ленты друг под другом
        for n in range(4):
            tile(img, arts[n], tags[n], (0, 112 + n * 154, S, 146), acc, dark)
        headline_panel(img, 728, headline, teaser, light, dark, dark, light)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, S, 112], fill=dark)
    big(img, "АКТУАЛОЧКА ПОДЪЕХАЛА", 36, 28, 760, 58, acc)
    chip(d, 840, 30, "6 НОВОСТЕЙ", light, dark, 28)
    return save(img)

# ---------- концовка: три варианта ----------
def ending(question, theme=0, data=None):
    acc, dark, light = PALETTES[theme % len(PALETTES)]
    style = theme % 3
    if style == 0:  # гигантские буквы на цвете
        img = Image.new("RGB", (S, S), acc)
        d = ImageDraw.Draw(img)
        chip(d, 44, 40, "RETROPAY NEWS", dark, acc, 30)
        big(img, "ЭТО ЕЩЁ", 52, 140, 976, 230, dark)
        big(img, "НЕ ВСЁ", 52, 400, 800, 230, dark)
        text_block(d, "Больше игровых новостей — в нашем Telegram", 52, 668, 980, 1, 40, dark)
        d.polygon([(0, 752), (S, 718), (S, 902), (0, 936)], fill=dark)
        big(img, "@ReTroPayNews", 90, 776, 900, 100, acc, 1.15, center=True)
        ink = dark
    else:
        img = dim(data, 0.3) if data and style == 1 else Image.new("RGB", (S, S), dark)
        d = ImageDraw.Draw(img)
        if style == 1:  # по центру поверх кадра
            d.rectangle([34, 34, S - 34, S - 34], outline=acc, width=8)
        else:  # круги
            for r, width in ((520, 6), (460, 3), (400, 2)):
                d.ellipse([540 - r, 400 - r, 540 + r, 400 + r], outline=acc, width=width)
        d.text((540, 130), "RETROPAY NEWS", font=font(40), fill=acc, anchor="mm")
        big(img, "ЭТО ЕЩЁ", 140, 250, 800, 170, light, center=True)
        big(img, "НЕ ВСЁ", 140, 450, 800, 170, acc, center=True)
        text_block(d, "Больше игровых новостей — в нашем Telegram", 80, 670, 920, 1, 38, light, center=True)
        d.rounded_rectangle([140, 750, 940, 890], 70 if style == 2 else 14, fill=acc)
        big(img, "@ReTroPayNews", 190, 784, 700, 72, dark, 1.15, center=True)
        ink = light
    d = ImageDraw.Draw(img)
    text_block(d, "Ссылка в профиле. Заглядывай!", 60, 950, 960, 1, 36, ink, center=True)
    text_block(d, question, 60, 1004, 960, 1, 32, ink, center=True)
    return save(img)
