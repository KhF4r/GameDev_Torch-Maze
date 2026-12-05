//! Penggambaran sprite: salin ubin tanah, campur (alpha blend) overlay, dan gambar sel animasi dari atlas.
//! Data atlas dibuat oleh tools/build_assets.py (lihat assets_gen.rs).

use crate::assets_gen::*;

/// Salin ubin 16x16 pada posisi (tx,ty) dari gambar latar penuh 240x160 (rumput atau dinding) ke buffer.
pub fn copy_bg_tile(buf: &mut [u8], width: usize, src: &[u8], tx: usize, ty: usize) {
    for row in 0..16 {
        let y = ty * 16 + row;
        let s = (y * 240 + tx * 16) * 4;
        let d = (y * width + tx * 16) * 4;
        buf[d..d + 64].copy_from_slice(&src[s..s + 64]);
    }
}

#[inline]
fn blend_px(dst: &mut [u8], src: &[u8]) {
    let a = src[3] as u32;
    if a == 0 {
        return;
    }
    if a == 255 {
        dst[0] = src[0];
        dst[1] = src[1];
        dst[2] = src[2];
        dst[3] = 255;
        return;
    }
    for k in 0..3 {
        dst[k] = ((src[k] as u32 * a + dst[k] as u32 * (255 - a)) / 255) as u8;
    }
    dst[3] = 255;
}

/// Overlay ubin khusus nomor `idx` (0 = es, 1 = angin, 2 = pintu keluar) di (x, y).
pub fn blend_tile(buf: &mut [u8], width: usize, idx: usize, x: usize, y: usize) {
    for sy in 0..16 {
        for sx in 0..16 {
            let s = (sy * 48 + idx * 16 + sx) * 4;
            let d = ((y + sy) * width + x + sx) * 4;
            blend_px(&mut buf[d..d + 4], &TILES[s..s + 4]);
        }
    }
}

/// Pojok kiri-atas sel di layar, bila titik kaki sel diletakkan di `foot_x`.
pub fn cell_origin_x(foot_x: i32, flip: bool) -> i32 {
    if flip {
        foot_x - (CELL_W as i32 - 1 - FOOT_X)
    } else {
        foot_x - FOOT_X
    }
}

/// Gambar sel atlas `cell` dengan titik kaki (tengah-bawah) di (foot_x, foot_y). flip = cermin horizontal.
pub fn blit_cell(buf: &mut [u8], width: usize, height: usize, cell: usize, foot_x: i32, foot_y: i32, flip: bool) {
    let gx = (cell % ATLAS_COLS) * CELL_W;
    let gy = (cell / ATLAS_COLS) * CELL_H;
    let ox = cell_origin_x(foot_x, flip);
    let oy = foot_y - FOOT_Y;
    for sy in 0..CELL_H {
        let dy = oy + sy as i32;
        if dy < 0 || dy >= height as i32 {
            continue;
        }
        for sx in 0..CELL_W {
            let src_x = if flip { CELL_W - 1 - sx } else { sx };
            let s = ((gy + sy) * (CELL_W * ATLAS_COLS) + gx + src_x) * 4;
            if ATLAS[s + 3] == 0 {
                continue;
            }
            let dx = ox + sx as i32;
            if dx < 0 || dx >= width as i32 {
                continue;
            }
            let d = (dy as usize * width + dx as usize) * 4;
            blend_px(&mut buf[d..d + 4], &ATLAS[s..s + 4]);
        }
    }
}
