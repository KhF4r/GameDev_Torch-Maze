#!/usr/bin/env python3
"""
build_assets.py  -  mengubah 4 gambar aset (assets_src/) menjadi data yang dipakai game Rust/WASM.

Jalankan dari ROOT repo:   python tools/build_assets.py

Masukan  (assets_src/):
  Torchbearer_Character_Sprite_Atlas.png   -> Kroyte (idle/run/hurt/die + efek gerak + efek api obor)
  Sinister_Clown_Animation_Sprite_Sheet.png-> Penjaga (walk 4 arah)
  Seamless_Pixel_Grass_Field.png           -> tanah rumput
  Moss-Covered_Stone_Wall_with_Roots.png   -> dinding batu
Keluaran:
  game_wasm/assets/atlas.rgba, grass_bg.rgba, wall_bg.rgba, tiles.rgba   (byte mentah RGBA)
  game_wasm/src/assets_gen.rs                                             (tabel animasi + jangkar api, OTOMATIS)
  assets_extracted/                                                       (semua frame ukuran asli + contact sheet)
"""
import os, sys, json
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
from frames import load_rgb, fg_mask, split_by_gaps, split_by_valleys, cut_frame
from montage import montage

SRC = os.path.join(ROOT, 'assets_src')
OUT_ASSETS = os.path.join(ROOT, 'game_wasm', 'assets')
OUT_RS = os.path.join(ROOT, 'game_wasm', 'src', 'assets_gen.rs')
OUT_EXTRACT = os.path.join(ROOT, 'assets_extracted')

# ------------------------- PARAMETER YANG BOLEH DISETEL -------------------------
KROYTE_H = 26        # tinggi tubuh Kroyte di layar (px game, 1 tile = 16 px)
CLOWN_H = 28         # tinggi tubuh penjaga
ATLAS_COLS = 16
ALPHA_CUT = 110      # ambang alpha karakter (tepi dibuat tegas ala pixel art)
BG_CROP_SCALE = 4.0  # 1 px game = 4 px gambar asli untuk rumput/dinding
GRASS_OFFSET = (0, 0)
WALL_OFFSET = (0, 0)

# ------------------------- DAFTAR ANIMASI & LOKASI DI ATLAS -------------------------
# nama: (wilayah piksel x0,y0,x1,y1 di atlas, jumlah frame). Wilayah = baris frame di bawah label.
KROYTE_ROWS = {
    'run_right': ((290, 60, 930, 215), 6), 'run_left': ((940, 60, 1530, 215), 5),
    'run_down': ((290, 262, 930, 412), 5), 'run_up': ((940, 262, 1530, 412), 5),
    'turn_rl': ((130, 462, 930, 610), 7), 'turn_lr': ((930, 462, 1480, 610), 5),
    'turn_du': ((30, 655, 460, 805), 4), 'idle': ((470, 655, 910, 805), 4),
    'hurt': ((920, 670, 1210, 805), 2), 'die': ((1230, 670, 1536, 805), 3),
}
KROYTE_BG = (22, 22, 24)
CLOWN_ROWS = {  # dipotong otomatis lewat celah antar frame (jumlah hanya untuk pemeriksaan)
    'walk_right': ((370, 70, 950, 235), 6), 'walk_left': ((990, 70, 1536, 235), 5),
    'walk_down': ((370, 330, 950, 495), 5), 'walk_up': ((990, 330, 1536, 495), 5),
    'turn_rl': ((380, 580, 950, 745), 6), 'turn_lr': ((990, 580, 1536, 745), 5),
    'turn_du': ((380, 820, 1280, 990), 8),
}
CLOWN_BG = (5, 5, 5)
FLAME_REGION = (20, 855, 1140, 985)
MOVE_REGION = (1150, 880, 1536, 975)
# animasi yang dimasukkan ke game (sisanya hanya diekstrak ke assets_extracted/)
KROYTE_USED = ['idle', 'run_right', 'run_left', 'run_down', 'run_up', 'hurt', 'die']
CLOWN_USED = ['walk_right', 'walk_left', 'walk_down', 'walk_up']

# ------------------------- UTILITAS WARNA -------------------------
def hsv(rgb):
    rgb = rgb.astype(float)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx = np.maximum.reduce([r, g, b]); mn = np.minimum.reduce([r, g, b]); d = np.maximum(mx - mn, 1e-6)
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    s = (mx - mn) / np.maximum(mx, 1e-6); v = mx / 255.0
    return h, s, v

