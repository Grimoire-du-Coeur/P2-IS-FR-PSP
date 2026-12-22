"""TM_EVE.BNP / F_BE.BNP : texte remplacé dans les blocs décompressés.

L'ancien encodeur écrivait dans le flux compressé et laissait passer des
balises de commande déplacées : l'interview de Maya (contact) plantait.
"""
import json
import os
import struct

import pytest

from p2is.core.bnp_blocs import (lire_blocs, reconstruire, rle_allonger, rle_compresser,
                                 rle_decompresser, table_messages)
from p2is.core.text import text_to_bytes
from p2is.encoders.tm_eve_encoder import encoder_f_be, encoder_tm_eve, valider
from p2is.parsers.tm_eve_parser import extraire_f_be, extraire_tm_eve

TR = os.path.join(os.path.dirname(__file__), "..", "traduction")
EN_TETE = b"\x31\x14\x00\x00\x00\x00"  # [E4][NULL][NULL]
FIN = text_to_bytes("\n[E1][E2][E3]")


def _bloc(num, data, place=None, typ=1):
    comp = rle_compresser(data) if typ == 1 else data
    tot = 12 + len(comp)
    place = tot if place == "juste" else place or ((tot + 0x7FF) & ~0x7FF)
    return struct.pack("<BBHII", 1, typ, num, tot, len(data)) + comp + bytes(place - tot)


def _message(nom, texte):
    return EN_TETE + text_to_bytes(f'"{nom}\n{texte}') + FIN


def _bloc_messages(messages):
    n = len(messages)
    table, corps, pos = [], b"", 4 + 4 * n
    for m in messages:
        table.append(pos + len(corps))
        corps += m
    return struct.pack(f"<I{n}I", n, *table) + corps


def _tm_eve(place=None):
    msgs = [_message("[120E][NULL]", "Hello[SP]there!"),
            _message("Maya", "[120B][0004][1107]Congratulations![1107]"),
            _message("[120E][NULL]", "Bye.")]
    return _bloc(0, bytes(0x40), typ=0) + _bloc(3, _bloc_messages(msgs), place)


def test_rle_aller_retour():
    for data in (b"", b"a", bytes(500), b"ab" * 300 + b"\x07" * 3 + b"xyz"):
        assert rle_decompresser(rle_compresser(data)) == data
    assert rle_compresser(bytes(10)) == b"\x87\x00"  # 10 zéros : une répétition


def test_reconstruire_sans_changement_est_identique():
    d = _tm_eve()
    assert reconstruire(d, {b["pos"]: b["data"] for b in lire_blocs(d) if b["typ"] == 1}) == d


def test_tm_eve_traduction_plus_longue_et_table_recalculee():
    d = _tm_eve()
    entrees = extraire_tm_eve(d)
    assert [e["texte_orig"] for e in entrees] == [
        "Hello[SP]there!", "[120B][0004][1107]Congratulations![1107]", "Bye."]
    entrees[0]["texte_fr"] = "Salut, toi! Ça va? On discute un peu?"
    entrees[1]["texte_fr"] = "[120B][0004][1107]Félicitations![1107]"
    out = encoder_tm_eve(d, entrees)
    assert len(out) == len(d)
    relu = extraire_tm_eve(out)
    assert [e["texte_orig"] for e in relu] == [
        "Salut,[SP]toi![SP]Ça[SP]va?[SP]On[SP]discute[SP]un[SP]peu?".replace("Ç", "[U+00C7]"),
        "[120B][0004][1107]F[U+011E]licitations![1107]", "Bye."]
    x = [b for b in lire_blocs(out) if b["typ"] == 1][0]["data"]
    assert len(table_messages(x)) == 3


def test_commande_deplacee_refusee():
    en = "[120B][0004][1107]Congratulations![1107]"
    assert valider(en, "[120B][0004][1107]Bravo![1107]") == []
    assert valider(en, "Bravo![120B][0004][1107][1107]") == []  # même ordre : accepté
    assert valider(en, "[1107]Bravo![120B][0004][1107]") != []
    assert valider(en, "[120B][0005][1107]Bravo![1107]") != []
    assert valider(en, "Bravo!") != []


def test_noms_mobiles_et_limites():
    en = "Hey,[SP][1113]![SP]Hello[SP][120E][NULL]."
    assert valider(en, "[120E][NULL], salut [1113]!") == []
    assert valider(en, "Salut [1113]!") != []
    assert valider("Hi.", "Une\ndeux\ntrois") == []
    assert valider("Hi.", "Une\ndeux\ntrois\nquatre") != []
    assert valider("Hi.", "x" * 47) != []
    assert valider("Hi.", "Il l’a dit") != []  # apostrophe typographique : hors police


