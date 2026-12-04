# **Rencana Pengerjaan: Torch Maze (Vector Valley, Aljabar Linear Bab 3\)**

Dokumen kerja untuk **Rasyad** dan **Farras**. Sumber: `JOBSHEET_BAB3_VECTOR_VALLEY.docx` dan repo starter `kyeiki/25ti2103-alin`.

> Semua angka gameplay (kecepatan, radius obor, batas waktu) berlabel **nilai awal**. Itu titik mulai untuk diuji, belum hasil uji. Potongan kode berlabel **kerangka**: sudah dicek logikanya, tapi **belum dikompilasi dan dijalankan**.

---

## **0\. Ringkasan Proyek**

| Item | Isi |
| ----- | ----- |
| Mata kuliah | 25TI2103 Aljabar Linear (Praktikum), Bab 3 |
| Proyek | Vector Valley (Rust \+ WebAssembly \+ Axum \+ SQLite) |
| Game kita | **Torch Maze**: labirin gelap, pemain membawa obor |
| Pemain | **Kroyte** (karakter yang dikendalikan, pembawa obor) |
| Lawan | **Penjaga** (1 NPC patroli lurus; di kode bernama `trainer`) |
| Opsi tantangan | **Opsi 1 (Wind Zone)** dan **Opsi 2 (NPC Patroli)** |
| Pengumpulan | Microsoft Teams (Assignments): `.zip` proyek tanpa `target/` \+ jobsheet `.docx` |
| Deadline | `[isi tanggal]` |

### **Bobot penilaian (dari jobsheet)**

| Bagian | Isi | Bobot |
| ----- | ----- | ----- |
| 2 (Tugas Wajib A) | 6 fungsi di `game_wasm/src/linalg.rs`, `cargo test` lulus | **40%** |
| 3 (Build & WASM) | `wasm-pack` ke `public/pkg/`, uji gerak, lantai es, Line-of-Sight | **20%** |
| 4 (Tugas Wajib B) | Migrasi `02_add_stats.sql`, ubah `main.rs` dan `index.html` | **20%** |
| 5 (Modifikasi Vektor) | Minimal 1 fitur vektor di `lib.rs` \+ penjelasan 3–5 kalimat | **20%** |

Jobsheet hanya mewajibkan **minimal 1** opsi di Bagian 5\. Kita mengambil 2 (Opsi 1 \+ Opsi 2). Kalau dosen atau asisten menyebut syarat lain secara lisan, itu yang berlaku.

---

## **1\. Keputusan Desain yang Sudah Final**

1. Tema: labirin gelap, Kroyte membawa obor.  
2. Alur: Start → **intermission 30 detik** (peta terlihat penuh, penjaga bergerak, belum ada deteksi) → layar **meredup perlahan** sampai hanya radius obor yang terang → Kroyte harus keluar sebelum waktu habis.  
3. **Kroyte tertangkap penjaga → kembali ke titik awal, timer tetap berjalan.**  
4. **Penjaga hanya satu**, mondar-mandir **lurus** (atas-bawah atau kiri-kanan) di antara dua titik yang ditentukan.  
5. **Penjaga tidak bisa melihat menembus dinding.**  
6. Kalah otomatis kalau waktu habis. Menang kalau menyentuh pintu keluar.  
7. Peta Level 1: lihat bagian 4.1. Peta referensi 17×17 (gambar labirin) dijadikan **Level 2 / pengembangan**.

---

## **2\. Tupoksi (Pembagian Kerja)**

> Ini **usulan**. Tukar kalau ada yang kurang cocok. Prinsipnya: Rasyad memegang inti game (`lib.rs`, terbesar), Farras memegang matematika dasar, database, dan dokumentasi, lalu saling review.

### **Rasyad: Engine & Gameplay Lead**