def erase_fire(img, min_blob=70):
    """Hapus api statis dari frame Kroyte. Kembalikan (gambar tanpa api, [(x,y) dasar tiap api])."""
    arr = np.array(img).astype(np.uint8)
    h, s, v = hsv(arr[..., :3]); al = arr[..., 3]
    opaque = al > 120
    core = opaque & (h < 30) & (s > 0.8) & (v > 0.85)   # oranye-merah terang: hanya api, bukan jubah kuning
    warm = opaque & (h < 62) & (s > 0.4) & (v > 0.55)
    lab, n = ndi.label(warm, structure=np.ones((3, 3)))
    ids = set(np.unique(lab[core])) - {0}
    near = ndi.binary_dilation(core, iterations=9)
    region = (np.isin(lab, list(ids)) & near) | core if ids else core
    region = ndi.binary_dilation(region, iterations=1)
    lab2, n2 = ndi.label(ndi.binary_dilation(region, iterations=3), structure=np.ones((3, 3)))
    blobs = []
    for k in range(1, n2 + 1):
        ys, xs = np.where((lab2 == k) & region)
        if len(ys) >= min_blob:
            blobs.append((len(ys), (xs.min() + xs.max()) / 2.0, float(ys.max()), ys.max() - ys.min() + 1))
    blobs.sort(reverse=True); blobs = blobs[:2]
    arr[..., 3] = np.where(region, 0, al)
    ys, xs = np.where(arr[..., 3] > 0)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    out = Image.fromarray(arr, 'RGBA').crop((x0, y0, x1, y1))
    anchors = sorted([(b[1] - x0, b[2] - y0) for b in blobs])
    return out, anchors, [b[3] for b in blobs]

def foot_x(img):
    a = np.array(img)[..., 3] > 0
    hgt = a.shape[0]; rows = max(4, int(hgt * 0.08))
    ys, xs = np.where(a[hgt - rows:])
    return float(np.median(xs))

def scale_img(img, S, soft=False):
    w, h = img.size; nw, nh = max(1, round(w * S)), max(1, round(h * S))
    im = img.resize((nw, nh), Image.LANCZOS)
    arr = np.array(im)
    if not soft:
        arr[..., 3] = np.where(arr[..., 3] >= ALPHA_CUT, 255, 0)
    arr[arr[..., 3] == 0] = 0
    return Image.fromarray(arr, 'RGBA')

# ------------------------- EKSTRAKSI -------------------------
def extract_rows(a, bg, rows, thr, mode):
    out = {}
    for name, (reg, n) in rows.items():
        x0, y0, x1, y1 = reg
        if mode == 'valley':
            m = fg_mask(a[y0:y1, x0:x1], bg, thr); cells = split_by_valleys(m, n)
        else:
            m = fg_mask(a[y0:y1, x0:x1], bg, thr); cells = split_by_gaps(m, gap=3, minw=20)
            if len(cells) != n:
                print(f'  [peringatan] {name}: terdeteksi {len(cells)} frame, diharapkan {n}')
        frs = []
        for c0, c1 in cells:
            r = cut_frame(a, bg, x0 + c0, y0, x0 + c1, y1, thr)
            frs.append(r[0])
        out[name] = frs
    return out

