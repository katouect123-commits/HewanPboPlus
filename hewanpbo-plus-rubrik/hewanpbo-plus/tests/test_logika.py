"""Uji logika bisnis dengan SQLite sungguhan di file sementara.

Jalankan dari folder proyek:  python -m unittest discover -s tests -v
"""

from contextlib import closing
import sqlite3
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import database  # noqa: E402
from models.hewan import Anjing, HewanPeliharaan, Kelinci, Kucing, buat_model_hewan  # noqa: E402
from models.transaksi import Transaksi  # noqa: E402
from services.errors import (  # noqa: E402
    AutentikasiError, DataTerpakaiError, DuplikatError, ValidasiError,
)
from services.format import format_rupiah, parse_rupiah, parse_tanggal  # noqa: E402
from services.keamanan import hash_password, sudah_di_hash, verifikasi_password  # noqa: E402
from services.repositori import (  # noqa: E402
    AuthService, HewanRepo, KandangRepo, LayananRepo, PegawaiRepo, PemilikRepo,
    PengaturanService,
)
from services.struk import buat_struk  # noqa: E402
from services.transaksi_service import TransaksiService  # noqa: E402

HARI = date(2026, 11, 24)


class DasarDB(unittest.TestCase):
    def setUp(self):
        self._folder = tempfile.TemporaryDirectory()
        self._asli = database.DB_PATH
        database.DB_PATH = Path(self._folder.name) / "uji.db"
        database.init_db()
        self.servis = TransaksiService(hari_ini=lambda: self.hari)
        self.hari = HARI

    def tearDown(self):
        database.DB_PATH = self._asli
        self._folder.cleanup()

    def id_hewan(self, nama):
        return next(h["id"] for h in HewanRepo().daftar() if h["nama"] == nama)

    def id_kandang(self, nomor):
        return next(k["id"] for k in KandangRepo().daftar() if k["nomor"] == nomor)

    def id_layanan(self, nama):
        return next(l["id"] for l in LayananRepo().daftar() if l["nama"] == nama)


class TestModelDanTarif(unittest.TestCase):
    def test_tarif_polimorfik(self):
        self.assertEqual(Kucing("Milo", "Domestik", 2, 4.2).hitung_biaya(30000, 3), 90000)
        self.assertEqual(Anjing("Bruno", "Golden", 3, 18).hitung_biaya(30000, 2), 110000)
        self.assertEqual(Anjing("Kecil", "Pom", 3, 4).hitung_biaya(30000, 2), 60000)
        self.assertEqual(Kelinci("Mochi", "Rex", 1, 1.5).hitung_biaya(30000, 4), 100000)

    def test_rumus_rubrik_hitung_biaya(self):
        """Rumus persis seperti rubrik: Kucing h*d, Anjing>10kg (h+25000)*d, Kelinci (h-5000)*d."""
        h, d = 30000, 3
        self.assertEqual(Kucing("A", "x", 1, 3).hitung_biaya(h, d), h * d)
        self.assertEqual(Anjing("B", "x", 1, 10.5).hitung_biaya(h, d), (h + 25000) * d)
        self.assertEqual(Anjing("C", "x", 1, 10).hitung_biaya(h, d), h * d)  # tepat 10 kg tidak kena tambahan
        self.assertEqual(Kelinci("D", "x", 1, 1).hitung_biaya(h, d), (h - 5000) * d)

    def test_kelas_abstrak_tidak_bisa_dibuat(self):
        with self.assertRaises(TypeError):
            HewanPeliharaan("A", "Kucing", "x", 1, 1)

    def test_encapsulation_atribut_privat(self):
        kucing = Kucing("Milo", "Domestik", 2, 4.2)
        self.assertFalse(hasattr(kucing, "__nama"))
        self.assertEqual(kucing.get_nama(), "Milo")
        with self.assertRaises(ValueError):
            kucing.set_berat_kg("abc")

    def test_kembalian(self):
        self.assertEqual(Transaksi.hitung_kembalian(90000, 100000), 10000)
        with self.assertRaises(ValueError):
            Transaksi.hitung_kembalian(90000, 80000)

    def test_validasi_model(self):
        with self.assertRaises(ValueError):
            buat_model_hewan("", "Kucing", "x", 1, 1)
        with self.assertRaises(ValueError):
            buat_model_hewan("A", "Kucing", "x", -1, 1)
        with self.assertRaises(ValueError):
            buat_model_hewan("A", "Kucing", "x", 1, 0)
        with self.assertRaises(ValueError):
            buat_model_hewan("A", "Burung", "x", 1, 1)

    def test_format(self):
        self.assertEqual(format_rupiah(1250000), "Rp 1.250.000")
        self.assertEqual(parse_rupiah("Rp 85.000"), 85000)
        with self.assertRaises(ValidasiError):
            parse_rupiah("abc")
        with self.assertRaises(ValidasiError):
            parse_tanggal("24-11-2026")

    def test_hash(self):
        h = hash_password("rahasia")
        self.assertTrue(sudah_di_hash(h))
        self.assertTrue(verifikasi_password("rahasia", h))
        self.assertFalse(verifikasi_password("salah", h))
        self.assertFalse(verifikasi_password("rahasia", "rahasia"))