def test_bloc_trop_gros_reste_en_anglais():
    d = _tm_eve(place="juste")  # aucune marge dans le bloc de messages
    entrees = extraire_tm_eve(d)
    entrees[0]["texte_fr"] = "Bonjour à toi, très longue phrase ici!"
    assert encoder_tm_eve(d, entrees) == d


def test_f_be_meme_taille():
    data = bytes(8) + _message("Maya", "Persona!") + bytes(8)
    d = _bloc(0, data)
    entrees = extraire_f_be(d)
    assert [e["texte_orig"] for e in entrees] == ["Persona!"]
    entrees[0]["texte_fr"] = "Go!"
    out = encoder_f_be(d, entrees)
    assert extraire_f_be(out)[0]["texte_orig"] == "Go![SP][SP][SP][SP][SP]"
    entrees[0]["texte_fr"] = "Persona, viens!"
    assert encoder_f_be(d, entrees) == d


@pytest.mark.parametrize("fichier", ["TM_EVE.json", "F_BE.json"])
def test_traductions_livrees_valides(fichier):
    chemin = os.path.join(TR, fichier)
    if not os.path.exists(chemin):
        pytest.skip("pas de traduction")
    erreurs = []
    for e in json.load(open(chemin, encoding="utf-8")):
        fr = e.get("texte_fr")
        if fr and fr != e["texte_orig"]:
            pb = valider(e["texte_orig"], fr)
            if pb:
                erreurs.append(f"{e['id']} : {', '.join(pb)}")
    assert not erreurs, f"{len(erreurs)} répliques refusées :\n" + "\n".join(erreurs[:30])

def test_rle_allonger_garde_le_contenu():
    data = b"ab" * 300 + bytes(40) + b"xyz" * 20
    comp = rle_compresser(data)
    for cible in (len(comp), len(comp) + 1, len(comp) + 37, len(comp) + 200):
        long = rle_allonger(comp, cible)
        assert len(long) == cible and rle_decompresser(long) == data
    with pytest.raises(ValueError):
        rle_allonger(comp, len(comp) - 1)


def test_bloc_plus_court_ne_rompt_pas_la_chaine():
    """Un bloc qui rétrécit garde sa taille : le bloc suivant reste à
    l'alignement de pos + taille (sinon lire_blocs, comme le jeu, s'arrête)."""
    gros = bytes(range(256)) * 12
    d = (_bloc(0, bytes(0x40), typ=0) + _bloc(3, gros, place="juste")
         + bytes((-(0x800 + 12 + len(rle_compresser(gros)))) % 0x800)
         + _bloc(5, b"suite" * 50))
    avant = lire_blocs(d)
    out = reconstruire(d, {avant[1]["pos"]: bytes(len(gros))})  # se compresse en presque rien
    apres = lire_blocs(out)
    assert [(b["pos"], b["num"]) for b in apres] == [(b["pos"], b["num"]) for b in avant]
    assert apres[1]["data"] == bytes(len(gros)) and apres[2]["data"] == b"suite" * 50


def test_menu_question_et_reponses():
    """Les menus de contact (question + réponses) sont extraits et traduits à part."""
    menu = EN_TETE + text_to_bytes('"[120E][NULL]\nWhat[SP]now?\n[1208][0002]Fight\nTalk\n[1109][E2][E3]')
    d = _bloc(0, bytes(0x40), typ=0) + _bloc(3, _bloc_messages([menu, _message("Maya", "Bye.")]))
    ent = extraire_tm_eve(d)
    menus = [e for e in ent if e["id"].rsplit(":", 1)[1].startswith("m")]
    assert "Fight" in "".join(e["texte_orig"] for e in menus)
    for e in menus:
        e["texte_fr"] = e["texte_orig"].replace("Fight", "Se battre").replace("Talk", "Parler")
    neuf = encoder_tm_eve(d, ent, lambda *a: None)
    neuf = neuf[0] if isinstance(neuf, tuple) else neuf
    relu = "".join(e["texte_orig"] for e in extraire_tm_eve(bytes(neuf)))
    assert "Se[SP]battre" in relu and "Parler" in relu and "Fight" not in relu
    assert "Bye." in relu
