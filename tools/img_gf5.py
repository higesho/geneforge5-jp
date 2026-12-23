"""Redraw the English text of the Geneforge 5 pictures in Japanese (BIZ UDPGothic, SIL OFL, only).
usage: python -I tools/img_gf5.py [G231 ...]
Reads ../_backup_original/Geneforge 5 Files/Graphics Core, writes "img_out/Graphics Core".
Proper names come from ref/image_terms.tsv ({English} in the texts below): edit there and run again.
Size, bit depth and file type stay those of the original."""
import os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.stdout.reconfigure(encoding='utf-8')
H = os.path.dirname(os.path.abspath(__file__)) + '/../'
SRC, OUT = H + '../_backup_original/Geneforge 5 Files/Graphics Core/', H + 'img_out/Graphics Core/'
FONT = H + 'work/fonts/BIZUDPGothic-Bold.ttf'
EXT = {f.split('.')[0]: f for f in os.listdir(SRC) if 'orig' not in f}
TERM = dict(l.split('\t')[:2] for l in open(H + 'ref/image_terms.tsv', encoding='utf-8').read().split('\n')[1:] if l)
W = (255, 255, 255)
GOLD, GOLDE = [(250, 218, 146), (236, 196, 116)], (74, 50, 20)
ORNG, ORNGE = [(242, 178, 88), (214, 134, 44)], (70, 40, 10)
BROWN, BROWNE = [(190, 140, 92), (150, 102, 60), (122, 80, 44)], (62, 38, 18)
STONE, STONEE = [(214, 180, 152), (176, 140, 112), (140, 106, 80)], (58, 38, 24)
GREEN, GREENE = [(176, 226, 212), (50, 158, 130), (4, 112, 88), (0, 96, 74)], (0, 38, 30)
RED, REDE = [(252, 196, 130), (240, 130, 60), (206, 60, 20)], (120, 26, 4)
INK = (52, 8, 6)

def tr(s):
    for k, v in TERM.items(): s = s.replace('{' + k + '}', v)
    assert '{' not in s, s
    return s
def font(s): return ImageFont.truetype(FONT, s)
def load(n):
    p = Image.open(SRC + EXT[n]); p.load(); return p, p.convert('RGBA' if p.mode == 'RGBA' else 'RGB')

def to_pal(rgb, pimg):
    """only pixels that changed get a new index; pure white (transparent) only for pure white"""
    pal = np.array((pimg.getpalette() + [0] * 768)[:768], np.int32).reshape(-1, 3)
    old = np.array(pimg); a = np.array(rgb, np.int32); ch = (a != np.array(pimg.convert('RGB'), np.int32)).any(2)
    used = np.unique(old); cand = pal[used]; c, inv = np.unique(a[ch], axis=0, return_inverse=True)
    idx = used[((c[:, None] - cand[None]) ** 2).sum(2).argmin(1)]
    nw = np.array([u for u in used if tuple(pal[u]) != W])
    idx = np.where((c == 255).all(1), idx, nw[((c[:, None] - pal[nw][None]) ** 2).sum(2).argmin(1)])
    old = old.copy(); old[ch] = idx[inv.reshape(-1)]
    o = Image.fromarray(old.astype(np.uint8), 'P'); o.putpalette(pimg.getpalette()); return o

def save(n, im, pimg):
    f = OUT + EXT[n]; src = open(SRC + EXT[n], 'rb').read()
    if f.endswith('.jpg'): im.save(f, quality=95, subsampling=0)
    elif f.endswith('.tga'):
        rle = src[2] == 10; im.save(f, compression='tga_rle' if rle else None, orientation=1 if src[17] & 0x20 else -1)
        d = open(f, 'rb').read(); assert (d[2], d[16], d[17]) == (src[2], src[16], src[17]), (n, d[:18], src[:18])
    elif pimg.mode == 'P':
        out = to_pal(im, pimg); out.save(f); d = open(f, 'rb').read(); assert d[28:30] == src[28:30]
    else:
        im.convert(pimg.mode).save(f); d = open(f, 'rb').read(); assert d[28:30] == src[28:30]
    assert Image.open(f).size == pimg.size; DONE.append(n)
DONE = []

