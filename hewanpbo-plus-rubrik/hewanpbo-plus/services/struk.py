"""Struk teks untuk transaksi, bisa ditampilkan atau disimpan ke file."""

from services.format import format_rupiah, format_tanggal

LEBAR = 44


def _baris(kiri, kanan=""):
    sisa = max(1, LEBAR - len(kanan) - 1)
    return kiri[:sisa].ljust(sisa) + " " + kanan


def buat_struk(data):
    """data adalah satu hasil TransaksiService.detail(), atau daftar untuk satu pemilik."""
    daftar = data if isinstance(data, list) else [data]
    d = daftar[0]
    banyak = len(daftar) > 1
    garis = "-" * LEBAR
    baris = [
        "PET HOTEL & SALON".center(LEBAR),
        "Transaksi {}".format(", ".join("#{}".format(x["id"]) for x in daftar)).center(LEBAR),
        garis,
    ]
    satu_pemilik = len({x["owner_id"] for x in daftar}) == 1
    if satu_pemilik:
        baris.append(_baris("Pemilik", d["nama_pemilik"]))
    for x in daftar:
        baris += [
            garis,
            *([] if satu_pemilik else [_baris("Pemilik", x["nama_pemilik"])]),
            _baris("Hewan", "{} ({})".format(x["nama_hewan"], x["jenis_hewan"])),
            _baris("Kandang", x["nomor_kandang"]),
            _baris("Masuk", format_tanggal(x["tanggal_masuk"])),
            _baris("Keluar", format_tanggal(x["tanggal_keluar"])),
            _baris("Menginap {} hari x {}".format(x["lama_hari"], format_rupiah(x["biaya_menginap"] // x["lama_hari"])),
                   format_rupiah(x["biaya_menginap"])),
        ]
        baris += [_baris(i["nama"], format_rupiah(i["harga"])) for i in x.get("layanan_items", [])]
        if banyak:
            baris.append(_baris("Subtotal " + x["nama_hewan"], format_rupiah(x["total_biaya"])))
    baris += [garis, _baris("TOTAL", format_rupiah(sum(x["total_biaya"] for x in daftar)))]
    if d["jumlah_bayar"] is not None:
        baris.append(_baris("Dibayar", format_rupiah(sum(x["jumlah_bayar"] for x in daftar))))
        baris.append(_baris("Kembalian", format_rupiah(sum(x["kembalian"] for x in daftar))))
    for x in daftar:
        if x.get("catatan"):
            baris += [garis, "Catatan{}: {}".format(" " + x["nama_hewan"] if banyak else "", x["catatan"])]
    if d.get("kasir"):
        baris.append(_baris("Kasir", d["kasir"]))
    if d.get("waktu_checkout"):
        baris.append(_baris("Waktu", d["waktu_checkout"].replace("T", " ")))
    baris += [garis, "Terima kasih sudah menitipkan hewan Anda.".center(LEBAR)]
    return "\n".join(baris)
