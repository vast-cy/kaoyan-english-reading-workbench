# -*- coding: utf-8 -*-
"""把 data.json 内联进模板(build/index_template.html)的 __DATA__ 占位符，生成可双击直接使用的单文件工作台。"""
import json, os

BASE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(BASE, "index_template.html")
HTML = os.path.join(BASE, "..", "workbench", "index.html")
JSON = os.path.join(BASE, "..", "workbench", "data.json")

with open(JSON, "r", encoding="utf-8") as f:
    data = json.load(f)

payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
# 防止 JSON 中的 </ 提前闭合 <script>
payload = payload.replace("</", "<\\/")

with open(TPL, "r", encoding="utf-8") as f:
    html = f.read()

if "__DATA__" not in html:
    print("错误: 模板中未找到 __DATA__ 占位符")
else:
    html = html.replace("__DATA__", payload)
    with open(HTML, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"已内联数据: {len(data['notes'])} 篇")
    print(f"最终文件: {HTML} ({os.path.getsize(HTML)/1024:.0f} KB)")
