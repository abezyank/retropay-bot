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

ACID, INK = (214, 255, 32), (8, 8, 10)

def big(img, text, x, y, width, height, color, stretch=1.0):
    """Высокий плотный заголовок: текст вписывается в заданный прямоугольник."""
    f = font(200)
    box = ImageDraw.Draw(img).textbbox((0, 0), text, font=f)
    mask = Image.new("L", (box[2] - box[0], box[3] - box[1]))
    ImageDraw.Draw(mask).text((-box[0], -box[1]), text, font=f, fill=255)
    w = min(width, int(mask.width * height / mask.height * stretch))
    img.paste(Image.new("RGB", (w, height), color), (x, y), mask.resize((w, height), Image.LANCZOS))

def chip(d, x, y, text, fill, ink, size):
    f = font(size)
    w, h = d.textlength(text, font=f) + 40, size + 26
    d.polygon([(x + 12, y), (x + w + 12, y), (x + w, y + h), (x, y + h)], fill=fill)
    d.text((x + 26, y + h / 2), text, font=f, fill=ink, anchor="lm")

def save(img):
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()

def cover(arts, tags, headline, teaser):
    """Четыре наклонные полосы с играми и крупный заголовок на лаймовой плашке."""
    img = Image.new("RGB", (S, S), INK)
    count = min(4, len(arts))
    step, slant, top, bottom = S / count, 60, 112, 720
    for n in range(count):
        art = ImageOps.fit(Image.open(io.BytesIO(arts[n])).convert("RGB"), (int(step) + slant, bottom - top))
        left = int(n * step - slant / 2)
        mask = Image.new("L", art.size)
        l0, r0 = (0 if n == 0 else slant), art.width - (0 if n < count - 1 else slant / 2)
        ImageDraw.Draw(mask).polygon([(l0, 0), (r0 + (slant if n == 0 else 0), 0),
                                      (r0 - (0 if n == count - 1 else slant), art.height),
                                      (l0 - (0 if n == 0 else slant), art.height)], fill=255)
        img.paste(art, (left, top), mask)
    d = ImageDraw.Draw(img)
    for n in range(1, count):
        d.line([(n * step + slant / 2, top), (n * step - slant / 2, bottom)], fill=INK, width=12)
    for n in range(count):
        f, lines = fit(d, tags[n].upper(), step - 40, 1, 36, 20)
        d.text(((n + 0.5) * step, bottom - 36), lines[0], font=f, fill=ACID if n < 2 else ORANGE,
               anchor="mm", stroke_width=4, stroke_fill=INK)
    big(img, "АКТУАЛОЧКА ПОДЪЕХАЛА", 36, 28, 760, 58, ACID)
    chip(d, 840, 30, "6 НОВОСТЕЙ", WHITE, INK, 28)
    d.rectangle([0, bottom, S, S], fill=ACID)
    chip(d, 44, bottom + 18, "СВЕЖИЕ ИГРОВЫЕ НОВОСТИ", INK, ACID, 28)
    words = headline.upper().split()
    cut = min(range(1, len(words)), key=lambda k: abs(len(" ".join(words[:k])) - len(" ".join(words[k:])))) if len(words) > 1 else 1
    y = bottom + 90
    for line in (" ".join(words[:cut]), " ".join(words[cut:])):
        if line:
            big(img, line, 44, y, 992, 100, INK)
            y += 114
    f, lines = fit(d, teaser + " →", 992, 1, 34, 22)
    d.text((44, 1036), lines[0], font=f, fill=INK, anchor="lm")
    return save(img)

def ending(question):
    img = Image.new("RGB", (S, S), ACID)
    d = ImageDraw.Draw(img)
    chip(d, 44, 40, "RETROPAY NEWS", INK, ACID, 30)
    big(img, "ЭТО ЕЩЁ", 52, 140, 976, 230, INK)
    big(img, "НЕ ВСЁ", 52, 400, 800, 230, INK)
    f, lines = fit(d, "Больше игровых новостей — в нашем Telegram", 980, 1, 40, 26)
    d.text((52, 690), lines[0], font=f, fill=INK, anchor="lm")
    d.polygon([(0, 752), (S, 718), (S, 902), (0, 936)], fill=INK)
    big(img, "@ReTroPayNews", 90, 776, 900, 100, ACID, 1.15)
    d.text((52, 978), "Ссылка в профиле. Заглядывай!", font=font(38), fill=INK, anchor="lm")
    f, lines = fit(d, question, 980, 1, 32, 20)
    d.text((52, 1034), lines[0], font=f, fill=INK, anchor="lm")
    return save(img)
