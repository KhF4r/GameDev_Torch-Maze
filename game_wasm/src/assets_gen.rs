// FILE OTOMATIS - dibuat oleh tools/build_assets.py. JANGAN diedit tangan; jalankan ulang script-nya.

#![allow(dead_code)]

pub const CELL_W: usize = 38;
pub const CELL_H: usize = 31;
pub const FOOT_X: i32 = 19;
pub const FOOT_Y: i32 = 29;
pub const ATLAS_COLS: usize = 16;
pub const ATLAS_ROWS: usize = 5;
pub const KROYTE_H: i32 = 26;
pub const CLOWN_H: i32 = 28;
pub const ATLAS: &[u8] = include_bytes!("../assets/atlas.rgba");
pub const GRASS_BG: &[u8] = include_bytes!("../assets/grass_bg.rgba");
pub const WALL_BG: &[u8] = include_bytes!("../assets/wall_bg.rgba");
pub const TILES: &[u8] = include_bytes!("../assets/tiles.rgba");
const _: () = assert!(ATLAS.len() == CELL_W * ATLAS_COLS * CELL_H * ATLAS_ROWS * 4, "atlas.rgba tidak cocok");
const _: () = assert!(GRASS_BG.len() == 240 * 160 * 4 && WALL_BG.len() == 240 * 160 * 4, "bg rgba tidak cocok");
const _: () = assert!(TILES.len() == 48 * 16 * 4, "tiles.rgba tidak cocok");

#[derive(Clone, Copy)]
pub struct Anim {
    pub first: usize,
    pub count: usize,
}

pub const K_IDLE: Anim = Anim { first: 0, count: 4 };
pub const K_RUN_RIGHT: Anim = Anim { first: 4, count: 6 };
pub const K_RUN_LEFT: Anim = Anim { first: 10, count: 5 };
pub const K_RUN_DOWN: Anim = Anim { first: 15, count: 5 };
pub const K_RUN_UP: Anim = Anim { first: 20, count: 5 };
pub const K_HURT: Anim = Anim { first: 25, count: 2 };
pub const K_DIE: Anim = Anim { first: 27, count: 3 };
pub const G_WALK_RIGHT: Anim = Anim { first: 30, count: 6 };
pub const G_WALK_LEFT: Anim = Anim { first: 36, count: 5 };
pub const G_WALK_DOWN: Anim = Anim { first: 41, count: 5 };
pub const G_WALK_UP: Anim = Anim { first: 46, count: 5 };
pub const FX_FLAME: Anim = Anim { first: 51, count: 17 };
pub const FX_MOVE: Anim = Anim { first: 68, count: 5 };

/// Jangkar api obor tiap frame Kroyte (indeks = nomor sel Kroyte, 0..), koordinat dalam sel. Maks 2 api per frame.
pub const KROYTE_FRAMES: usize = 30;
pub const KROYTE_ANCHORS: [[(i16, i16); 2]; KROYTE_FRAMES] = [
    [(28, 17), (-999, -999)],
    [(27, 17), (-999, -999)],
    [(29, 16), (-999, -999)],
    [(27, 16), (-999, -999)],
    [(28, 18), (-999, -999)],
    [(27, 19), (-999, -999)],
    [(34, 18), (-999, -999)],
    [(27, 18), (-999, -999)],
    [(28, 18), (-999, -999)],
    [(15, 18), (33, 18)],
    [(11, 18), (-999, -999)],
    [(11, 19), (-999, -999)],
    [(10, 19), (-999, -999)],
    [(11, 19), (-999, -999)],
    [(26, 19), (-999, -999)],
    [(10, 18), (24, 18)],
    [(10, 17), (23, 16)],
    [(8, 17), (23, 16)],
    [(7, 17), (26, 18)],
    [(9, 17), (24, 17)],
    [(11, 17), (-999, -999)],
    [(9, 17), (-999, -999)],
    [(8, 17), (-999, -999)],
    [(8, 16), (-999, -999)],
    [(10, 16), (26, 17)],
    [(32, 17), (-999, -999)],
    [(30, 17), (-999, -999)],
    [(28, 21), (-999, -999)],
    [(28, 27), (-999, -999)],
    [(28, 30), (-999, -999)],
];
