# Pet Hotel & Salon (fork hewanpbo)

Aplikasi desktop untuk mencatat penitipan dan grooming hewan. Dibuat dengan Python, Tkinter, dan SQLite.
Proyek ini adalah fork dari `hewanpbo-main`: struktur model dan konsep OOP tetap ada, sistem dan tampilannya
diubah, dan beberapa fitur baru ditambahkan.

## Menjalankan

Kebutuhan: Python 3.8 atau lebih baru. Tidak ada paket tambahan.

```
python main.py
```

Linux: bila muncul `No module named tkinter`, pasang dengan `sudo apt install python3-tk`.

Akun contoh (dibuat otomatis pada database baru):

| Username | Password | Role |
|---|---|---|
| admin | admin123 | Admin |
| pegawai | pegawai123 | Pegawai |

Database `pethotel.db` dibuat di folder proyek. Database dari versi awal akan dimigrasi otomatis
saat aplikasi dibuka, tanpa kehilangan data.

## Perubahan dari proyek awal

| Area | Versi awal | Fork ini |
|---|---|---|
| Jendela | Lima jendela terpisah | Satu jendela dengan sidebar, data dimuat ulang setiap halaman dibuka |
| Login | Hanya untuk modul Pegawai | Layar login di awal, hak akses per role |
| Password | Teks biasa di database | Hash PBKDF2-SHA256 dengan garam per akun |
| Beranda | Tombol menu | Papan kandang berwarna, klik kandang untuk check-in atau check-out |
| Check-in | Satu layanan, tanggal diketik | Banyak layanan, lama menginap, estimasi biaya langsung, catatan |
| Check-out | Total tetap | Biaya hari terlambat otomatis, perpanjangan, status layanan, struk |
| Banyak hewan satu pemilik | Tidak ada | Klik satu hewan di Check-out: hewan lain milik pemilik yang sama ikut terpilih. Kotak centang di samping nama hewan menambah hewan pemilik lain. Semua yang terpilih dibayar dalam satu struk |
| Riwayat | Tidak ada | Filter, total pendapatan, ekspor CSV, struk ulang |
| Tarif | Konstanta di kode | Tarif dasar disimpan di database dan bisa diubah Admin |
| Kode CRUD | Form yang sama ditulis ulang di tiap modul | Satu `PanelCrud` dan satu `RepositoriDasar` |
| Pencarian | Tidak ada | Kolom cari di semua tabel master |
| Cadangan | Tidak ada | Tombol cadangkan database (Admin) |

Perbaikan yang tidak terlihat dari luar:

- Data dibaca dari `iid` baris tabel, bukan dari teks yang diformat ulang (kode lama membuang "Rp" dan titik dari teks harga).
- Hewan yang masih menginap tidak muncul di pilihan check-in, dan kandang yang tampil sudah sesuai jenis hewan.
- Mengubah pegawai tidak lagi memaksa mengetik ulang password.
- Akun Admin terakhir tidak bisa dihapus atau diturunkan rolenya.
- Hapus paket layanan tidak menghilangkan rincian transaksi lama, karena nama dan harga disalin ke transaksi.
- Kesalahan database dan validasi muncul sebagai pesan singkat dari satu tempat (`aman()`), bukan blok `try/except` per tombol.

## Hak akses

| Fitur | Pegawai | Admin |
|---|---|---|
| Check-in, check-out, riwayat | ya | ya |
| Tambah dan ubah pemilik, hewan | ya | ya |
| Hapus pemilik, hewan | tidak | ya |
| Ubah layanan, kandang, tarif | tidak | ya |
| Kelola pegawai, cadangan database | tidak | ya |

## Struktur

```
main.py                  jendela utama, sidebar, navigasi
database.py              koneksi, skema, migrasi, data contoh, cadangan
models/                  Hewan (abstrak + Kucing/Anjing/Kelinci), Pemilik, Layanan, User, Transaksi
services/
  repositori.py          RepositoriDasar + turunan, AuthService, PengaturanService
  transaksi_service.py   check-in, tagihan, perpanjangan, check-out, papan kandang, riwayat
  struk.py, format.py, keamanan.py, sesi.py, errors.py
ui/tema.py               palet, huruf, gaya ttk
ui/komponen.py           PanelCrud, RincianBiaya, FrameGulir, tabel
views/                   satu file per halaman
tests/test_logika.py     39 uji logika dengan SQLite sungguhan
PENJELASAN_RUBRIK.md     pemetaan rubrik UAS ke file dan kode
```

Lapisan `services` dan `models` tidak mengimpor Tkinter, jadi bisa diuji tanpa layar:

```
python -m unittest discover -s tests -v
```

## Konsep OOP yang dipakai

- **Abstraksi:** `HewanPeliharaan` dan `RepositoriDasar` adalah kelas abstrak (`ABC`).
- **Inheritance:** `Kucing`, `Anjing`, `Kelinci` turun dari `HewanPeliharaan`. `PemilikRepo`, `HewanRepo`, `LayananRepo`, `KandangRepo`, `PegawaiRepo` turun dari `RepositoriDasar`.
- **Polymorphism:** `hitung_biaya(harga_dasar, lama_hari)` adalah method abstrak di `HewanPeliharaan` dan ditulis ulang (override) oleh `Kucing`, `Anjing`, `Kelinci` dengan rumus masing-masing. Check-in cukup memanggil `hewan.hitung_biaya(...)` tanpa `if jenis == ...`. `aturan_tarif()` juga polimorfik.
- **Encapsulation:** atribut privat dengan getter dan setter yang memvalidasi (`Layanan`, `Pemilik`, `User`, hewan). `Transaksi` memakai properti read-only.
- **Template method:** `RepositoriDasar.tambah/ubah/hapus` memegang alur, turunan mengisi `bersihkan()` dan pemeriksaan khusus.

## Aturan tarif

Tarif dasar bawaan Rp 30.000 per hari, bisa diubah Admin.

- Kucing: `harga_dasar * lama_hari`.
- Anjing: bila berat di atas 10 kg `(harga_dasar + 25000) * lama_hari`, selain itu `harga_dasar * lama_hari`.
- Kelinci: `(harga_dasar - 5000) * lama_hari`.
- Status layanan: Menunggu → Dikerjakan → Selesai (hanya boleh maju, diatur di `models/transaksi.py`).
- Check-out lewat tanggal keluar: setiap hari tambahan ditagih dengan tarif harian yang sama.
- Check-out lebih awal tidak mengurangi tagihan.
