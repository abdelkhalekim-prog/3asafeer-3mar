import sys, os, re, json, glob
sys.path.insert(0, os.path.dirname(__file__))
from parse import parse
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

WPM = 85          # measured from Omar/Islam's recorded stories (919-921)
GAP = 1.2         # seconds of silence between recorded lines
OUT = '/home/claude/stories/out'
NAMES = ['عُمَرُ','عُمَرَ','مُعَاذٌ','مُعَاذًا','حَمْزَةُ','لِيلِي','أَيْلَا','عَزَّةُ','نُورُ','مُعْتَصِمٌ','خَالُو','عَمُّو','جِدُّو','تِيتَا','مَامَا','بَابَا','خَالَتُو','عَمَّتُو','تِيكُو','فَرِيدَةُ','لُجَيْنُ','طَنْط','الْكَابْتِن','الطَّائِرُ','سَمَاحُ','سُوسُو','حَلُولِي','نَعْسَانُ','نُونُو','الدُّكْتُورُ']
SPK = {'عُمَرُ':'عمر','عُمَرَ':'عمر','مُعَاذٌ':'معاذ','مُعَاذًا':'معاذ','حَمْزَةُ':'حمزة','لِيلِي':'ليلي','أَيْلَا':'أيلا','عَزَّةُ':'عزة','نُورُ':'نور','مُعْتَصِمٌ':'معتصم','خَالُو':'خالو محمد','عَمُّو':'العم','جِدُّو':'جدو','تِيتَا':'تيتا منى','مَامَا':'ماما','بَابَا':'بابا','خَالَتُو':'الخالة','عَمَّتُو':'عمتو وسام','تِيكُو':'تيكو','فَرِيدَةُ':'فريدة','لُجَيْنُ':'لجين','طَنْط':'طنط سارة','الْكَابْتِن':'الكابتن','الطَّائِرُ':'طائر أبو منجل','سَمَاحُ':'خالتو سماح','سُوسُو':'سوسو','حَلُولِي':'حلولي','نَعْسَانُ':'نعسان','نُونُو':'نونو','الدُّكْتُورُ':'الدكتور ضرس'}

def secs(t): return len(t.split()) / WPM * 60
def ts(x):
    h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60
    return f"{h:02}:{m:02}:{int(s):02},{int((s - int(s)) * 1000):03}"

def rtl(p):
    pPr = p._p.get_or_add_pPr(); b = OxmlElement('w:bidi'); b.set(qn('w:val'), '1'); pPr.append(b)
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    return p
def run(p, t, size=13, bold=False, color=None):
    r = p.add_run(t); r.font.size = Pt(size); r.bold = bold; r.font.name = 'Arial'
    r._element.rPr.rFonts.set(qn('w:cs'), 'Arial'); rp = r._element.get_or_add_rPr()
    rt = OxmlElement('w:rtl'); rt.set(qn('w:val'), '1'); rp.append(rt)
    szcs = OxmlElement('w:szCs'); szcs.set(qn('w:val'), str(size * 2)); rp.append(szcs)
    if bold:
        bc = OxmlElement('w:bCs'); rp.append(bc)
    if color: r.font.color.rgb = RGBColor.from_string(color)
    return r

def speaker(text):
    m = re.search(r'(\S+)\s+(?:[^«]{0,40})?«', text)
    for n in NAMES:
        i = text.find(n); j = text.find('«')
        if i != -1 and j != -1 and i < j: return SPK[n]
    return 'الراوي'

