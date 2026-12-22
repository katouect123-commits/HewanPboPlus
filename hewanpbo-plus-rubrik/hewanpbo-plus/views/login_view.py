"""Layar login. Muncul saat aplikasi dibuka dan setelah keluar."""

import tkinter as tk
from tkinter import ttk

from services.errors import AplikasiError
from services.repositori import AuthService
from ui.bulat import campur
from ui.hias import POSISI_LOGIN, Logo, hamparan_kaki
from ui.tema import WARNA, huruf
from ui.gambar import ikon_mata


class LoginView(ttk.Frame):
    def __init__(self, parent, saat_berhasil):
        super().__init__(parent)
        self._saat_berhasil = saat_berhasil
        self.username_var = tk.StringVar()
        self.password_var = tk.StringVar()
        self.columnconfigure(0, weight=5, uniform="kolom")
        self.columnconfigure(1, weight=4, uniform="kolom")
        self.rowconfigure(0, weight=1)

        self.kiri = tk.Canvas(self, bg=WARNA["laut"], highlightthickness=0, bd=0)
        self.kiri.grid(row=0, column=0, sticky="nsew")
        self.kiri.bind("<Configure>", self._gambar_kiri)
        self._logo = Logo(self.kiri, WARNA["laut"], 56)

        kanan = ttk.Frame(self)
        kanan.grid(row=0, column=1, sticky="nsew")
        panel = ttk.Frame(kanan)
        panel.place(relx=0.5, rely=0.46, anchor="center")
        ttk.Label(panel, text="Masuk", style="Judul.TLabel").pack(anchor="w")
        ttk.Label(panel, text="Gunakan akun yang diberikan administrator.",
                  style="Redup.TLabel").pack(anchor="w", pady=(2, 24))

        ttk.Label(panel, text="Username").pack(anchor="w")
        self.entry_username = ttk.Entry(panel, textvariable=self.username_var, width=34)
        self.entry_username.pack(anchor="w", pady=(3, 14))
        ttk.Label(panel, text="Password").pack(anchor="w")
        frame_password = ttk.Frame(panel)
        frame_password.pack(anchor="w", pady=(3, 20))
        self.entry_password = ttk.Entry(frame_password, textvariable=self.password_var, show="*", width=27)
        self.entry_password.pack(side="left")
        self._ikon_password_tersembunyi = ikon_mata(WARNA["redup"], WARNA["kertas"], False)
        self._ikon_password_terlihat = ikon_mata(WARNA["redup"], WARNA["kertas"], True)
        self.tombol_lihat = ttk.Button(frame_password, image=self._ikon_password_tersembunyi, command=self._toggle_password, cursor="hand2", padding=3)
        self.tombol_lihat.pack(side="left", padx=(5, 0))

        ttk.Button(panel, text="Masuk", style="Aksen.TButton", command=self._masuk,
                   cursor="hand2").pack(anchor="w", ipadx=18)
        self.pesan = ttk.Label(panel, text="", style="Bahaya.TLabel", wraplength=320, justify="left")
        self.pesan.pack(anchor="w", pady=(12, 0))
        ttk.Label(panel, text="Akun contoh: admin / admin123 atau pegawai / pegawai123",
                  style="Redup.TLabel").pack(anchor="w", pady=(26, 0))

        for widget in (self.entry_username, self.entry_password):
            widget.bind("<Return>", lambda _e: self._masuk())
        self.after(100, self.entry_username.focus_set)

    def _toggle_password(self):
        if self.entry_password.cget("show") == "*":
            self.entry_password.configure(show="")
            self.tombol_lihat.configure(image=self._ikon_password_terlihat)
        else:
            self.entry_password.configure(show="*")
            self.tombol_lihat.configure(image=self._ikon_password_tersembunyi)

    def _gambar_kiri(self, _event):
        lebar, tinggi = self.kiri.winfo_width(), self.kiri.winfo_height()
        if lebar < 100:
            return
        self.kiri.delete("hiasan")
        hamparan_kaki(self.kiri, lebar, tinggi, campur(WARNA["laut_muda"], WARNA["laut"], .45), tag="hiasan",
                      posisi=POSISI_LOGIN)
        self.kiri.create_window(44, 40, window=self._logo, anchor="nw", tags="hiasan")
        self.kiri.create_text(114, 68, text="Pet Hotel & Salon", anchor="w", fill=WARNA["kertas"],
                              font=huruf(14, "bold", tampil=True), tags="hiasan")
        judul = self.kiri.create_text(48, tinggi * 0.36, text="Sistem penitipan\ndan grooming hewan", anchor="nw",
                                      fill=WARNA["kertas"], font=huruf(28, "bold", tampil=True), tags="hiasan")
        bawah = self.kiri.bbox(judul)[3]
        self.kiri.create_text(48, bawah + 16, anchor="nw", fill="#DCE3F5", font=huruf(12), tags="hiasan",
                              text="Kelola kandang, layanan, dan tagihan\ndalam satu aplikasi.")

    def _masuk(self):
        try:
            user = AuthService.masuk(self.username_var.get(), self.password_var.get())
        except AplikasiError as error:
            self.pesan.configure(text=str(error))
            self.password_var.set("")
            return
        self._saat_berhasil(user)