| \# | Tugas | File | Bagian jobsheet |
| ----- | ----- | ----- | ----- |
| R1 | Ganti `MAP` ke peta Level 1, tambah warna tile 3 (angin) dan 4 (keluar) di `render()` | `game_wasm/src/lib.rs` | 5 |
| R2 | **Opsi 1**: zona angin, tambah vektor dorong w ke `player_vel` | `lib.rs` | 5 |
| R3 | **Opsi 2**: patroli penjaga p1 ↔ p2, perbarui `trainer_dir` | `lib.rs` | 5 |
| R4 | Cek dinding untuk penglihatan penjaga (`line_clear`) | `lib.rs` | 3, 5 |
| R5 | Kroyte tertangkap → reset ke start, `spotted_count` \+1 | `lib.rs` | 5 |
| R6 | Fase (`Intermission/Playing/Won/Lost`), kondisi menang (tile 4\) | `lib.rs` | 5 |
| R7 | Efek obor (gelap dengan radius) \+ `set_darkness` | `lib.rs` | 5 |
| R8 | Game loop, layar fase, timer sungguhan, tombol "Mulai sekarang", layar menang/kalah | `public/index.html` (blok game loop/UI) | 3, 5 |
| R9 | `wasm-pack build` dan uji gameplay di browser | `public/pkg/` | 3 |

### **Farras: Math, Data & Dokumentasi Lead**

| \# | Tugas | File | Bagian jobsheet |
| ----- | ----- | ----- | ----- |
| F1 | **Implementasi 6 fungsi vektor** (`dot`, `norm`, `normalize`, `project_onto`, `slide_along_wall`, `trainer_can_see`), `cargo test` lulus. **Kerjakan duluan**, karena R3 dan R4 bergantung padanya | `game_wasm/src/linalg.rs` | 2 (40%) |
| F2 | Migrasi `02_add_stats.sql` (kolom `spotted_count`) | `migrations/02_add_stats.sql` | 4 |
| F3 | Jalankan migrasi **idempoten** (cek kolom dulu), ubah `AuthRes`, `SaveReq`, query SELECT dan UPDATE | `server/src/main.rs` | 4 |
| F4 | Kirim dan tampilkan `spotted_count` di HUD, tombol Save/Load (blok save/HUD) | `public/index.html` (blok save/HUD) | 4 |
| F5 | Bukti database (screenshot `users` dan `player_saves`) | `server/game.db` | 4 |
| F6 | Susun jobsheet `.docx`, README (3–5 kalimat modifikasi), draft analisis | `.docx`, `README.md` | 1–6 |

### **Dikerjakan bersama**

* **Pair F1**: tiga unit test dijalankan bersama di awal (bukan "tinggal tunggu"), karena nilai 40% bergantung di sini.  
* **Review silang**: Rasyad review F1–F3, Farras review R2–R6 sebelum merge.  
* **Uji akhir** dan screenshot: dilakukan berdua di satu komputer, bergantian.  
* **Isian analisis jobsheet** (2.1, 2.2, 4.1, tabel 3.1, Isian 5.1): **ditulis masing-masing dengan kata sendiri** supaya tidak identik, walau kode proyeknya satu.

### **Aturan kerja bersama**

* Buat **repo bersama sendiri** dari starter (jangan push ke repo `kyeiki`).  
* Branch: `feat/engine` (Rasyad), `feat/backend` (Farras). Merge ke `main` setelah review.  
* **Hindari konflik di `index.html`**: Rasyad hanya mengubah blok game loop/UI fase, Farras hanya blok save/HUD. Kabari di chat sebelum menyentuh blok milik yang lain.  
* **Jangan ubah blok `#[cfg(test)]`** di `linalg.rs` (aturan jobsheet).

---

## **3\. Urutan Pengerjaan (Tahap)**

### **Tahap 0: Setup (berdua, pertama)**

* \[ \] Clone repo, buat repo bersama, tambahkan satu sama lain.  
* \[ \] Pasang toolchain: Rust, target `wasm32-unknown-unknown`, `wasm-pack`, Git, build tools C/C++.  
* \[ \] Jalankan starter apa adanya: `wasm-pack build` lalu `cargo run`, buka `http://localhost:3000`.  
* \[ \] **Screenshot 1.1** (versi `rustc`, `cargo`, `rustup target list`, `wasm-pack`).

### **Tahap 1: Matematika dasar (Farras, Rasyad review)**

* \[ \] F1: isi 6 fungsi, `cd game_wasm && cargo test` → `3 passed; 0 failed`.  
* \[ \] **Screenshot 2.1** (hasil `cargo test`) dan **2.2** (`linalg.rs` tanpa `todo!()`).

