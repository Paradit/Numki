from PIL import Image, ImageDraw, ImageFont, ImageFilter
from pathlib import Path
from typing import List, Tuple

def find_font(safe_fonts: list[str]) -> str | None:
    for f in safe_fonts:
        if Path(f).exists():
            return f
    return None

def _wrap_lines(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width_px: int) -> List[str]:
    # Wortweises Umbrechen mit exakter Messung über draw.textlength
    words = text.split()
    if not words:
        return [""]
    lines: List[str] = []
    cur = words[0]
    for w in words[1:]:
        trial = f"{cur} {w}"
        if draw.textlength(trial, font=font) <= max_width_px:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines

def _render_shadow_layer(size: Tuple[int, int], lines: List[str], font, xy, line_height_px: int, stroke_width: int,
                         shadow_offset: Tuple[int, int], shadow_blur: int, shadow_opacity: float) -> Image.Image:
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    x0, y0 = xy
    alpha = int(255 * max(0.0, min(1.0, shadow_opacity)))
    for i, line in enumerate(lines):
        y = y0 + i * line_height_px
        draw.text(
            (x0 + shadow_offset[0], y + shadow_offset[1]),
            line,
            font=font,
            fill=(0, 0, 0, alpha),
            stroke_width=stroke_width,
            stroke_fill=(0, 0, 0, alpha),
        )
    if shadow_blur > 0:
        layer = layer.filter(ImageFilter.GaussianBlur(radius=shadow_blur))
    return layer

def make_text_panel(
    text: str,
    panel_w: int,
    panel_h: int,
    font_size: int,
    text_color: tuple[int, int, int],
    stroke_color: tuple[int, int, int],
    stroke_width: int,
    safe_fonts: list[str],
    align: str = "center",        # "left" | "center" | "right"
    line_height: float = 1.12,
    uppercase: bool = False,
    shadow: bool = True,
    shadow_offset: tuple[int, int] = (0, 2),
    shadow_blur: int = 8,
    shadow_opacity: float = 0.6,
    side_margin_px: int = 24,
) -> Image.Image:
    """
    Baut eine transparente PNG mit schön gerendertem Text (Wrapping, Stroke, Shadow, Align).
    """
    if uppercase:
        text = text.upper()

    font_path = find_font(safe_fonts)
    try:
        font = ImageFont.truetype(font_path, size=font_size) if font_path else ImageFont.load_default()
    except Exception:
        font = ImageFont.load_default()

    # Zeichenfläche
    img = Image.new("RGBA", (panel_w, panel_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    max_text_w = max(10, panel_w - 2 * side_margin_px)

    # Umbrechen
    lines = _wrap_lines(draw, text, font, max_text_w)
    # Zeilenhöhe
    line_h_px = max(1, int(font.size * float(line_height)))
    text_h = len(lines) * line_h_px

    # vertikal mittig platzieren
    y0 = max(0, (panel_h - text_h) // 2)

    # horizontale Ausrichtung je Zeile
    for i, line in enumerate(lines):
        lw = draw.textlength(line, font=font)
        if align == "left":
            x = side_margin_px
        elif align == "right":
            x = panel_w - side_margin_px - int(lw)
        else:
            x = (panel_w - int(lw)) // 2

        y = y0 + i * line_h_px

        # Shadow-Layer
        if shadow:
            shadow_layer = _render_shadow_layer(
                img.size, [line], font, (x, y), line_h_px, stroke_width,
                shadow_offset, shadow_blur, shadow_opacity
            )
            img.alpha_composite(shadow_layer)

        # Text
        draw.text(
            (x, y),
            line,
            font=font,
            fill=tuple(text_color),
            stroke_width=int(stroke_width),
            stroke_fill=tuple(stroke_color),
        )

    return img

def build_bar_image(width: int, height: int, text_img: Image.Image, bg=(0, 0, 0)) -> Image.Image:
    """
    Erzeugt eine vollfarbige Bar (RGB) und legt das Textbild zentriert darauf.
    """
    bar = Image.new("RGB", (width, height), tuple(bg))
    # vertikal und horizontal zentriert einpassen
    x = (width - text_img.width) // 2
    y = (height - text_img.height) // 2
    bar.paste(text_img, (max(0, x), max(0, y)), text_img)
    return bar
