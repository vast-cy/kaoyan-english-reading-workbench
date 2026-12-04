# -*- coding: utf-8 -*-
"""
解析 Destinnnnn/kaoyan-english-1-2005-2026 仓库的「考研英语一阅读精翻」markdown。
每年一个文件(2005-2026)，每年 4 篇 Passage，逐句精翻：
  ## Passage N -> ### 正文与逐句精翻 -> #### Paragraph N -> **S1**...
  每句含: > [!quote] 原文 / **精译** / > [!info] 词汇与搭配 / > [!tip] 长难句拆解
  另有: 段落逻辑与核心表达、题目解析(题干/答案/选项/解析)、本篇复盘。
输出 workbench/data.json。
"""
import re, json, os, glob

SRC = os.path.join(os.path.dirname(__file__), "..", "repos", "kaoyan-english-1-2005-2026")
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "workbench")
OUT_JSON = os.path.join(OUT_DIR, "data.json")

def read(p):
    with open(p, "r", encoding="utf-8") as f:
        return f.read()

# ---------- 逐句解析 ----------
def parse_vocab_item(line):
    s = line.strip()
    s = re.sub(r'^[-•]\s*', '', s)
    m = re.split(r'[:：]', s, maxsplit=1)
    if len(m) == 2:
        w = m[0].strip()
        d = m[1].strip()
        return {"w": w, "d": d} if w else None
    return {"w": s, "d": ""} if s else None

def parse_sentence(text):
    en_lines = []
    zh = ""
    vocab = []
    tip_lines = []
    mode = None  # None | quote | info | tip
    for raw in text.split('\n'):
        s = raw.strip()
        if re.match(r'^\*\*S\d+\*\*', s):
            continue
        if s.startswith('> [!quote]'):
            mode = 'quote'; continue
        if s.startswith('> [!info]'):
            mode = 'info'; continue
        if s.startswith('> [!tip]'):
            mode = 'tip'; continue
        if s.startswith('> [!') or s.startswith('> [!'):
            mode = None; continue
        if s.startswith('**精译**'):
            zh = re.sub(r'^\*\*精译\*\*[:：]\s*', '', s).strip()
            mode = None; continue
        if s.startswith('>'):
            content = s[1:].strip()
            if mode == 'quote':
                en_lines.append(content)
            elif mode == 'info':
                if content.startswith('-'):
                    v = parse_vocab_item(content)
                    if v: vocab.append(v)
            elif mode == 'tip':
                if content.startswith('-'):
                    tip_lines.append(content[1:].strip())
                elif content:
                    tip_lines.append(content)
            continue
        if s.startswith('-') and mode == 'info':
            v = parse_vocab_item(s)
            if v: vocab.append(v)
            continue
        if s.startswith('-') and mode == 'tip':
            tip_lines.append(s[1:].strip())
            continue
    en = ' '.join(en_lines).strip()
    en = re.sub(r'[（(]定位[:：][^）)]*[）)]', '', en).strip()
    key = ('==' in en)
    en_clean = en.replace('==', '')
    tip = '\n'.join([t for t in tip_lines if t]).strip()
    return {"en": en_clean, "zh": zh, "key": key, "vocab": vocab, "tip": tip}

# ---------- 段落逻辑 ----------
def parse_logic(text):
    """提取段落作用 + 值得复习的表达，合并为文本。"""
    if not text:
        return ""
    out = []
    mode = None
    for raw in text.split('\n'):
        s = raw.strip()
        if s.startswith('> [!summary]'):
            out.append('【段落作用】'); mode = 'summary'; continue
        if s.startswith('> [!note]'):
            out.append('【值得复习的表达】'); mode = 'note'; continue
        if s.startswith('> [!') or s.startswith('> [!'):
            mode = None; continue
        if s.startswith('>') or s.startswith('-'):
            content = re.sub(r'^[>\-]\s*', '', s).strip()
            if content and mode:
                out.append(content)
    return '\n'.join(out)

# ---------- 题目解析 ----------
def parse_questions(text):
    if not text:
        return []
    qs = []
    cur = None
    mode = None
    def flush():
        if cur and cur.get('stem'):
            qs.append(cur)
    for raw in text.split('\n'):
        s = raw.strip()
        m = re.match(r'^####\s*Q(\d+)', s)
        if m:
            flush()
            cur = {"no": int(m.group(1)), "stem": "", "answer": "", "options": [], "analysis": []}
            mode = None
            continue
        if cur is None:
            continue
        if s.startswith('**题干**'):
            cur['stem'] = re.sub(r'^\*\*题干\*\*[:：]\s*', '', s).strip(); mode = None; continue
        if s.startswith('**标准答案**'):
            cur['answer'] = re.sub(r'^\*\*标准答案\*\*[:：]\s*', '', s).strip(); mode = None; continue
        if s.startswith('**选项**'):
            mode = 'options'; continue
        if s.startswith('> [!quote]'):
            mode = 'loc'; continue
        if s.startswith('> [!success]'):
            cur['analysis'].append(re.sub(r'^>\s*\[!success\]\s*', '', s).strip()); mode = 'success'; continue
        if s.startswith('> [!failure]'):
            cur['analysis'].append(re.sub(r'^>\s*\[!failure\]\s*', '', s).strip()); mode = 'failure'; continue
        if s.startswith('> [!') or s.startswith('> [!'):
            mode = None; continue
        if mode == 'options':
            if re.match(r'^-\s*\*\*[A-D]\*\*', s):
                opt = re.sub(r'^-\s*\*\*([A-D])\*\*\s*', r'\1. ', s).strip()
                cur['options'].append(opt)
            continue
        if mode in ('success', 'failure'):
            if s.startswith('>') or s.startswith('-'):
                c = re.sub(r'^[>\-]\s*', '', s).strip()
                if c:
                    cur['analysis'].append(c)
            continue
    flush()
    for q in qs:
        q['analysis'] = '\n'.join(q['analysis'])
        q['options'] = '\n'.join(q['options'])
    return qs