### **Tahap 2: Game inti tanpa gelap (Rasyad) dan database (Farras), paralel**

* \[ \] R1: peta Level 1, warna tile 3 dan 4\.  
* \[ \] R2: angin. R3: patroli. R4: cek dinding. R5: tertangkap → reset. R6: fase dan menang.  
* \[ \] F2–F4: migrasi, server, HUD `spotted_count`.  
* \[ \] Uji skenario 3.1 (lihat bagian 5). **Screenshot 3.1 dan 3.2.**  
* \[ \] **Titik aman:** setelah tahap ini, proyek sudah memenuhi semua syarat jobsheet dan layak dikumpulkan.

### **Tahap 3: Efek gelap dan alur lengkap (Rasyad)**

* \[ \] R7: obor (`apply_darkness`) dan `set_darkness`.  
* \[ \] R8: intermission 30 detik, fade, timer main, layar menang/kalah, tombol skip.  
* \[ \] Tombol debug (mis. `L`) untuk mematikan gelap saat screenshot.  
* \[ \] Kalibrasi batas waktu main (uji beberapa kali).

### **Tahap 4: Bukti dan laporan (Farras memimpin, berdua mengisi)**

* \[ \] Screenshot **4.1** (database) dan **5.1** (fitur modifikasi aktif).  
* \[ \] README: 3–5 kalimat modifikasi vektor.  
* \[ \] Isi jobsheet `.docx`, zip proyek, unggah ke Teams.

---

## **4\. Spesifikasi Teknis**

### **4.1 Peta Level 1 (15×10, tile 16 px)**

Sudah diuji lewat BFS: **63/63 petak lantai terjangkau**, jalur start → keluar **21 langkah tile**.

```
###############     # = dinding (1)     I = lantai es (2)
#...#.....#..E#     W = angin (3)       E = pintu keluar (4)
#.#.#.###.#.#.#     S = start Kroyte = tile (2,7) = posisi default (32,112)
#.#...#...#...#
#.#.#.#.#.###.#
#...#.WW#.....#
#.###.#.#.###.#
#.SII.#.WW#...#
#.#####.#####.#
###############
```

```rust
// 0 = Rumput, 1 = Dinding, 2 = Lantai Es, 3 = Angin, 4 = Pintu keluar
const MAP: [[u8; 15]; 10] = [
    [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
    [1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 4, 1],
    [1, 0, 1, 0, 1, 0, 1, 1, 1, 0, 1, 0, 1, 0, 1],
    [1, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1],
    [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 1, 1, 0, 1],
    [1, 0, 0, 0, 1, 0, 3, 3, 1, 0, 0, 0, 0, 0, 1],
    [1, 0, 1, 1, 1, 0, 1, 0, 1, 0, 1, 1, 1, 0, 1],
    [1, 0, 0, 2, 2, 0, 1, 0, 3, 3, 1, 0, 0, 0, 1],
    [1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1],
    [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
];
```

| Elemen | Lokasi (kolom, baris) | Fungsi |
| ----- | ----- | ----- |
| Start Kroyte | (2,7) | Sama dengan posisi default starter (32,112) |
| Lantai es | (3,7), (4,7) | Memenuhi uji momentum di tabel 3.1 |
| Angin (Opsi 1\) | (6,5), (7,5) dan (8,7), (9,7) | Dorong ke kiri, melawan arah jalan |
| Pintu keluar | (13,1) | Pixel (208, 16\) |
| Penjaga (Opsi 2\) | patroli di baris 5, **p1 \= (160, 80\)**, **p2 \= (192, 80\)** | Kolom 10 sampai 12, arah awal (1, 0\) |

Kolom 9 dan 13 di lorong baris 5 sengaja dibiarkan di luar patroli sebagai petak aman di ujung.

### **4.2 Konstanta awal (semua untuk diuji dan disetel)**