class TestAutentikasiDanPegawai(DasarDB):
    def test_login(self):
        self.assertEqual(AuthService.masuk("admin", "admin123").get_role(), "Admin")
        with self.assertRaises(AutentikasiError):
            AuthService.masuk("admin", "salah")
        with self.assertRaises(AutentikasiError):
            AuthService.masuk("tidakada", "admin123")
        with self.assertRaises(ValidasiError):
            AuthService.masuk("", "")

    def test_password_tersimpan_sebagai_hash(self):
        with database.get_connection() as k:
            sandi = k.execute("SELECT password FROM users WHERE username='admin'").fetchone()[0]
        self.assertTrue(sandi.startswith("pbkdf2_sha256$"))

    def test_ubah_tanpa_password_mempertahankan_login(self):
        repo = PegawaiRepo()
        uid = next(p["id"] for p in repo.daftar() if p["username"] == "pegawai")
        repo.ubah(uid, {"nama": "Nama Baru", "username": "pegawai", "password": "", "role": "Pegawai"})
        self.assertEqual(AuthService.masuk("pegawai", "pegawai123").get_nama(), "Nama Baru")

    def test_ganti_password(self):
        repo = PegawaiRepo()
        uid = next(p["id"] for p in repo.daftar() if p["username"] == "pegawai")
        repo.ubah(uid, {"nama": "P", "username": "pegawai", "password": "baru1234", "role": "Pegawai"})
        AuthService.masuk("pegawai", "baru1234")
        with self.assertRaises(AutentikasiError):
            AuthService.masuk("pegawai", "pegawai123")

    def test_tambah_duplikat_dan_password_pendek(self):
        repo = PegawaiRepo()
        with self.assertRaises(DuplikatError):
            repo.tambah({"nama": "X", "username": "admin", "password": "abcdef", "role": "Pegawai"})
        with self.assertRaises(ValidasiError):
            repo.tambah({"nama": "X", "username": "baru", "password": "123", "role": "Pegawai"})

    def test_admin_terakhir_dan_hapus_diri(self):
        repo = PegawaiRepo()
        admin = next(p["id"] for p in repo.daftar() if p["username"] == "admin")
        with self.assertRaises(ValidasiError):
            repo.hapus(admin, oleh_id=admin)
        with self.assertRaises(ValidasiError):
            repo.hapus(admin)
        with self.assertRaises(ValidasiError):
            repo.ubah(admin, {"nama": "A", "username": "admin", "password": "", "role": "Pegawai"})


