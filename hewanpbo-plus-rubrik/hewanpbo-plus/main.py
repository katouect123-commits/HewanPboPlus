"""Pet Hotel & Salon: jendela utama dengan sidebar, login, dan navigasi antar halaman."""

import sys
import tkinter as tk
import traceback
from tkinter import messagebox, ttk

from database import init_db
from services.sesi import Sesi
from ui.gambar import ikon_nav
from ui.hias import Logo
from ui.komponen import aman
from ui.tema import WARNA, huruf, terapkan_tema
from views.beranda_view import BerandaView
from views.checkin_view import CheckinView
from views.checkout_view import CheckoutView
from views.hewan_view import HewanView
from views.layanan_view import LayananView
from views.login_view import LoginView
from views.pegawai_view import PegawaiView
from views.riwayat_view import RiwayatView

# (kunci, label di sidebar, kelas halaman, izin yang dibutuhkan)
SISI_SAMPING = 248
MARGIN_SAMPING = 14  # jarak tepi samping ke tepi tombol; dipakai juga oleh logo dan nama pengguna

MODUL = (
    ("beranda", "Beranda", BerandaView, None),
    ("checkin", "Check-in", CheckinView, None),
    ("checkout", "Check-out", CheckoutView, None),
    ("hewan", "Pemilik & hewan", HewanView, None),
    ("layanan", "Layanan & kandang", LayananView, None),
    ("riwayat", "Riwayat", RiwayatView, None),
    ("pegawai", "Pegawai", PegawaiView, "kelola_pegawai"),
)


class Aplikasi:
    def __init__(self, root):
        self.root = root
        self.sesi = None
        self.halaman, self.tombol_nav, self._aktif = {}, {}, None
        root.title("Pet Hotel & Salon")
        root.geometry("1180x740")
        root.minsize(1160, 700)
        terapkan_tema(root)
        root.report_callback_exception = self._galat_tak_terduga
        self.tampilkan_login()

    def _bersihkan_root(self):
        for anak in self.root.winfo_children():
            anak.destroy()
        self.halaman, self.tombol_nav, self._aktif = {}, {}, None

    def tampilkan_login(self):
        self.sesi = None
        self.root.unbind("<F5>")
        self._bersihkan_root()
        LoginView(self.root, self._masuk).pack(fill="both", expand=True)

    def _masuk(self, user):
        self.sesi = Sesi(user)
        self._bersihkan_root()
        self._buat_layout()
        self.root.bind("<F5>", lambda _e: self._segarkan())
        self.navigasi("beranda")

    def _buat_layout(self):
        samping = tk.Frame(self.root, bg=WARNA["laut"], width=SISI_SAMPING)
        samping.pack(side="left", fill="y")
        samping.pack_propagate(False)
        merek = tk.Frame(samping, bg=WARNA["laut"])
        merek.pack(fill="x", padx=MARGIN_SAMPING, pady=(24, 4))
        Logo(merek, WARNA["laut"], 46).pack(side="left")
        tk.Label(merek, text="Pet Hotel\n& Salon", bg=WARNA["laut"], fg=WARNA["kertas"],
                 font=huruf(14, "bold", tampil=True), justify="left", anchor="w").pack(side="left", padx=12)
        user = self.sesi.user
        tk.Label(samping, text="{}\n{}".format(user.get_nama(), user.get_role()), bg=WARNA["laut"],
                 fg="#B6C2E0", font=huruf(10), justify="left", anchor="w").pack(fill="x", padx=MARGIN_SAMPING, pady=(10, 20))

        for kunci, label, kelas, izin in MODUL:
            if izin and not self.sesi.bisa(izin):
                continue
            tombol = ttk.Button(samping, text="  " + label, style="Nav.TButton", compound="left",
                                cursor="hand2", command=lambda k=kunci: self.navigasi(k))
            tombol.pack(fill="x", padx=MARGIN_SAMPING, pady=2)
            tombol.bind("<Enter>", lambda _e, k=kunci: self._ikon(k, "hover"))
            tombol.bind("<Leave>", lambda _e, k=kunci: self._ikon(k))
            self.tombol_nav[kunci] = tombol
            self._ikon(kunci)
        ttk.Button(samping, text="Keluar", style="Nav.TButton", command=self.tampilkan_login).pack(
            side="bottom", fill="x", padx=MARGIN_SAMPING, pady=(0, 16))

        self.konten = ttk.Frame(self.root, padding=(26, 20))
        self.konten.pack(side="right", fill="both", expand=True)
        for kunci, label, kelas, izin in MODUL:
            if izin and not self.sesi.bisa(izin):
                continue
            self.halaman[kunci] = kelas(self.konten, self)

    def _ikon(self, kunci, keadaan=None):
        """Memasang ikon menu. Latar ikon harus sama dengan warna tombol pada keadaannya."""
        if kunci == self._aktif:
            keadaan = "aktif"
        warna, latar = {"aktif": (WARNA["tinta"], WARNA["kuningan"]),
                        "hover": (WARNA["kertas"], WARNA["laut_muda"])}.get(
            keadaan, (WARNA["kertas"], WARNA["laut"]))
        self.tombol_nav[kunci].configure(image=ikon_nav(kunci, warna, latar))

    def navigasi(self, kunci, **opsi):
        lama = self._aktif
        if lama:
            self.halaman[lama].pack_forget()
            self.tombol_nav[lama].configure(style="Nav.TButton")
        self.halaman[kunci].pack(fill="both", expand=True)
        self.tombol_nav[kunci].configure(style="NavAktif.TButton")
        self._aktif = kunci
        if lama:
            self._ikon(lama)
        self._ikon(kunci)
        aman(self.halaman[kunci].refresh, **opsi)

    def _segarkan(self):
        if self._aktif:
            aman(self.halaman[self._aktif].refresh)

    @staticmethod
    def _galat_tak_terduga(jenis, nilai, jejak):
        traceback.print_exception(jenis, nilai, jejak)
        messagebox.showerror(
            "Kesalahan tak terduga",
            "{}: {}\n\nRincian lengkap ada di jendela terminal.".format(jenis.__name__, nilai))


def main():
    if sys.platform == "win32":
        try:  # membuat tampilan tajam pada layar beresolusi tinggi
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    init_db()
    root = tk.Tk()
    Aplikasi(root)
    root.mainloop()


if __name__ == "__main__":
    main()
