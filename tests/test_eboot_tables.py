"""Tables de rumeurs de l'EBOOT : textes de taille libre, table de taille fixe."""
import json
import struct

import pytest

from p2is.core.text import text_to_bytes
from p2is.parsers import eboot_tables as T

# la table finit juste après son dernier texte, comme dans le jeu
ADR, FIN = 0x10, 0x10 + 88
TEXTES = ["The shop is[SP]closed.", "[1433][NULL][NULL][0020]Ramen", "Last one"]


@pytest.fixture
def eboot(monkeypatch):
    monkeypatch.setattr(T, "TABLES", {ADR: FIN})
    corps = [text_to_bytes(t) for t in TEXTES]
    offs, p = [], 4 + 4 * len(corps)
    for c in corps:
        offs.append(p)
        p += len(c)
    table = struct.pack(f"<{len(corps) + 1}I", len(corps), *offs) + b"".join(corps)
    return bytearray(b"\xaa" * ADR + table.ljust(FIN - ADR, b"\0") + b"\xbb" * 16)


def _entree(d, i, fr):
    return {"table": ADR, "index": i, "texte_orig": T.texte_hexa(T.lire_table(bytes(d), ADR)[i]),
            "texte_fr": fr}


def test_traduction_plus_longue_decale_les_suivantes(eboot):
    avant = T.lire_table(bytes(eboot), ADR)
    fr = "La boutique est fermée."
    # le dernier texte s'étend jusqu'au bout de la table : le raccourcir libère la place
    assert T.ecrire_tables(eboot, [_entree(eboot, 0, fr), _entree(eboot, 2, "Fin")]) == 2
    apres = T.lire_table(bytes(eboot), ADR)
    assert apres[0] == text_to_bytes(fr)
    assert apres[1] == avant[1]
    assert apres[2].startswith(text_to_bytes("Fin"))
    assert eboot[:ADR] == b"\xaa" * ADR and eboot[FIN:] == b"\xbb" * 16


def test_numero_d_icone_conserve(eboot):
    texte = T.texte_hexa(T.lire_table(bytes(eboot), ADR)[1])
    assert "[0020]" in texte
    assert text_to_bytes(texte) == text_to_bytes(TEXTES[1])


@pytest.mark.parametrize("fr", ["x" * 200, "Balise[NL][1433][NULL][NULL][0020] en trop"])
def test_refus_sans_rien_abimer(eboot, fr):
    avant, journal = bytes(eboot), []
    T.ecrire_tables(eboot, [_entree(eboot, 0, fr)], journal.append)
    assert journal
    assert T.lire_table(bytes(eboot), ADR) == T.lire_table(avant, ADR)


def test_fichier_absent(tmp_path, eboot):
    assert T.injecter_tables_eboot(eboot, tmp_path / "rien.json") == 0


def test_traductions_du_depot():
    from pathlib import Path
    f = Path(__file__).parent.parent / "traduction" / "EBOOT_tables.json"
    for e in json.loads(f.read_text(encoding="utf-8")):
        assert T.balises(e["texte_orig"]) == T.balises(e["texte_fr"]), e["texte_orig"]
