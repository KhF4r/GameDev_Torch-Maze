# Torch Maze

Game labirin gelap berbasis **Rust + WebAssembly** (Vector Valley, Aljabar Linear Bab 3). Kroyte, si pembawa obor, harus menemukan pintu keluar sebelum waktu habis sambil menghindari penjaga yang berpatroli.

## Anggota

| Nama | NIM | Kelas |

| Muhammad Rasyad An Nazhif | 251524078 | 2C |

| Khalifah Muhammad Farras | 251524073 | 2C |

## Cara Bermain

1. Login (akun baru otomatis dibuat saat login pertama).
2. **Intermission 30 detik:** seluruh peta terlihat. Hafalkan jalur, tile angin, dan ritme patroli penjaga. Tombol **Mulai sekarang** melewati hitungan mundur.
3. Layar **meredup perlahan (±4 detik)** sampai hanya radius obor Kroyte yang terang.
4. Capai **pintu keluar** sebelum waktu main (25 detik) habis.
5. Kalau Kroyte terlihat penjaga, ia **kembali ke titik awal**, jumlah tertangkap bertambah, dan **timer tetap berjalan**.
6. Menyentuh pintu keluar menang, waktu habis kalah. Keduanya menampilkan layar hasil dengan tombol main lagi.

**Kontrol:** `W A S D` atau tombol panah untuk bergerak. `L` mematikan efek gelap (untuk keperluan debug dan screenshot).

## Elemen Game

| Tile | Nilai di `MAP` | Efek |
|---|---|---|
| Rumput | 0 | Lantai biasa |
| Dinding | 1 | Menghalangi gerak dan penglihatan penjaga |
| Lantai es | 2 | Momentum: kecepatan berubah bertahap |
| Angin (Wind Zone) | 3 | Menambah vektor dorong w = (−0,5; 0) ke kecepatan Kroyte |
| Pintu keluar | 4 | Menang |

- **Kroyte:** karakter berjubah kuning pembawa obor. Animasi: idle, run (4 arah), hurt (tertangkap), die (waktu habis), efek debu saat berlari, dan api obor yang selalu beranimasi.
- **Penjaga:** badut seram yang berjalan bolak-balik secara lurus antara dua titik patroli.

## Struktur Proyek

```
game_wasm/            Logika game (Rust -> WebAssembly)
  src/linalg.rs       Vec2 dan fungsi vektor (dot, norm, normalize, proyeksi, sliding, Line-of-Sight)
  src/lib.rs          Engine: peta, gerak, angin, patroli, deteksi, fase, efek gelap, render
  src/gfx.rs          Penggambaran sprite dan tile
  src/assets_gen.rs   Indeks atlas (dihasilkan otomatis oleh tools/build_assets.py)
  assets/             Atlas sprite dan tekstur (.rgba)
public/index.html     Tampilan (canvas), login, timer fase, layar hasil, Save/Load
server/src/main.rs    Server Axum + SQLite (login, simpan progres)
migrations/           01_init.sql, 02_add_stats.sql (kolom spotted_count)
tools/                Skrip pembuat atlas sprite dari gambar aset
docs/                 Jobsheet dan panduan instalasi
```

## Cara Menjalankan

Prasyarat: Rust (`rustup`), target `wasm32-unknown-unknown`, `wasm-pack`, dan Build Tools C/C++ (lihat `docs/PANDUAN_INSTALASI.md`).

```powershell
# 1. Uji fungsi vektor
cd game_wasm
cargo test

# 2. Bangun WebAssembly ke public/pkg/
wasm-pack build --target web --out-dir ../public/pkg

# 3. Jalankan server
cd ..\server
cargo run
```

Buka `http://localhost:3000`. Setelah mengubah kode Rust, ulangi langkah 2 lalu muat ulang halaman dengan `Ctrl+F5`.

## Database

SQLite (`server/game.db`) dibuat otomatis saat server pertama berjalan. Kata sandi disimpan sebagai hash **Argon2**. Migrasi `02_add_stats.sql` menambahkan kolom `spotted_count` (berapa kali Kroyte tertangkap) pada tabel `player_saves`; migrasi dijalankan **hanya bila kolom belum ada**, sehingga server aman di-restart berulang kali. Posisi Kroyte dan `spotted_count` disimpan lewat tombol Save dan dipulihkan saat login.

## Pembagian Tugas

- **Rasyad:** `dot`, `norm`, `normalize`, `trainer_can_see`; patroli penjaga, `line_clear`, logika tertangkap; fase, timer, dan layar hasil; penerapan sprite dan animasi.
- **Farras:** `project_onto`, `slide_along_wall`; peta, tile angin dan pintu keluar; migrasi SQLite, server, dan HUD `spotted_count`; efek obor (gelap).

## Catatan Teknis

- Timer fase memakai `performance.now()` (waktu nyata), sehingga tidak terpengaruh frekuensi layar. Kecepatan gerak tetap dihitung per frame, jadi game dirancang untuk layar 60 Hz.
- Nilai yang bisa disetel: `WIND_X`, `GUARD_SPEED`, `TORCH_RADIUS` (di `lib.rs`) dan `INTERMISSION_MS`, `FADE_MS`, `PLAY_MS` (di `index.html`).

---

## Penjelasan Modifikasi Vektor (Opsi 1, Opsi 2, dan Opsi 4)

Opsi 1 (Wind Zone) menambahkan tile bernilai 3 pada MAP yang menambah vektor dorong konstan w = (−0,5; 0) ke kecepatan Kroyte (player_vel = u + w) di update(), sehingga berjalan melawan angin melambat menjadi 1,0 px/frame dan searah angin menjadi 2,0 px/frame. Opsi 2 (NPC Patroli) menggerakkan penjaga bolak-balik antara p1 = (176, 80) dan p2 = (208, 80) dengan vektor selisih d = target − posisi yang dinormalisasi menjadi trainer_dir, sehingga kerucut pandang trainer_can_see (jarak ≤ 72 px, cos θ ≥ cos 30°) ikut berbalik dan line_clear mencegahnya menembus dinding. Opsi 4 (Visualisasi Vektor / Sprite AI) mengganti kotak warna dengan atlas sprite hasil AI (sel karakter 38×31 px, tile 16×16) yang digambar ke framebuffer oleh gfx.rs. Pilihan animasinya ditentukan vektor: vektor kecepatan v menentukan idle atau lari beserta arahnya (komponen dominan dan tandanya) dan posisi debu di belakang arah lari, sedangkan trainer_dir menentukan animasi jalan penjaga. Pada pengujian, penjaga berbalik di kedua ujung patroli, dan Kroyte yang terlihat memainkan animasi hurt lalu kembali ke titik awal dengan spotted_count bertambah satu sementara timer tetap berjalan.
