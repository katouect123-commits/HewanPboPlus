"""Hash password dengan PBKDF2 dari pustaka standar."""

import hashlib
import hmac
import secrets

PREFIKS = "pbkdf2_sha256"
ITERASI = 120_000


def hash_password(password):
    garam = secrets.token_bytes(16)
    hasil = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), garam, ITERASI)
    return "{}${}${}${}".format(PREFIKS, ITERASI, garam.hex(), hasil.hex())


def sudah_di_hash(tersimpan):
    return str(tersimpan).startswith(PREFIKS + "$")


def verifikasi_password(password, tersimpan):
    if not sudah_di_hash(tersimpan):
        return False
    try:
        _, iterasi, garam, hasil = tersimpan.split("$")
        dihitung = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(garam), int(iterasi)
        )
        return hmac.compare_digest(dihitung.hex(), hasil)
    except ValueError:
        return False
