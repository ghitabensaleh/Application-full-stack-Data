"""Hachage des mots de passe : ni base ni client HTTP."""

import hashlib
import secrets
import time

from app.core.security import ITERATIONS, hash_password, verify_password


def test_deux_hachages_du_meme_mot_de_passe_sont_differents() -> None:
    # Sel aléatoire différent à chaque appel : deux comptes au même mot de passe ne se
    # reconnaissent pas en base, et une table précalculée ne sert à rien.
    assert hash_password("motdepasse-alice") != hash_password("motdepasse-alice")


def test_le_bon_mot_de_passe_est_accepte() -> None:
    assert verify_password("motdepasse-alice", hash_password("motdepasse-alice"))


def test_un_mauvais_mot_de_passe_est_refuse() -> None:
    assert not verify_password("motdepasse-bob", hash_password("motdepasse-alice"))


def test_le_condensat_est_auto_descriptif() -> None:
    algorithme, iterations, sel, condensat = hash_password("motdepasse-alice").split("$")

    assert (algorithme, int(iterations)) == ("pbkdf2_sha256", ITERATIONS)
    assert len(bytes.fromhex(sel)) == 16
    assert len(bytes.fromhex(condensat)) == 32


def test_un_condensat_malforme_est_refuse_sans_erreur() -> None:
    # Cas réel : password_hash = "x" pour les comptes de démonstration de la séance 4.
    for stocke in ["x", "", "pbkdf2_sha256$abc$zz$zz", "md5$1$00$00", "pbkdf2_sha256$0$00$00"]:
        assert verify_password("nimporte", stocke) is False


def test_un_condensat_avec_un_autre_cout_reste_verifiable() -> None:
    # verify_password relit le coût dans la chaîne stockée, pas dans la constante.
    sel = secrets.token_bytes(16)
    condensat = hashlib.pbkdf2_hmac("sha256", b"motdepasse-alice", sel, 1_000)
    ancien = f"pbkdf2_sha256$1000${sel.hex()}${condensat.hex()}"

    assert verify_password("motdepasse-alice", ancien)
    assert not verify_password("autre-mot-de-passe", ancien)


def test_le_hachage_est_volontairement_lent() -> None:
    debut = time.perf_counter()
    hash_password("motdepasse-alice")

    # Ordre de grandeur de 100 ms : imperceptible au login, coûteux pour un attaquant.
    assert time.perf_counter() - debut > 0.02
