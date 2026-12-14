"""CPK synthétique : extraction, reconstruction in-place et mode référence.

Aucun fichier du jeu : le CPK est fabriqué ici (en-tête + TOC via UTFWriter).

Limite connue (comportement conservé tel quel) : un fichier stocké compressé dont la
taille compressée est >= à la taille extraite est traité comme brut par build_cpk
(détection `orig_size < orig_extract`) ; une version modifiée y serait donc écrite sans
CRILAYLA. Les fichiers de test compressés ci-dessous sont bien plus petits que leur brut.
"""
import os
import random

import pytest

from p2is.core.cpk import (
    UTFReader,
    UTFWriter,
    align,
    build_cpk,
    compress_crilayla,
    extract_cpk,
    read_cpk_entries,
)

TOC_OFFSET = 0x800
CONTENT_OFFSET = 0x1000

A_BIN = bytes(256) + b"ABCDEFGH" * 500
B_GIM = random.Random(1234).getrandbits(8 * 3000).to_bytes(3000, "little")
C_BIN = b"P2IS" * 700
PETIT = b"xyz"

FICHIERS = [
    ("", "A.BIN", A_BIN, True),
    ("img", "B.GIM", B_GIM, False),
    ("", "C.BIN", C_BIN, True),
    ("", "PETIT.BIN", PETIT, False),
]


@pytest.fixture(autouse=True)
def _silence(capsys):
    yield
    capsys.readouterr()


def _fabriquer_cpk(chemin, fichiers):
    """Écrit un CPK minimal : en-tête, TOC en 0x800, contenu aligné 2048 dès 0x1000."""
    lignes = []
    blobs = []
    pos = CONTENT_OFFSET
    for dirname, nom, contenu, compresse in fichiers:
        stocke = compress_crilayla(contenu) if compresse else contenu
        if compresse:
            assert len(stocke) < len(contenu)
        lignes.append([dirname, nom, len(stocke), len(contenu), pos - TOC_OFFSET])
        blobs.append((pos, stocke))
        pos = align(pos + len(stocke), 2048)

    toc = UTFWriter("CpkTocInfo")
    for col, typ in (("DirName", 0x5A), ("FileName", 0x5A), ("FileSize", 0x54),
                     ("ExtractSize", 0x54), ("FileOffset", 0x56)):
        toc.add_column(col, typ)
    for ligne in lignes:
        toc.add_row(ligne)
    toc_bloc = b"TOC " + bytes(12) + toc.build()
    assert TOC_OFFSET + len(toc_bloc) <= CONTENT_OFFSET

    hdr = UTFWriter("CpkHeader")
    for col in ("TocOffset", "TocSize", "ContentOffset"):
        hdr.add_column(col, 0x56)
    hdr.add_row([TOC_OFFSET, len(toc_bloc), CONTENT_OFFSET])
    hdr_bloc = b"CPK " + bytes(12) + hdr.build()
    assert len(hdr_bloc) <= TOC_OFFSET

    data = bytearray(pos)
    data[:len(hdr_bloc)] = hdr_bloc
    data[TOC_OFFSET:TOC_OFFSET + len(toc_bloc)] = toc_bloc
    for off, stocke in blobs:
        data[off:off + len(stocke)] = stocke
    with open(chemin, "wb") as f:
        f.write(data)


def _toc(chemin):
    """{nom: (offset absolu, FileSize, ExtractSize)} lu directement dans le TOC."""
    with open(chemin, "rb") as f:
        data = f.read()
    hdr = UTFReader(data[0x10:0x10 + 2048])
    c = {col["name"]: i for i, col in enumerate(hdr.columns)}
    toc_off = hdr.rows[0][c["TocOffset"]]
    toc_size = hdr.rows[0][c["TocSize"]]
    base = min(toc_off, hdr.rows[0][c["ContentOffset"]])
    toc = UTFReader(data[toc_off:toc_off + toc_size][0x10:])
    ct = {col["name"]: i for i, col in enumerate(toc.columns)}
    return {
        r[ct["FileName"]]: (base + r[ct["FileOffset"]], r[ct["FileSize"]], r[ct["ExtractSize"]])
        for r in toc.rows
    }


def _lire(chemin):
    with open(chemin, "rb") as f:
        return f.read()


def _chemin(dossier, dirname, nom):
    return os.path.join(dossier, dirname, nom) if dirname else os.path.join(dossier, nom)


@pytest.fixture
def cpk(tmp_path):
    p = str(tmp_path / "orig.cpk")
    _fabriquer_cpk(p, FICHIERS)
    return p


def _extraire(cpk, dossier):
    assert extract_cpk(cpk, str(dossier)) is True
    return str(dossier)


def _modifier(dossier, modifs):
    for (dirname, nom), contenu in modifs.items():
        with open(_chemin(dossier, dirname, nom), "wb") as f:
            f.write(contenu)