| Konstanta | Nilai awal | Catatan |
| ----- | ----- | ----- |
| Kecepatan Kroyte | 1,5 px/frame | Bawaan starter |
| Vektor angin **w** | (−0,5, 0\) | Harus \< 1,5 agar masih bisa dilawan |
| Kecepatan penjaga | 0,8 px/frame | Tebakan awal |
| Jarak pandang / FOV penjaga | 72 px / 60° | Bawaan starter |
| Radius obor | 56 px | Sekitar 3,5 tile |
| Intermission | 30 detik | Ada tombol "Mulai sekarang" |
| Durasi fade | 4 detik |  |
| Batas waktu main | 25 detik | Jalur lurus ±4 detik, kalibrasi dengan uji nyata |

### **4.3 Kerangka kode `lib.rs` (belum dikompilasi)**

**Warna tile baru di `render()`**

```rust
let c = match MAP[ty][tx] {
    1 => [45, 90, 55, 255],
    2 => [165, 225, 250, 255],
    3 => [190, 210, 120, 255],   // angin
    4 => [250, 200, 60, 255],    // pintu keluar
    _ => [130, 200, 100, 255],
};
```

**Opsi 1: angin.** Letakkan **setelah** blok `if tile == 2 {...} else {...}` yang mengatur `player_vel`, dan **sebelum** `let mut next = ...`. Kalau diletakkan sebelum, dorongan terhapus karena di lantai biasa `player_vel` di-reset tiap frame.

```rust
if tile == 3 {
    self.player_vel = self.player_vel.add(Vec2::new(-0.5, 0.0));
}
```

**Opsi 2: patroli penjaga** (field baru: `guard_a`, `guard_b`: `Vec2`, `guard_to_b`: `bool`)

```rust
fn update_guard(&mut self) {
    let target = if self.guard_to_b { self.guard_b } else { self.guard_a };
    let d = target.sub(self.trainer_pos);
    if d.norm() < 1.0 {
        self.trainer_pos = target;
        self.guard_to_b = !self.guard_to_b;
    } else {
        let dir = d.normalize();            // vektor satuan arah gerak
        self.trainer_dir = dir;
        self.trainer_pos = self.trainer_pos.add(dir.scale(0.8));
    }
}
```

**Penglihatan tidak tembus dinding**

```rust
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
// di update(), hanya saat fase Playing:
// self.spotted = trainer_can_see(self.trainer_pos, self.trainer_dir, self.player_pos, 72.0, 60.0)
//              && self.line_clear(self.trainer_pos, self.player_pos);
```

**Tertangkap** (saat `spotted` bernilai true di fase Playing)

```rust
// player_pos = START (32.0, 112.0); player_vel = Vec2::new(0.0, 0.0);
// self.spotted_count += 1;   // timer TIDAK disentuh
```

**Efek obor** (panggil di akhir `render()`)

```rust
fn apply_darkness(&mut self) {
    if self.darkness <= 0.0 { return; }
    let cx = self.player_pos.x + 8.0;
    let cy = self.player_pos.y + 8.0;
    for y in 0..HEIGHT {
        for x in 0..WIDTH {
            let dx = x as f32 - cx;
            let dy = y as f32 - cy;
            let dist = (dx * dx + dy * dy).sqrt();           // norma vektor (p - pusat obor)
            let lit = (1.0 - dist / 56.0).clamp(0.0, 1.0);
            let f = 1.0 - self.darkness * (1.0 - lit);
            let i = (y * WIDTH + x) * 4;
            for k in 0..3 {
                self.buffer[i + k] = (self.buffer[i + k] as f32 * f) as u8;
            }
        }
    }
}
```

### **4.4 Kontrak WASM ↔ JS (supaya Rasyad dan Farras tidak saling menunggu)**

| Fungsi Rust (diekspor) | Dipakai oleh | Arti |
| ----- | ----- | ----- |
| `set_phase(u8)` / `get_phase() -> u8` | JS (Rasyad) | 0 \= Intermission, 1 \= Playing, 2 \= Won, 3 \= Lost. Engine mengubah ke Won sendiri saat menyentuh tile 4 |
| `set_darkness(f32)` | JS (Rasyad) | 0.0 terang … 1.0 gelap penuh |
| `get_spotted_count() -> u32` | JS HUD dan Save (Farras) | Jumlah tertangkap |
| `set_spotted_count(u32)` | JS saat Load (Farras) | Pulihkan total dari database |
| `reset_round()` | JS saat main lagi | Posisi ke start, penjaga ke p1, fase 0 |