# ---------- 主题拆分 ----------
def split_topics(overview):
    m = re.search(r'四篇文章依次讨论(.+?)[。．]', overview, re.DOTALL)
    if not m:
        return []
    s = m.group(1).replace('\n', '')
    parts = re.split(r'[，,]\s*以及', s)
    if len(parts) == 2:
        topics = [t.strip() for t in re.split(r'[、，,]', parts[0]) if t.strip()] + [parts[1].strip()]
    else:
        topics = [t.strip() for t in re.split(r'[、，,]', s) if t.strip()]
    return topics

def main():
    files = sorted(glob.glob(os.path.join(SRC, "*年考研英语一阅读精翻.md")))
    print(f"找到精翻文件: {len(files)} 个")
    notes = []

    for f in files:
        text = read(f)
        year_m = re.search(r'(\d{4})年考研英语一阅读精翻', os.path.basename(f))
        year = int(year_m.group(1)) if year_m else None

        # 文章概览 -> 主题拆分
        ov_m = re.search(r'> \[!abstract\] 文章概览(.*?)(?=\n---|\n## )', text, re.DOTALL)
        overview = ov_m.group(1) if ov_m else ""
        topics = split_topics(overview)

        # 按 ## Passage 分割
        pass_blocks = re.split(r'\n## Passage (\d+)\s*\n', text)
        # pass_blocks: [前言, '1', 内容1, '2', 内容2, ...]
        i = 1
        while i < len(pass_blocks):
            pnum = int(pass_blocks[i])
            pbody = pass_blocks[i+1]
            i += 2

            # 逐句精翻部分
            seg_m = re.search(r'### 正文与逐句精翻(.*?)(?=\n### |\Z)', pbody, re.DOTALL)
            seg = seg_m.group(1) if seg_m else pbody

            paragraphs = []
            para_blocks = re.split(r'\n#### Paragraph (\d+)\s*\n', seg)
            j = 1
            while j < len(para_blocks):
                pidx = int(para_blocks[j])
                ptext = para_blocks[j+1]
                j += 2
                sentences = []
                sent_blocks = re.split(r'\n(?=\*\*S\d+\*\*)', ptext)
                for sb in sent_blocks:
                    if re.search(r'\*\*S\d+\*\*', sb):
                        sent = parse_sentence(sb)
                        if sent['en'] or sent['zh']:
                            sentences.append(sent)
                if sentences:
                    paragraphs.append({"idx": pidx, "sentences": sentences})

            # 段落逻辑
            logic_m = re.search(r'### 段落逻辑与核心表达(.*?)(?=\n### |\Z)', pbody, re.DOTALL)
            logic = parse_logic(logic_m.group(1)) if logic_m else ""

            # 题目解析
            q_m = re.search(r'### 题目解析(.*?)(?=\n### |\n## |\Z)', pbody, re.DOTALL)
            questions = parse_questions(q_m.group(1)) if q_m else []

            topic = topics[pnum-1] if 0 <= pnum-1 < len(topics) else ""

            notes.append({
                "id": f"{year}-p{pnum}",
                "year": year,
                "passage": pnum,
                "topic": topic,
                "paragraphs": paragraphs,
                "logic": logic,
                "questions": questions,
            })

    notes.sort(key=lambda n: (n['year'] or 0, n['passage'] or 0))

    total_sent = sum(len(s['sentences']) for n in notes for s in n['paragraphs'])
    total_vocab = sum(len(s['vocab']) for n in notes for p in n['paragraphs'] for s in p['sentences'])
    total_q = sum(len(n['questions']) for n in notes)
    print(f"解析成功: {len(notes)} 篇")
    print(f"  总段落: {sum(len(n['paragraphs']) for n in notes)} 段")
    print(f"  总句子: {total_sent} 句")
    print(f"  总词汇条目: {total_vocab} 条")
    print(f"  总题目: {total_q} 题")
    years = sorted(set(n['year'] for n in notes))
    print(f"  年份: {years[0]}-{years[-1]}, 共 {len(years)} 年")
    # 无段落/无句子的篇
    bad = [n['id'] for n in notes if not n['paragraphs']]
    if bad:
        print("  无段落的篇:", bad)

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump({"source": "Destinnnnn/kaoyan-english-1-2005-2026", "notes": notes},
                  f, ensure_ascii=False, indent=1)
    print(f"已写出: {OUT_JSON} ({os.path.getsize(OUT_JSON)/1024:.1f} KB)")

if __name__ == "__main__":
    main()
