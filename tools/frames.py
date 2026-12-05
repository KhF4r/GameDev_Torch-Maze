"""Pemotongan frame dari atlas animasi + penghapusan latar. Dipakai oleh build_assets.py"""
from PIL import Image
import numpy as np
from scipy import ndimage as ndi

def load_rgb(path):
    return np.array(Image.open(path).convert('RGB')).astype(np.int32)

def fg_mask(a, bg, thr):
    m = np.abs(a - np.array(bg)).sum(axis=2) > thr
    # buang sisa kotak label biru-tua ("RUN RIGHT" dll.): karakter/efek tidak memakai warna biru
    navy = (a[..., 2] - a[..., 0] > 22) & (a[..., 2] > 55) & (a[..., 1] < 120)
    return m & ~navy

def split_by_gaps(m, gap=3, minw=4):
    cols = m.any(axis=0); runs = []; start = None; blank = 0; last = 0
    for x, c in enumerate(cols):
        if c:
            if start is None: start = x
            blank = 0; last = x
        elif start is not None:
            blank += 1
            if blank >= gap:
                runs.append((start, last + 1)); start = None
    if start is not None: runs.append((start, last + 1))
    return [(s, e) for s, e in runs if e - s >= minw]

def split_by_valleys(m, n, win=0.38):
    """Bagi n frame yang saling menempel dengan memotong di lembah kepadatan kolom terdekat."""
    dens = m.sum(axis=0).astype(float)
    k = np.ones(5) / 5; dens_s = np.convolve(dens, k, mode='same')
    xs = np.where(dens > 0)[0]; x0, x1 = xs[0], xs[-1] + 1
    cw = (x1 - x0) / n
    cuts = [x0]
    for i in range(1, n):
        e = x0 + i * cw; lo = int(max(cuts[-1] + 8, e - win * cw)); hi = int(min(x1 - 8, e + win * cw))
        seg = dens_s[lo:hi + 1]
        # lembah terendah; jika sama, pilih yang paling dekat posisi harapan
        best = min(range(len(seg)), key=lambda j: (round(seg[j], 1), abs(lo + j - e)))
        cuts.append(lo + best)
    cuts.append(x1)
    return list(zip(cuts[:-1], cuts[1:]))

def cut_frame(a, bg, x0, y0, x1, y1, thr, pad=3, keep_all=False):
    """Kembalikan gambar RGBA frame (latar dihapus) dan bbox-nya. Latar = piksel mirip bg yang terhubung ke tepi."""
    y0 = max(0, y0 - pad); x0 = max(0, x0 - pad); y1 = min(a.shape[0], y1 + pad); x1 = min(a.shape[1], x1 + pad)
    sub = a[y0:y1, x0:x1]
    fg = fg_mask(sub, bg, thr)
    # ambil komponen terbesar (setelah dilasi kecil) supaya sisa frame tetangga ikut terbuang
    if not keep_all:
        lab, nl = ndi.label(ndi.binary_dilation(fg, iterations=3), structure=np.ones((3, 3)))
        if nl > 1:
            sizes = ndi.sum(fg, lab, range(1, nl + 1))
            fg = fg & (lab == (1 + int(np.argmax(sizes))))
    # lubang di dalam tubuh (baju hitam dll.) dibuat solid
    solid = ndi.binary_fill_holes(ndi.binary_closing(fg, iterations=1))
    ys, xs = np.where(solid)
    if len(ys) == 0: return None
    by0, by1, bx0, bx1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    d = np.abs(sub - np.array(bg)).sum(axis=2)
    alpha = np.where(solid, 255, 0).astype(np.uint8)
    # tepi lembut: piksel semi-terang di sekitar solid (glow api) diberi alpha sebanding kecerahan
    halo = ndi.binary_dilation(solid, iterations=2) & ~solid
    alpha[halo] = np.clip((d[halo] - thr * 0.5) * 3, 0, 255).astype(np.uint8)
    rgba = np.dstack([sub.clip(0, 255).astype(np.uint8), alpha])
    img = Image.fromarray(rgba, 'RGBA').crop((bx0, by0, bx1, by1))
    return img, (x0 + bx0, y0 + by0, x0 + bx1, y0 + by1)