def build(path):
    meta, S = parse(path); sid = meta['id']; od = f'{OUT}/{sid}'; os.makedirs(od, exist_ok=True)
    L = [x for s in S for x in s['lines']]
    words = sum(len(x['text'].split()) for x in L)
    dur = sum(secs(x['text']) for x in L) + GAP * len(L)
    mins = round(dur / 60, 1)
    meta.update(words=words, minutes=mins, lines=len(L), scenes=len(S))
    # TXT
    T = [f"{meta['title']}", f"قصة رقم {sid} — {meta['category']} — العمر: {meta['age']} — المدة المتوقعة: نحو {round(mins)} دقيقة ({words} كلمة)", '',
         'تعليمات التسجيل:', '• سجّل كل سطر في ملف مستقل: 0.mp3 ثم 1.mp3 … بالترتيب، وضعها في مجلد باسم رقم القصة على الدرايف.',
         '• الرقم في أول السطر للتقسيم فقط ولا يُقرأ، وكذلك الكلام بين [ ] فهو توجيه للأداء ولا يُقرأ.',
         '• اترك نصف ثانية صمت قبل الكلام وبعده. لا تضف موسيقى أو مؤثرات؛ نحن نضيف أصوات الطبيعة والمؤثرات بعد التسجيل.', '']
    for s in S:
        T.append(f"── {s['title']} ──")
        for x in s['lines']: T.append(f"{x['n']:02d} — {x['raw']}")
        T.append('')
    open(f'{od}/{sid}_script.txt', 'w', encoding='utf-8').write('\n'.join(T))
    # SRT (estimated until real MP3 arrives)
    t = 0; R = []
    for x in L:
        d = secs(x['text']) + 0.4; R.append(f"{x['n']+1}\n{ts(t+0.3)} --> {ts(t+0.3+d)}\n{x['text']}\n"); t += d + GAP
    open(f'{od}/{sid}_estimated.srt', 'w', encoding='utf-8').write('\n'.join(R))
    # DOCX
    D = Document()
    for sec in D.sections: sec.left_margin = sec.right_margin = Cm(2)
    run(rtl(D.add_paragraph()), meta['title'], 22, True, '1E1C81')
    run(rtl(D.add_paragraph()), meta['desc'], 12, False, '4D5761')
    info = [('رقم القصة', sid), ('التصنيف', meta['category']), ('العمر المناسب', meta['age']),
            ('المدة المتوقعة', f'نحو {round(mins)} دقيقة ({words} كلمة، {len(L)} سطرًا)'),
            ('الأبطال', meta['main']), ('الشخصيات المساعدة', meta['secondary']),
            ('الأهداف التعليمية', ' • '.join(meta['objectives'].split(';'))), ('الموسيقى', meta['music'])]
    for k, v in info:
        p = rtl(D.add_paragraph()); run(p, k + ': ', 12, True, 'FF5800'); run(p, v, 12)
    p = rtl(D.add_paragraph()); run(p, 'تعليمات التسجيل: ', 12, True, '0153FF')
    run(p, 'سجّل كل سطر في ملف مستقل (0.mp3، 1.mp3 …). الرقم والكلام بين [ ] لا يُقرآن. نحن نضيف المؤثرات وأصوات الطبيعة بعد التسجيل.', 12)
    for s in S:
        h = rtl(D.add_paragraph()); run(h, s['title'], 15, True, '0153FF')
        if s.get('sfx'): run(rtl(D.add_paragraph()), 'المؤثرات: ' + s['sfx'], 10, False, '6C737F')
        for x in s['lines']:
            p = rtl(D.add_paragraph()); run(p, f"{x['n']:02d} — ", 13, True, 'FF5800')
            if x['dir']: run(p, '[' + '، '.join(x['dir']) + '] ', 11, False, '6C737F')
            run(p, x['text'], 14)
    D.save(f'{od}/{sid}_script.docx')
    # package (Markdown)
    P = [f"# {meta['title']}", '', f"**الوصف:** {meta['desc']}", '',
         f"- **رقم القصة:** {sid}", f"- **التصنيف:** {meta['category']}", f"- **العمر المناسب:** {meta['age']}",
         f"- **المدة المتوقعة للسرد:** نحو {round(mins)} دقيقة (محسوبة على سرعة تسجيلاتك الفعلية: {WPM} كلمة/دقيقة + وقفات)",
         f"- **عدد الكلمات/السطور/المشاهد:** {words} / {len(L)} / {len(S)}",
         f"- **الغلاف:** `studio/{sid}/cover.webp`", '', '## الأهداف التعليمية'] + [f"- {o.strip()}" for o in meta['objectives'].split(';')] + [
         '', '## الشخصيات', f"- **الأبطال:** {meta['main']}", f"- **الشخصيات المساعدة:** {meta['secondary']}",
         f"- **مراجع الشخصيات المعتمدة:** {', '.join('img/chars/'+r+'.webp' for r in meta['refs'].split(','))}", '',
         '## الموسيقى الخلفية المقترحة', meta['music'], '', '## المشاهد (تقسيم المشهد + برومبت الرسم + المؤثرات)']
    for i, s in enumerate(S, 1):
        a, b = s['lines'][0]['n'], s['lines'][-1]['n']
        P += [f"### {i}. {s['title']} — السطور {a:02d}–{b:02d}", f"- **المؤثرات:** {s.get('sfx','')}",
              f"- **الشخصيات في الصورة:** {s.get('refs','')}", f"- **برومبت الرسم:** {s.get('img','')}",
              '- **توجيهات الأداء:** ' + ('، '.join(sorted({d for x in s['lines'] for d in x['dir']})) or 'سرد هادئ طبيعي'), '']
    P += ['## حوار الشخصيات']
    for x in L:
        if '«' in x['text']: P.append(f"- **{x['n']:02d} · {speaker(x['text'])}:** {x['text']}")
    P += ['', '## ملفات القصة', f"- السكريبت TXT: `{sid}_script.txt`", f"- السكريبت DOCX: `{sid}_script.docx`",
          f"- ترجمة تقديرية SRT: `{sid}_estimated.srt` (تُعاد بدقة بعد وصول الـMP3 الحقيقي)", '',
          '## برومبت الغلاف', meta['cover']]
    open(f'{od}/{sid}_package.md', 'w', encoding='utf-8').write('\n'.join(P))
    return {k: meta[k] for k in ['id', 'title', 'plain', 'category', 'world', 'age', 'desc', 'minutes', 'words', 'lines', 'scenes', 'main', 'secondary']}

if __name__ == '__main__':
    idx = [build(f) for f in sorted(glob.glob('/home/claude/stories/src/*.md'))]
    json.dump(idx, open(f'{OUT}/index.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for i in idx: print(i['id'], i['minutes'], 'min', i['words'], 'w', i['title'])