def fit(text, px, w, low=7):
    p = px
    while p > low and font(p).getlength(text) > w: p -= 1
    if font(p).getlength(text) > w: print('!! はみ出し', text, w)
    elif p < px - 2: print('縮小', text, px, '->', p)
    return p
def mask(size, x, y, w, h, text, px, align='l'):
    """one line, vertically centred on its ink in (x,y,w,h); shrinks to the width"""
    f = font(fit(text, px, w)); m = Image.new('L', size, 0); tw = f.getlength(text)
    x += {'l': 0, 'c': (w - tw) / 2, 'r': w - tw}[align]; t, b = f.getbbox('漢')[1::2]
    ImageDraw.Draw(m).text((round(x), round(y + (h - b - t) / 2)), text, font=f, fill=255); return m.point(lambda v: min(255, int(v * 1.5))) if px >= 18 else m
def grad(size, b, stops):
    g = np.zeros((size[1], size[0], 3), np.uint8); n = len(stops) - 1
    for y in range(size[1]):
        t = min(.9999, max(0, (y - b[1]) / max(1, b[3] - b[1]))) * n; i = int(t)
        g[y] = [stops[i][k] + (stops[i + 1][k] - stops[i][k]) * (t - i) for k in range(3)]
    return Image.fromarray(g)
def put(im, m, fill, edge=None, grow=3):
    """hard edge (no half-white pixels against the transparent white), smooth fill inside it"""
    if edge is not None:
        im.paste(Image.new('RGB', im.size, edge), (0, 0), m.filter(ImageFilter.MaxFilter(grow)).point(lambda v: 255 if v > 80 else 0))
    im.paste(grad(im.size, m.getbbox(), fill) if isinstance(fill, list) else Image.new('RGB', im.size, fill), (0, 0), m)
def line(im, x, y, w, h, text, px, fill=GOLD, edge=GOLDE, align='l'):
    put(im, mask(im.size, x, y, w, h, tr(text), px, align), fill, edge)
def clear(im, *boxes, c=W):
    for b in boxes: ImageDraw.Draw(im).rectangle((b[0], b[1], b[2] - 1, b[3] - 1), fill=c)