class TestDataMaster(DasarDB):
    def test_pemilik_validasi_dan_hapus_terpakai(self):
        repo = PemilikRepo()
        with self.assertRaises(ValidasiError):
            repo.tambah({"nama": "A", "telepon": "123", "alamat": ""})
        pemilik = next(p["id"] for p in repo.daftar() if p["nama"] == "Ayu Lestari")
        with self.assertRaises(DataTerpakaiError):
            repo.hapus(pemilik)

    def test_hewan_status_menginap(self):
        self.servis.checkin(self.id_hewan("Milo"), self.id_kandang("K-01"), HARI, 2, [])
        status = {h["nama"]: h["status"] for h in HewanRepo().daftar()}
        self.assertEqual(status["Milo"], "Menginap")
        self.assertEqual(status["Bruno"], "")
        milo = next(h for h in HewanRepo().daftar() if h["nama"] == "Milo")
        with self.assertRaises(ValidasiError):
            HewanRepo().ubah(milo["id"], dict(milo, jenis="Anjing"))

    def test_kandang_aturan(self):
        self.servis.checkin(self.id_hewan("Milo"), self.id_kandang("K-01"), HARI, 2, [])
        repo = KandangRepo()
        kid = self.id_kandang("K-01")
        with self.assertRaises(ValidasiError):
            repo.ubah(kid, {"nomor": "K-01", "jenis_hewan": "Kucing", "status": "Kosong"})
        with self.assertRaises(ValidasiError):
            repo.hapus(kid)
        with self.assertRaises(DuplikatError):
            repo.tambah({"nomor": "k-02", "jenis_hewan": "Kucing", "status": "Kosong"})

    def test_layanan_dihapus_tidak_menghilangkan_riwayat(self):
        lid = self.id_layanan("Potong Kuku")
        tid = self.servis.checkin(self.id_hewan("Milo"), self.id_kandang("K-01"), HARI, 1, [lid])
        LayananRepo().hapus(lid)
        d = self.servis.detail(tid)
        self.assertEqual([(i["nama"], i["harga"]) for i in d["layanan_items"]], [("Potong Kuku", 20000)])

    def test_tarif_dasar_diatur_admin(self):
        pengaturan = PengaturanService()
        self.assertEqual(pengaturan.harga_dasar(), 30000)
        pengaturan.atur_harga_dasar("40.000")
        r = self.servis.estimasi(
            {"nama": "M", "jenis": "Kucing", "ras": "x", "umur": 1, "berat_kg": 3}, 2, [])
        self.assertEqual(r.biaya_menginap, 80000)
        with self.assertRaises(ValidasiError):
            pengaturan.atur_harga_dasar("10")


