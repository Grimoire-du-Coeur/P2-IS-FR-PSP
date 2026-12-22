"""Conteneur PSMF des cinématiques : découpe du flux H.264 et réécriture à l'identique."""
import struct

import pytest

from p2is.core import pmf

AUD = b"\x00\x00\x00\x01\x09\x10"
SPS = b"\x00\x00\x00\x01\x67\x4d\x40\x15"
IDR = b"\x00\x00\x01\x65\x88\x84"
P = b"\x00\x00\x01\x41\x9a\x02"


def _pack(sid, charge):
    """Un pack MPEG-PS de 2048 octets contenant un seul PES (en-tête PES sans PTS)."""
    pes = b"\x81\x00\x00" + charge
    corps = b"\x00\x00\x01\xba" + bytes(9) + b"\xf8" + b"\x00\x00\x01" + bytes([sid]) + struct.pack(">H", len(pes)) + pes
    reste = pmf.PACK - len(corps)
    bourrage = b"\x00\x00\x01\xbe" + struct.pack(">H", reste - 6) + b"\xff" * (reste - 6)
    return corps + bourrage


def _psmf(es_parts):
    return b"PSMF0015" + bytes(pmf.PACK - 8) + b"".join(_pack(0xE0, p) for p in es_parts) + _pack(0xBD, b"\x00" * 10)


ES = AUD + SPS + IDR + AUD + P + AUD + P + AUD + SPS + IDR + AUD + P


def test_unites_et_gops():
    aus = pmf.unites_acces(ES)
    assert len(aus) == 5
    assert [a["sps"] for a in aus] == [True, False, False, True, False]
    assert pmf.gops(aus) == [[0, 1, 2], [3, 4]]


def test_video_es_et_reecriture_identique():
    data = _psmf([ES[:20], ES[20:]])
    assert pmf.video_es(data) == ES
    assert pmf.remplacer_video(data, ES) == data
    autre = bytes(len(ES))
    nouveau = pmf.remplacer_video(data, autre)
    assert len(nouveau) == len(data)
    assert pmf.video_es(nouveau) == autre
    assert nouveau[:pmf.PACK] == data[:pmf.PACK]  # en-tête PSMF intact


def test_reecriture_refuse_une_autre_taille():
    with pytest.raises(ValueError):
        pmf.remplacer_video(_psmf([ES]), ES + b"\x00")


@pytest.mark.parametrize("manque", [0, 1, 5, 6, 40])
def test_bourrer_taille_exacte(manque):
    au = AUD + P
    plein = pmf.bourrer(au, len(au) + manque)
    assert len(plein) == len(au) + manque
    assert plein.startswith(au)
    types = [t for _, t in pmf.nals(plein)]
    assert types[:2] == [pmf.NAL_AUD, 1]
    assert set(types[2:]) <= {pmf.NAL_FILLER}


def test_bourrer_refuse_trop_grand():
    with pytest.raises(ValueError):
        pmf.bourrer(AUD + P, 3)


def test_sous_titres_dans_la_zone_visible():
    """Le jeu coupe le haut et le bas des vidéos 4:3 : le texte doit rester au-dessus."""
    from p2is.outils.soustitrer_cinematique import marge_basse
    assert marge_basse(320, 240) >= 30 + 8  # 30 lignes coupées en bas
    assert marge_basse(480, 272) == 272 // 24  # plein écran : rien n'est coupé
