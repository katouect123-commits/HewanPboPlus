"""Kelola pegawai dan cadangan database. Hanya Admin yang melihat halaman ini."""

from tkinter import messagebox, ttk

from database import cadangkan
from models.user import User
from services.repositori import PegawaiRepo
from ui.komponen import Field, Halaman, Kolom, PanelCrud, aman


class PegawaiView(Halaman):
    judul = "Pegawai"
    deskripsi = "Kelola akun. Password disimpan sebagai hash dan tidak bisa dibaca kembali."

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.repo = PegawaiRepo()
        aksi = self.buat_header()
        ttk.Button(aksi, text="Cadangkan database", command=self._cadangkan).pack()
        self.panel = PanelCrud(
            self, "Data pegawai", "pegawai",
            [Field("nama", "Nama", lebar=24), Field("username", "Username", lebar=18),
             Field("password", "Password (kosongkan bila tidak diubah)", "sandi", lebar=24),
             Field("role", "Role", "pilihan", User.ROLE, 12)],
            [Kolom("nama", "Nama", 240), Kolom("username", "Username", 180), Kolom("role", "Role", 110)],
            self.repo.daftar, self.repo.tambah, self.repo.ubah,
            lambda uid: self.repo.hapus(uid, oleh_id=app.sesi.user.get_id()),
            padding=0, per_baris=2)
        self.panel.pack(fill="both", expand=True)

    def refresh(self, **opsi):
        self.panel.muat()

    def _cadangkan(self):
        ok, path = aman(cadangkan)
        if ok:
            messagebox.showinfo("Cadangan dibuat", "Database disalin ke:\n{}".format(path))