class TestCheckinCheckout(DasarDB):
    def test_checkin_banyak_layanan_dan_total(self):
        ids = [self.id_layanan("Mandi & Sisir"), self.id_layanan("Potong Kuku")]
        tid = self.servis.checkin(self.id_hewan("Bruno"), self.id_kandang("A-01"), HARI, 2, ids, "Alergi ayam")
        t, item = self.servis.ambil(tid)
        self.assertEqual(t.biaya_menginap, 110000)
        self.assertEqual(t.biaya_layanan, 70000)
        self.assertEqual(t.total_biaya, 180000)
        self.assertEqual(len(item), 2)
        self.assertEqual(t.tanggal_keluar, date(2026, 11, 26))
        self.assertEqual(t.catatan, "Alergi ayam")
        self.assertEqual(t.status_layanan, "Menunggu")

    def test_tanpa_layanan_status_tidak_ada(self):
        tid = self.servis.checkin(self.id_hewan("Milo"), self.id_kandang("K-01"), HARI, 1, [])
        self.assertEqual(self.servis.ambil(tid)[0].status_layanan, "Tidak Ada")

    def test_validasi_checkin(self):
        milo, k01 = self.id_hewan("Milo"), self.id_kandang("K-01")
        with self.assertRaises(ValidasiError):
            self.servis.checkin(milo, self.id_kandang("A-01"), HARI, 1, [])
        with self.assertRaises(ValidasiError):
            self.servis.checkin(milo, k01, HARI, 0, [])
        with self.assertRaises(ValidasiError):
            self.servis.checkin(milo, k01, HARI, 91, [])
        self.servis.checkin(milo, k01, HARI, 1, [])
        with self.assertRaises(ValidasiError):
            self.servis.checkin(milo, self.id_kandang("K-02"), HARI, 1, [])

    def test_kandang_terisi_tidak_bisa_dipakai_lagi(self):
        self.servis.checkin(self.id_hewan("Milo"), self.id_kandang("K-01"), HARI, 1, [])
        with database.get_connection() as k:
            k.execute("INSERT INTO pets (owner_id,nama,jenis,ras,umur,berat_kg) VALUES (1,'Luna','Kucing','x',1,3)")
        with self.assertRaises(ValidasiError):
            self.servis.checkin(self.id_hewan("Luna"), self.id_kandang("K-01"), HARI, 1, [])

    def test_pilihan_checkin_menyaring_hewan_menginap(self):
        self.servis.checkin(self.id_hewan("Milo"), self.id_kandang("K-01"), HARI, 1, [])
        hewan, kandang, _ = self.servis.pilihan_checkin()
        self.assertNotIn("Milo", [h["nama"] for h in hewan])
        self.assertNotIn("K-01", [k["nomor"] for k in kandang])

    def test_checkout_tepat_waktu(self):
        tid = self.servis.checkin(self.id_hewan("Milo"), self.id_kandang("K-01"), HARI, 3, [])
        self.hari = date(2026, 11, 27)
        t, _ = self.servis.ambil(tid)
        self.assertEqual(self.servis.hitung_tagihan(t).total, 90000)
        with self.assertRaises(ValidasiError):
            self.servis.checkout(tid, 80000, "Kasir")
        d = self.servis.checkout(tid, 100000, "Kasir")
        self.assertEqual((d["status"], d["kembalian"], d["kasir"]), ("Selesai", 10000, "Kasir"))
        self.assertEqual(KandangRepo().daftar()[0]["status"], "Kosong")
        with self.assertRaises(ValidasiError):
            self.servis.checkout(tid, 100000, "Kasir")

    def test_checkout_terlambat_menambah_biaya(self):
        tid = self.servis.checkin(self.id_hewan("Bruno"), self.id_kandang("A-01"), HARI, 2, [])
        self.hari = date(2026, 11, 28)
        t, _ = self.servis.ambil(tid)
        tagihan = self.servis.hitung_tagihan(t)
        self.assertEqual((tagihan.hari_terlambat, tagihan.biaya_telat, tagihan.total), (2, 110000, 220000))
        d = self.servis.checkout(tid, 220000, "K")
        self.assertEqual((d["lama_hari"], d["tanggal_keluar"], d["total_biaya"]), (4, "2026-11-28", 220000))
        self.assertIn("4 hari x Rp 55.000", buat_struk(d))

    def test_checkout_lebih_awal_tetap_membayar_penuh(self):
        tid = self.servis.checkin(self.id_hewan("Milo"), self.id_kandang("K-01"), HARI, 3, [])
        t, _ = self.servis.ambil(tid)
        self.assertEqual(self.servis.hitung_tagihan(t).total, 90000)

    def test_perpanjang(self):
        tid = self.servis.checkin(self.id_hewan("Mochi"), self.id_kandang("L-01"), HARI, 2, [])
        self.servis.perpanjang(tid, 3)
        t, _ = self.servis.ambil(tid)
        self.assertEqual((t.lama_hari, t.biaya_menginap, t.tanggal_keluar), (5, 125000, date(2026, 11, 29)))
        with self.assertRaises(ValidasiError):
            self.servis.perpanjang(tid, 0)

    def test_status_layanan(self):
        tid = self.servis.checkin(self.id_hewan("Milo"), self.id_kandang("K-01"), HARI, 1,
                                  [self.id_layanan("Potong Kuku")])
        self.assertEqual(self.servis.ambil(tid)[0].status_layanan, "Menunggu")
        self.servis.ubah_status_layanan(tid, "Dikerjakan")
        self.servis.ubah_status_layanan(tid, "Selesai")
        t, _ = self.servis.ambil(tid)
        self.assertFalse(t.layanan_belum_selesai())
        with self.assertRaises(ValidasiError):  # status tidak boleh mundur
            self.servis.ubah_status_layanan(tid, "Menunggu")
        tanpa = self.servis.checkin(self.id_hewan("Mochi"), self.id_kandang("L-01"), HARI, 1, [])
        with self.assertRaises(ValidasiError):
            self.servis.ubah_status_layanan(tanpa, "Selesai")
        with self.assertRaises(ValidasiError):
            self.servis.ubah_status_layanan(tid, "Ngawur")


