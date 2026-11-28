"""High-Resolution 1080x1920 PIL Graphic Card Generator for GTA 6 Short Videos.

Generates 18 bespoke vertical graphics across 3 distinct thematic palettes:
1. Topic 1: Vice City Neon Pink/Cyan (#FF007F, #00F0FF, #120A1E)
2. Topic 2: Everglades Emerald/Gold (#00E676, #00E5FF, #FFB300, #0A1A18)
3. Topic 3: Tactical Yellow/Red (#FFEA00, #FF1744, #14171F, #262C3A)
"""
from __future__ import annotations
import math
from pathlib import Path
from typing import Tuple, List, Dict, Any
from PIL import Image, ImageDraw, ImageFont


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Load Segoe UI or Arial font from Windows, with fallback."""
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/calibrib.ttf" if bold else "C:/Windows/Fonts/calibri.ttf",
    ]
    for c in candidates:
        if Path(c).exists():
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _draw_vertical_gradient(
    img: Image.Image,
    top_color: Tuple[int, int, int],
    bottom_color: Tuple[int, int, int],
) -> None:
    """Draw a smooth vertical background gradient."""
    width, height = img.size
    base = Image.new("RGB", (width, height), top_color)
    draw = ImageDraw.Draw(base)
    for y in range(height):
        factor = y / float(height)
        r = int(top_color[0] + factor * (bottom_color[0] - top_color[0]))
        g = int(top_color[1] + factor * (bottom_color[1] - top_color[1]))
        b = int(top_color[2] + factor * (bottom_color[2] - top_color[2]))
        draw.line([(0, y), (width, y)], fill=(r, g, b))
    img.paste(base, (0, 0))


def _draw_grid(
    draw: ImageDraw.ImageDraw,
    width: int,
    height: int,
    grid_color: Tuple[int, int, int],
    step: int = 80,
) -> None:
    """Draw a subtle perspective or tactical grid."""
    for x in range(0, width, step):
        draw.line([(x, 0), (x, height)], fill=grid_color, width=1)
    for y in range(0, height, step):
        draw.line([(0, y), (width, y)], fill=grid_color, width=1)


def _draw_pill_badge(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    text: str,
    font: ImageFont.ImageFont,
    bg_color: Tuple[int, int, int],
    text_color: Tuple[int, int, int],
    border_color: Tuple[int, int, int] | None = None,
    padding_x: int = 36,
    padding_y: int = 14,
) -> None:
    """Draw a rounded pill badge centered at (cx, cy)."""
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    bx1 = cx - tw // 2 - padding_x
    by1 = cy - th // 2 - padding_y
    bx2 = cx + tw // 2 + padding_x
    by2 = cy + th // 2 + padding_y
    radius = (by2 - by1) // 2

    if border_color:
        draw.rounded_rectangle([bx1 - 2, by1 - 2, bx2 + 2, by2 + 2], radius=radius + 2, fill=border_color)
    draw.rounded_rectangle([bx1, by1, bx2, by2], radius=radius, fill=bg_color)
    draw.text((cx, cy), text, fill=text_color, font=font, anchor="mm")


def _draw_card_container(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    w: int,
    h: int,
    fill_color: Tuple[int, int, int],
    border_color: Tuple[int, int, int],
    radius: int = 28,
    border_width: int = 3,
) -> None:
    """Draw a modern rounded card with outline glow."""
    draw.rounded_rectangle(
        [x - border_width, y - border_width, x + w + border_width, y + h + border_width],
        radius=radius + border_width,
        fill=border_color,
    )
    draw.rounded_rectangle([x, y, x + w, y + h], radius=radius, fill=fill_color)


# ===========================================================================
# TOPIC 1: Vice City Neon Pink / Cyan Palettes
# ===========================================================================

def generate_topic1_scene(scene_num: int, out_path: Path) -> Path:
    """Generate 1080x1920 graphic for Topic 1: Dual Protagonists Lucia & Jason."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    width, height = 1080, 1920
    img = Image.new("RGB", (width, height))
    
    # Palette
    bg_top = (18, 10, 32)
    bg_bottom = (32, 12, 54)
    neon_pink = (255, 0, 128)
    neon_cyan = (0, 240, 255)
    gold = (255, 215, 0)
    card_fill = (24, 16, 42)
    grid_col = (45, 22, 68)

    _draw_vertical_gradient(img, bg_top, bg_bottom)
    draw = ImageDraw.Draw(img)
    _draw_grid(draw, width, height, grid_col, step=90)

    # Top Category Pill
    font_category = _load_font(26, bold=True)
    _draw_pill_badge(draw, 540, 120, "GTA VI • CHARACTER REVEAL", font_category, (40, 20, 65), neon_cyan, neon_cyan)

    font_badge = _load_font(44, bold=True)
    font_title = _load_font(52, bold=True)
    font_body = _load_font(34, bold=False)
    font_stat = _load_font(72, bold=True)
    font_tag = _load_font(28, bold=True)

    if scene_num == 1:
        # Scene 1: Hook / Introduction
        _draw_pill_badge(draw, 540, 220, "GTA 6 DUO REVEALED", font_badge, (255, 0, 128), (255, 255, 255))
        
        # Main Card
        card_w, card_h = 920, 1200
        card_x, card_y = 80, 320
        _draw_card_container(draw, card_x, card_y, card_w, card_h, card_fill, neon_pink, radius=32)

        # Graphic inside card: Neon Palm + Duo Graphic
        # Skyline silhouette
        draw.rectangle([card_x + 40, card_y + 350, card_x + card_w - 40, card_y + 650], fill=(16, 10, 28))
        for sx in range(card_x + 80, card_x + card_w - 120, 90):
            sh = 150 + ((sx * 37) % 120)
            draw.rectangle([sx, card_y + 650 - sh, sx + 60, card_y + 650], fill=(45, 20, 75))
            for wy in range(card_y + 650 - sh + 20, card_y + 630, 25):
                draw.rectangle([sx + 15, wy, sx + 25, wy + 12], fill=neon_cyan)
                draw.rectangle([sx + 35, wy, sx + 45, wy + 12], fill=neon_pink)

        draw.text((540, card_y + 110), "LUCIA & JASON", fill=(255, 255, 255), font=font_title, anchor="mm")
        draw.text((540, card_y + 180), "FIRST CO-OP CRIMINAL COUPLE", fill=neon_cyan, font=font_body, anchor="mm")
        draw.line([(card_x + 80, card_y + 240), (card_x + card_w - 80, card_y + 240)], fill=neon_pink, width=3)

        draw.text((540, card_y + 740), "BONNIE & CLYDE OF LEONIDA", fill=gold, font=font_stat, anchor="mm")
        draw.text((540, card_y + 830), "Two playable protagonists bound by trust and crime.", fill=(220, 220, 235), font=font_body, anchor="mm")

        # Feature pills
        _draw_pill_badge(draw, 340, card_y + 960, "DUAL CAMPAIGN", font_tag, (40, 25, 70), (255, 255, 255), neon_pink)
        _draw_pill_badge(draw, 740, card_y + 960, "SHARED HEISTS", font_tag, (40, 25, 70), (255, 255, 255), neon_cyan)

        # Footer CTA
        _draw_pill_badge(draw, 540, 1680, "SWIPE TO EXPLORE LUCIA'S ORIGIN 👉", font_tag, (25, 15, 45), (200, 210, 240), gold)

    elif scene_num == 2:
        # Scene 2: Lucia Caminos Profile
        _draw_pill_badge(draw, 540, 220, "LUCIA CAMINOS", font_badge, neon_pink, (255, 255, 255))
        
        card_w, card_h = 920, 1200
        card_x, card_y = 80, 320
        _draw_card_container(draw, card_x, card_y, card_w, card_h, card_fill, neon_pink, radius=32)

        draw.text((540, card_y + 90), "LEONIDA CORRECTIONAL FACILITY", fill=(255, 100, 180), font=font_title, anchor="mm")
        draw.text((540, card_y + 160), "INMATE DOSSIER • DOC ID #04829-LEO", fill=neon_cyan, font=font_body, anchor="mm")
        draw.line([(card_x + 80, card_y + 210), (card_x + card_w - 80, card_y + 210)], fill=neon_pink, width=3)

        # Inmate Profile Grid
        dossier_y = card_y + 260
        specs = [
            ("STATUS", "PAROLE / MONITORED"),
            ("CHARGES", "ARMED BANK ROBBERY"),
            ("ORIGIN", "VICE CITY METRO"),
            ("SPECIALTY", "HOSTAGE CONTROL & SAFECRACKING"),
            ("TRACKER", "ACTIVE GPS ANKLE BRACELET"),
        ]
        for idx, (label, val) in enumerate(specs):
            row_y = dossier_y + (idx * 110)
            draw.rounded_rectangle([card_x + 50, row_y, card_x + card_w - 50, row_y + 85], radius=16, fill=(35, 22, 60))
            draw.text((card_x + 80, row_y + 42), label, fill=neon_cyan, font=font_tag, anchor="lm")
            draw.text((card_x + card_w - 80, row_y + 42), val, fill=(255, 255, 255), font=font_tag, anchor="rm")

        # Ankle Monitor Indicator
        draw.rounded_rectangle([card_x + 80, card_y + 860, card_x + card_w - 80, card_y + 1020], radius=20, fill=(50, 15, 35), outline=(255, 50, 100), width=2)
        draw.text((540, card_y + 910), "⚠️ ACTIVE GPS RESTRAINT DETECTED", fill=(255, 80, 120), font=font_badge, anchor="mm")
        draw.text((540, card_y + 970), "Restricts early-game free roaming across Leonida counties.", fill=(220, 220, 235), font=font_body, anchor="mm")

        _draw_pill_badge(draw, 540, 1680, "NEXT: MEET THE WHEELMAN JASON 👉", font_tag, (25, 15, 45), (200, 210, 240), neon_cyan)

    elif scene_num == 3:
        # Scene 3: Jason Duval Profile
        _draw_pill_badge(draw, 540, 220, "JASON DUVAL", font_badge, neon_cyan, (15, 20, 35))

        card_w, card_h = 920, 1200
        card_x, card_y = 80, 320
        _draw_card_container(draw, card_x, card_y, card_w, card_h, card_fill, neon_cyan, radius=32)

        draw.text((540, card_y + 90), "EX-MILITARY OPERATIVE", fill=(100, 220, 255), font=font_title, anchor="mm")
        draw.text((540, card_y + 160), "TACTICAL WHEELMAN & HEAVY ENFORCER", fill=gold, font=font_body, anchor="mm")
        draw.line([(card_x + 80, card_y + 210), (card_x + card_w - 80, card_y + 210)], fill=neon_cyan, width=3)

        specs = [
            ("BACKGROUND", "ARMY COMBAT VETERAN"),
            ("WEAPON", "TACTICAL CARBINES & SHOTGUNS"),
            ("DRIVING", "OFF-ROAD & PURSUIT ESCAPE"),
            ("VEHICLE", "TULIP MUSCLE V8 • 720 HP"),
            ("PERK", "EAGLE EYE WEAPON HANDLING"),
        ]
        for idx, (label, val) in enumerate(specs):
            row_y = card_y + 260 + (idx * 110)
            draw.rounded_rectangle([card_x + 50, row_y, card_x + card_w - 50, row_y + 85], radius=16, fill=(20, 35, 60))
            draw.text((card_x + 80, row_y + 42), label, fill=gold, font=font_tag, anchor="lm")
            draw.text((card_x + card_w - 80, row_y + 42), val, fill=(255, 255, 255), font=font_tag, anchor="rm")

        # Vehicle Spec Box
        draw.rounded_rectangle([card_x + 80, card_y + 860, card_x + card_w - 80, card_y + 1020], radius=20, fill=(15, 35, 50), outline=neon_cyan, width=2)
        draw.text((540, card_y + 910), "🏎️ GETAWAY VEHICLE ARSENAL", fill=neon_cyan, font=font_badge, anchor="mm")
        draw.text((540, card_y + 970), "Stores heavy arms and equipment in custom vehicle trunk.", fill=(220, 220, 235), font=font_body, anchor="mm")

        _draw_pill_badge(draw, 540, 1680, "NEXT: THE 4-TIER RELATIONSHIP SYSTEM 👉", font_tag, (25, 15, 45), (200, 210, 240), gold)

    elif scene_num == 4:
        # Scene 4: Relationship Bond Mechanic
        _draw_pill_badge(draw, 540, 220, "RELATIONSHIP SYSTEM", font_badge, gold, (18, 10, 30))

        card_w, card_h = 920, 1200
        card_x, card_y = 80, 320
        _draw_card_container(draw, card_x, card_y, card_w, card_h, card_fill, gold, radius=32)

        draw.text((540, card_y + 90), "4-TIER DYNAMIC BOND", fill=gold, font=font_title, anchor="mm")
        draw.text((540, card_y + 160), "DECISIONS ALTER HEIST PAYOUTS & PERKS", fill=neon_cyan, font=font_body, anchor="mm")
        draw.line([(card_x + 80, card_y + 210), (card_x + card_w - 80, card_y + 210)], fill=gold, width=3)

        tiers = [
            ("TIER 1: RUNNING ON EMPTY", "High tension, independent tactics, distrust", (180, 80, 80)),
            ("TIER 2: PARTNERS IN CRIME", "Standard co-op callouts & shared cash", (200, 150, 80)),
            ("TIER 3: RIDE OR DIE", "Enhanced combat synergy & revive speed", (80, 200, 150)),
            ("TIER 4: HOT TOGETHER", "+25% Heist payout & bullet-time slow-mo", neon_pink),
        ]
        for idx, (tname, tdesc, col) in enumerate(tiers):
            row_y = card_y + 250 + (idx * 140)
            draw.rounded_rectangle([card_x + 50, row_y, card_x + card_w - 50, row_y + 115], radius=18, fill=(30, 22, 50), outline=col, width=2)
            draw.text((card_x + 80, row_y + 35), tname, fill=col, font=font_tag, anchor="lm")
            draw.text((card_x + 80, row_y + 80), tdesc, fill=(225, 225, 240), font=font_body, anchor="lm")

        # Meter Progress Bar
        bar_y = card_y + 860
        draw.text((540, bar_y), "CURRENT SYNERGY RATING: 94%", fill=neon_cyan, font=font_tag, anchor="mm")
        draw.rounded_rectangle([card_x + 80, bar_y + 30, card_x + card_w - 80, bar_y + 70], radius=20, fill=(30, 20, 50))
        draw.rounded_rectangle([card_x + 80, bar_y + 30, card_x + int((card_w - 160) * 0.94) + 80, bar_y + 70], radius=20, fill=neon_pink)

        draw.text((540, card_y + 1010), "Unlocks exclusive duo animations and special dialogue.", fill=(200, 210, 230), font=font_body, anchor="mm")

        _draw_pill_badge(draw, 540, 1680, "NEXT: CO-OP COMBAT BREAKDOWN 👉", font_tag, (25, 15, 45), (200, 210, 240), neon_pink)

    elif scene_num == 5:
        # Scene 5: Tactical Character Swapping & Synergy
        _draw_pill_badge(draw, 540, 220, "CO-OP COMBAT SYNERGY", font_badge, neon_pink, (255, 255, 255))

        card_w, card_h = 920, 1200
        card_x, card_y = 80, 320
        _draw_card_container(draw, card_x, card_y, card_w, card_h, card_fill, neon_cyan, radius=32)

        draw.text((540, card_y + 90), "REAL-TIME ROLE SWITCHING", fill=(255, 255, 255), font=font_title, anchor="mm")
        draw.text((540, card_y + 160), "SEAMLESS IN-MISSION TACTICAL CONTROL", fill=gold, font=font_body, anchor="mm")
        draw.line([(card_x + 80, card_y + 210), (card_x + card_w - 80, card_y + 210)], fill=neon_cyan, width=3)

        # 2-Column Split Card
        col_w = (card_w - 140) // 2
        col_h = 560
        left_x = card_x + 50
        right_x = left_x + col_w + 40
        col_y = card_y + 260

        # Lucia Side
        draw.rounded_rectangle([left_x, col_y, left_x + col_w, col_y + col_h], radius=20, fill=(45, 15, 38), outline=neon_pink, width=3)
        draw.text((left_x + col_w // 2, col_y + 50), "LUCIA", fill=neon_pink, font=font_badge, anchor="mm")
        draw.text((left_x + col_w // 2, col_y + 105), "THE OPERATOR", fill=(220, 180, 210), font=font_tag, anchor="mm")
        draw.line([(left_x + 30, col_y + 140), (left_x + col_w - 30, col_y + 140)], fill=neon_pink, width=2)
        lucia_skills = ["• Hostage Control", "• Vault Cracking", "• Stealth Takedowns", "• Crowd Intimidation"]
        for sidx, sk in enumerate(lucia_skills):
            draw.text((left_x + 30, col_y + 180 + (sidx * 65)), sk, fill=(255, 255, 255), font=font_body, anchor="lm")

        # Jason Side
        draw.rounded_rectangle([right_x, col_y, right_x + col_w, col_y + col_h], radius=20, fill=(15, 35, 55), outline=neon_cyan, width=3)
        draw.text((right_x + col_w // 2, col_y + 50), "JASON", fill=neon_cyan, font=font_badge, anchor="mm")
        draw.text((right_x + col_w // 2, col_y + 105), "THE ENFORCER", fill=(180, 220, 240), font=font_tag, anchor="mm")
        draw.line([(right_x + 30, col_y + 140), (right_x + col_w - 30, col_y + 140)], fill=neon_cyan, width=2)
        jason_skills = ["• Suppressive Fire", "• Perimeter Clearance", "• Heavy Breaching", "• Getaway Wheelman"]
        for sidx, sk in enumerate(jason_skills):
            draw.text((right_x + 30, col_y + 180 + (sidx * 65)), sk, fill=(255, 255, 255), font=font_body, anchor="lm")

        # Swap button badge
        draw.rounded_rectangle([card_x + 100, card_y + 880, card_x + card_w - 100, card_y + 1020], radius=24, fill=(35, 22, 60), outline=gold, width=2)
        draw.text((540, card_y + 925), "🎮 INSTANT CHARACTER SWAP", fill=gold, font=font_badge, anchor="mm")
        draw.text((540, card_y + 980), "Press D-Pad Down to swap roles in under 0.2 seconds.", fill=(220, 220, 240), font=font_body, anchor="mm")

        _draw_pill_badge(draw, 540, 1680, "FINAL: WHO WILL YOU PLAY AS FIRST? 👇", font_tag, (25, 15, 45), (200, 210, 240), gold)

    elif scene_num == 6:
        # Scene 6: Payoff / Call to Action
        _draw_pill_badge(draw, 540, 220, "WHO WILL YOU MAIN?", font_badge, gold, (18, 10, 30))

        card_w, card_h = 920, 1200
        card_x, card_y = 80, 320
        _draw_card_container(draw, card_x, card_y, card_w, card_h, card_fill, neon_pink, radius=32)

        # Huge GTA VI Emblem
        draw.text((540, card_y + 140), "GRAND THEFT AUTO VI", fill=gold, font=font_title, anchor="mm")
        draw.text((540, card_y + 220), "VICE CITY & LEONIDA", fill=neon_cyan, font=font_badge, anchor="mm")
        draw.line([(card_x + 80, card_y + 290), (card_x + card_w - 80, card_y + 290)], fill=neon_pink, width=3)

        draw.text((540, card_y + 390), "WHO WILL YOU MAIN IN GTA 6?", fill=(255, 255, 255), font=font_title, anchor="mm")

        # Two Large Voting Buttons
        btn_y = card_y + 500
        draw.rounded_rectangle([card_x + 80, btn_y, card_x + card_w - 80, btn_y + 140], radius=24, fill=(50, 12, 40), outline=neon_pink, width=3)
        draw.text((540, btn_y + 50), "TEAM LUCIA", fill=neon_pink, font=font_badge, anchor="mm")
        draw.text((540, btn_y + 100), "Mastermind • Tactical Mind • Heist Lead", fill=(240, 200, 220), font=font_tag, anchor="mm")

        btn2_y = btn_y + 180
        draw.rounded_rectangle([card_x + 80, btn2_y, card_x + card_w - 80, btn2_y + 140], radius=24, fill=(12, 38, 55), outline=neon_cyan, width=3)
        draw.text((540, btn2_y + 50), "TEAM JASON", fill=neon_cyan, font=font_badge, anchor="mm")
        draw.text((540, btn2_y + 100), "Combat Specialist • Veteran • Wheelman", fill=(200, 230, 245), font=font_tag, anchor="mm")

        # Call to Action
        draw.text((540, card_y + 940), "💬 DROP YOUR CHOICE IN THE COMMENTS! 👇", fill=gold, font=font_badge, anchor="mm")
        draw.text((540, card_y + 1010), "Subscribe for daily GTA 6 news & updates!", fill=(220, 220, 240), font=font_body, anchor="mm")

        _draw_pill_badge(draw, 540, 1680, "🔔 LIKE & SUBSCRIBE FOR MORE GTA VI", font_tag, (40, 20, 60), (255, 255, 255), neon_pink)

    img.save(str(out_path), "PNG")
    return out_path


# ===========================================================================
# TOPIC 2: Everglades / Ocean Emerald & Gold Palettes
# ===========================================================================

def generate_topic2_scene(scene_num: int, out_path: Path) -> Path:
    """Generate 1080x1920 graphic for Topic 2: Setting & Scale Leonida Map."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    width, height = 1080, 1920
    img = Image.new("RGB", (width, height))
    
    # Palette
    bg_top = (10, 24, 28)
    bg_bottom = (16, 48, 44)
    emerald = (0, 230, 118)
    turquoise = (0, 229, 255)
    gold = (255, 179, 0)
    card_fill = (14, 36, 38)
    grid_col = (20, 58, 55)

    _draw_vertical_gradient(img, bg_top, bg_bottom)
    draw = ImageDraw.Draw(img)
    _draw_grid(draw, width, height, grid_col, step=90)

    font_category = _load_font(26, bold=True)
    _draw_pill_badge(draw, 540, 120, "GTA VI • MAP & WORLD INNOVATIONS", font_category, (18, 50, 48), turquoise, emerald)

    font_badge = _load_font(44, bold=True)
    font_title = _load_font(52, bold=True)
    font_body = _load_font(34, bold=False)
    font_stat = _load_font(72, bold=True)
    font_tag = _load_font(28, bold=True)

    card_w, card_h = 920, 1200
    card_x, card_y = 80, 320

    if scene_num == 1:
        # Scene 1: Hook / Massive Map Reveal
        _draw_pill_badge(draw, 540, 220, "MASSIVE MAP REVEAL", font_badge, emerald, (10, 25, 24))
        _draw_card_container(draw, card_x, card_y, card_w, card_h, card_fill, emerald, radius=32)

        draw.text((540, card_y + 110), "STATE OF LEONIDA", fill=(255, 255, 255), font=font_title, anchor="mm")
        draw.text((540, card_y + 180), "LARGEST OPEN WORLD IN ROCKSTAR HISTORY", fill=turquoise, font=font_body, anchor="mm")
        draw.line([(card_x + 80, card_y + 240), (card_x + card_w - 80, card_y + 240)], fill=emerald, width=3)

        # Holographic Map Graphic Representation
        draw.rounded_rectangle([card_x + 60, card_y + 280, card_x + card_w - 60, card_y + 680], radius=24, fill=(10, 28, 30), outline=turquoise, width=2)
        # Radar circles & coordinates
        cx, cy = 540, card_y + 480
        for rad in [60, 120, 180]:
            draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=(20, 75, 70), width=2)
        draw.line([(cx - 200, cy), (cx + 200, cy)], fill=(20, 90, 80), width=2)
        draw.line([(cx, cy - 180), (cx, cy + 180)], fill=(20, 90, 80), width=2)
        draw.text((cx, cy), "📍 VICE CITY", fill=gold, font=font_badge, anchor="mm")
        draw.text((cx - 130, cy + 80), "GRASSRIVERS", fill=emerald, font=font_tag, anchor="mm")
        draw.text((cx + 120, cy + 120), "LEONIDA KEYS", fill=turquoise, font=font_tag, anchor="mm")

        draw.text((540, card_y + 750), "100% SEAMLESS STREAMING", fill=gold, font=font_stat, anchor="mm")
        draw.text((540, card_y + 840), "Zero loading screens between districts, swamps, and islands.", fill=(210, 230, 225), font=font_body, anchor="mm")

        _draw_pill_badge(draw, 340, card_y + 960, "RAGE 9 ENGINE", font_tag, (20, 55, 50), (255, 255, 255), emerald)
        _draw_pill_badge(draw, 740, card_y + 960, "3X INTERIORS", font_tag, (20, 55, 50), (255, 255, 255), turquoise)

        _draw_pill_badge(draw, 540, 1680, "NEXT: SCALE COMPARISON VS GTA V 👉", font_tag, (15, 35, 35), (200, 230, 220), gold)

    elif scene_num == 2:
        # Scene 2: 2.5x GTA V Scale
        _draw_pill_badge(draw, 540, 220, "2.5X GTA V SCALE", font_badge, gold, (10, 25, 24))
        _draw_card_container(draw, card_x, card_y, card_w, card_h, card_fill, gold, radius=32)

        draw.text((540, card_y + 90), "MAP SCALE BENCHMARK", fill=gold, font=font_title, anchor="mm")
        draw.text((540, card_y + 160), "LOS SANTOS VS STATE OF LEONIDA", fill=turquoise, font=font_body, anchor="mm")
        draw.line([(card_x + 80, card_y + 210), (card_x + card_w - 80, card_y + 210)], fill=gold, width=3)

        # Scale comparison bars
        bar_y1 = card_y + 290
        draw.text((card_x + 80, bar_y1), "GTA V • LOS SANTOS", fill=(180, 200, 210), font=font_tag, anchor="lm")
        draw.text((card_x + card_w - 80, bar_y1), "48.2 SQ MILES", fill=(255, 255, 255), font=font_tag, anchor="rm")
        draw.rounded_rectangle([card_x + 80, bar_y1 + 30, card_x + card_w - 80, bar_y1 + 80], radius=16, fill=(20, 35, 40))
        draw.rounded_rectangle([card_x + 80, bar_y1 + 30, card_x + 360, bar_y1 + 80], radius=16, fill=(80, 140, 160))

        bar_y2 = card_y + 440
        draw.text((card_x + 80, bar_y2), "GTA 6 • STATE OF LEONIDA", fill=gold, font=font_tag, anchor="lm")
        draw.text((card_x + card_w - 80, bar_y2), "118.5 SQ MILES", fill=gold, font=font_tag, anchor="rm")
        draw.rounded_rectangle([card_x + 80, bar_y2 + 30, card_x + card_w - 80, bar_y2 + 80], radius=16, fill=(20, 35, 40))
        draw.rounded_rectangle([card_x + 80, bar_y2 + 30, card_x + card_w - 80, bar_y2 + 80], radius=16, fill=emerald)

        # Stat Callout
        draw.rounded_rectangle([card_x + 80, card_y + 600, card_x + card_w - 80, card_y + 820], radius=24, fill=(15, 42, 45), outline=emerald, width=3)
        draw.text((540, card_y + 670), "+145% LANDMASS INCREASE", fill=emerald, font=font_stat, anchor="mm")
        draw.text((540, card_y + 760), "Over double the playable landmass of Grand Theft Auto V.", fill=(220, 235, 230), font=font_body, anchor="mm")

        # Explorable Interiors
        draw.rounded_rectangle([card_x + 80, card_y + 870, card_x + card_w - 80, card_y + 1020], radius=20, fill=(20, 48, 50), outline=turquoise, width=2)
        draw.text((540, card_y + 920), "🏢 70%+ ACCESSIBLE BUILDING INTERIORS", fill=turquoise, font=font_badge, anchor="mm")
        draw.text((540, card_y + 975), "Malls, motels, gas stations, pawn shops, and clubs fully enterable.", fill=(210, 225, 220), font=font_body, anchor="mm")

        _draw_pill_badge(draw, 540, 1680, "NEXT: EXPLORE THE DIVERSE BIOMES 👉", font_tag, (15, 35, 35), (200, 230, 220), emerald)

    elif scene_num == 3:
        # Scene 3: Diverse Biomes
        _draw_pill_badge(draw, 540, 220, "DIVERSE BIOMES", font_badge, turquoise, (10, 25, 24))
        _draw_card_container(draw, card_x, card_y, card_w, card_h, card_fill, turquoise, radius=32)

        draw.text((540, card_y + 90), "ECOSYSTEMS OF LEONIDA", fill=(255, 255, 255), font=font_title, anchor="mm")
        draw.text((540, card_y + 160), "FROM NEON COASTS TO MURKY SWAMPLANDS", fill=emerald, font=font_body, anchor="mm")
        draw.line([(card_x + 80, card_y + 210), (card_x + card_w - 80, card_y + 210)], fill=turquoise, width=3)

        biomes = [
            ("🌴 VICE CITY METRO", "Neon skylines, luxury beachfronts, high-speed supercars", emerald),
            ("🐊 GRASSRIVERS EVERGLADES", "Deep wetlands, alligators, airboats, contraband drops", gold),
            ("🏝️ LEONIDA KEYS", "Island causeways, coral reefs, scuba diving, marinas", turquoise),
            ("🏭 PORT GELLHORN", "Industrial refinery docks, street drag racing, chop shops", (255, 120, 80)),
        ]
        for idx, (bname, bdesc, col) in enumerate(biomes):
            row_y = card_y + 250 + (idx * 155)
            draw.rounded_rectangle([card_x + 50, row_y, card_x + card_w - 50, row_y + 130], radius=20, fill=(18, 44, 46), outline=col, width=2)
            draw.text((card_x + 80, row_y + 40), bname, fill=col, font=font_tag, anchor="lm")
            draw.text((card_x + 80, row_y + 88), bdesc, fill=(225, 235, 230), font=font_body, anchor="lm")

        # Dynamic Ecosystem Badge
        draw.rounded_rectangle([card_x + 80, card_y + 910, card_x + card_w - 80, card_y + 1040], radius=20, fill=(22, 52, 54), outline=gold, width=2)
        draw.text((540, card_y + 955), "🐾 LIVING WILDLIFE ECOSYSTEM", fill=gold, font=font_badge, anchor="mm")
        draw.text((540, card_y + 1005), "Predator-prey wildlife simulation across all water and land biomes.", fill=(210, 225, 220), font=font_body, anchor="mm")

        _draw_pill_badge(draw, 540, 1680, "NEXT: RAGE 9 VOLUMETRIC WEATHER & PHYSICS 👉", font_tag, (15, 35, 35), (200, 230, 220), gold)

    elif scene_num == 4:
        # Scene 4: Volumetric Weather & RAGE 9 Physics
        _draw_pill_badge(draw, 540, 220, "DYNAMIC WEATHER & PHYSICS", font_badge, emerald, (10, 25, 24))
        _draw_card_container(draw, card_x, card_y, card_w, card_h, card_fill, emerald, radius=32)

        draw.text((540, card_y + 90), "RAGE 9 ENGINE PHYSICS", fill=emerald, font=font_title, anchor="mm")
        draw.text((540, card_y + 160), "HURRICANE STORMS & DYNAMIC TIRE TRACTION", fill=turquoise, font=font_body, anchor="mm")
        draw.line([(card_x + 80, card_y + 210), (card_x + card_w - 80, card_y + 210)], fill=emerald, width=3)

        # Telemetry HUD
        hud_specs = [
            ("HURRICANE ALERT", "CATEGORY 3 TROPICAL STORM", (255, 80, 80)),
            ("WIND VELOCITY", "85 MPH GUSTS • DEBRIS PHYSICS", gold),
            ("ROAD TRACTION", "-45% WET SURFACE HYDROPLANING", emerald),
            ("WATER RENDERING", "FULL RAY-TRACED FLUID WAVES", turquoise),
            ("VEHICLE AERODYNAMICS", "REAL-TIME DRAG & SPOILER DOWNFORCE", (255, 255, 255)),
        ]
        for idx, (label, val, col) in enumerate(hud_specs):
            row_y = card_y + 260 + (idx * 115)
            draw.rounded_rectangle([card_x + 50, row_y, card_x + card_w - 50, row_y + 90], radius=16, fill=(18, 42, 45))
            draw.text((card_x + 80, row_y + 45), label, fill=col, font=font_tag, anchor="lm")
            draw.text((card_x + card_w - 80, row_y + 45), val, fill=(255, 255, 255), font=font_tag, anchor="rm")

        # Handling Callout
        draw.rounded_rectangle([card_x + 80, card_y + 880, card_x + card_w - 80, card_y + 1030], radius=22, fill=(12, 35, 38), outline=turquoise, width=2)
        draw.text((540, card_y + 930), "🌧️ REAL-TIME WEATHER IMPACT", fill=turquoise, font=font_badge, anchor="mm")
        draw.text((540, card_y + 985), "Flash floods submerge streets and alter pursuit getaway paths.", fill=(210, 230, 225), font=font_body, anchor="mm")

        _draw_pill_badge(draw, 540, 1680, "NEXT: IN-GAME SOCIAL MEDIA SIMULATION 👉", font_tag, (15, 35, 35), (200, 230, 220), turquoise)

    elif scene_num == 5:
        # Scene 5: Living Crowd AI & Social Media
        _draw_pill_badge(draw, 540, 220, "LIVING SOCIAL SIMULATION", font_badge, gold, (10, 25, 24))
        _draw_card_container(draw, card_x, card_y, card_w, card_h, card_fill, gold, radius=32)

        draw.text((540, card_y + 90), "IN-GAME SOCIAL FEED", fill=gold, font=font_title, anchor="mm")
        draw.text((540, card_y + 160), "VIRAL PHONE LIVESTREAMS & CROWD AI", fill=emerald, font=font_body, anchor="mm")
        draw.line([(card_x + 80, card_y + 210), (card_x + card_w - 80, card_y + 210)], fill=gold, width=3)

        # Phone Livestream Mock
        phone_w, phone_h = 760, 560
        phone_x = card_x + (card_w - phone_w) // 2
        phone_y = card_y + 260
        draw.rounded_rectangle([phone_x, phone_y, phone_x + phone_w, phone_y + phone_h], radius=28, fill=(10, 26, 30), outline=emerald, width=3)

        # Livestream UI
        draw.text((phone_x + 40, phone_y + 50), "🔴 LIVE", fill=(255, 60, 60), font=font_tag, anchor="lm")
        draw.text((phone_x + 160, phone_y + 50), "1.8M VIEWERS", fill=(255, 255, 255), font=font_tag, anchor="lm")
        draw.text((phone_x + phone_w - 40, phone_y + 50), "@ViceCityClips", fill=turquoise, font=font_tag, anchor="rm")
        draw.line([(phone_x + 30, phone_y + 85), (phone_x + phone_w - 30, phone_y + 85)], fill=(30, 60, 65), width=2)

        # Simulated Chat
        chats = [
            ("@LeonidaMan", "BRO IS DRIFTING ON 5 POLICE CARS 💀🔥"),
            ("@ViceBeachGirl", "Someone call SWAT holy moly!! 😱"),
            ("@PortGellhornRacer", "Only in Leonida bro never a dull day 😂"),
            ("@ViceCityNews", "BREAKING: Armed suspects escaping across causeway!"),
        ]
        for cidx, (usr, msg) in enumerate(chats):
            cy_pos = phone_y + 130 + (cidx * 90)
            draw.text((phone_x + 40, cy_pos), usr, fill=gold, font=font_tag, anchor="lm")
            draw.text((phone_x + 40, cy_pos + 38), msg, fill=(230, 240, 235), font=font_body, anchor="lm")

        # Callout
        draw.rounded_rectangle([card_x + 80, card_y + 870, card_x + card_w - 80, card_y + 1020], radius=22, fill=(18, 45, 48), outline=emerald, width=2)
        draw.text((540, card_y + 920), "📱 CRIMES GO VIRAL IN REAL TIME", fill=emerald, font=font_badge, anchor="mm")
        draw.text((540, card_y + 975), "NPCs film player escapades, alerting police dispatchers faster.", fill=(210, 230, 225), font=font_body, anchor="mm")

        _draw_pill_badge(draw, 540, 1680, "FINAL: ARE YOU READY TO EXPLORE? 👇", font_tag, (15, 35, 35), (200, 230, 220), emerald)

    elif scene_num == 6:
        # Scene 6: Payoff / CTA
        _draw_pill_badge(draw, 540, 220, "EXPLORE LEONIDA", font_badge, emerald, (10, 25, 24))
        _draw_card_container(draw, card_x, card_y, card_w, card_h, card_fill, turquoise, radius=32)

        draw.text((540, card_y + 130), "WELCOME TO LEONIDA", fill=gold, font=font_title, anchor="mm")
        draw.text((540, card_y + 210), "THE DEFINITIVE OPEN WORLD AWAITS", fill=turquoise, font=font_badge, anchor="mm")
        draw.line([(card_x + 80, card_y + 280), (card_x + card_w - 80, card_y + 280)], fill=emerald, width=3)

        draw.text((540, card_y + 380), "ARE YOU READY TO EXPLORE VICE CITY?", fill=(255, 255, 255), font=font_title, anchor="mm")

        # 3 Destination Poll Cards
        dests = [
            ("🌴 VICE CITY BEACHES", "Neon nightlife, street racing & penthouses", emerald),
            ("🐊 THE DEEP EVERGLADES", "Swamps, contraband airboats & outlaws", gold),
            ("🏝️ THE LEONIDA KEYS", "Ocean islands, yacht heists & coral diving", turquoise),
        ]
        for didx, (dtitle, dsub, col) in enumerate(dests):
            dy_pos = card_y + 470 + (didx * 150)
            draw.rounded_rectangle([card_x + 80, dy_pos, card_x + card_w - 80, dy_pos + 125], radius=22, fill=(16, 42, 45), outline=col, width=2)
            draw.text((card_x + 120, dy_pos + 40), dtitle, fill=col, font=font_tag, anchor="lm")
            draw.text((card_x + 120, dy_pos + 85), dsub, fill=(225, 235, 230), font=font_body, anchor="lm")

        # CTA Callout
        draw.text((540, card_y + 980), "💬 DROP YOUR FIRST DESTINATION BELOW! 👇", fill=gold, font=font_badge, anchor="mm")

        _draw_pill_badge(draw, 540, 1680, "🔔 SUBSCRIBE FOR DAILY GTA 6 LEAKS & MAP INTEL", font_tag, (15, 45, 45), (255, 255, 255), emerald)

    img.save(str(out_path), "PNG")
    return out_path


# ===========================================================================
# TOPIC 3: Tactical Yellow / Emergency Red Palettes
# ===========================================================================

def generate_topic3_scene(scene_num: int, out_path: Path) -> Path:
    """Generate 1080x1920 graphic for Topic 3: Release Roadmap & Tactical Realism."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    width, height = 1080, 1920
    img = Image.new("RGB", (width, height))
    
    # Palette
    bg_top = (18, 20, 28)
    bg_bottom = (28, 22, 26)
    tactical_yellow = (255, 234, 0)
    alert_red = (255, 23, 68)
    tech_blue = (0, 176, 255)
    card_fill = (25, 28, 38)
    grid_col = (45, 48, 62)

    _draw_vertical_gradient(img, bg_top, bg_bottom)
    draw = ImageDraw.Draw(img)
    _draw_grid(draw, width, height, grid_col, step=90)

    font_category = _load_font(26, bold=True)
    _draw_pill_badge(draw, 540, 120, "GTA VI • GAMEPLAY & RELEASE INTEL", font_category, (40, 42, 55), tactical_yellow, alert_red)

    font_badge = _load_font(44, bold=True)
    font_title = _load_font(52, bold=True)
    font_body = _load_font(34, bold=False)
    font_stat = _load_font(72, bold=True)
    font_tag = _load_font(28, bold=True)

    card_w, card_h = 920, 1200
    card_x, card_y = 80, 320

    if scene_num == 1:
        # Scene 1: Hook / Leaked Mechanics
        _draw_pill_badge(draw, 540, 220, "LEAKED GAMEPLAY & LAUNCH", font_badge, tactical_yellow, (18, 20, 28))
        _draw_card_container(draw, card_x, card_y, card_w, card_h, card_fill, tactical_yellow, radius=32)

        draw.text((540, card_y + 110), "CONFIRMED GAMEPLAY REVOLUTION", fill=(255, 255, 255), font=font_title, anchor="mm")
        draw.text((540, card_y + 180), "BREAKDOWN OF NEXT-GEN REALISM MECHANICS", fill=tactical_yellow, font=font_body, anchor="mm")
        draw.line([(card_x + 80, card_y + 240), (card_x + card_w - 80, card_y + 240)], fill=alert_red, width=3)

        # Classified Badge
        draw.rounded_rectangle([card_x + 100, card_y + 280, card_x + card_w - 100, card_y + 440], radius=20, fill=(45, 20, 25), outline=alert_red, width=3)
        draw.text((540, card_y + 335), "🔒 TOP SECRET • VERIFIED INTEL", fill=alert_red, font=font_badge, anchor="mm")
        draw.text((540, card_y + 395), "Analyzed from Take-Two financial calls and leaked development builds.", fill=(225, 225, 235), font=font_body, anchor="mm")

        # Feature Highlights
        draw.text((540, card_y + 530), "RDR2-INSPIRED REALISM", fill=tactical_yellow, font=font_stat, anchor="mm")
        draw.text((540, card_y + 620), "Next-gen inventory, advanced police AI, and tactical weapon storage.", fill=(215, 220, 230), font=font_body, anchor="mm")

        pillars = [
            ("TACTICAL HEAT", "Police remember license plates & suspect faces"),
            ("TRUNK ARSENAL", "Heavy weapons stored inside vehicle trunks"),
            ("DYNAMIC WORLD", "Living gyms, scuba wrecks, and burglary ops"),
        ]
        for pidx, (pname, pdesc) in enumerate(pillars):
            py_pos = card_y + 700 + (pidx * 105)
            draw.rounded_rectangle([card_x + 60, py_pos, card_x + card_w - 60, py_pos + 85], radius=16, fill=(35, 38, 52))
            draw.text((card_x + 90, py_pos + 42), pname, fill=tech_blue, font=font_tag, anchor="lm")
            draw.text((card_x + card_w - 90, py_pos + 42), pdesc, fill=(240, 240, 245), font=font_tag, anchor="rm")

        _draw_pill_badge(draw, 540, 1680, "NEXT: CONSOLE PLATFORM SPECS 👉", font_tag, (25, 28, 38), (220, 220, 230), tactical_yellow)

    elif scene_num == 2:
        # Scene 2: Current-Gen Launch
        _draw_pill_badge(draw, 540, 220, "CURRENT-GEN LAUNCH", font_badge, tech_blue, (15, 20, 30))
        _draw_card_container(draw, card_x, card_y, card_w, card_h, card_fill, tech_blue, radius=32)

        draw.text((540, card_y + 90), "CONSOLE EXCLUSIVITY", fill=(255, 255, 255), font=font_title, anchor="mm")
        draw.text((540, card_y + 160), "PLAYSTATION 5 & XBOX SERIES X/S LAUNCH", fill=tech_blue, font=font_body, anchor="mm")
        draw.line([(card_x + 80, card_y + 210), (card_x + card_w - 80, card_y + 210)], fill=tech_blue, width=3)

        # Platform Cards
        platforms = [
            ("🎮 PLAYSTATION 5 & PS5 PRO", "Native 4K, DualSense Haptics, High Frame Mode", tech_blue),
            ("🎮 XBOX SERIES X | SERIES S", "Target 60 FPS Performance Mode & Fast Resume", (100, 230, 100)),
            ("💻 PC PLATFORM RELEASE", "Targeted 12-18 Months Post-Console Debut", tactical_yellow),
        ]
        for pidx, (pname, pdesc, pcol) in enumerate(platforms):
            py_pos = card_y + 260 + (pidx * 160)
            draw.rounded_rectangle([card_x + 50, py_pos, card_x + card_w - 50, py_pos + 130], radius=20, fill=(32, 36, 50), outline=pcol, width=2)
            draw.text((card_x + 80, py_pos + 42), pname, fill=pcol, font=font_tag, anchor="lm")
            draw.text((card_x + 80, py_pos + 90), pdesc, fill=(230, 235, 245), font=font_body, anchor="lm")

        # Hardware Feature Callout
        draw.rounded_rectangle([card_x + 80, card_y + 780, card_x + card_w - 80, card_y + 980], radius=24, fill=(20, 30, 48), outline=tactical_yellow, width=2)
        draw.text((540, card_y + 840), "⚡ HARDWARE-ACCELERATED RAY TRACING", fill=tactical_yellow, font=font_badge, anchor="mm")
        draw.text((540, card_y + 910), "Full global illumination, dynamic neon reflections, and zero pop-in.", fill=(215, 225, 235), font=font_body, anchor="mm")

        _draw_pill_badge(draw, 540, 1680, "NEXT: OVERHAULED 6-STAR POLICE HEAT 👉", font_tag, (25, 28, 38), (220, 220, 230), alert_red)

    elif scene_num == 3:
        # Scene 3: Overhauled 6-Star Heat Profile
        _draw_pill_badge(draw, 540, 220, "6-STAR POLICE HEAT", font_badge, alert_red, (255, 255, 255))
        _draw_card_container(draw, card_x, card_y, card_w, card_h, card_fill, alert_red, radius=32)

        # Flashing Stars
        draw.text((540, card_y + 80), "★★★★★★", fill=tactical_yellow, font=font_stat, anchor="mm")
        draw.text((540, card_y + 160), "LAW ENFORCEMENT MEMORY OVERHAUL", fill=alert_red, font=font_body, anchor="mm")
        draw.line([(card_x + 80, card_y + 210), (card_x + card_w - 80, card_y + 210)], fill=alert_red, width=3)

        # Police Recognition HUD
        hud_elements = [
            ("SUSPECT FACIAL ID", "CAMERAS REMEMBER RECENT CRIMES", alert_red),
            ("LICENSE PLATE TRACKING", "SWAPPING VEHICLES IS NOW MANDATORY", tactical_yellow),
            ("CLOTHING RECOGNITION", "CANNOT ESCAPE BY JUST DRIVING AWAY", tech_blue),
            ("CORONER INVESTIGATION", "POLICE INVESTIGATE BODIES & FORENSICS", (255, 150, 100)),
            ("SPIKE STRIPS & SWAT", "AGGRESSIVE PIT MANEUVERS & BLOCKADES", (255, 255, 255)),
        ]
        for hidx, (hlbl, hval, hcol) in enumerate(hud_elements):
            hy_pos = card_y + 260 + (hidx * 115)
            draw.rounded_rectangle([card_x + 50, hy_pos, card_x + card_w - 50, hy_pos + 90], radius=16, fill=(35, 28, 35))
            draw.text((card_x + 80, hy_pos + 45), hlbl, fill=hcol, font=font_tag, anchor="lm")
            draw.text((card_x + card_w - 80, hy_pos + 45), hval, fill=(255, 255, 255), font=font_tag, anchor="rm")

        # CCTV Stamp Callout
        draw.rounded_rectangle([card_x + 80, card_y + 880, card_x + card_w - 80, card_y + 1030], radius=22, fill=(45, 18, 24), outline=alert_red, width=2)
        draw.text((540, card_y + 930), "🚨 SURVEILLANCE & CCTV NETWORK", fill=alert_red, font=font_badge, anchor="mm")
        draw.text((540, card_y + 985), "Security cameras in stores capture your attire and report your vehicle.", fill=(230, 220, 225), font=font_body, anchor="mm")

        _draw_pill_badge(draw, 540, 1680, "NEXT: RDR2 WEAPON TRUNK SYSTEM 👉", font_tag, (25, 28, 38), (220, 220, 230), tactical_yellow)

    elif scene_num == 4:
        # Scene 4: Tactical Trunk Weapon Inventory
        _draw_pill_badge(draw, 540, 220, "RDR2 WEAPON SYSTEM", font_badge, tactical_yellow, (18, 20, 28))
        _draw_card_container(draw, card_x, card_y, card_w, card_h, card_fill, tactical_yellow, radius=32)

        draw.text((540, card_y + 90), "PHYSICAL WEAPON LOADOUT", fill=tactical_yellow, font=font_title, anchor="mm")
        draw.text((540, card_y + 160), "NO MORE UNREALISTIC WEAPON WHEELS", fill=tech_blue, font=font_body, anchor="mm")
        draw.line([(card_x + 80, card_y + 210), (card_x + card_w - 80, card_y + 210)], fill=tactical_yellow, width=3)

        # 2-Row Loadout comparison
        draw.rounded_rectangle([card_x + 60, card_y + 260, card_x + card_w - 60, card_y + 510], radius=22, fill=(32, 36, 48), outline=tactical_yellow, width=2)
        draw.text((card_x + 90, card_y + 310), "🔫 ON-BODY CONCEALED LOADOUT", fill=tactical_yellow, font=font_badge, anchor="lm")
        draw.text((card_x + 90, card_y + 370), "• Primary Sidearm: 9mm Pistol or Revolver", fill=(240, 240, 245), font=font_body, anchor="lm")
        draw.text((card_x + 90, card_y + 420), "• Secondary Holster: Compact Submachine Gun", fill=(240, 240, 245), font=font_body, anchor="lm")
        draw.text((card_x + 90, card_y + 470), "• Melee / Utility: Tactical Knife, Zip Ties & Duffel Bag", fill=(240, 240, 245), font=font_body, anchor="lm")

        draw.rounded_rectangle([card_x + 60, card_y + 540, card_x + card_w - 60, card_y + 800], radius=22, fill=(40, 25, 30), outline=alert_red, width=2)
        draw.text((card_x + 90, card_y + 590), "🚗 VEHICLE TRUNK ARSENAL", fill=alert_red, font=font_badge, anchor="lm")
        draw.text((card_x + 90, card_y + 650), "• Heavy Assault Carbines & Sniper Rifles", fill=(240, 240, 245), font=font_body, anchor="lm")
        draw.text((card_x + 90, card_y + 700), "• Pump Shotguns & Heavy Body Armor Vests", fill=(240, 240, 245), font=font_body, anchor="lm")
        draw.text((card_x + 90, card_y + 750), "• Rocket Launchers & Breaching Explosives", fill=(240, 240, 245), font=font_body, anchor="lm")

        # Tactical Implication Callout
        draw.rounded_rectangle([card_x + 80, card_y + 840, card_x + card_w - 80, card_y + 1020], radius=22, fill=(28, 32, 45), outline=tech_blue, width=2)
        draw.text((540, card_y + 895), "🎯 TACTICAL PREPARATION MATTERS", fill=tech_blue, font=font_badge, anchor="mm")
        draw.text((540, card_y + 960), "Plan every robbery before parking: heavy guns must be retrieved from trunk.", fill=(215, 225, 235), font=font_body, anchor="mm")

        _draw_pill_badge(draw, 540, 1680, "NEXT: DEEP WORLD SIMULATION ACTIVITIES 👉", font_tag, (25, 28, 38), (220, 220, 230), tech_blue)

    elif scene_num == 5:
        # Scene 5: Living World Simulation
        _draw_pill_badge(draw, 540, 220, "DEEP WORLD SIMULATION", font_badge, alert_red, (255, 255, 255))
        _draw_card_container(draw, card_x, card_y, card_w, card_h, card_fill, alert_red, radius=32)

        draw.text((540, card_y + 90), "LIVING WORLD ACTIVITIES", fill=(255, 255, 255), font=font_title, anchor="mm")
        draw.text((540, card_y + 160), "FITNESS, DIVING, BURGLARY & PROPERTY HEISTS", fill=tactical_yellow, font=font_body, anchor="mm")
        draw.line([(card_x + 80, card_y + 210), (card_x + card_w - 80, card_y + 210)], fill=alert_red, width=3)

        # 4 Quadrants
        acts = [
            ("🏋️ BODYBUILDING GYMS", "Workout to boost stamina, melee strength & appearance", tactical_yellow),
            ("🤿 DEEP-SEA SCUBA DIVING", "Explore underwater shipwrecks and recover sunken gold", tech_blue),
            ("🏠 HOUSE BURGLARIES", "Break into residences stealthily while owners sleep", alert_red),
            ("🏢 MONEY LAUNDERING", "Purchase car washes and strip clubs to clean heist cash", (100, 230, 120)),
        ]
        for aidx, (atitle, adesc, acol) in enumerate(acts):
            ay_pos = card_y + 250 + (aidx * 155)
            draw.rounded_rectangle([card_x + 50, ay_pos, card_x + card_w - 50, ay_pos + 130], radius=20, fill=(32, 34, 46), outline=acol, width=2)
            draw.text((card_x + 80, ay_pos + 40), atitle, fill=acol, font=font_tag, anchor="lm")
            draw.text((card_x + 80, ay_pos + 88), adesc, fill=(230, 235, 245), font=font_body, anchor="lm")

        # World Depth Callout
        draw.rounded_rectangle([card_x + 80, card_y + 910, card_x + card_w - 80, card_y + 1040], radius=22, fill=(38, 25, 30), outline=tactical_yellow, width=2)
        draw.text((540, card_y + 955), "🌍 UNMATCHED OPEN-WORLD DEPTH", fill=tactical_yellow, font=font_badge, anchor="mm")
        draw.text((540, card_y + 1005), "Every activity shapes your character's reputation across Leonida.", fill=(225, 225, 235), font=font_body, anchor="mm")

        _draw_pill_badge(draw, 540, 1680, "FINAL: WILL GTA 6 BE THE GREATEST? 👇", font_tag, (25, 28, 38), (220, 220, 230), tactical_yellow)

    elif scene_num == 6:
        # Scene 6: Payoff / CTA
        _draw_pill_badge(draw, 540, 220, "THE GREATEST GTA?", font_badge, tactical_yellow, (18, 20, 28))
        _draw_card_container(draw, card_x, card_y, card_w, card_h, card_fill, tactical_yellow, radius=32)

        draw.text((540, card_y + 130), "GRAND THEFT AUTO VI", fill=tactical_yellow, font=font_title, anchor="mm")
        draw.text((540, card_y + 210), "ROCKSTAR GAMES NEXT MASTERPIECE", fill=alert_red, font=font_badge, anchor="mm")
        draw.line([(card_x + 80, card_y + 280), (card_x + card_w - 80, card_y + 280)], fill=tactical_yellow, width=3)

        draw.text((540, card_y + 380), "WILL THIS BE THE GREATEST GAME EVER?", fill=(255, 255, 255), font=font_title, anchor="mm")

        # Two Large Community Choice Buttons
        b1_y = card_y + 490
        draw.rounded_rectangle([card_x + 80, b1_y, card_x + card_w - 80, b1_y + 140], radius=24, fill=(45, 40, 20), outline=tactical_yellow, width=3)
        draw.text((540, b1_y + 50), "YES - UNRIVALED MASTERPIECE", fill=tactical_yellow, font=font_badge, anchor="mm")
        draw.text((540, b1_y + 100), "No other open world can compete with Rockstar's scale.", fill=(240, 240, 220), font=font_tag, anchor="mm")

        b2_y = b1_y + 180
        draw.rounded_rectangle([card_x + 80, b2_y, card_x + card_w - 80, b2_y + 140], radius=24, fill=(45, 20, 25), outline=alert_red, width=3)
        draw.text((540, b2_y + 50), "STILL SKEPTICAL - WAIT AND SEE", fill=alert_red, font=font_badge, anchor="mm")
        draw.text((540, b2_y + 100), "Will high expectations be hard to fulfill?", fill=(240, 210, 215), font=font_tag, anchor="mm")

        # CTA Callout
        draw.text((540, card_y + 960), "💬 TELL US YOUR PREDICTION IN THE COMMENTS! 👇", fill=tech_blue, font=font_badge, anchor="mm")

        _draw_pill_badge(draw, 540, 1680, "🔔 SUBSCRIBE FOR DAILY GTA 6 BREAKING INTEL", font_tag, (35, 30, 45), (255, 255, 255), tactical_yellow)

    img.save(str(out_path), "PNG")
    return out_path