Aturan fase di `update()`:

* **Intermission**: penjaga berpatroli, Kroyte diam, **tidak ada deteksi**.  
* **Playing**: semua aktif.  
* **Won/Lost**: semua berhenti.

Timer **dipegang JS** memakai `performance.now()`, bukan hitungan frame (lihat bagian 7).

### **4.5 Database (Bagian B)**

```sql
-- migrations/02_add_stats.sql
ALTER TABLE player_saves ADD COLUMN spotted_count INTEGER NOT NULL DEFAULT 0;
```

* Di `main.rs`, **jangan** menjalankan `ALTER TABLE` buta setiap start: cek dulu apakah kolom sudah ada (mis. lewat `pragma_table_info('player_saves')`), pola yang sama dengan `migrate_passwords` yang sudah ada di starter.  
* Tambahkan `spotted_count` di `SaveReq`, `AuthRes`, query SELECT dan UPDATE.  
* Nilai disimpan **apa adanya dari engine** (total kumulatif, dipulihkan lewat `set_spotted_count`).  
* Opsional: kolom kedua `best_time_ms` (waktu tercepat menang).

---

## **5\. Pengujian dan Bukti (Screenshot)**

### **Skenario uji di browser (tabel 3.1)**

| Skenario | Cara uji | Hal yang dicatat |
| ----- | ----- | ----- |
| 1\. Gerak & sliding dinding | Tekan dua arah (mis. W+D) menabrak dinding | Arah luncur mengikuti proyeksi pada normal dinding |
| 2\. Lantai es | Di (3,7)/(4,7), lepas tombol lalu ubah arah | Momentum tanpa input, interpolasi kecepatan |
| 3\. Line-of-Sight penjaga | Masuk kerucut pandang penjaga ≤ 72 px | Tanda `!` merah dan perubahan teks HUD |
| 4\. Save & Load | Save, restart server, muat ulang, login ulang | Koordinat tersimpan vs setelah login ulang |

> Skenario 4: posisi **tetap dipulihkan** seperti perilaku starter (agar uji ini punya hasil yang bisa dibandingkan). Hanya saat Kroyte **tertangkap**, ia kembali ke titik start tetap (2,7).

### **Daftar screenshot**

| Kode | Isi | Siapa | Catatan |
| ----- | ----- | ----- | ----- |
| 1.1 | Versi `rustc`, `cargo`, `rustup target list`, `wasm-pack` | Berdua | Tahap 0 |
| 2.1 | `cargo test`: `3 passed; 0 failed` | Farras |  |
| 2.2 | `linalg.rs` lengkap tanpa `todo!()` | Farras |  |
| 3.1 | Terminal `wasm-pack build` sukses dan `cargo run` aktif | Rasyad |  |
| 3.2 | Browser: lantai es / tanda `!` / HUD | Rasyad | Ambil **tanpa gelap** (tombol debug `L`) |
| 4.1 | `users` dan `player_saves` di `game.db` | Farras | Perlihatkan kolom `spotted_count` |
| 5.1 | Fitur modifikasi aktif (angin dan patroli) | Berdua | Bisa saat fase intermission supaya jelas |

---

## **6\. Bahan Isian Jobsheet**

Ini **bahan pikir**, bukan teks jadi. Tulis jawaban dengan kata sendiri.

**Analisis 2.1: guard vektor nol.** Titik bahasan: tanpa guard, `normalize()` pada (0,0) membagi dengan 0, hasilnya NaN. Kaitkan dengan `input.normalize().scale(1.5)` saat tidak ada tombol ditekan: posisi pemain bisa menjadi NaN dan karakter hilang. Dengan guard, hasilnya (0,0), karakter diam.

**Analisis 2.2: sliding.** Hitung manual dengan v \= (1,5; −1,5) dan n \= (1, 0). Hasil yang seharusnya didapat: proj\_n(v) \= (1,5; 0\) dan v\_slide \= (0; −1,5). Bahas: komponen yang menembus dinding dihapus, komponen sejajar dinding dipertahankan, jadi karakter meluncur menyusuri dinding.

