mod assets_gen;
mod gfx;
mod linalg;

use assets_gen::*;
use linalg::{trainer_can_see, Vec2};
use serde::{Deserialize, Serialize};
use wasm_bindgen::prelude::*;

const WIDTH: usize = 240;
const HEIGHT: usize = 160;
const BTN_UP: u8 = 1 << 0;
const BTN_DOWN: u8 = 1 << 1;
const BTN_LEFT: u8 = 1 << 2;
const BTN_RIGHT: u8 = 1 << 3;
const WIND_X: f32 = -0.5;
const WIND_Y: f32 = 0.0;
const TORCH_RADIUS: f32 = 35.0;

// [Rasyad] Titik awal Kroyte, fase permainan, dan parameter penjaga
const START_X: f32 = 32.0;
const START_Y: f32 = 112.0;
const PHASE_INTERMISSION: u8 = 0;
const PHASE_PLAYING: u8 = 1;
const PHASE_WON: u8 = 2;
const PHASE_LOST: u8 = 3;
const GUARD_SPEED: f32 = 0.4; // nilai awal, boleh disetel
// Titik patroli penjaga (piksel = kolom*16, baris*16). Ubah dua baris ini untuk memindahkan penjaga.
const GUARD_A: (f32, f32) = (176.0, 80.0); // tile (11,5)
const GUARD_B: (f32, f32) = (208.0, 80.0); // tile (13,5)

