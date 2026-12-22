"""Jendela pratinjau struk dengan opsi simpan ke file teks."""

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont


class StrukView(tk.Toplevel):
    def __init__(self, parent, teks, nama_file="struk.txt"):
        super().__init__(parent)
        self.title("Struk")
        self.transient(parent)
        self.geometry("440x560")
        self._teks, self._nama_file = teks, nama_file

        kotak = tk.Text(self, wrap="none", padx=14, pady=14, relief="flat",
                        font=tkfont.nametofont("TkFixedFont"))
        kotak.insert("1.0", teks)
        kotak.configure(state="disabled")
        kotak.pack(fill="both", expand=True)

        tombol = ttk.Frame(self, padding=10)
        tombol.pack(fill="x")
        ttk.Button(tombol, text="Simpan sebagai file", command=self._simpan).pack(side="left")
        ttk.Button(tombol, text="Tutup", command=self.destroy).pack(side="right")
        self.focus_set()

    def _simpan(self):
        path = filedialog.asksaveasfilename(
            parent=self, defaultextension=".txt", initialfile=self._nama_file,
            filetypes=[("Teks", "*.txt"), ("Semua file", "*.*")],
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as berkas:
                berkas.write(self._teks)
        except OSError as error:
            messagebox.showerror("Gagal menyimpan", str(error), parent=self)
            return
        messagebox.showinfo("Tersimpan", "Struk disimpan di:\n{}".format(path), parent=self)
