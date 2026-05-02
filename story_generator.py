"""
UAAT Event-Story-Generator (Production)
=========================================
Erzeugt 1080x1920 Instagram/Facebook-Story-Bilder fuer Events
des Verbands ukrainischer Organisationen in Oesterreich.

Wird als Vercel-Serverless-Function aufgerufen (siehe api/generate.py).
"""

from PIL import Image, ImageDraw, ImageFont
from io import BytesIO
import os
import urllib.request

# ---------------------------------------------------------------
# PFADE
# ---------------------------------------------------------------
# story_generator.py liegt im Root des Vercel-Pakets.
# Die Assets liegen daneben in /assets/.
ROOT_DIR    = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR  = os.path.join(ROOT_DIR, "assets")

FRAME_PATH  = os.path.join(ASSETS_DIR, "frame_story.png")
F_BOLD_TTF  = os.path.join(ASSETS_DIR, "Montserrat-Bold.ttf")
F_SEMI_TTF  = os.path.join(ASSETS_DIR, "Montserrat-SemiBold.ttf")
F_REG_TTF   = os.path.join(ASSETS_DIR, "Montserrat-Regular.ttf")

# ---------------------------------------------------------------
# MARKENFARBEN (aus dem Vyshyvanka-Rahmen extrahiert)
# ---------------------------------------------------------------
NAVY       = (13, 52, 95)
GOLD       = (245, 181, 0)
WHITE      = (255, 255, 255)
LIGHT_GOLD = (255, 213, 79)
TAG_BG     = (245, 181, 0)
TAG_FG     = (13, 52, 95)

# ---------------------------------------------------------------
# LAYOUT (vom Markenrahmen abgeleitet)
# ---------------------------------------------------------------
INNER_LEFT, INNER_RIGHT = 84, 996
INNER_TOP                = 84
INFO_BOTTOM              = 1837
INFO_SPLIT_X             = 400
RIGHT_TEXT_PAD           = 28
POSTER_MIN_HEIGHT        = 700
LOGO_BOX                 = (INNER_LEFT, 1670, INFO_SPLIT_X, INFO_BOTTOM)


# ===============================================================
# UTILS
# ===============================================================
def _f(path, size):
    return ImageFont.truetype(path, size)


def _text_w(draw, text, font):
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0]


def _wrap(draw, text, font, max_w):
    if not text:
        return []
    words = text.split()
    if not words:
        return []
    lines, cur = [], words[0]
    for w in words[1:]:
        candidate = cur + " " + w
        if _text_w(draw, candidate, font) <= max_w:
            cur = candidate
        else:
            lines.append(cur); cur = w
    lines.append(cur)
    return lines


def _fit_contain(img, tw, th):
    w, h = img.size
    if w / h > tw / th:
        nw, nh = tw, max(1, int(tw * h / w))
    else:
        nh, nw = th, max(1, int(th * w / h))
    return img.resize((nw, nh), Image.LANCZOS)