def main():
    for d in (OUT_ASSETS, OUT_EXTRACT): os.makedirs(d, exist_ok=True)
    print('1/6 Memotong frame Kroyte ...')
    ka = load_rgb(os.path.join(SRC, 'Torchbearer_Character_Sprite_Atlas.png'))
    kro = extract_rows(ka, KROYTE_BG, KROYTE_ROWS, 60, 'valley')
    print('2/6 Memotong frame penjaga (badut) ...')
    ca = load_rgb(os.path.join(SRC, 'Sinister_Clown_Animation_Sprite_Sheet.png'))
    clo = extract_rows(ca, CLOWN_BG, CLOWN_ROWS, 60, 'gaps')
    # efek api obor (17 frame) & efek gerak (5 frame)
    x0, y0, x1, y1 = FLAME_REGION
    runs = split_by_gaps(fg_mask(ka[y0:y1, x0:x1], KROYTE_BG, 220), gap=3, minw=10)
    flame_raw = [cut_frame(ka, KROYTE_BG, x0 + s, y0, x0 + e, y1, 90)[0] for s, e in runs]
    x0, y0, x1, y1 = MOVE_REGION
    runs = [r for r in split_by_gaps(fg_mask(ka[y0:y1, x0:x1], KROYTE_BG, 220), gap=3, minw=12)]
    move_raw = [cut_frame(ka, KROYTE_BG, x0 + s, y0, x0 + e, y1, 60, keep_all=True)[0] for s, e in runs][:5]
    print(f'    api: {len(flame_raw)} frame, efek gerak: {len(move_raw)} frame')

    # simpan SEMUA frame ukuran asli
    for who, dd in (('kroyte', kro), ('penjaga', clo)):
        for name, frs in dd.items():
            os.makedirs(os.path.join(OUT_EXTRACT, who, name), exist_ok=True)
            for i, f in enumerate(frs): f.save(os.path.join(OUT_EXTRACT, who, name, f'{i:02d}.png'))
    for who, frs in (('efek_api_obor', flame_raw), ('efek_gerak', move_raw)):
        os.makedirs(os.path.join(OUT_EXTRACT, who), exist_ok=True)
        for i, f in enumerate(frs): f.save(os.path.join(OUT_EXTRACT, who, f'{i:02d}.png'))
    montage([(k, v) for k, v in kro.items()][:5], os.path.join(OUT_EXTRACT, 'contact_kroyte_1.png'))
    montage([(k, v) for k, v in kro.items()][5:] + [('efek_api', flame_raw), ('efek_gerak', move_raw)], os.path.join(OUT_EXTRACT, 'contact_kroyte_2.png'))
    montage([(k, v) for k, v in clo.items()], os.path.join(OUT_EXTRACT, 'contact_penjaga.png'))

    print('3/6 Menghapus api statis & mencari jangkar api ...')
    kr = {}  # name -> list of dict(img, anchors, foot_x)
    emb_heights = []
    for name in KROYTE_USED:
        lst = []
        for f in kro[name]:
            img, anc, hh = erase_fire(f)
            emb_heights += hh
            lst.append(dict(img=img, anc=anc, fx=foot_x(img), fy=img.size[1]))
        kr[name] = lst
    # isi jangkar yang hilang (api terpotong ke frame tetangga) dengan median dari frame lain di animasi yang sama
    for name, lst in kr.items():
        cnt = [len(f['anc']) for f in lst]
        k = max(1, max(set(cnt), key=cnt.count))
        ref = [f for f in lst if len(f['anc']) == k]
        if ref:
            med = [(float(np.median([f['anc'][j][0] - f['fx'] for f in ref])), float(np.median([f['anc'][j][1] - f['fy'] for f in ref]))) for j in range(k)]
        for f in lst:
            if len(f['anc']) < k and ref:
                f['anc'] = [(f['fx'] + mx, f['fy'] + my) for mx, my in med]
                f['filled'] = True
    # skala karakter
    ref_h = float(np.median([f['img'].size[1] for f in kr['idle']]))
    S_k = KROYTE_H / ref_h
    cl = {n: [dict(img=f, fx=foot_x(f), fy=f.size[1]) for f in clo[n]] for n in CLOWN_USED}
    ref_hc = float(np.median([f['img'].size[1] for n in CLOWN_USED for f in cl[n]]))
    S_c = CLOWN_H / ref_hc
    print(f'    skala Kroyte {S_k:.3f} (tinggi acuan {ref_h:.0f}px), penjaga {S_c:.3f} (acuan {ref_hc:.0f}px)')

    # api efek: crop ke bagian api (buang gagang obor), skala relatif terhadap api statis
    def fire_crop(img):
        arr = np.array(img); h, s, v = hsv(arr[..., :3])
        m = (arr[..., 3] > 120) & (v > 0.6)
        lab, n = ndi.label(ndi.binary_dilation(m, iterations=2), structure=np.ones((3, 3)))
        sizes = ndi.sum(m, lab, range(1, n + 1)); k = 1 + int(np.argmax(sizes))
        ys, xs = np.where((lab == k) & m)
        return img.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    flame = [fire_crop(f) for f in flame_raw]
    h_fx = float(np.median([f.size[1] for f in flame]))
    h_emb = float(np.median(emb_heights)) if emb_heights else h_fx * 0.6
    S_fx = S_k * min(1.0, max(0.5, h_emb / h_fx))
    print(f'    api statis ~{h_emb:.0f}px, api efek ~{h_fx:.0f}px -> skala api {S_fx:.3f}')

    print('4/6 Menyusun atlas ...')
    cells = []       # (nama, PIL image sudah diskalakan, foot_x_scaled, foot_y_scaled)
    def add(name, img, fx, fy, S, soft=False):
        sc = scale_img(img, S, soft)
        cells.append(dict(name=name, img=sc, fx=fx * S, fy=fy * S))
    kidx = {}
    for name in KROYTE_USED:
        kidx[name] = len(cells)
        for i, f in enumerate(kr[name]): add(f'kroyte_{name}_{i}', f['img'], f['fx'], f['fy'], S_k)
    cidx = {}
    for name in CLOWN_USED:
        cidx[name] = len(cells)
        for i, f in enumerate(cl[name]): add(f'penjaga_{name}_{i}', f['img'], f['fx'], f['fy'], S_c)
    flame_first = len(cells)
    for i, f in enumerate(flame): add(f'api_{i}', f, f.size[0] / 2, f.size[1], S_fx, soft=True)
    move_first = len(cells)
    for i, f in enumerate(move_raw): add(f'gerak_{i}', f, f.size[0] / 2, f.size[1], S_k * 0.9, soft=True)
    # ukuran sel: cukup untuk semua frame dengan jangkar kaki di tengah-bawah
    half = max(max(c['fx'], c['img'].size[0] - c['fx']) for c in cells)
    CW = int(np.ceil(half * 2)) + 2; CW += CW % 2
    CH = max(c['img'].size[1] for c in cells) + 2
    FOOT_X, FOOT_Y = CW // 2, CH - 2
    rows_n = (len(cells) + ATLAS_COLS - 1) // ATLAS_COLS
    atlas = Image.new('RGBA', (CW * ATLAS_COLS, CH * rows_n), (0, 0, 0, 0))
    for i, c in enumerate(cells):
        ox = FOOT_X - int(round(c['fx'])); oy = FOOT_Y + 1 - c['img'].size[1]
        gx, gy = (i % ATLAS_COLS) * CW, (i // ATLAS_COLS) * CH
        atlas.alpha_composite(c['img'], (gx + max(0, ox), gy + max(0, oy)))
        c['ox'], c['oy'] = ox, oy
    print(f'    {len(cells)} sel, ukuran sel {CW}x{CH}, atlas {atlas.size}')
    atlas.save(os.path.join(OUT_EXTRACT, 'atlas_preview.png'))
    open(os.path.join(OUT_ASSETS, 'atlas.rgba'), 'wb').write(atlas.tobytes())

    # jangkar api per frame Kroyte, dalam koordinat sel
    anchors = []
    for name in KROYTE_USED:
        for i, f in enumerate(kr[name]):
            pts = [(int(round(FOOT_X + (ax - f['fx']) * S_k)), int(round(FOOT_Y + 1 + (ay - f['fy']) * S_k))) for ax, ay in f['anc']][:2]
            anchors.append(pts)

    print('5/6 Menyiapkan tanah (rumput) dan dinding ...')
    def bg_from(path, off):
        im = Image.open(path).convert('RGBA')
        bgc = Image.new('RGBA', im.size, (0, 0, 0, 255)); bgc.alpha_composite(im); im = bgc.convert('RGB')
        cw, ch = int(240 * BG_CROP_SCALE), int(160 * BG_CROP_SCALE)
        crop = im.crop((off[0], off[1], off[0] + cw, off[1] + ch))
        return crop.resize((240, 160), Image.LANCZOS)
    grass = bg_from(os.path.join(SRC, 'Seamless_Pixel_Grass_Field.png'), GRASS_OFFSET)
    wall = bg_from(os.path.join(SRC, 'Moss-Covered_Stone_Wall_with_Roots.png'), WALL_OFFSET)
    for nm, im in (('grass_bg', grass), ('wall_bg', wall)):
        im.convert('RGBA').save(os.path.join(OUT_EXTRACT, nm + '_preview.png'))
        open(os.path.join(OUT_ASSETS, nm + '.rgba'), 'wb').write(im.convert('RGBA').tobytes())
    # ubin khusus (overlay setengah transparan di atas rumput): es, angin, pintu keluar
    tiles = Image.new('RGBA', (48, 16), (0, 0, 0, 0)); px = tiles.load()
    for y in range(16):
        for x in range(16):
            px[x, y] = (175, 225, 250, 150)                                          # es
            px[16 + x, y] = (235, 240, 170, 85)                                      # angin
            px[32 + x, y] = (255, 205, 70, 175)                                      # pintu keluar
    for (x, y) in [(3, 3), (4, 4), (5, 5), (6, 6), (10, 9), (11, 10), (12, 11), (9, 3), (10, 4)]: px[x, y] = (255, 255, 255, 235)
    for x in range(4, 13): px[16 + x, 8] = (255, 255, 225, 235)                      # panah angin menuju KIRI
    for (x, y) in [(4, 8), (5, 7), (5, 9), (6, 6), (6, 10)]: px[16 + x, y] = (255, 255, 225, 235)
    for i in range(16):
        for (x, y) in [(i, 0), (i, 15), (0, i), (15, i)]: px[32 + x, y] = (230, 160, 30, 235)
    for (x, y) in [(8, 4), (8, 5), (7, 6), (8, 6), (9, 6), (6, 7), (7, 7), (8, 7), (9, 7), (10, 7), (7, 8), (8, 8), (9, 8), (7, 9), (9, 9), (6, 10), (10, 10)]: px[32 + x, y] = (255, 255, 255, 255)
    tiles.save(os.path.join(OUT_EXTRACT, 'tiles_preview.png'))
    open(os.path.join(OUT_ASSETS, 'tiles.rgba'), 'wb').write(tiles.tobytes())

    print('6/6 Menulis assets_gen.rs ...')
    L = []
    L.append('// FILE OTOMATIS - dibuat oleh tools/build_assets.py. JANGAN diedit tangan; jalankan ulang script-nya.\n')
    L.append('#![allow(dead_code)]\n')
    L.append(f'pub const CELL_W: usize = {CW};\npub const CELL_H: usize = {CH};')
    L.append(f'pub const FOOT_X: i32 = {FOOT_X};\npub const FOOT_Y: i32 = {FOOT_Y};')
    L.append(f'pub const ATLAS_COLS: usize = {ATLAS_COLS};')
    L.append(f'pub const ATLAS_ROWS: usize = {rows_n};')
    L.append(f'pub const KROYTE_H: i32 = {KROYTE_H};\npub const CLOWN_H: i32 = {CLOWN_H};')
    L.append('pub const ATLAS: &[u8] = include_bytes!("../assets/atlas.rgba");')
    L.append('pub const GRASS_BG: &[u8] = include_bytes!("../assets/grass_bg.rgba");')
    L.append('pub const WALL_BG: &[u8] = include_bytes!("../assets/wall_bg.rgba");')
    L.append('pub const TILES: &[u8] = include_bytes!("../assets/tiles.rgba");')
    L.append('const _: () = assert!(ATLAS.len() == CELL_W * ATLAS_COLS * CELL_H * ATLAS_ROWS * 4, "atlas.rgba tidak cocok");')
    L.append('const _: () = assert!(GRASS_BG.len() == 240 * 160 * 4 && WALL_BG.len() == 240 * 160 * 4, "bg rgba tidak cocok");')
    L.append('const _: () = assert!(TILES.len() == 48 * 16 * 4, "tiles.rgba tidak cocok");\n')
    L.append('#[derive(Clone, Copy)]\npub struct Anim {\n    pub first: usize,\n    pub count: usize,\n}\n')
    for name in KROYTE_USED:
        L.append(f'pub const K_{name.upper()}: Anim = Anim {{ first: {kidx[name]}, count: {len(kr[name])} }};')
    for name in CLOWN_USED:
        L.append(f'pub const G_{name.upper()}: Anim = Anim {{ first: {cidx[name]}, count: {len(cl[name])} }};')
    L.append(f'pub const FX_FLAME: Anim = Anim {{ first: {flame_first}, count: {len(flame)} }};')
    L.append(f'pub const FX_MOVE: Anim = Anim {{ first: {move_first}, count: {len(move_raw)} }};\n')
    L.append('/// Jangkar api obor tiap frame Kroyte (indeks = nomor sel Kroyte, 0..), koordinat dalam sel. Maks 2 api per frame.')
    L.append(f'pub const KROYTE_FRAMES: usize = {len(anchors)};')
    L.append('pub const KROYTE_ANCHORS: [[(i16, i16); 2]; KROYTE_FRAMES] = [')
    for pts in anchors:
        p = list(pts) + [(-999, -999)] * (2 - len(pts))
        L.append('    [' + ', '.join(f'({x}, {y})' for x, y in p) + '],')
    L.append('];')
    open(OUT_RS, 'w', newline='\n').write('\n'.join(L) + '\n')
    json.dump(dict(CW=CW, CH=CH, S_k=S_k, S_c=S_c, S_fx=S_fx, cells=[c['name'] for c in cells]), open(os.path.join(OUT_EXTRACT, 'build_info.json'), 'w'), indent=1)
    print('SELESAI. Sel', CW, 'x', CH, '| frame:', len(cells))

if __name__ == '__main__':
    main()
