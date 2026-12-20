import sys, os, json, subprocess, glob
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
from parse import parse
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')) + '/'
TPL = Image.open(R + 'books/919/3.webp').convert('RGB')
X0, Y0, X1, Y1 = 379, 217, 2220, 1259
MW, MH = X1 - X0, Y1 - Y0
MARK = Image.open(R + 'img/mark.png').convert('RGBA')
mask = Image.new('L', (MW, MH), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, MW - 1, MH - 1), 20, fill=255)

def fill(im):
    im = im.convert('RGB'); r = MW / MH
    if im.width / im.height > r:
        w = int(im.height * r); im = im.crop(((im.width - w) // 2, 0, (im.width - w) // 2 + w, im.height))
    else:
        h = int(im.width / r); im = im.crop((0, (im.height - h) // 2, im.width, (im.height - h) // 2 + h))
    return im.resize((MW, MH), Image.LANCZOS)

def page(src, out):
    pic = fill(src)
    s = 88; x, y = 34, MH - s - 30
    from PIL import ImageStat; lum = ImageStat.Stat(pic.crop((x, y, x + s, y + s)).convert('L')).mean[0]
    col = (255, 255, 255, 255) if lum < 150 else (1, 83, 255, 255)
    m = MARK.resize((s, s), Image.LANCZOS); a = m.split()[3]
    pic.paste(Image.new('RGBA', (s, s), col), (x, y), a)
    c = TPL.copy(); ImageDraw.Draw(c).rectangle((X0, Y0, X1, Y1), fill='white')
    c.paste(pic, (X0, Y0), mask); c.save(out, quality=86)

def audio(src, out):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-af', 'afade=t=in:d=0.04,areverse,afade=t=in:d=0.1,areverse,loudnorm=I=-16:TP=-1.5', '-ac', '1', '-ar', '44100', '-b:a', '80k', out], check=True)

def dur(f):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout)

def build(sid, scene_imgs):
    meta, sc = parse(R + f'studio/{sid}/{sid}_source.md')
    d = R + f'books/{sid}/'; os.makedirs(d, exist_ok=True)
    cover = Image.open(R + f'studio/{sid}/cover.webp')
    texts = []; n = 0; tot = 0
    for k, s in enumerate(sc, 1):
        img = scene_imgs.get(k)
        src = Image.open(img) if img else cover
        for ln in s['lines']:
            t = ln['text'] if isinstance(ln, dict) else ln
            texts.append(t)
            page(src, d + f'{n}.webp')
            # الصوت جاهز ومتنضّف في books/{id}/ — ممنوع إعادة معالجته
            tot += dur(d + f'{n}.mp3'); n += 1
    return meta, texts, tot

if __name__ == '__main__':
    sid = sys.argv[1]
    imgs = {int(os.path.basename(f).split('.')[0]): f for f in glob.glob(R + f'studio/{sid}/scenes/*.png') + glob.glob(R + f'studio/{sid}/scenes/*.webp')}
    meta, texts, tot = build(sid, imgs)
    json.dump({'id': sid, 'title': meta['plain'], 'texts': texts, 'sec': tot, 'imgs': sorted(imgs)}, open(R + f'studio/{sid}/pub_{sid}.json', 'w'), ensure_ascii=False)
    print(sid, len(texts), round(tot / 60, 1), 'min', 'scenes', sorted(imgs))