class TestKeamananData(DasarDB):
    def test_data_contoh_tidak_muncul_lagi(self):
        for hewan in HewanRepo().daftar():
            HewanRepo().hapus(hewan["id"])
        database.init_db()  # simulasi aplikasi dibuka lagi
        self.assertEqual(HewanRepo().daftar(), [])

    def test_csv_tidak_memuat_rumus(self):
        self.servis.checkin(self.id_hewan("Milo"), self.id_kandang("K-01"), HARI, 1, [], "=1+1")
        baris, _ = self.servis.riwayat()
        berkas = Path(self._folder.name) / "r.csv"
        self.servis.ekspor_csv(baris, berkas)
        isi = berkas.read_text(encoding="utf-8-sig")
        self.assertIn("'=1+1", isi)
        self.assertNotIn(",=1+1", isi)


class TestSatuPemilikDuaHewan(DasarDB):
    def test_pemilik_menitipkan_dua_hewan_sekaligus(self):
        pemilik = {}
        for h in HewanRepo().daftar():
            pemilik.setdefault(h["owner_id"], []).append(h)
        banyak = [hs for hs in pemilik.values() if len(hs) >= 2]
        self.assertTrue(banyak, "data contoh harus punya pemilik dengan 2 hewan")
        a, b = banyak[0][:2]
        kandang = {"Kucing": "K-01", "Anjing": "A-01", "Kelinci": "L-01"}
        t1 = self.servis.checkin(a["id"], self.id_kandang(kandang[a["jenis"]]), HARI, 2, [])
        hewan, _, _ = self.servis.pilihan_checkin()
        self.assertIn(b["id"], [h["id"] for h in hewan])  # hewan kedua tetap bisa dipilih
        t2 = self.servis.checkin(b["id"], self.id_kandang(kandang[b["jenis"]]), HARI, 2, [])
        self.assertNotEqual(t1, t2)
        with self.assertRaises(ValidasiError):  # hewan yang sama tidak boleh dua kali
            self.servis.checkin(a["id"], self.id_kandang("K-02"), HARI, 1, [])


class TestStrukGabungan(DasarDB):
    def _dua_hewan(self):
        a = self.servis.checkin(self.id_hewan("Milo"), self.id_kandang("K-01"), HARI, 1, [])
        b = self.servis.checkin(self.id_hewan("Mochi"), self.id_kandang("L-01"), HARI, 2, [])
        return a, b

    def test_satu_pembayaran_untuk_dua_hewan(self):
        a, b = self._dua_hewan()  # Milo Rp 30.000 + Mochi 2 hari x Rp 25.000
        with self.assertRaises(ValidasiError):
            self.servis.checkout_gabungan([a, b], 79999, "K")
        detail = self.servis.checkout_gabungan([a, b], 100000, "K")
        self.assertEqual(sum(d["total_biaya"] for d in detail), 80000)
        self.assertEqual(sum(d["jumlah_bayar"] for d in detail), 100000)
        self.assertEqual(sum(d["kembalian"] for d in detail), 20000)
        struk = buat_struk(detail)
        self.assertIn("Milo", struk)
        self.assertIn("Mochi", struk)
        self.assertEqual(struk.count("TOTAL"), 1)
        self.assertIn("Rp 80.000", struk)
        self.assertEqual([d["id"] for d in self.servis.kelompok_struk(b)], [a, b])  # struk ulang dari riwayat
        self.assertEqual(self.servis.ringkasan()["kandang_terisi"], 0)

    def test_beda_pemilik_boleh_digabung_dan_struk_terpisah_untuk_sisanya(self):
        a, b = self._dua_hewan()
        c = self.servis.checkin(self.id_hewan("Bruno"), self.id_kandang("A-01"), HARI, 1, [])
        self.servis.checkout_gabungan([a, c], 100000, "K")
        self.assertEqual([d["id"] for d in self.servis.kelompok_struk(c)], [a, c])
        self.assertIn("Budi Santoso", buat_struk(self.servis.kelompok_struk(c)))
        self.servis.checkout(b, 50000, "K")
        self.assertEqual([d["id"] for d in self.servis.kelompok_struk(b)], [b])  # tidak ikut struk lain
        with self.assertRaises(ValidasiError):
            self.servis.checkout_gabungan([a], 100000, "K")  # sudah selesai, tidak ada yang berubah


