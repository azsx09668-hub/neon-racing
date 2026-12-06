#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Neon Horizon 3D - PWA 圖示產生器
--------------------------------
執行:  python gen_icons.py
需求:  pip install pillow

會在 ./icons/ 產生:
  - icon-72/96/128/144/152/192/384/512.png   (purpose: any，圓角透明底)
  - icon-maskable-192/512.png               (purpose: maskable，滿版背景 + 安全區)
  - apple-touch-icon.png (180x180，iOS 主畫面圖示，滿版不透明)
  - favicon-32.png / favicon-16.png
"""
import os
from PIL import Image, ImageDraw, ImageFilter

BASE = 1024  # 以 1024 超取樣繪製，再縮小到各尺寸（邊緣更平滑）
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons")

CYAN = (0, 243, 255)
PINK = (255, 0, 127)
PURPLE = (157, 0, 255)
ORANGE = (255, 170, 0)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def make_background():
    """深紫夜空垂直漸層"""
    img = Image.new("RGB", (BASE, BASE))
    px = ImageDraw.Draw(img)
    top, bottom = (6, 4, 20), (34, 8, 64)
    for y in range(BASE):
        px.line([(0, y), (BASE, y)], fill=lerp(top, bottom, y / BASE))
    return img


def glow(layer, radius, strength=1.0):
    """對 RGBA 圖層做發光效果"""
    blurred = layer.filter(ImageFilter.GaussianBlur(radius))
    if strength != 1.0:
        r, g, b, a = blurred.split()
        a = a.point(lambda v: min(255, int(v * strength)))
        blurred = Image.merge("RGBA", (r, g, b, a))
    return blurred


def make_art():
    """繪製主視覺（透明底 RGBA）：霓虹夕陽 + 透視賽道"""
    horizon = 600
    vp = (BASE // 2, horizon)  # 消失點
    art = Image.new("RGBA", (BASE, BASE), (0, 0, 0, 0))

    # --- 太陽（上半部，被地平線截斷）---
    sun = Image.new("RGBA", (BASE, BASE), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sun)
    cx, cy, r = BASE // 2, 430, 270
    for y in range(cy - r, horizon):
        t = (y - (cy - r)) / (horizon - (cy - r))
        c = lerp(ORANGE, PINK, t)
        half = int((r * r - (y - cy) ** 2) ** 0.5) if abs(y - cy) < r else 0
        if half > 0:
            sd.line([(cx - half, y), (cx + half, y)], fill=c + (255,))
    # 復古條紋（下半部逐漸變粗的透明帶）
    stripe = ImageDraw.Draw(sun)
    y = 440
    h = 6
    while y < horizon:
        stripe.rectangle([0, y, BASE, y + h], fill=(0, 0, 0, 0))
        y += h + 26
        h += 5
    art = Image.alpha_composite(art, glow(sun, 40, 0.9))
    art = Image.alpha_composite(art, sun)

    # --- 地面 ---
    ground = Image.new("RGBA", (BASE, BASE), (0, 0, 0, 0))
    gd = ImageDraw.Draw(ground)
    gd.rectangle([0, horizon, BASE, BASE], fill=(9, 6, 29, 255))

    # 透視網格（橫線越近越疏、直線由消失點放射）
    grid = Image.new("RGBA", (BASE, BASE), (0, 0, 0, 0))
    gg = ImageDraw.Draw(grid)
    for i in range(1, 9):
        y = horizon + int(((i / 8) ** 2.2) * (BASE - horizon))
        gg.line([(0, y), (BASE, y)], fill=PINK + (150,), width=4)
    for i in range(-10, 11):
        x_bottom = BASE // 2 + i * 150
        gg.line([vp, (x_bottom, BASE)], fill=PINK + (120,), width=3)
    ground = Image.alpha_composite(ground, grid)
    art = Image.alpha_composite(art, ground)

    # --- 賽道 ---
    road = Image.new("RGBA", (BASE, BASE), (0, 0, 0, 0))
    rd = ImageDraw.Draw(road)
    left_b, right_b = 150, BASE - 150
    rd.polygon([(vp[0] - 22, horizon), (vp[0] + 22, horizon), (right_b, BASE), (left_b, BASE)],
               fill=(11, 13, 26, 255))
    art = Image.alpha_composite(art, road)

    # 護欄光條（左青右粉，與遊戲一致）
    edges = Image.new("RGBA", (BASE, BASE), (0, 0, 0, 0))
    ed = ImageDraw.Draw(edges)
    ed.line([(vp[0] - 22, horizon), (left_b, BASE)], fill=CYAN + (255,), width=18)
    ed.line([(vp[0] + 22, horizon), (right_b, BASE)], fill=PINK + (255,), width=18)
    art = Image.alpha_composite(art, glow(edges, 22, 1.0))
    art = Image.alpha_composite(art, edges)

    # 中央虛線（越近越長越粗）
    dash = ImageDraw.Draw(art)
    segs = [(0.02, 0.07), (0.14, 0.24), (0.34, 0.52), (0.62, 0.95)]
    for a, b in segs:
        def pt(t):
            y = horizon + t * (BASE - horizon)
            return vp[0], y
        x1, y1 = pt(a)
        x2, y2 = pt(b)
        w = int(4 + 18 * b)
        dash.line([(x1, y1), (x2, y2)], fill=(255, 255, 255, 230), width=w)

    # --- 地平線發光線 ---
    hl = Image.new("RGBA", (BASE, BASE), (0, 0, 0, 0))
    ImageDraw.Draw(hl).line([(0, horizon), (BASE, horizon)], fill=CYAN + (255,), width=8)
    art = Image.alpha_composite(art, glow(hl, 14, 1.0))
    art = Image.alpha_composite(art, hl)
    return art


def compose(art, bg, content_scale, rounded):
    """把主視覺縮放後貼到背景上；rounded=True 時輸出圓角透明底"""
    canvas = bg.convert("RGBA")
    size = int(BASE * content_scale)
    scaled = art.resize((size, size), Image.LANCZOS)
    off = (BASE - size) // 2
    canvas.alpha_composite(scaled, (off, off))

    if rounded:
        mask = Image.new("L", (BASE, BASE), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, BASE - 1, BASE - 1], radius=int(BASE * 0.22), fill=255)
        out = Image.new("RGBA", (BASE, BASE), (0, 0, 0, 0))
        out.paste(canvas, (0, 0), mask)
        # 外框霓虹線
        border = Image.new("RGBA", (BASE, BASE), (0, 0, 0, 0))
        ImageDraw.Draw(border).rounded_rectangle([10, 10, BASE - 11, BASE - 11],
                                                 radius=int(BASE * 0.21), outline=CYAN + (200,), width=10)
        return Image.alpha_composite(out, border)
    return canvas


def save(img, name, size):
    path = os.path.join(OUT_DIR, name)
    img.resize((size, size), Image.LANCZOS).save(path, optimize=True)
    print(f"  ✓ {name} ({size}x{size})")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    print("繪製主視覺 ...")
    bg = make_background()
    art = make_art()

    any_icon = compose(art, bg, content_scale=1.0, rounded=True)           # purpose: any
    maskable = compose(art, bg, content_scale=0.74, rounded=False)         # purpose: maskable（安全區內）
    apple = compose(art, bg, content_scale=1.0, rounded=False)             # iOS 自動套圓角，需不透明

    print("輸出圖示 ...")
    for s in (72, 96, 128, 144, 152, 192, 384, 512):
        save(any_icon, f"icon-{s}.png", s)
    for s in (192, 512):
        save(maskable, f"icon-maskable-{s}.png", s)
    save(apple, "apple-touch-icon.png", 180)
    save(any_icon, "favicon-32.png", 32)
    save(any_icon, "favicon-16.png", 16)
    print("完成！圖示已輸出至:", OUT_DIR)


if __name__ == "__main__":
    main()
