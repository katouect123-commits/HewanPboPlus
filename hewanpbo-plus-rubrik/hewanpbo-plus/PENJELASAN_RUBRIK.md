# Pemetaan Rubrik UAS PBO ke Aplikasi Pet Hotel & Salon

Dokumen ini menunjukkan di file mana setiap poin rubrik dipenuhi, supaya mudah dijelaskan saat demo.

## 1. Empat standar arsitektur

| Standar rubrik | Di aplikasi ini |
|---|---|
| Pemisahan lapisan (models dan views/controllers) | `models/` hanya kelas entitas dan perhitungan OOP. `views/` antarmuka Tkinter. `services/` berperan sebagai controller yang menjalankan query SQLite. `models` dan `services` tidak mengimpor Tkinter. |
| Encapsulation | Atribut privat `self.__nama`, `self.__berat_kg`, dst. dengan `get_...()` / `set_...()` yang memvalidasi (`models/hewan.py`, `pemilik.py`, `layanan.py`, `user.py`). `Transaksi` memakai properti read-only. |
| Abstraction | `class HewanPeliharaan(ABC)` dengan `@abstractmethod hitung_biaya()` di `models/hewan.py`. Objeknya tidak bisa dibuat langsung. |
| Inheritance | `class Kucing(HewanPeliharaan)`, `class Anjing(HewanPeliharaan)`, `class Kelinci(HewanPeliharaan)`. |
| Polymorphism `hitung_biaya(harga_dasar, lama_hari)` | Setiap kelas anak menulis ulang rumusnya sendiri (lihat bagian 2). Check-in memanggil `hewan.hitung_biaya(...)` tanpa `if jenis == ...` (`services/transaksi_service.py`, fungsi `checkin`). |
| Database relasional | SQLite `pethotel.db`. Tabel `users`, `owners`, `pets` (FK `owner_id`), `services`, `cages`, `transactions` (FK `pet_id`, `cage_id`), `transaction_services` (`database.py`). |
| Satu pintu navigasi | `main.py`: setelah login tampil jendela utama dengan menu samping (Beranda, Check-in, Check-out, Pemilik & hewan, Layanan & kandang, Riwayat, Pegawai) yang menghubungkan kelima modul. |

## 2. Rumus polymorphism (persis seperti rubrik)

```python
class Kucing(HewanPeliharaan):
    def hitung_biaya(self, harga_dasar, lama_hari):
        return int(harga_dasar * lama_hari)

class Anjing(HewanPeliharaan):
    def hitung_biaya(self, harga_dasar, lama_hari):
        if self.get_berat_kg() > self.BATAS_BERAT_KG:          # 10 kg
            return int((harga_dasar + self.TAMBAHAN) * lama_hari)  # +25.000/hari
        return int(harga_dasar * lama_hari)

class Kelinci(HewanPeliharaan):
    def hitung_biaya(self, harga_dasar, lama_hari):
        return int(max(0, harga_dasar - self.POTONGAN) * lama_hari)  # -5.000/hari
```

Contoh dengan tarif dasar Rp 30.000 selama 3 hari: Kucing Rp 90.000, Anjing 18 kg Rp 165.000, Anjing 5 kg Rp 90.000, Kelinci Rp 75.000.

## 3. Modul per anggota

| Anggota | Modul | File | Fitur wajib |
|---|---|---|---|
| 1 | Autentikasi & Pegawai | `models/user.py`, `views/login_view.py`, `views/pegawai_view.py`, `AuthService` & `PegawaiRepo` di `services/repositori.py` | Login dicek ke tabel `users` (password di-hash). Nama & role petugas aktif tampil di menu samping. CRUD pegawai (Admin). |
| 2 | Pemilik & Hewan | `models/pemilik.py`, `models/hewan.py`, `views/hewan_view.py`, `PemilikRepo` & `HewanRepo` | CRUD pemilik (Nama, No. HP, Alamat). CRUD hewan (Nama, Jenis, Ras, Umur, Berat) dengan pilihan pemilik (`owner_id`). |
| 3 | Layanan & Kandang | `models/layanan.py`, `views/layanan_view.py`, `LayananRepo` & `KandangRepo` | CRUD paket layanan & harga. CRUD kandang dengan status Kosong/Terisi. Tab tarif dasar per hari. |
| 4 | Check-in | `models/transaksi.py`, `views/checkin_view.py`, `TransaksiService.checkin` | Pilih hewan, layanan, kandang kosong, lama hari. Biaya dari `hewan.hitung_biaya()`. Kandang otomatis `Terisi`. |
| 5 | Check-out & Kasir | `models/transaksi.py`, `views/checkout_view.py`, `TransaksiService.checkout_gabungan`, `ubah_status_layanan`, `rekap_pendapatan` | Status layanan Menunggu → Dikerjakan → Selesai (tidak bisa mundur). Hitung kembalian (`Transaksi.hitung_kembalian`). Kandang kembali `Kosong`. Rekap pendapatan (hari ini dan total) di pojok kanan atas halaman Check-out, rincian di halaman Riwayat. |

## 4. Validasi input

Input kosong atau salah tipe ditolak oleh setter di `models` (misalnya berat "abc", umur negatif, telepon bukan angka) dan muncul sebagai pesan peringatan, bukan crash. Pembayaran kurang dari tagihan juga ditolak.

## 5. Latihan "Tantangan Edit Kode"

Dosen biasanya meminta mengubah satu aturan kecil saat demo. Tempat yang paling mungkin:

| Permintaan | Ubah di |
|---|---|
| Tambahan anjing jadi Rp 30.000 / batas berat 15 kg | `Anjing.TAMBAHAN` / `Anjing.BATAS_BERAT_KG` di `models/hewan.py` |
| Potongan kelinci jadi Rp 7.000 | `Kelinci.POTONGAN` |
| Kucing diskon 10% bila menginap lebih dari 7 hari | `Kucing.hitung_biaya`: `if lama_hari > 7: return int(harga_dasar * lama_hari * 0.9)` |
| Tarif dasar | Menu Layanan & kandang, tab Tarif penginapan (Admin), atau `HARGA_DASAR_AWAL` di `database.py` untuk database baru |
| Tambah status layanan baru | `Transaksi.STATUS_LAYANAN` di `models/transaksi.py` |
| Lama inap maksimal | `LAMA_MAKS` di `services/transaksi_service.py` |

Setelah mengubah, jalankan `python -m unittest discover -s tests` untuk memastikan tidak ada yang rusak (uji yang sengaja dicek rumusnya akan gagal, dan itu tanda perubahan bekerja).