class TestBerandaRiwayat(DasarDB):
    def test_papan_dan_ringkasan(self):
        a = self.servis.checkin(self.id_hewan("Milo"), self.id_kandang("K-01"), date(2026, 11, 21), 2, [])
        self.servis.checkin(self.id_hewan("Bruno"), self.id_kandang("A-01"), HARI, 1, [])
        self.servis.checkin(self.id_hewan("Mochi"), self.id_kandang("L-01"), HARI, 5, [])
        papan = {p["nomor"]: p["kondisi"] for p in self.servis.papan_kandang()}
        self.assertEqual(papan["K-01"], "terlambat")
        self.assertEqual(papan["A-01"], "menginap")
        self.assertEqual(papan["K-02"], "kosong")
        r = self.servis.ringkasan()
        self.assertEqual((r["kandang_total"], r["kandang_terisi"], r["terlambat"]), (6, 3, 1))
        self.servis.checkout(a, 200000, "K")
        self.assertEqual(self.servis.ringkasan()["pendapatan_hari_ini"], 90000)  # 2 hari + 1 hari telat

    def test_riwayat_filter_dan_csv(self):
        a = self.servis.checkin(self.id_hewan("Milo"), self.id_kandang("K-01"), HARI, 1, [])
        self.servis.checkin(self.id_hewan("Bruno"), self.id_kandang("A-01"), HARI, 1, [])
        self.hari = date(2026, 11, 25)
        self.servis.checkout(a, 30000, "K")
        semua, total = self.servis.riwayat()
        self.assertEqual((len(semua), total), (2, 30000))
        self.assertEqual(len(self.servis.riwayat(status="Menginap")[0]), 1)
        self.assertEqual(len(self.servis.riwayat(kata="bru")[0]), 1)
        self.assertEqual(len(self.servis.riwayat(dari=date(2026, 12, 1))[0]), 0)
        path = Path(self._folder.name) / "riwayat.csv"
        self.assertEqual(self.servis.ekspor_csv(semua, path), 2)
        self.assertIn("Milo", path.read_text(encoding="utf-8-sig"))

    def test_rekap_pendapatan(self):
        a = self.servis.checkin(self.id_hewan("Milo"), self.id_kandang("K-01"), HARI, 1, [])
        self.servis.checkout(a, 50000, "K")
        r = self.servis.rekap_pendapatan()
        self.assertEqual((r["jumlah_selesai"], r["total_pendapatan"], r["pendapatan_hari_ini"]), (1, 30000, 30000))

    def test_cadangan(self):
        hasil = database.cadangkan(Path(self._folder.name) / "cad")
        self.assertTrue(hasil.exists())
        with closing(sqlite3.connect(hasil)) as k:
            self.assertEqual(k.execute("SELECT COUNT(*) FROM users").fetchone()[0], 2)