// 0 = Rumput, 1 = Dinding, 2 = Lantai Es, 3 = Angin, 4 = Pintu keluar
const MAP: [[u8; 15]; 10] = [
    [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
    [1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 4, 1],
    [1, 0, 1, 0, 1, 0, 1, 1, 1, 0, 1, 0, 1, 0, 1],
    [1, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1],
    [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 1, 1, 0, 1],
    [1, 0, 0, 0, 1, 0, 3, 3, 1, 0, 0, 0, 0, 0, 1],
    [1, 0, 1, 1, 1, 0, 1, 0, 1, 0, 1, 1, 1, 0, 1],
    [1, 0, 0, 2, 2, 0, 1, 0, 3, 3, 0, 0, 0, 0, 1],
    [1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1],
    [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
];

#[allow(dead_code)]
#[derive(Serialize, Deserialize)]
pub struct SaveState {
    pub pos_x: f32,
    pub pos_y: f32,
    pub map_id: String,
}

#[wasm_bindgen]
pub struct GameEngine {
    buffer: Vec<u8>,
    player_pos: Vec2,
    player_vel: Vec2,
    trainer_pos: Vec2,
    trainer_dir: Vec2,
    spotted: bool,
    input_mask: u8,
    // [Rasyad] patroli penjaga, fase, dan hitungan tertangkap
    guard_a: Vec2,
    guard_b: Vec2,
    guard_to_b: bool,
    phase: u8,
    spotted_count: u32,
    darkness: f32,
    debug_light: bool,
    // [Rasyad] animasi sprite
    tick: u32,          // penghitung frame, naik tiap update()
    face_left: bool,    // terakhir bergerak ke kiri (untuk cermin sprite idle)
    hurt_timer: u32,    // >0: sedang animasi hurt setelah tertangkap
    lost_tick0: u32,    // tick saat fase LOST dimulai (animasi die)
}

#[wasm_bindgen]
impl GameEngine {
    #[wasm_bindgen(constructor)]
    pub fn new(pos_x: f32, pos_y: f32) -> Self {
        let mut engine = Self {
            buffer: vec![0; WIDTH * HEIGHT * 4],
            player_pos: Vec2::new(pos_x, pos_y),
            player_vel: Vec2::new(0.0, 0.0),
            trainer_pos: Vec2::new(GUARD_A.0, GUARD_A.1),
            trainer_dir: Vec2::new(GUARD_B.0 - GUARD_A.0, GUARD_B.1 - GUARD_A.1).normalize(),
            spotted: false,
            input_mask: 0,
            guard_a: Vec2::new(GUARD_A.0, GUARD_A.1),
            guard_b: Vec2::new(GUARD_B.0, GUARD_B.1),
            guard_to_b: true,
            phase: PHASE_PLAYING, // P0: langsung main. P1: JS memanggil reset_round() -> intermission
            spotted_count: 0,            
            darkness: 0.0,
            debug_light: false,
            tick: 0,
            face_left: false,
            hurt_timer: 0,
            lost_tick0: 0,
        };
        engine.render();
        engine
    }

    pub fn set_input(&mut self, mask: u8) {
        self.input_mask = mask;
    }

    pub fn get_buffer_ptr(&self) -> *const u8 {
        self.buffer.as_ptr()
    }

    pub fn is_spotted(&self) -> bool {
        self.spotted
    }

    pub fn get_pos_x(&self) -> f32 {
        self.player_pos.x
    }

    pub fn get_pos_y(&self) -> f32 {
        self.player_pos.y
    }

    pub fn update(&mut self) {
        self.tick = self.tick.wrapping_add(1);
        if self.hurt_timer > 0 {
            self.hurt_timer -= 1;
        }
        // [Rasyad] Fase Won/Lost: semua berhenti
        if self.phase == PHASE_WON || self.phase == PHASE_LOST {
            self.spotted = false;
            self.render();
            return;
        }
        // [Rasyad] Penjaga berpatroli di intermission maupun saat bermain
        self.update_guard();
        // [Rasyad] Intermission: Kroyte diam, belum ada deteksi
        if self.phase == PHASE_INTERMISSION {
            self.player_vel = Vec2::new(0.0, 0.0);
            self.spotted = false;
            self.render();
            return;
        }

        let mut input = Vec2::new(0.0, 0.0);
        if self.input_mask & BTN_UP != 0 {
            input.y -= 1.0;
        }
        if self.input_mask & BTN_DOWN != 0 {
            input.y += 1.0;
        }
        if self.input_mask & BTN_LEFT != 0 {
            input.x -= 1.0;
        }
        if self.input_mask & BTN_RIGHT != 0 {
            input.x += 1.0;
        }

        let tile = self.tile_at(self.player_pos.x + 8.0, self.player_pos.y + 8.0);
        if tile == 2 {
            if input.norm() > 0.0 {
                let target = input.normalize().scale(1.6);
                self.player_vel = self.player_vel.add(target.sub(self.player_vel).scale(0.1));
            }
        } else {
            self.player_vel = input.normalize().scale(1.5);
        }
        
        if tile == 3 {
            self.player_vel = self.player_vel.add(Vec2::new(WIND_X, WIND_Y));
        }
    
        let mut next = self.player_pos.add(self.player_vel);
        if self.hits_wall(next.x, self.player_pos.y) {
            self.player_vel = self.player_vel.slide_along_wall(Vec2::new(1.0, 0.0));
            next.x = self.player_pos.x;
        }
        if self.hits_wall(next.x, next.y) {
            self.player_vel = self.player_vel.slide_along_wall(Vec2::new(0.0, 1.0));
            next.y = self.player_pos.y;
        }
        self.player_pos = next;

        if self.player_vel.x < -0.1 {
            self.face_left = true;
        } else if self.player_vel.x > 0.1 {
            self.face_left = false;
        }

        // [Rasyad] Menyentuh pintu keluar (tile 4, helper milik Farras) -> menang
        if self.on_exit_tile() {
            self.phase = PHASE_WON;
            self.spotted = false;
            self.render();
            return;
        }

        // [Rasyad] Terlihat = di jangkauan + di kerucut pandang + tidak terhalang dinding
        self.spotted = trainer_can_see(
            self.trainer_pos,
            self.trainer_dir,
            self.player_pos,
            72.0,
            60.0,
        ) && self.line_clear(self.trainer_pos, self.player_pos);
        if self.spotted {
            self.on_caught();
        }
        self.render();
    }

    fn tile_at(&self, px: f32, py: f32) -> u8 {
        let tx = (px.floor() as i32).div_euclid(16).clamp(0, 14) as usize;
        let ty = (py.floor() as i32).div_euclid(16).clamp(0, 9) as usize;
        MAP[ty][tx]
    }

    fn is_solid(&self, px: f32, py: f32) -> bool {
        self.tile_at(px, py) == 1
    }

    fn hits_wall(&self, x: f32, y: f32) -> bool {
        let min_x = x + 2.0;
        let max_x = x + 13.9;
        let min_y = y + 2.0;
        let max_y = y + 13.9;
        self.is_solid(min_x, min_y)
            || self.is_solid(max_x, min_y)
            || self.is_solid(min_x, max_y)
            || self.is_solid(max_x, max_y)
    }

    fn draw_rect(&mut self, x: i32, y: i32, w: i32, h: i32, rgba: [u8; 4]) {
        for dy in 0..h {
            for dx in 0..w {
                let (px, py) = (x + dx, y + dy);
                if px >= 0 && px < WIDTH as i32 && py >= 0 && py < HEIGHT as i32 {
                    let idx = ((py as usize) * WIDTH + (px as usize)) * 4;
                    self.buffer[idx..idx + 4].copy_from_slice(&rgba);
                }
            }
        }
    }

    fn render(&mut self) {
        // Tanah: rumput / dinding batu dari tekstur; es, angin, pintu keluar sebagai overlay
        for ty in 0..10 {
            for tx in 0..15 {
                let t = MAP[ty][tx];
                let src = if t == 1 { WALL_BG } else { GRASS_BG };
                gfx::copy_bg_tile(&mut self.buffer, WIDTH, src, tx, ty);
                match t {
                    2 => gfx::blend_tile(&mut self.buffer, WIDTH, 0, tx * 16, ty * 16), // es
                    3 => gfx::blend_tile(&mut self.buffer, WIDTH, 1, tx * 16, ty * 16), // angin
                    4 => gfx::blend_tile(&mut self.buffer, WIDTH, 2, tx * 16, ty * 16), // pintu keluar
                    _ => {}
                }
            }
        }
        // Penjaga (badut): animasi jalan mengikuti arah hadap trainer_dir
        let (gx, gy) = (self.trainer_pos.x as i32 + 8, self.trainer_pos.y as i32 + 14);
        let d = self.trainer_dir;
        let ga = if d.x.abs() >= d.y.abs() {
            if d.x >= 0.0 { G_WALK_RIGHT } else { G_WALK_LEFT }
        } else if d.y >= 0.0 {
            G_WALK_DOWN
        } else {
            G_WALK_UP
        };
        let gcell = ga.first + (self.tick / 10) as usize % ga.count;
        gfx::blit_cell(&mut self.buffer, WIDTH, HEIGHT, gcell, gx, gy, false);

        self.apply_darkness();

        if self.spotted {
            self.draw_rect(gx - 2, gy - CLOWN_H - 11, 4, 8, [255, 50, 50, 255]);
            self.draw_rect(gx - 2, gy - CLOWN_H - 1, 4, 2, [255, 50, 50, 255]);
        }
        self.draw_player();
    }

    /// Kroyte: idle / run / hurt / die + efek gerak (debu) + api obor beranimasi.
    fn draw_player(&mut self) {
        let fx = self.player_pos.x as i32 + 8;
        let fy = self.player_pos.y as i32 + 14;
        let v = self.player_vel;
        let moving = v.norm() > 0.2 && self.phase == PHASE_PLAYING;
        let (cell, flip) = if self.phase == PHASE_LOST {
            let i = (self.tick.wrapping_sub(self.lost_tick0) / 12) as usize;
            (K_DIE.first + i.min(K_DIE.count - 1), false) // tahan di frame terakhir
        } else if self.hurt_timer > 0 {
            (K_HURT.first + (self.hurt_timer / 8) as usize % K_HURT.count, false)
        } else if moving {
            let a = if v.x.abs() >= v.y.abs() {
                if v.x >= 0.0 { K_RUN_RIGHT } else { K_RUN_LEFT }
            } else if v.y >= 0.0 {
                K_RUN_DOWN
            } else {
                K_RUN_UP
            };
            (a.first + (self.tick / 5) as usize % a.count, false)
        } else {
            (K_IDLE.first + (self.tick / 12) as usize % K_IDLE.count, self.face_left)
        };

        // Efek gerak: debu di kaki, di belakang arah lari (hanya saat run)
        if moving && self.hurt_timer == 0 {
            let horizontal = v.x.abs() >= v.y.abs();
            let n = if horizontal { FX_MOVE.count } else { 3 };
            let fcell = FX_MOVE.first + (self.tick / 4) as usize % n;
            let (ex, ey) = if horizontal {
                (fx - (v.x.signum() * 7.0) as i32, fy)
            } else {
                (fx, fy - (v.y.signum() * 3.0) as i32)
            };
            gfx::blit_cell(&mut self.buffer, WIDTH, HEIGHT, fcell, ex, ey, v.x < 0.0 && horizontal);
        }

        gfx::blit_cell(&mut self.buffer, WIDTH, HEIGHT, cell, fx, fy, flip);

        // Api obor: efek beranimasi di setiap frame (api statis pada gambar sudah dihapus)
        if cell < KROYTE_FRAMES {
            let ox = gfx::cell_origin_x(fx, flip);
            let oy = fy - FOOT_Y;
            for (j, &(ax, ay)) in KROYTE_ANCHORS[cell].iter().enumerate() {
                if ax < -100 {
                    continue;
                }
                let sx = if flip { ox + (CELL_W as i32 - 1 - ax as i32) } else { ox + ax as i32 };
                let fcell = FX_FLAME.first + (self.tick / 3) as usize % FX_FLAME.count + j * 5;
                let fcell = FX_FLAME.first + (fcell - FX_FLAME.first) % FX_FLAME.count;
                gfx::blit_cell(&mut self.buffer, WIDTH, HEIGHT, fcell, sx, oy + ay as i32, false);
            }
        }
    }
}

#[allow(dead_code)]
impl GameEngine {
    /// true kalau pusat Kroyte berada di tile pintu keluar (4).
    fn on_exit_tile(&self) -> bool {
        self.tile_at(self.player_pos.x + 8.0, self.player_pos.y + 8.0) == 4
    }
}

// ===================== [Rasyad] Ekspor ke JavaScript =====================
#[wasm_bindgen]
impl GameEngine {
    pub fn get_spotted_count(&self) -> u32 {
        self.spotted_count
    }

    pub fn set_spotted_count(&mut self, n: u32) {
        self.spotted_count = n;
    }

    /// 0 = Intermission, 1 = Playing, 2 = Won, 3 = Lost
    pub fn get_phase(&self) -> u8 {
        self.phase
    }

    pub fn set_phase(&mut self, p: u8) {
        if p == PHASE_LOST && self.phase != PHASE_LOST {
            self.lost_tick0 = self.tick; // mulai animasi die
        }
        self.phase = p.min(PHASE_LOST);
    }

    /// Ronde baru: Kroyte ke start, penjaga ke p1, fase kembali ke intermission.
    /// spotted_count TIDAK direset (total kumulatif).
    pub fn reset_round(&mut self) {
        self.player_pos = Vec2::new(START_X, START_Y);
        self.player_vel = Vec2::new(0.0, 0.0);
        self.trainer_pos = self.guard_a;
        self.trainer_dir = self.guard_b.sub(self.guard_a).normalize();
        self.guard_to_b = true;
        self.spotted = false;
        self.hurt_timer = 0;
        self.face_left = false;
        self.phase = PHASE_INTERMISSION;
        self.render();
    }
}

// ===================== [Rasyad] Fungsi pembantu (tidak diekspor) =====================
impl GameEngine {
    /// Opsi 2: patroli lurus p1 <-> p2. Arah hadap = vektor satuan arah gerak.
    fn update_guard(&mut self) {
        let target = if self.guard_to_b { self.guard_b } else { self.guard_a };
        let d = target.sub(self.trainer_pos); // vektor selisih
        if d.norm() < GUARD_SPEED {
            self.trainer_pos = target;
            self.guard_to_b = !self.guard_to_b; // sampai -> balik arah
        } else {
            let dir = d.normalize(); // vektor satuan arah gerak
            self.trainer_dir = dir;
            self.trainer_pos = self.trainer_pos.add(dir.scale(GUARD_SPEED));
        }
    }

    /// true jika garis pandang a -> b tidak melewati tile dinding.
    fn line_clear(&self, a: Vec2, b: Vec2) -> bool {
        let d = b.sub(a);
        let steps = (d.norm() / 4.0).ceil().max(1.0) as i32;
        for i in 1..steps {
            let t = i as f32 / steps as f32;
            let p = a.add(d.scale(t));
            if self.tile_at(p.x + 8.0, p.y + 8.0) == 1 {
                return false;
            }
        }
        true
    }

    /// Tertangkap: kembali ke start, hitung +1. Timer (di JS) tidak disentuh.
    fn on_caught(&mut self) {
        self.player_pos = Vec2::new(START_X, START_Y);
        self.player_vel = Vec2::new(0.0, 0.0);
        self.spotted_count += 1;
        self.hurt_timer = 40; // animasi hurt ~0,7 dtk
    }
}


// ===================== [Farras] Efek obor (P2) =====================
#[wasm_bindgen]
impl GameEngine {
    /// 0.0 = terang penuh ... 1.0 = gelap penuh (hanya radius obor yang terang).
    pub fn set_darkness(&mut self, d: f32) {
        self.darkness = d.clamp(0.0, 1.0);
    }

    /// Tombol debug (L): matikan/nyalakan gelap. Mengembalikan true jika gelap sedang dimatikan.
    pub fn toggle_debug_light(&mut self) -> bool {
        self.debug_light = !self.debug_light;
        self.debug_light
    }
}

impl GameEngine {
    /// p = vektor dari pusat obor ke piksel; lit = 1 - |p| / R (dijepit 0..1);
    /// faktor f = 1 - darkness * (1 - lit).
    fn apply_darkness(&mut self) {
        if self.debug_light || self.darkness <= 0.0 {
            return;
        }
        let cx = self.player_pos.x + 8.0;
        let cy = self.player_pos.y + 8.0;
        for y in 0..HEIGHT {
            for x in 0..WIDTH {
                let p = Vec2::new(x as f32 - cx, y as f32 - cy);
                let lit = (1.0 - p.norm() / TORCH_RADIUS).clamp(0.0, 1.0);
                let f = 1.0 - self.darkness * (1.0 - lit);
                let i = (y * WIDTH + x) * 4;
                for k in 0..3 {
                    self.buffer[i + k] = (self.buffer[i + k] as f32 * f) as u8;
                }
            }
        }
    }
}