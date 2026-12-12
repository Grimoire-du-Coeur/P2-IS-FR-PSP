"""Corrections des ateliers (labs/) : archives d'images, sous-titres, import/export.

Les données sont fabriquées ici : aucun fichier du jeu n'est versionné.
"""
import gzip
import json
import random
import struct
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]


# ── Atelier images : archives EVENT_BIN (blocs gzip alignés sur 2048 octets) ──

def _archive_event_bin(blocs, alignement=2048, en_tete=2048):
    """Table (début, fin) par bloc, puis les blocs complétés à l'alignement."""
    table, donnees, pos = bytearray(en_tete), bytearray(), en_tete
    for k, bloc in enumerate(blocs):
        plein = bloc + bytes((-len(bloc)) % alignement)
        struct.pack_into("<II", table, k * 8, pos, pos + len(plein))
        donnees += plein
        pos += len(plein)
    return bytes(table + donnees)


def test_reconstruction_garde_l_alignement_et_suit_les_blocs_deplaces():
    pytest.importorskip("PIL")
    from labs.image.server.core.image_format import _current_chunk, archive_entries, rebuild_event_bin

    blocs = [gzip.compress(bytes([k]) * 3000, mtime=0) for k in range(4)]
    data = _archive_event_bin(blocs)
    avant = archive_entries(data, "EVENT_BIN")
    assert len(avant) == 4

    # Le bloc 1 grossit : les suivants se décalent, mais restent alignés.
    aleatoire = random.Random(2048).randbytes(6000)  # incompressible : le bloc passe de 1 à 3 secteurs
    gros = gzip.compress(aleatoire, mtime=0)
    neuf = rebuild_event_bin(data, 1, gros)
    apres = archive_entries(neuf, "EVENT_BIN")
    assert all(debut % 2048 == 0 for debut, _ in apres)
    assert apres[2][0] > avant[2][0]

    # La position du scan d'origine est périmée : on relit la table.
    debut, taille = _current_chunk(neuf, "EVENT_BIN", 2, *avant[2])
    assert (debut, debut + taille) == apres[2]
    assert gzip.decompress(neuf[debut:debut + taille]) == bytes([2]) * 3000
    assert gzip.decompress(neuf[apres[1][0]:apres[1][1]]) == aleatoire


def _gim_sans_palette(largeur, hauteur, fmt, pixels):
    """GIM minimal : en-tête, bloc racine 0x02, bloc image 0x04 (sans bloc palette 0x05)."""
    info = bytearray(0x40)
    # taille de l'en-tête, format, ordre (0 = linéaire), largeur, hauteur, bits par pixel
    struct.pack_into("<HHHHHHH", info, 0, 0x30, 0, fmt, 0, largeur, hauteur, 4 if fmt == 4 else 8)
    struct.pack_into("<I", info, 28, len(info))  # les pixels suivent l'en-tête
    bloc_image = struct.pack("<HHIII", 0x04, 0, 0x10 + len(info) + len(pixels), 0x10 + len(info) + len(pixels), 0x10)
    bloc_image += bytes(info) + pixels
    racine = struct.pack("<HHIII", 0x02, 0, 0x10 + len(bloc_image), 0x10 + len(bloc_image), 0x10) + bloc_image
    return b"MIG.00.1PSP\x00" + bytes(4) + racine


@pytest.mark.parametrize("fmt", [4, 5])
def test_image_sans_palette_ressort_identique(tmp_path, fmt):
    """Sans palette, l'aperçu montre l'index en gris : l'encodeur doit refaire le chemin inverse."""
    pytest.importorskip("PIL")
    from labs.image.server.core.gim_encoder import encode_png_to_gim_in_place
    from labs.image.server.core.image_format import parse_gim, render_gim

    largeur, hauteur = 32, 8
    n = largeur * hauteur
    if fmt == 4:
        idx = [(x * 7 + y) % 16 for y in range(hauteur) for x in range(largeur)]
        pixels = bytes(idx[k] | (idx[k + 1] << 4) for k in range(0, n, 2))
    else:
        pixels = bytes((x * 9 + y * 3) % 256 for y in range(hauteur) for x in range(largeur))
    gim = _gim_sans_palette(largeur, hauteur, fmt, pixels)

    imgs, pal, _ = parse_gim(gim, 0)
    if not imgs:
        pytest.skip("le lecteur GIM ne reconnaît pas le GIM synthétique")
    assert pal is None
    rendu = render_gim(gim, imgs[0], pal)
    png = tmp_path / "image.png"
    rendu.save(png)

    neuf = encode_png_to_gim_in_place(str(png), gim)
    imgs2, pal2, _ = parse_gim(neuf, 0)
    assert render_gim(neuf, imgs2[0], pal2).convert("RGBA").tobytes() == rendu.convert("RGBA").tobytes()


# ── Atelier vidéo : fichiers de sous-titres ──────────────────────────────────

def test_sous_titres_reecrits_a_l_identique():
    from labs.video.server.core import sous_titres

    dossier = RACINE / "traduction" / "cinematiques"
    for chemin in dossier.glob("*.json"):
        cfg = sous_titres.valider(sous_titres.lire(dossier, chemin.stem))
        assert sous_titres.formater(cfg).encode("utf-8") == chemin.read_bytes(), chemin.name


def test_sous_titres_chevauchants_refuses():
    from labs.video.server.core import sous_titres

    cfg = sous_titres.modele("F0001")
    cfg["sous_titres"] = [
        {"debut": 1, "fin": 3, "fr": "Un"},
        {"debut": 2.5, "fin": 4, "fr": "Deux"},
    ]
    with pytest.raises(ValueError, match="chevauchent"):
        sous_titres.valider(cfg)


# ── Atelier texte : export vers traduction/ sans diff parasite ───────────────

def test_export_n_ecrit_que_les_fichiers_changes_et_garde_les_fins_de_ligne(tmp_path):
    pytest.importorskip("fastapi")
    from labs.tool.server.server import _ecrire_si_change

    cible = tmp_path / "MMAP01.json"
    contenu = [{"texte_fr": "Bonjour"}]
    cible.write_bytes(json.dumps(contenu, indent=2).replace("\n", "\r\n").encode())
    avant = cible.read_bytes()

    # Même contenu, formaté autrement : rien n'est réécrit.
    assert not _ecrire_si_change(cible, contenu, json.dumps(contenu, indent=4))
    assert cible.read_bytes() == avant

    # Contenu changé : réécrit, en gardant le CRLF du fichier existant.
    contenu[0]["texte_fr"] = "Salut"
    assert _ecrire_si_change(cible, contenu, json.dumps(contenu, indent=2))
    assert b"\r\n" in cible.read_bytes()
    assert json.loads(cible.read_bytes()) == contenu
