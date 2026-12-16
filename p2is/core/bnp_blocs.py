"""
Conteneurs « 01 01 » (TM_EVE.BNP, F_BE.BNP) : une suite de blocs alignés sur
0x800 octets, sans table d'index (le jeu les lit dans l'ordre).

  bloc = u8 1 | u8 type (0 = brut, 1 = compressé) | u16 numéro
         | u32 taille totale (en-tête de 12 octets compris)
         | u32 taille décompressée | données

Compression (RLE, différente du LZ des conteneurs « 01 02 ») :
  octet c < 0x80  -> c+1 octets littéraux suivent ;
  octet c >= 0x80 -> l'octet suivant, répété (c & 0x7F) + 3 fois.

Le texte se trouve dans les blocs compressés. On ne le modifie JAMAIS dans le
flux compressé : une copie LZ plus loin peut pointer sur les octets changés,
et tout ce qui suit (texte et code) serait abîmé, d'où des plantages. On
décompresse le bloc, on remplace le texte, on recompresse, et le bloc garde sa
place dans le fichier (la taille du fichier ne change pas).
"""

import struct


def rle_decompresser(src: bytes) -> bytes:
    out = bytearray()
    pos = 0
    while pos < len(src):
        c = src[pos]
        if c < 0x80:
            out += src[pos + 1:pos + 2 + c]
            pos += c + 2
        else:
            out += bytes([src[pos + 1]]) * ((c & 0x7F) + 3)
            pos += 2
    return bytes(out)


def rle_compresser(data: bytes) -> bytes:
    """Répétitions de 3 à 130 octets, le reste en littéraux (128 au plus)."""
    out = bytearray()
    lit = bytearray()

    def vider():
        for k in range(0, len(lit), 128):
            morceau = lit[k:k + 128]
            out.append(len(morceau) - 1)
            out.extend(morceau)
        lit.clear()

    i, n = 0, len(data)
    while i < n:
        j = i
        while j < n and j - i < 130 and data[j] == data[i]:
            j += 1
        if j - i >= 3:
            vider()
            out += bytes([0x80 | (j - i - 3), data[i]])
            i = j
        else:
            lit.append(data[i])
            i += 1
    vider()
    return bytes(out)

ENTETE = 12
ALIGN = 0x800


def lire_blocs(d: bytes) -> list:
    """Liste des blocs : dict(pos, typ, num, tot, ds, place, data décompressée)."""
    res, pos = [], 0
    while pos + ENTETE <= len(d):
        un, typ, num, tot, ds = struct.unpack_from("<BBHII", d, pos)
        if un != 1 or typ not in (0, 1) or tot < ENTETE or pos + tot > len(d):
            break
        brut = d[pos + ENTETE:pos + tot]
        data = rle_decompresser(brut) if typ == 1 else brut
        suivant = (pos + tot + ALIGN - 1) & ~(ALIGN - 1)
        res.append(dict(pos=pos, typ=typ, num=num, tot=tot, ds=ds,
                        place=min(suivant, len(d)) - pos, data=data))
        pos = suivant
    return res


def reconstruire(d: bytes, nouveaux: dict) -> bytes:
    """Recompresse les blocs de `nouveaux` ({pos: données décompressées}).

    Chaque bloc reste à sa position : sa version compressée doit tenir dans la
    place qu'occupait l'ancien (jusqu'au bloc suivant), sinon ValueError.
    """
    out = bytearray(d)
    for b in lire_blocs(d):
        if b["pos"] not in nouveaux:
            continue
        if b["typ"] != 1:
            raise ValueError(f"bloc 0x{b['pos']:x} non compressé")
        data = nouveaux[b["pos"]]
        comp = rle_compresser(data)
        if rle_decompresser(comp) != data:
            raise ValueError(f"bloc 0x{b['pos']:x} : recompression incorrecte")
        tot = ENTETE + len(comp)
        if tot > b["place"]:
            raise ValueError(
                f"bloc 0x{b['pos']:x} : {tot} octets compressés > place {b['place']}")
        p = b["pos"]
        out[p:p + b["place"]] = (struct.pack("<BBHII", 1, 1, b["num"], tot, len(data))
                                 + comp + bytes(b["place"] - tot))
    return bytes(out)


def table_messages(data: bytes):
    """Table de pointeurs d'un bloc de messages, ou None.

    Format : u32 (nombre ou octets de remplissage), puis un u32 par message
    (position du message dans le bloc) ; le premier message suit la table.
    """
    if len(data) < 8:
        return None
    premier = struct.unpack_from("<I", data, 4)[0]
    if premier < 8 or premier > len(data) or (premier - 4) % 4:
        return None
    n = (premier - 4) // 4
    t = list(struct.unpack_from(f"<{n}I", data, 4))
    if any(v < premier or v > len(data) or v % 2 for v in t):
        return None
    return t