def inpaint(im, ms, r=3):
    a = cv2.cvtColor(np.array(im.convert('RGB')), cv2.COLOR_RGB2BGR)
    im.paste(Image.fromarray(cv2.cvtColor(cv2.inpaint(a, ms.astype(np.uint8) * 255, r, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB)))
def boxmask(im, box, f, grow=3):
    a = np.array(im.convert('RGB')).astype(int); ms = np.zeros(a.shape[:2], np.uint8); x0, y0, x1, y1 = box
    ms[y0:y1, x0:x1] = f(a[y0:y1, x0:x1]); g = cv2.dilate(ms, np.ones((grow, grow), np.uint8))
    k = np.zeros_like(ms); k[y0:y1, x0:x1] = 1; return g & k

HEAD = {'G150': '創造体を作る', 'G151': 'キャラクターの作成', 'G152': '能力値', 'G153': '特殊能力', 'G155': 'ゲームのセーブ',
        'G156': 'ゲームのロード', 'G159': '記録', 'G160': 'ジーンフォージ5 操作説明', 'G164': '製品登録'}
def heading(n):
    p, im = load(n); w, h = im.size; clear(im, (0, 0, w, h)); line(im, 6, 0, w - 12, h, HEAD[n], 25, BROWN, BROWNE); save(n, im, p)

def g158():
    p, im = load('G158'); X = ((1, 257), (260, 515)); Y = ((1, 46), (47, 92), (93, 140), (141, 186))
    for r, t in enumerate((('新しいゲーム', '設定'), ('ゲームのロード', '操作説明'), ('購入方法', 'クレジット'), ('製品登録', '終了'))):
        for (a, b), s in zip(X, t): clear(im, (a, Y[r][0], b, Y[r][1])); line(im, a + 4, Y[r][0], b - a - 8, Y[r][1] - Y[r][0], s, 30, GREEN, GREENE, 'c')
    save('G158', im, p)
def g203():
    p, im = load('G203')
    for r, t in ((0, 'ゲームに戻る'), (2, 'ゲームのセーブ'), (3, 'ゲームのロード'), (5, 'ゲームの設定'), (6, 'ショートカットキー'), (8, 'タイトル画面に戻る'), (9, '終了')):
        y = 28 * r + 1; clear(im, (1, y, 288, y + 27)); line(im, 6, y, 278, 27, t, 20, STONE, STONEE, 'c')
    save('G203', im, p)

def g166():
    p, im = load('G166'); bg = im.getpixel((3, 60)); c = lambda *b: clear(im, *b, c=bg)
    c((110, 3, 250, 21), (24, 22, 76, 112), (24, 112, 120, 130), (96, 22, 150, 112), (171, 22, 254, 134), (276, 22, 377, 134))
    line(im, 60, 3, 240, 19, '魔法の効果', 16, INK, None, 'c')
    for x, w, Y, L in ((25, 52, (31, 49, 66, 84, 102), ['呪い', '祝福', '減速', '加速', '毒']), (25, 100, (119,), ['{Lightning Aura}']),
        (97, 52, (31, 49, 66, 84, 102), ['気絶', '魅了', '酸', '恐怖', '守護']),
        (173, 82, (32, 50, 67, 85, 105, 123), ['{Essence Blade}', '{Essence Infusion}', '{Essence Shield}', '{Essence Armor}', '{Weakened}', '幻惑']),
        (278, 98, (30, 48, 67, 85, 104, 122), ['{Mindshield Aura}', '{Battle Aura}', '{Elemental Aura}', '{Spineshield Aura}', '{Regeneration Aura}', '{Protection Aura}'])):
        for y, t in zip(Y, L): line(im, x, y - 8, w, 16, t, 13, INK, None)
    save('G166', im, p)
def g167():
    p, im = load('G167'); clear(im, (178, 15, 337, 118))
    for i, t in enumerate(('A - 地形画面', 'B - メッセージ欄', 'C - ボタン', 'D - 隊の一覧', 'E - 自動マップ')): line(im, 185, 22 + 17 * i, 148, 17, t, 14)
    save('G167', im, p)
def g185():
    p, im = load('G185'); clear(im, (136, 22, 270, 84))
    for i, t in enumerate(('A - 地面のアイテム', 'B - 装備中のアイテム', 'C - クイック使用枠', 'D - 背負い袋')): line(im, 138, 25 + 14 * i, 130, 14, t, 12, ORNG, ORNGE)
    save('G185', im, p)
def g168():
    p, im = load('G168'); clear(im, (47, 4, 120, 48), (47, 49, 120, 94), (168, 4, 230, 48), (168, 49, 230, 94), (276, 4, 370, 48), (276, 49, 370, 94))
    for x, y, w, L in ((49, 26, 70, ['拾う']), (49, 71, 70, ['日誌', '特別品', 'クエスト']), (170, 26, 60, ['相手を', '攻撃']), (170, 71, 60, ['近接', '攻撃']),
                       (278, 26, 90, ['創造体を作る']), (278, 71, 90, ['クイック呪文', '（未設定）'])):
        for i, t in enumerate(L): line(im, x, y - 7.5 * len(L) + 15 * i, w, 15, t, 13)
    save('G168', im, p)
def g169(n):
    p, im = load(n); s = (GOLD, GOLDE) if n == 'G169' else (INK, None); clear(im, (0, 0, 157, 19), (20, 113, 125, 131))
    line(im, 3, 1, 152, 16, '既定の攻撃ボタン:', 14, *s); line(im, 30, 113, 50, 16, '武器', 14, *s, 'c'); line(im, 74, 113, 50, 16, '呪文', 14, *s, 'c'); save(n, im, p)
def g188():
    p, im = load('G188'); clear(im, (46, 8, 132, 55), (46, 60, 132, 108), (180, 8, 258, 55), (312, 8, 377, 56), (312, 58, 377, 108))
    for x, y, w, L in ((48, 32, 84, ['セーブ／', 'ロード／終了']), (48, 83, 80, ['操作説明']), (181, 32, 76, ['隊形を', '変える']), (314, 32, 62, ['戦闘開始']), (314, 83, 62, ['戦闘終了'])):
        for i, t in enumerate(L): line(im, x, y - 8 * len(L) + 16 * i, w, 16, t, 14)
    save('G188', im, p)

def yellow(a): return (a[:, :, 0] > 165) & (a[:, :, 1] > 105) & (a[:, :, 2] < 160)
def button(im, box, text, px, f=yellow, fill=((255, 206, 90), (244, 158, 36)), edge=(66, 30, 6)):
    inpaint(im, boxmask(im, box, f, 5)); x0, y0, x1, y1 = box; line(im, x0 - 4, y0, x1 - x0 + 8, y1 - y0, text, px, list(fill), edge, 'c')
def g194():
    p, im = load('G194'); clear(im, (0, 6, 157, 46), (0, 55, 157, 74), (0, 74, 155, 92), (0, 92, 124, 108), (0, 108, 80, 124), (155, 84, 157, 92), (124, 96, 126, 105))
    for y, t in ((9, '魔法の金床を'), (26, '使うには:'), (57, '1. 合成するアイテムを'), (74, '　 鍛造台に置く。'), (91, '2.「合成」を押す。'), (107, '3. うまくいくよう祈る。')): line(im, 4, y, 150 if y != 91 else 119, 16, t, 14)
    clear(im, (189, 4, 290, 25), c=(0, 0, 0)); line(im, 196, 5, 86, 18, '鍛造台:', 14, (206, 206, 232), (60, 60, 78), 'c')
    button(im, (217, 133, 264, 148), '合成', 13); save('G194', im, p)
def g132():
    p, im = load('G132'); button(im, (515, 275, 549, 289), '購入', 13); button(im, (513, 294, 559, 308), '合成', 13)
    button(im, (515, 374, 549, 388), '購入', 13, lambda a: a.sum(2) > 0, ((244, 240, 236), (232, 226, 220)), (150, 146, 142)); save('G132', im, p)
def g133():
    p, im = load('G133'); clear(im, (1, 204, 99, 230)); line(im, 3, 204, 92, 25, '移動', 24, RED, REDE); save('G133', im, p)

def bars():
    for n, box, t in (('G261', (21, 3, 97, 17), 'エリアマップ'), ('G262', (21, 3, 76, 17), '隊の一覧')):
        p, im = load(n); al = im.getchannel('A'); rgb = im.convert('RGB'); x0, y0, x1, y1 = box; a = np.array(rgb)
        if n == 'G261': a[y0:y1, x0:x1] = a[y0:y1, 112:112 + x1 - x0]
        else: a[y0:y1, x0:x1] = np.concatenate([a[y0:y1, 78:106], a[y0:y1, 78:105][:, ::-1]], 1)
        for i in range(8):                      # blend the copied wood grain into the bar
            u = (i + 1) / 9; o = np.array(im.convert('RGB')); xr = x1 - 1 + 8 - i
            a[y0:y1, xr] = (o[y0:y1, xr] * u + a[y0:y1, x1 - 1 - (8 - i)] * (1 - u)).astype(np.uint8)
        rgb = Image.fromarray(a); m = mask(rgb.size, x0 + 1, y0 - 1, x1 - x0 + 8, y1 - y0 + 1, t, 13).point(lambda v: min(255, int(v * 1.7)))
        hl = Image.new('L', m.size, 0); hl.paste(m, (1, 1)); rgb.paste((206, 160, 96), (0, 0), hl.point(lambda v: v // 2)); rgb.paste((40, 20, 4), (0, 0), m)
        rgb.putalpha(al); save(n, rgb, p)

# ---- maps: (box of the English, term, centre, px)
MAP = {'G231': [((762,86,966,168),'Northwest Terrestia',(864,126),25),((553,146,756,178),'The Whitespires',(655,161),21),((828,196,992,226),'Okavano Fen',(910,211),18),
  ((358,214,448,262),'The Foundry',(404,238),18),((340,290,410,309),'Minallah',(375,300),14),((646,283,722,301),'Haria-Kel',(684,292),13),((660,346,712,367),'Mera',(687,357),15),
  ((271,338,320,357),'Penta',(296,348),13),((10,315,162,345),'Nodye Coast',(86,329),20),((458,412,632,443),'The Mera-Tev',(545,427),22),((388,566,522,590),'The Mera Fen',(455,577),16),
  ((650,565,684,584),'Kaz',(667,575),13),((184,692,293,713),'Shaper Citadel',(238,702),13),((358,733,466,753),"Lerman's Pass",(412,742),13),((584,734,668,753),'Kratoa-Kel',(626,744),13)],
 'G232': [((186,17,295,37),'Shaper Citadel',(240,26),13),((355,58,463,78),"Lerman's Pass",(409,67),13),((587,56,671,75),'Kratoa-Kel',(629,65),13),((898,108,1006,131),'Gazaki-Uss',(952,119),15),
  ((778,138,880,174),'Border Wasteland',(829,156),16),((584,183,652,216),'Fort Defiance',(610,199),13),((606,245,688,278),'Fort Vengeance',(640,261),13),((658,305,722,338),'Fort Rockfall',(685,321),13),
  ((696,196,752,274),'The Line',(723,235),16),((364,227,577,256),'The Storm Plains',(470,241),22),((306,297,385,318),'Perikalia',(345,307),14),((10,286,123,344),'Lethia Province',(66,314),21),
  ((461,416,560,436),'Zephyr Oasis',(510,426),13),((486,570,648,599),'Dera Reaches',(567,584),21),((695,690,797,711),"Kayar's Spire",(746,700),13),((812,610,1012,694),'Southwest Terrestia',(911,652),25)]}
LEG = {'G231': (668, 24, 1002, 62), 'G232': (682, 19, 1016, 57)}
def cream(a): return (a[:, :, :2].min(2) > 168) & (a[:, :, 0] - a[:, :, 2] > -14)
def glow(im, m):
    g = m.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.4)).point(lambda v: min(255, int(v * 1.7)))
    im.paste((8, 20, 28), (0, 0), g); im.paste((255, 255, 240), (0, 0), m)
def label(im, cx, cy, t, px):
    w = font(px).getlength(t); x = min(max(cx - w / 2, 3), im.size[0] - w - 3); glow(im, mask(im.size, x, cy - px, w + 4, 2 * px, t, px))
MAPS = {}
def mapjp(n):
    if n in MAPS: return MAPS[n]
    p, im = load(n)
    for box, k, c, px in MAP[n]: 
        big = (max(0, box[0] - 6), max(0, box[1] - 6), box[2] + 6, box[3] + 6); sea = k.endswith('Terrestia')
        inpaint(im, boxmask(im, box, lambda a: a.sum(2) > 0) if k == 'The Foundry' else boxmask(im, big, cream, (23 if n == 'G231' else 15) if sea else 11), 5)   # wide: the dark glow goes too
    inpaint(im, boxmask(im, (LEG[n][0] - 8, LEG[n][1] - 6, 1022, LEG[n][3] + 6), cream, 19), 5)
    for box, k, c, px in MAP[n]:
        if k == 'The Line':
            t = Image.new('L', (120, 40), 0); f = font(px); ImageDraw.Draw(t).text((60, 20), TERM[k], font=f, fill=255, anchor='mm')
            t = t.rotate(-55, Image.BICUBIC, True); m = Image.new('L', im.size, 0); m.paste(t, (c[0] - t.width // 2, c[1] - t.height // 2)); glow(im, m)
        else: label(im, *c, TERM[k], px)
    x0, y0, x1, y1 = LEG[n]
    for i, t in enumerate(('赤いエリア: 未制圧　　緑のエリア: 制圧済み', '行き先をクリックし、「移動」を選んでください。')):
        glow(im, mask(im.size, x0 + 4, y0 + 1 + 18 * i, x1 - x0 - 8, 18, t, 14))
    MAPS[n] = im; return im
def g_map(n): save(n, mapjp(n), load(n)[0])

def smallmap(im, n, x, y, w, h, skip, title, tc, bar, bt, tv):
    """the picture of a map inside a help picture: replace the labels with those of the redrawn map"""
    o = np.array(load(n)[1]).astype(int); j = mapjp(n); d = (abs(o - np.array(j)).sum(2) > 60).astype(np.uint8) * 255
    d = np.array(Image.fromarray(d).resize((w, h), Image.BOX)) > 20; j = np.array(j.resize((w, h), Image.LANCZOS)); a = np.array(im)
    d = cv2.dilate(d.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    for b in skip: d[max(0, b[1] - y):b[3] - y, max(0, b[0] - x):b[2] - x] = False
    a[y:y + h, x:x + w][d] = j[d]; im.paste(Image.fromarray(a))
    c = im.getpixel((bar[0] + 1, bar[1] + 1)); a = np.array(im); a[bar[1]:bar[3], bar[0]:bar[2]] = np.median(a[bar[1]:bar[3], bar[0]:bar[2]].reshape(-1, 3), axis=0); im.paste(Image.fromarray(a))
    if bt: line(im, bar[0] + 1, bar[1] - 1, 40, bar[3] - bar[1] + 2, bt, 8, (16, 30, 50), None)   # kanji are unreadable at this size: left out
    inpaint(im, boxmask(im, tv, lambda a: (a[:, :, 0] > 120) & (a[:, :, 0] > a[:, :, 2] + 30), 5)); line(im, tv[0], tv[1], tv[2] - tv[0], tv[3] - tv[1], '移動', 10, [(255, 226, 120), (244, 120, 40)], (110, 10, 0), 'c')
def g219():
    p, im = load('G219'); clear(im, (0, 0, 234, 24), (0, 24, 135, 78), (0, 78, 101, 96), (92, 137, 247, 154), (92, 154, 200, 172))
    smallmap(im, 'G231', 256, 8, 213, 160, [(312, 40, 360, 80), (290, 60, 340, 100), (256, 157, 445, 163)], '', 0, (264, 15, 338, 20), '{Minallah}', (440, 152, 464, 165))
    line(im, 4, 2, 226, 22, '新しいエリアへの移動', 21)
    for y, t in ((27, '別のエリアへ移る'), (44, 'には……'), (61, '1. 色の付いた地面'), (78, '　 に乗る。')): line(im, 4, y, 128 if y < 78 else 95, 16, t, 14)
    line(im, 97, 138, 148, 16, '2. 行き先をクリックする。', 14); line(im, 97, 154, 101, 16, '3.「移動」を押す。', 14); save('G219', im, p)
def g220():
    p, im = load('G220'); clear(im, (0, 0, 400, 33)); line(im, 8, 3, 380, 28, '冒険はまだ続く……', 25, STONE, STONEE)
    smallmap(im, 'G232', 110, 114, 180, 135, [(238, 114, 290, 169), (192, 120, 236, 150)], '', 0, (118, 238, 180, 243), '', (265, 235, 287, 247)); save('G220', im, p)

# ---- creation surveys: heading, title, then (x0, x1, y0, y1, align, px, lines); every small dark blob off the animal is wiped
SURVEY = {
'G225': ('創造体調査　4133年　型番901', '{Fyora}［第103世代・第17設計］', [
  (24,330,80,138,'l',17,'基体: 爬虫類','噴射腺を大幅に改変'), (378,792,72,154,'c',17,'用途: 戦闘、軽量級','消耗品としての適性: 非常に高い','全高: 8スパン','全重: 160ストーン'),
  (396,560,166,238,'c',14,'感覚はおおむね','爬虫類の標準','嗅覚は標準を','大きく下回る'), (586,766,198,300,'c',17,'知能は低い','安定性は高い','暴走への耐性は','すべての変種に','共通する'),
  (590,770,358,404,'c',17,'権限: 全階級'), (380,580,412,498,'c',14,'火炎腺は厚い鱗に','覆われている','最近の設計では','首の爆発は起きにくい'),
  (8,226,456,546,'c',14,'火炎腺の最初の','設計を受け継ぐ','後の世代で','大きく改良された'), (10,230,586,660,'c',17,'移動方法: 二足歩行','（四足の体を改変）'),
  (8,232,680,790,'c',17,'第6級の創造体','設計は安定','制御も安定','見習い候補の訓練に最適'), (300,466,616,674,'c',14,'尾は釣り合いに必要','短くしないこと'),
  (250,510,708,786,'c',14,'外皮: 標準的な爬虫類','ほとんどの世代では、','重要な臓器の上が','より厚く守られている'), (536,790,732,792,'c',14,'体温: おおむね変温','体内の熱源は一つだけ')]),
'G226': ('創造体調査　4133年　型番12', '{War Trall}［第5世代・第2設計］', [
  (10,196,80,158,'l',17,'素材: 人型','{Battle Alpha}','を原型とする'), (440,730,72,154,'c',17,'用途: 戦闘、重量級','全高: 22スパン','全重: 450ストーン'),
  (384,560,182,250,'c',14,'最近の世代では','性能が飛躍的に','向上している'), (566,790,188,272,'c',17,'知能は低いが','個体差がある','創造には師の','階級が必要'),
  (636,794,400,520,'c',16,'注意:','繁殖能力が残って','いる徴候あり。','警戒せよ！'), (6,192,460,568,'c',14,'投射物は脇の袋に','入れる。袋は体の','一部ではないため、','補給係が支給する','こと。'),
  (336,514,464,536,'c',14,'感覚は標準的な','人型と同じ。','視力はいくらか','強化されている。'), (6,222,586,660,'c',17,'移動方法:','標準的な二足歩行','（安定性は高い）'),
  (6,230,680,790,'c',17,'第2級の創造体','急造の設計','独立心が強い','こまめな接触が必要'), (336,512,614,688,'c',14,'手足の爪は','2か月ごとの','手入れが必要'),
  (274,496,708,788,'c',16,'外皮: きわめて厚い','筋肉と骨格は','耐久性重視で改変'), (560,794,718,790,'c',14,'体温: 恒温','服が必要なのは、よそ者','を怖がらせないためだけ')]),
'G227': ('創造体調査　4133年　型番113', '{Kyshakk}［第23世代・第5設計］', [
  (24,320,82,160,'l',17,'基体: 爬虫類','{Fyora}の影響が強い','電撃腺は基本設計'), (440,730,72,154,'c',17,'用途: 戦闘、突撃級','全高: 12スパン','全重: 350ストーン'),
  (6,150,178,218,'c',14,'感覚:','爬虫類以下'), (570,774,192,272,'c',17,'知能は低い','安定性は中程度','暖かく満腹なら','おとなしい'),
  (548,746,296,342,'c',17,'権限: 師'), (490,676,372,422,'c',14,'十分な電荷を保つには','餌を多めに与える','必要がある'),
  (6,230,512,568,'c',14,'背骨と腹に沿って','蓄電腺が並んでいる'), (4,250,586,660,'c',17,'移動方法:','標準的な四足歩行','速度は標準以下'),
  (6,230,680,786,'c',16,'第2級の創造体','繊細な設計','制御は安定','創造直後に爆発する','危険がいくらかある'), (684,776,646,670,'c',14,'繁殖不能'),
  (262,518,724,788,'c',15,'外皮: 標準的な爬虫類','非常に頑丈な装甲が','蓄電腺を守る'), (520,798,734,794,'c',14,'体温: 変温','低温では不安定になる')])}
def survey(n):
    p, im = load(n); a = np.array(im); tot = a.astype(int).sum(2); ink = (tot < 700).astype(np.uint8)
    cnt, lab, st, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)
    keep = [k for k in range(1, cnt) if st[k][4] > 6000]; a[~np.isin(lab, keep)] = 255; im = Image.fromarray(a); C = (58, 48, 34)
    head, title, B = SURVEY[n]; line(im, 10, 6, 500, 24, head, 18, C, None); line(im, 40, 34, 740, 36, title, 30, C, None)
    animal = np.isin(lab, keep)
    for x0, x1, y0, y1, al, px, *L in B:
        L = [tr(t) for t in L]; px = min(fit(t, px, x1 - x0) for t in L); s = px + 4; y = (y0 + y1 - s * len(L)) / 2; m = Image.new('L', im.size, 0)
        for i, t in enumerate(L): m.paste(255, (0, 0), mask(im.size, x0, round(y + s * i), x1 - x0, s, t, px, al))
        if (np.array(m) > 60)[animal].any(): print('!! 絵に重なる', n, L[0], int(((np.array(m) > 60) & animal).sum()))
        put(im, m, C)
    save(n, im, p)

JOB = {**{n: (lambda n=n: heading(n)) for n in HEAD}, 'G132': g132, 'G133': g133, 'G158': g158, 'G166': g166, 'G167': g167, 'G168': g168, 'G169': lambda: g169('G169'), 'G179': lambda: g169('G179'),
       'G185': g185, 'G188': g188, 'G194': g194, 'G203': g203, 'G219': g219, 'G220': g220, 'G231': lambda: g_map('G231'), 'G232': lambda: g_map('G232'), 'G261': bars, **{n: (lambda n=n: survey(n)) for n in SURVEY}}
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for n in (sys.argv[1:] or JOB): JOB[n]()
    print(len(DONE), '枚', ' '.join(DONE))