**Analisis 4.1: idempotensi.** Titik bahasan: cek keberadaan kolom sebelum `ALTER TABLE` (mis. via `pragma_table_info`), sehingga restart server berulang tidak error `duplicate column name`.

**Kerangka Isian 5.1 / README (3–5 kalimat).** Susun dengan urutan ini:

1. Fitur apa yang dibangun (zona angin tile 3 dan satu penjaga patroli lurus).  
2. Konsep vektor di baliknya: angin \= penjumlahan vektor (u \+ w); patroli \= vektor selisih d \= target − pos yang dinormalisasi untuk arah hadap.  
3. Cara kerja singkat di kode (di mana ditambahkan, urutannya di `update()`).  
4. Hasil uji di game (mis. berjalan melawan angin lebih lambat, penjaga berbalik di p1 dan p2, `trainer_can_see` ikut arah baru).

**Tabel 5.1 (sel "Opsi yang Dipilih").** Tulis kedua opsi: "Opsi 1 \- Wind Zone dan Opsi 2 \- NPC Patroli".

---

## **7\. Risiko dan Mitigasi**

| Risiko | Dampak | Mitigasi |
| ----- | ----- | ----- |
| Game loop memakai `requestAnimationFrame` | Di layar 120 Hz semuanya berjalan 2× lebih cepat | Timer pakai `performance.now()`. Kecepatan tetap ikut frame, catat sebagai batasan, uji di layar 60 Hz |
| Gelap menyulitkan screenshot dan pengamatan | Bukti tidak terbaca | Tombol debug `L` mematikan gelap, ambil screenshot saat intermission |
| Lorong 1 tile (16 px) dengan hitbox 12 px | Gerakan seret di tikungan | Uji peta, lebarkan satu-dua lorong bila perlu |
| `trainer_can_see` tidak mengecek dinding | Tertangkap dari balik tembok | `line_clear` (R4), jangan lupa uji kasus ini |
| `ALTER TABLE` dijalankan dua kali | Server crash saat restart | Cek kolom dulu di `main.rs` |
| Mengubah blok `#[cfg(test)]` | Nilai Bagian A hilang | Jangan sentuh, jalankan `cargo test` berkala |
| Konflik merge di `index.html` | Kerja hilang | Pembagian blok (bagian 2), commit kecil dan sering |
| Lupa `wasm-pack build` setelah ubah Rust | Perubahan tidak muncul di browser | Jadikan kebiasaan setiap selesai ubah `lib.rs` |
| Perilaku game belum pernah dijalankan | Angka awal bisa terasa salah | Sisakan waktu kalibrasi di Tahap 3 |

---

## **8\. Checklist Pengumpulan (Teams)**

Dari jobsheet 6.1, ditambah catatan kita:

* \[ \] 6 fungsi `linalg.rs` terisi, `cd game_wasm && cargo test` lulus, test tidak diubah.  
* \[ \] `wasm-pack build --target web --out-dir ../public/pkg` sukses, gameplay jalan di browser.  
* \[ \] Migrasi `02_add_stats.sql`, `server/src/main.rs`, `index.html` berfungsi (`cd server && cargo run`).  
* \[ \] `server/game.db` memuat minimal 1 akun uji dan **ikut dikumpulkan**.  
* \[ \] Penjelasan modifikasi vektor (3–5 kalimat) di bagian bawah `README.md` **dan** Isian 5.1.  
* \[ \] Zip proyek **tanpa `target/`** dan jobsheet `.docx` diunggah ke Teams.  
* \[ \] Nama file mengikuti contoh jobsheet, mis. `251524078_Rasyad_VectorValley.zip` (milik Farras: `[NIM]_Farras_VectorValley.zip`).  
* \[ \] Akun uji, mis. `uji-vector` / `Vector-Uji-2026!` (kedua kolom wajib diisi).

---

## **9\. Hal lainnya**

* \[ \] **Deadline** pengumpulan: `5 Desember 2026 jam 23:59`  
* \[ \] Kelompok  
* \[ \] Batas waktu tergantung kesulitan labirin  
* \[ \] Nama penjaga : Prawowo

---

