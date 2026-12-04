# -*- coding: utf-8 -*-
"""生成「小草 + 大树」成长主题图标（积少成多 / 幼苗长成大树）。
前景嫩绿小草（主角=现在的积累），背景一棵沉稳大树（目标=将来的成果）。
1. workbench/icon.ico（多尺寸，供桌面快捷方式用）
2. 更新 favicon（内联 SVG data URI）到 index_template.html 的 <head>
3. 更新桌面 .url 的 IconFile 指向 icon.ico
"""
import os
import re
import urllib.parse
from PIL import Image, ImageDraw

BASE = os.path.dirname(os.path.abspath(__file__))
WORKBENCH = os.path.normpath(os.path.join(BASE, "..", "workbench"))
TPL = os.path.join(BASE, "index_template.html")

S = 256
SCALE = 4  # 设计坐标 64 -> 256

# 配色（清新绿系）
SKY_TOP = (234, 247, 251)
SKY_BOTTOM = (213, 237, 245)
GROUND = (223, 236, 203)
TRUNK = (139, 106, 74)       # 树干棕
CROWN = (70, 160, 95)        # 树冠绿
CROWN_DARK = (58, 138, 82)   # 树冠阴影
SPROUT = (143, 220, 95)      # 嫩绿小草
SPROUT_DARK = (120, 200, 78)
SOIL = (185, 138, 90)        # 土丘


def P(x, y):
    return (x * SCALE, y * SCALE)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# 1) 天空渐变背景
grad = Image.new("RGBA", (S, S))
gd = ImageDraw.Draw(grad)
for y in range(S):
    c = lerp(SKY_TOP, SKY_BOTTOM, y / S)
    gd.line([(0, y), (S, y)], fill=c + (255,))

# 2) 圆角遮罩
mask = Image.new("L", (S, S), 0)
ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=46, fill=255)
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
img.paste(grad, (0, 0), mask)
d = ImageDraw.Draw(img)

# 3) 地面
d.rectangle([0, P(0, 50)[1], S, S], fill=GROUND + (255,))

# 4) 大树（背景，右侧）
d.rounded_rectangle([P(46, 34), P(50, 50)], radius=P(2, 0)[0], fill=TRUNK + (255,))
d.ellipse([P(48 - 13, 28 - 13), P(48 + 13, 28 + 13)], fill=CROWN + (255,))
d.ellipse([P(38 - 9, 32 - 9), P(38 + 9, 32 + 9)], fill=CROWN + (255,))
d.ellipse([P(58 - 9, 32 - 9), P(58 + 9, 32 + 9)], fill=CROWN + (255,))
d.ellipse([P(46 - 6, 31 - 6), P(46 + 6, 31 + 6)], fill=CROWN_DARK + (255,))

# 5) 小草（前景，左侧，嫩绿主角）
d.ellipse([P(18 - 7, 49 - 3), P(18 + 7, 49 + 3)], fill=SOIL + (255,))
leaf_left = [(18, 50), (8, 40), (8, 27), (14, 36), (18, 50)]
leaf_center = [(18, 50), (15, 36), (18, 24), (21, 36), (18, 50)]
leaf_right = [(18, 50), (28, 40), (28, 27), (22, 36), (18, 50)]
for leaf in (leaf_left, leaf_center, leaf_right):
    d.polygon([P(x, y) for x, y in leaf], fill=SPROUT + (255,))
d.line([P(18, 48), P(18, 30)], fill=SPROUT_DARK + (255,), width=3)

# 6) 保存 ico + png 预览
ico_path = os.path.join(WORKBENCH, "icon.ico")
png_path = os.path.join(WORKBENCH, "icon.png")
os.makedirs(WORKBENCH, exist_ok=True)
img.save(ico_path, format="ICO",
         sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
img.save(png_path, format="PNG")
print("已生成:", ico_path)
print("已生成预览:", png_path)

# 7) favicon SVG（同款设计）
svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
       '<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
       '<stop offset="0" stop-color="#eaf7fb"/><stop offset="1" stop-color="#d5edf5"/>'
       '</linearGradient></defs>'
       '<rect width="64" height="64" rx="14" fill="url(#sky)"/>'
       '<rect x="0" y="50" width="64" height="14" fill="#dfeccb"/>'
       '<rect x="46" y="34" width="4" height="16" rx="2" fill="#8b6a4a"/>'
       '<circle cx="48" cy="28" r="13" fill="#46a05f"/>'
       '<circle cx="38" cy="32" r="9" fill="#46a05f"/>'
       '<circle cx="58" cy="32" r="9" fill="#46a05f"/>'
       '<circle cx="46" cy="31" r="6" fill="#3a8a52"/>'
       '<ellipse cx="18" cy="49" rx="7" ry="2.5" fill="#b98a5a"/>'
       '<path d="M18 50 C10 42 8 32 8 27 C13 34 15 42 18 50 Z" fill="#8fdc5f"/>'
       '<path d="M18 50 C15 40 15 30 18 24 C21 30 21 40 18 50 Z" fill="#8fdc5f"/>'
       '<path d="M18 50 C26 42 28 32 28 27 C23 34 21 42 18 50 Z" fill="#8fdc5f"/>'
       '</svg>')

data_uri = "data:image/svg+xml," + urllib.parse.quote(svg, safe="")

with open(TPL, "r", encoding="utf-8") as f:
    html = f.read()

link = '<link rel="icon" type="image/svg+xml" href="%s">' % data_uri
# 替换旧的 favicon（若有），再插入新的
html = re.sub(r'<link rel="icon"[^>]*>\n?', '', html)
html = html.replace("</title>", "</title>\n" + link, 1)
with open(TPL, "w", encoding="utf-8") as f:
    f.write(html)
print("已更新 favicon 到 index_template.html")

# 8) 更新桌面 .url 图标
desktop = os.path.join(os.path.expanduser("~"), "Desktop", "考研英语精翻工作台.url")
if os.path.exists(desktop):
    icon_win = ico_path.replace("/", "\\")
    content = ("[InternetShortcut]\n"
               "URL=file:///C:/Users/liaok/WorkBuddy/2026-11-18-23-07-19/workbench/index.html\n"
               "IconFile=%s\n"
               "IconIndex=0\n") % icon_win
    with open(desktop, "w", encoding="utf-8") as f:
        f.write(content)
    print("已更新桌面快捷方式图标:", desktop)
else:
    print("未找到桌面快捷方式:", desktop)
