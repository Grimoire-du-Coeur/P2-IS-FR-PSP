"""Conteneur PSMF (.pmf) des cinématiques PSP.

Un .pmf = un en-tête PSMF de 2048 octets, puis un flux MPEG-PS en packs de
2048 octets : vidéo H.264 (PES 0xE0), audio ATRAC3+ (PES 0xBD), et tous les
~2 secondes un paquet privé 0xBF qui liste la taille de chaque image du GOP.

Pour modifier l'image sans rien casser, on ne touche qu'aux octets du flux
H.264 et chaque unité d'accès (image) garde exactement sa taille d'origine :
en-tête PSMF, packs, PTS/DTS, audio et tables 0xBF restent identiques.
"""

import struct

PACK = 2048
NAL_AUD, NAL_SEI, NAL_SPS, NAL_PPS, NAL_IDR, NAL_FILLER = 9, 6, 7, 8, 5, 12


def payloads(data: bytes, sid: int):
    """(début, fin) de la charge utile de chaque PES du flux `sid`, dans l'ordre."""
    if data[:4] != b"PSMF":
        raise ValueError("pas un fichier PSMF")
    out = []
    for p in range(PACK, len(data), PACK):
        if data[p:p + 4] != b"\x00\x00\x01\xba":
            raise ValueError(f"pack MPEG-PS attendu à {p:#x}")
        j = p + 14 + (data[p + 13] & 7)
        while j < p + PACK and data[j:j + 3] == b"\x00\x00\x01":
            s = data[j + 3]
            ln = struct.unpack(">H", data[j + 4:j + 6])[0]
            if s == sid:
                debut = j + 9 + data[j + 8]  # en-tête PES MPEG-2
                out.append((debut, j + 6 + ln))
            j += 6 + ln
    return out


def video_es(data: bytes) -> bytes:
    return b"".join(data[a:b] for a, b in payloads(data, 0xE0))


def remplacer_video(data: bytes, es: bytes) -> bytes:
    """Réécrit le flux H.264 dans les mêmes paquets. `es` doit avoir la taille d'origine."""
    slots = payloads(data, 0xE0)
    if len(es) != sum(b - a for a, b in slots):
        raise ValueError("le nouveau flux vidéo n'a pas la taille d'origine")
    out, k = bytearray(data), 0
    for a, b in slots:
        out[a:b] = es[k:k + b - a]
        k += b - a
    return bytes(out)


def nals(es: bytes):
    """[(début du code de départ, type)] de chaque NAL d'un flux Annex B."""
    out, i = [], 0
    while True:
        j = es.find(b"\x00\x00\x01", i)
        if j < 0 or j + 3 >= len(es):
            return out
        debut = j - 1 if j > 0 and es[j - 1] == 0 else j
        out.append((debut, es[j + 3] & 0x1F))
        i = j + 3


def unites_acces(es: bytes):
    """Découpe le flux en unités d'accès (une par image), chacune ouverte par un AUD."""
    ns = nals(es)
    starts = [d for d, t in ns if t == NAL_AUD]
    if not starts or starts[0] != 0:
        raise ValueError("flux sans délimiteurs d'unité d'accès (AUD)")
    aus = []
    for k, d in enumerate(starts):
        f = starts[k + 1] if k + 1 < len(starts) else len(es)
        types = {t for dd, t in ns if d <= dd < f}
        aus.append({"debut": d, "fin": f, "sps": NAL_SPS in types})
    return aus


def gops(aus):
    """Groupes d'images décodables seuls : de chaque SPS au suivant."""
    out, cur = [], []
    for k, a in enumerate(aus):
        if a["sps"] and cur:
            out.append(cur)
            cur = []
        cur.append(k)
    out.append(cur)
    return out


def bourrer(au: bytes, taille: int) -> bytes:
    """Complète une unité d'accès jusqu'à `taille` octets.

    NAL de remplissage (type 12, ignoré par les décodeurs) si la place le permet,
    sinon octets nuls (trailing_zero_8bits, autorisés entre deux NAL).
    """
    manque = taille - len(au)
    if manque < 0:
        raise ValueError("unité d'accès trop grande")
    if manque >= 6:
        return au + b"\x00\x00\x01\x0c" + b"\xff" * (manque - 5) + b"\x80"
    return au + b"\x00" * manque