def test_extraction_identique(cpk, tmp_path):
    out = _extraire(cpk, tmp_path / "out")
    for dirname, nom, contenu, _ in FICHIERS:
        assert _lire(_chemin(out, dirname, nom)) == contenu
    assert os.path.isdir(os.path.join(out, "img"))


def test_extraction_non_cpk(tmp_path):
    faux = tmp_path / "faux.bin"
    faux.write_bytes(b"NOPE" + bytes(100))
    assert extract_cpk(str(faux), str(tmp_path / "out")) is False


def test_reconstruction_sans_modification_identique(cpk, tmp_path):
    out = _extraire(cpk, tmp_path / "out")
    sortie = str(tmp_path / "new.cpk")
    assert build_cpk(out, sortie, cpk) is True
    assert _lire(sortie) == _lire(cpk)


NOUV_C = b"NOUVEAU!" * 900
NOUV_B = bytes(random.Random(99).getrandbits(8) for _ in range(5000))


def _cpk_modifie(cpk, tmp_path, nom_dossier="out", nom_sortie="new.cpk"):
    out = _extraire(cpk, tmp_path / nom_dossier)
    _modifier(out, {("", "C.BIN"): NOUV_C, ("img", "B.GIM"): NOUV_B})
    sortie = str(tmp_path / nom_sortie)
    build_cpk(out, sortie, cpk)
    return sortie


def test_modification_append_only(cpk, tmp_path):
    sortie = _cpk_modifie(cpk, tmp_path)
    orig, new = _lire(cpk), _lire(sortie)

    # Ré-extraction : nouveaux contenus, le reste intact
    re_out = _extraire(sortie, tmp_path / "re")
    assert _lire(_chemin(re_out, "", "C.BIN")) == NOUV_C
    assert _lire(_chemin(re_out, "img", "B.GIM")) == NOUV_B
    assert _lire(_chemin(re_out, "", "A.BIN")) == A_BIN
    assert _lire(_chemin(re_out, "", "PETIT.BIN")) == PETIT

    # Append-only : le contenu d'origine (dès 0x1000) est conservé, le fichier grandit
    assert new[CONTENT_OFFSET:len(orig)] == orig[CONTENT_OFFSET:]
    assert len(new) > len(orig)

    ancien, nouveau = _toc(cpk), _toc(sortie)
    for nom in ("C.BIN", "B.GIM"):
        off = nouveau[nom][0]
        assert off % 2048 == 0
        assert off >= len(orig)
    for nom in ("A.BIN", "PETIT.BIN"):
        assert nouveau[nom] == ancien[nom]

    # B.GIM brut ; C.BIN en CRILAYLA
    _, fs, es = nouveau["B.GIM"]
    assert fs == es == len(NOUV_B)
    off, fs, es = nouveau["C.BIN"]
    assert es == len(NOUV_C) and fs < es
    assert new[off:off + 8] == b"CRILAYLA"


def test_mode_reference(cpk, tmp_path):
    # `autre` : copie du CPK où A.BIN a déjà été modifié (même mécanisme que ci-dessus)
    out_a = _extraire(cpk, tmp_path / "out_a")
    nouv_a = b"AUTRE-VERSION" * 200
    _modifier(out_a, {("", "A.BIN"): nouv_a})
    autre = str(tmp_path / "autre.cpk")
    build_cpk(out_a, autre, cpk)

    # Images extraites de `cpk` ; seul B.GIM change
    out = _extraire(cpk, tmp_path / "out")
    _modifier(out, {("img", "B.GIM"): NOUV_B})
    sortie = str(tmp_path / "final.cpk")
    build_cpk(out, sortie, autre, cpk)

    lire = read_cpk_entries(sortie)
    assert lire("A.BIN") == nouv_a
    assert lire("B.GIM") == NOUV_B
    assert lire("C.BIN") == C_BIN
    assert lire("PETIT.BIN") == PETIT

    # Sans référence, A.BIN (resté ancien dans `out`) écraserait la version de `autre`
    sans_ref = str(tmp_path / "sans_ref.cpk")
    build_cpk(out, sans_ref, autre)
    assert read_cpk_entries(sans_ref)("A.BIN") == A_BIN


def test_read_cpk_entries(cpk):
    lire = read_cpk_entries(cpk)
    assert lire("A.BIN") == A_BIN  # décompressé
    assert lire("C.BIN") == C_BIN
    assert lire("B.GIM") == B_GIM
    assert lire("PETIT.BIN") == PETIT
    assert lire("INCONNU.BIN") is None


def test_build_cpk_original_invalide(tmp_path):
    faux = tmp_path / "faux.cpk"
    faux.write_bytes(b"NOPE" + bytes(4096))
    with pytest.raises(ValueError):
        build_cpk(str(tmp_path), str(tmp_path / "out.cpk"), str(faux))