SKEMA_LAMA = """
CREATE TABLE users (id INTEGER PRIMARY KEY AUTOINCREMENT, nama TEXT NOT NULL, username TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'Pegawai');
CREATE TABLE owners (id INTEGER PRIMARY KEY AUTOINCREMENT, nama TEXT NOT NULL, telepon TEXT NOT NULL,
    alamat TEXT NOT NULL DEFAULT '');
CREATE TABLE pets (id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER NOT NULL, nama TEXT NOT NULL,
    jenis TEXT NOT NULL CHECK (jenis IN ('Kucing','Anjing','Kelinci')), ras TEXT NOT NULL,
    umur INTEGER NOT NULL, berat_kg REAL NOT NULL,
    FOREIGN KEY (owner_id) REFERENCES owners(id) ON DELETE RESTRICT);
CREATE TABLE services (id INTEGER PRIMARY KEY AUTOINCREMENT, nama TEXT NOT NULL, kategori TEXT NOT NULL,
    harga INTEGER NOT NULL, deskripsi TEXT NOT NULL DEFAULT '');
CREATE TABLE cages (id INTEGER PRIMARY KEY AUTOINCREMENT, nomor TEXT NOT NULL UNIQUE,
    jenis_hewan TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Kosong' CHECK (status IN ('Kosong','Terisi')));
CREATE TABLE transactions (id INTEGER PRIMARY KEY AUTOINCREMENT, pet_id INTEGER NOT NULL,
    cage_id INTEGER NOT NULL, service_id INTEGER, tanggal_masuk TEXT NOT NULL, tanggal_keluar TEXT NOT NULL,
    lama_hari INTEGER NOT NULL, biaya_menginap INTEGER NOT NULL, biaya_layanan INTEGER NOT NULL DEFAULT 0,
    total_biaya INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'Menginap',
    status_layanan TEXT NOT NULL DEFAULT 'Belum Diproses', jumlah_bayar INTEGER, kembalian INTEGER,
    FOREIGN KEY (pet_id) REFERENCES pets(id), FOREIGN KEY (cage_id) REFERENCES cages(id),
    FOREIGN KEY (service_id) REFERENCES services(id) ON DELETE SET NULL);
INSERT INTO users (nama, username, password, role) VALUES ('Administrator','admin','admin123','Admin');
INSERT INTO owners (nama, telepon, alamat) VALUES ('Ayu','081234567890','Jl. A');
INSERT INTO pets (owner_id, nama, jenis, ras, umur, berat_kg) VALUES (1,'Milo','Kucing','Domestik',2,4.2);
INSERT INTO services (nama, kategori, harga) VALUES ('Mandi','Grooming',50000);
INSERT INTO cages (nomor, jenis_hewan, status) VALUES ('K-01','Kucing','Terisi');
INSERT INTO transactions (pet_id,cage_id,service_id,tanggal_masuk,tanggal_keluar,lama_hari,biaya_menginap,
    biaya_layanan,total_biaya,status,status_layanan) VALUES (1,1,1,'2026-11-20','2026-11-22',2,60000,50000,110000,'Menginap','Dalam Proses');
"""


class TestMigrasiDariVersiAwal(unittest.TestCase):
    def test_data_lama_tetap_utuh(self):
        with tempfile.TemporaryDirectory() as folder:
            asli = database.DB_PATH
            database.DB_PATH = Path(folder) / "lama.db"
            try:
                with closing(sqlite3.connect(database.DB_PATH)) as k:
                    k.executescript(SKEMA_LAMA)
                database.init_db()
                database.init_db()  # menjalankan dua kali tidak boleh menggandakan data
                self.assertEqual(AuthService.masuk("admin", "admin123").get_role(), "Admin")
                servis = TransaksiService(hari_ini=lambda: date(2026, 11, 24))
                aktif = servis.daftar_aktif()
                self.assertEqual(len(aktif), 1)
                t, item = servis.ambil(aktif[0].id)
                self.assertEqual([(i["nama"], i["harga"]) for i in item], [("Mandi", 50000)])
                self.assertEqual(t.status_layanan, "Dikerjakan")
                self.assertEqual(servis.hitung_tagihan(t).hari_terlambat, 2)
                self.assertEqual(PengaturanService().harga_dasar(), 30000)
            finally:
                database.DB_PATH = asli


if __name__ == "__main__":
    unittest.main()
