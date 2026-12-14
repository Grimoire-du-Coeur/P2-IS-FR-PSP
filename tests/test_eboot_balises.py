"""Balises de l'EBOOT : la troncature garde les balises, la dette connue est plafonnée.

Verdict sur la comparaison naïve des balises <S?XXXX> entre texte_orig et
texte_fr (662 entrées « perdent » une balise sur 6 570 traduites) :
- 365 sont des codes de ponctuation (<0003> , <0004> . <0006> : <0007> ; <0008> ?
  <0009> !) que encode_char régénère depuis la ponctuation tapée : pas un bug ;
- 275 perdent des <FF03>, 7 perdent le <FF03> final, 27 perdent un autre code de
  structure (<001E>, <FF11>). Le sens de FF03/001E/FF11 est seulement supposé
  (séparateur de ligne/d'élément) : on ne prétend jamais que les perdre est sans
  danger ;
- vrai bug corrigé : inject_eboot coupait à l'aveugle (encodé[:taille]) et
  perdait les balises finales d'un texte trop long."""

import glob
import json
import os
import struct

import pytest

from p2is.parsers.eboot_parser import (
    CODES_PONCTUATION,
    PONCTUATION,
    ajuster_au_slot,
    balises_de_structure,
    encode_string,
    inject_eboot,
)

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOSSIER_DECOUPE = os.path.join(RACINE, "traduction", "EBOOT_decoupe")


def _u(*codes):
    return b"".join(struct.pack(">H", c) for c in codes)


def test_la_ponctuation_n_est_pas_une_balise_perdue():
    """Verdict des 365 entrées : la ponctuation tapée redonne le même code que la balise."""
    assert encode_string("M.　Tomi") == encode_string("M<0004>　Tomi")
    assert CODES_PONCTUATION == {0x0003, 0x0004, 0x0006, 0x0007, 0x0008, 0x0009}


@pytest.mark.parametrize("car", list(".,:;?!"))
def test_chaque_ponctuation_emet_son_code(car):
    code = PONCTUATION[car]
    assert code in CODES_PONCTUATION
    assert encode_string(f"a{car}") == encode_string(f"a<{code:04X}>")


def test_balises_de_structure_ignore_la_ponctuation():
    c = balises_de_structure("a<0004>b<FF03><S8140><FF03>")
    assert c == {"<FF03>": 2, "<S8140>": 1}


def _eboot(tmp_path, orig, fr):
    texte = encode_string(orig.replace("[SP]", "　"))
    apres = bytes([0xAA, 0xBB, 0xCC, 0xDD]) * 4
    data = bytes(64) + texte + b"\xff\xff" + apres
    (tmp_path / "eboot.bin").write_bytes(data)
    entree = {"id": 0, "offset": 64, "data_size": len(texte), "slot_size": len(texte),
              "texte_orig": orig, "texte_fr": fr}
    (tmp_path / "e.json").write_text(json.dumps([entree]), encoding="utf-8")
    inject_eboot(str(tmp_path / "eboot.bin"), str(tmp_path / "e.json"),
                 str(tmp_path / "out.bin"), lambda m: None)
    return data, (tmp_path / "out.bin").read_bytes(), len(texte)


def test_la_troncature_garde_les_balises(tmp_path):
    orig = "Egg[SP]laid[SP]by[SP]a[SP]wildcat<0004><FF03>"
    fr = "Œuf pondu par un chat<0004><FF03>"
    taille = len(encode_string(orig.replace("[SP]", "　")))
    assert len(encode_string(fr)) == taille + 2  # le français déborde de 2 octets
    data, out, n = _eboot(tmp_path, orig, fr)
    slot = out[64:64 + n]
    assert slot.endswith(b"\x00\x04\xff\x03")
    assert out[64 + n:] == data[64 + n:]
    assert out[:64] == data[:64]
    assert len(out) == len(data)


def test_ajuster_identite_si_ca_tient():
    e = encode_string("ab<0004><FF03>")
    assert ajuster_au_slot(e, len(e)) == e
    assert ajuster_au_slot(e, len(e) + 10) == e


def test_ajuster_garde_les_balises_finales():
    e = encode_string("abcd<0004><FF03>")
    r = ajuster_au_slot(e, len(e) - 2)
    assert r == encode_string("abc<0004><FF03>")
    assert r.endswith(_u(0x0004, 0xFF03))


def test_ajuster_garde_une_balise_interne():
    e = encode_string("ab<FF03>cd")
    r = ajuster_au_slot(e, len(e) - 4)
    assert r == encode_string("ab<FF03>")


def test_ajuster_balises_seules_coupe_franche():
    e = _u(0x0004, 0xFF03, 0xFF11, 0x001E)
    r = ajuster_au_slot(e, 5)
    assert r == e[:4]
    assert len(r) <= 5 and len(r) % 2 == 0


@pytest.mark.parametrize("taille", range(0, 14))
def test_ajuster_resultat_pair_et_borne(taille):
    e = encode_string("abcdef<0004><FF03>")
    r = ajuster_au_slot(e, taille)
    assert len(r) <= taille and len(r) % 2 == 0


def test_dette_connue_des_balises_eboot():
    """Cliquet sur les traductions réelles (naïf : 662 ; verdict par couche ci-dessus).

    Plafonds à baisser, jamais à relever."""
    fichiers = sorted(glob.glob(os.path.join(DOSSIER_DECOUPE, "EBOOT_Part*.json")))
    if not fichiers:
        pytest.skip("traduction/EBOOT_decoupe absent")
    autre = fin = ff03 = depasse = 0
    for f in fichiers:
        with open(f, encoding="utf-8") as fh:
            entrees = json.load(fh)
        for e in entrees:
            orig, fr = e.get("texte_orig") or "", e.get("texte_fr") or ""
            if not fr or fr == orig:
                continue
            perdu = balises_de_structure(orig) - balises_de_structure(fr)
            if any(k != "<FF03>" for k in perdu):
                autre += 1
            if orig.endswith("<FF03>") and not fr.endswith("<FF03>"):
                fin += 1
            if perdu.get("<FF03>"):
                ff03 += 1
            if len(encode_string(fr.replace("[SP]", "　"))) > e["slot_size"]:
                depasse += 1
    assert autre <= 27
    assert fin <= 7
    assert ff03 <= 275
    assert depasse <= 3