def _load_poster(poster_url_or_path):
    """Laedt das Eventplakat aus URL oder Dateipfad. Wirft ValueError, wenn nicht ladbar."""
    if poster_url_or_path.startswith("http://") or poster_url_or_path.startswith("https://"):
        req = urllib.request.Request(
            poster_url_or_path,
            headers={'User-Agent': 'UAAT-StoryBot/1.0'}
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = resp.read()
        return Image.open(BytesIO(data)).convert('RGB')
    else:
        return Image.open(poster_url_or_path).convert('RGB')


# ===============================================================
# UEBERSETZUNGEN
# ===============================================================
def _translate_price(p):
    if not p:
        return "", ""
    pl = p.strip().lower()
    if any(t in pl for t in ["безкошт", "kostenlos", "gratis", "frei", "free"]) \
       or pl in ("0", "0 eur", "0eur"):
        return "Eintritt frei", "Безкоштовно"
    return p, p


def _translate_recurrence(r):
    if not r:
        return "", ""
    rl = r.strip().lower()
    table = {
        ("щодня", "daily", "täglich", "taeglich"):           ("Täglich",     "Щодня"),
        ("щотижня", "weekly", "wöchentlich", "woechentlich"):("Wöchentlich", "Щотижня"),
        ("щомісяця", "monthly", "monatlich"):                 ("Monatlich",   "Щомісяця"),
        ("щорічно", "yearly", "jährlich", "jaehrlich"):       ("Jährlich",    "Щорічно"),
    }
    for keys, val in table.items():
        if any(k in rl for k in keys):
            return val
    return r, r


def _translate_format(fmt):
    if not fmt:
        return ""
    fl = fmt.strip().lower()
    if any(t in fl for t in ["онлайн", "online"]):
        return "ONLINE · ОНЛАЙН"
    if any(t in fl for t in ["гібрид", "hybrid", "гибрид"]):
        return "HYBRID · ГІБРИДНИЙ"
    return ""


# ===============================================================
# DATUM-FORMATIERUNG (UA + DE)
# ===============================================================
MONTHS_DE = ["", "Januar", "Februar", "März", "April", "Mai", "Juni",
             "Juli", "August", "September", "Oktober", "November", "Dezember"]
MONTHS_UA = ["", "січня", "лютого", "березня", "квітня", "травня", "червня",
             "липня", "серпня", "вересня", "жовтня", "листопада", "грудня"]


def format_date_de(year, month, day):
    return f"{day}. {MONTHS_DE[month]} {year}"


def format_date_uk(year, month, day):
    return f"{day} {MONTHS_UA[month]} {year}"


# ===============================================================
# HAUPTFUNKTION
# ===============================================================
def build_event_story(event, poster_image):
    """
    event: dict mit den Schluesseln:
      title_uk     (str, Pflicht)
      title_de     (str, optional)
      date_str     (str, deutsche Datumsschreibweise, z.B. "22. April 2026")
      date_uk      (str, ukrainische Datumsschreibweise, z.B. "22 квітня 2026")
      time_str     (str, "HH:MM")
      address      (str, vollstaendige Adresse)
      organizer    (str, Veranstalter)
      format       (str, "Онлайн" | "Офлайн" | "Гібридний")
      recurrence   (str, "Щотижня" | ... | "" wenn einmalig)
      price_str    (str, "Безкоштовно" | "25 EUR" | ...)
    poster_image: PIL.Image - das Eventplakat

    Rueckgabe: PIL.Image (1080x1920 RGB), bereit zum Speichern als PNG.
    """
    frame  = Image.open(FRAME_PATH).convert('RGB')
    canvas = frame.copy()
    draw   = ImageDraw.Draw(canvas)

    logo_crop = frame.crop(LOGO_BOX)

    # Eingaben
    title_uk  = (event.get("title_uk")  or "").strip()
    title_de  = (event.get("title_de")  or "").strip()
    date_de   = (event.get("date_str")  or "").strip()
    date_uk   = (event.get("date_uk")   or "").strip()
    time_str  = (event.get("time_str")  or "").strip()
    address   = (event.get("address")   or "").strip()
    organizer = (event.get("organizer") or "").strip()
    fmt_tag   = _translate_format(event.get("format", ""))
    rec_de, rec_uk = _translate_recurrence(event.get("recurrence", ""))
    price_de, price_uk = _translate_price(event.get("price_str", ""))

    # Schriftgroessen
    SZ_TITLE_UK  = 50
    SZ_TITLE_DE  = 38
    SZ_META_BOLD = 30
    SZ_META      = 28
    SZ_LABEL     = 22
    SZ_FOOTER    = 22
    SZ_TAG       = 24

    f_title_uk = _f(F_BOLD_TTF, SZ_TITLE_UK)
    f_title_de = _f(F_SEMI_TTF, SZ_TITLE_DE)
    f_meta_b   = _f(F_BOLD_TTF, SZ_META_BOLD)
    f_meta     = _f(F_REG_TTF,  SZ_META)
    f_label    = _f(F_SEMI_TTF, SZ_LABEL)
    f_footer   = _f(F_REG_TTF,  SZ_FOOTER)
    f_tag      = _f(F_BOLD_TTF, SZ_TAG)

    # Spalte
    text_x = INFO_SPLIT_X + RIGHT_TEXT_PAD
    text_w = INNER_RIGHT - text_x - RIGHT_TEXT_PAD

    # Wrapping
    uk_lines   = _wrap(draw, title_uk, f_title_uk, text_w)
    de_lines   = _wrap(draw, title_de, f_title_de, text_w) if title_de else []
    addr_lines = _wrap(draw, address, f_meta, text_w)
    org_lines  = _wrap(draw, organizer, f_meta, text_w) if organizer else []

    line_dt_de = " · ".join(p for p in [date_de, time_str] if p)
    line_dt_uk = date_uk

    has_price      = bool(price_de or price_uk)
    has_recurrence = bool(rec_de)

    footer_text = "uaat.org  ·  @verband_ua_at"

    # Hoehenberechnung
    GAP_LINE  = 6
    GAP_BLOCK = 22
    GAP_DE    = 4

    h = 0
    h += len(uk_lines) * (SZ_TITLE_UK + GAP_LINE)
    if de_lines:
        h += GAP_DE + len(de_lines) * (SZ_TITLE_DE + GAP_LINE)
    h += GAP_BLOCK + (SZ_META_BOLD + GAP_LINE) + (SZ_META + GAP_LINE)
    if addr_lines:
        h += GAP_BLOCK + len(addr_lines) * (SZ_META + GAP_LINE)
    if org_lines:
        h += GAP_BLOCK + (SZ_LABEL + GAP_LINE) + len(org_lines) * (SZ_META + GAP_LINE)
    if has_recurrence:
        h += GAP_BLOCK + (SZ_LABEL + GAP_LINE) + (SZ_META + GAP_LINE)
    if has_price:
        h += GAP_BLOCK + (SZ_META + GAP_LINE)
        if price_de != price_uk:
            h += SZ_META + GAP_LINE
    h += GAP_BLOCK + (SZ_FOOTER + GAP_LINE)

    PADDING_TOP    = 28
    PADDING_BOTTOM = 28
    info_strip_h = h + PADDING_TOP + PADDING_BOTTOM

    Y_INFO_TOP = INFO_BOTTOM - info_strip_h
    min_info_top = INNER_TOP + POSTER_MIN_HEIGHT
    if Y_INFO_TOP < min_info_top:
        Y_INFO_TOP = min_info_top

    # Plakatbereich
    POSTER_TOP    = INNER_TOP
    POSTER_BOTTOM = Y_INFO_TOP - 6
    draw.rectangle(
        [(INNER_LEFT, POSTER_TOP), (INNER_RIGHT, POSTER_BOTTOM)],
        fill=NAVY
    )
    pa_w = INNER_RIGHT - INNER_LEFT
    pa_h = POSTER_BOTTOM - POSTER_TOP
    fitted = _fit_contain(poster_image, pa_w, pa_h)
    cx = INNER_LEFT + (pa_w - fitted.width) // 2
    cy = POSTER_TOP + (pa_h - fitted.height) // 2
    canvas.paste(fitted, (cx, cy))

    # Format-Tag
    if fmt_tag:
        pad_x, pad_y = 18, 9
        tw_tag = _text_w(draw, fmt_tag, f_tag)
        tag_w = tw_tag + 2 * pad_x
        tag_h = SZ_TAG + 2 * pad_y
        tag_x = INNER_LEFT + 24
        tag_y = INNER_TOP + 24
        draw.rounded_rectangle(
            [(tag_x, tag_y), (tag_x + tag_w, tag_y + tag_h)],
            radius=10, fill=TAG_BG
        )
        draw.text((tag_x + pad_x, tag_y + pad_y - 2),
                  fmt_tag, font=f_tag, fill=TAG_FG)

    # Infoleiste mit Navy uebermalen
    draw.rectangle(
        [(INNER_LEFT, Y_INFO_TOP), (INNER_RIGHT, INFO_BOTTOM)],
        fill=NAVY
    )
    # Logo zentriert
    logo_h = LOGO_BOX[3] - LOGO_BOX[1]
    strip_center_y = (Y_INFO_TOP + INFO_BOTTOM) // 2
    canvas.paste(logo_crop, (LOGO_BOX[0], strip_center_y - logo_h // 2))

    # Texte
    yc = Y_INFO_TOP + PADDING_TOP

    for line in uk_lines:
        draw.text((text_x, yc), line, font=f_title_uk, fill=GOLD)
        yc += SZ_TITLE_UK + GAP_LINE
    if de_lines:
        yc += GAP_DE
        for line in de_lines:
            draw.text((text_x, yc), line, font=f_title_de, fill=WHITE)
            yc += SZ_TITLE_DE + GAP_LINE

    yc += GAP_BLOCK
    draw.text((text_x, yc), line_dt_de, font=f_meta_b, fill=WHITE)
    yc += SZ_META_BOLD + GAP_LINE
    draw.text((text_x, yc), line_dt_uk, font=f_meta, fill=LIGHT_GOLD)
    yc += SZ_META + GAP_LINE

    if addr_lines:
        yc += GAP_BLOCK
        for line in addr_lines:
            draw.text((text_x, yc), line, font=f_meta, fill=WHITE)
            yc += SZ_META + GAP_LINE

    if org_lines:
        yc += GAP_BLOCK
        draw.text((text_x, yc), "Veranstalter · Організатор",
                  font=f_label, fill=GOLD)
        yc += SZ_LABEL + GAP_LINE
        for line in org_lines:
            draw.text((text_x, yc), line, font=f_meta, fill=WHITE)
            yc += SZ_META + GAP_LINE

    if has_recurrence:
        yc += GAP_BLOCK
        draw.text((text_x, yc), "Wiederholung · Повторюється",
                  font=f_label, fill=GOLD)
        yc += SZ_LABEL + GAP_LINE
        draw.text((text_x, yc),
                  f"{rec_de}  ·  {rec_uk}",
                  font=f_meta, fill=WHITE)
        yc += SZ_META + GAP_LINE

    if has_price:
        yc += GAP_BLOCK
        draw.text((text_x, yc), price_de, font=f_meta, fill=WHITE)
        yc += SZ_META + GAP_LINE
        if price_de != price_uk:
            draw.text((text_x, yc), price_uk, font=f_meta, fill=LIGHT_GOLD)
            yc += SZ_META + GAP_LINE

    yc += GAP_BLOCK
    draw.text((text_x, yc), footer_text, font=f_footer, fill=WHITE)

    return canvas
