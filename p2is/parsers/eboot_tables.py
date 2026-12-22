"""
Tables de textes de l'EBOOT (rumeurs) et petits messages de fouille.

Ces textes sont codés comme les dialogues (u16 little-endian), pas comme les
menus (big-endian) : extract_eboot ne les voit pas et ils restaient en anglais.

Une table = [u32 n][u32 offsets]*n puis les textes, offsets comptés depuis le
début de la table. Le jeu passe toujours par les offsets : les textes peuvent
donc changer de taille tant que l'ensemble tient dans la place d'origine.
Les messages isolés gardent leur place et leur taille (complétés par des espaces).

Fichier : traduction/EBOOT_tables.json
  {"table": adresse, "index": n, "texte_orig", "texte_fr"}       texte d'une table
  {"offset": adresse, "taille": mots, "texte_orig", "texte_fr"}  message isolé
"""

import json
import struct
from pathlib import Path

from p2is.core.text import text_to_bytes
from p2is.parsers.messages_parser import appliquer_messages, balises, decoder

# adresse : fin de la zone de textes
TABLES = {
    0x47EE30: 0x483398,  # démons qui répandent une rumeur
    0x483674: 0x488716,  # colporteurs et témoins
    0x489710: 0x489EE2,  # détails des rumeurs connues
    0x489F24: 0x48A64E,  # liste des rumeurs connues
}


def lire_table(d: bytes, adresse: int) -> list:
    """Textes bruts (octets) d'une table, dans l'ordre des index."""
    fin = TABLES[adresse] - adresse
    n = struct.unpack_from("<I", d, adresse)[0]
    offs = struct.unpack_from(f"<{n}I", d, adresse + 4) + (fin,)
    if offs[0] != 4 + 4 * n or list(offs) != sorted(offs):
        raise ValueError(f"table de textes introuvable en 0x{adresse:X}")
    return [d[adresse + a:adresse + b] for a, b in zip(offs, offs[1:])]


def texte_hexa(b: bytes) -> str:
    """Texte lisible ; le numéro d'icône ([1433] + 3 arguments) reste en hexadécimal."""
    v, out, i = struct.unpack(f"<{len(b) // 2}H", b), [], 0
    while i < len(v):
        if v[i] == 0x1433:
            out.append("[1433][NULL][NULL]" + f"[{v[i + 3]:04X}]")
            i += 4
        else:
            # 0x20 est toujours un argument : l'espace du texte est 0x1120
            out.append("[0020]" if v[i] == 0x20 else decoder(v[i:i + 1]))
            i += 1
    return "".join(out)


def ecrire_tables(data: bytearray, entrees: list, log=print) -> int:
    """Pose les traductions dans l'EBOOT ; renvoie le nombre de textes posés."""
    n = 0
    for adresse, fin in TABLES.items():
        fr = {e["index"]: e for e in entrees if e.get("table") == adresse and e.get("texte_fr")}
        if not fr:
            continue
        textes = lire_table(bytes(data), adresse)
        poses = 0
        for i, e in fr.items():
            if i >= len(textes) or texte_hexa(textes[i]) != e["texte_orig"]:
                log(f"WARNING: rumeur 0x{adresse:X}/{i} : l'anglais ne correspond pas, ignorée.")
            elif balises(e["texte_orig"]) != balises(e["texte_fr"]):
                log(f"WARNING: rumeur 0x{adresse:X}/{i} : balises différentes de l'anglais, ignorée.")
            else:
                textes[i] = text_to_bytes(e["texte_fr"])
                poses += 1
        entete, corps = 4 + 4 * len(textes), b"".join(textes)
        if entete + len(corps) > fin - adresse:
            log(f"WARNING: table 0x{adresse:X} trop longue de "
                f"{(entete + len(corps) - fin + adresse) // 2} caractères, laissée en anglais.")
            continue
        offs, p = [], entete
        for t in textes:
            offs.append(p)
            p += len(t)
        neuf = struct.pack(f"<{len(textes) + 1}I", len(textes), *offs) + corps
        data[adresse:fin] = neuf.ljust(fin - adresse, b"\0")
        n += poses
    seuls = [e for e in entrees if "offset" in e and e.get("texte_fr")]
    if seuls:
        orig = bytes(data)
        neuf = appliquer_messages(orig, orig, seuls, lambda m, _n="": log(m), "EBOOT")
        data[:] = neuf
        n += len(seuls)
    return n


def injecter_tables_eboot(data: bytearray, chemin, log=print) -> int:
    chemin = Path(chemin)
    if not chemin.exists():
        return 0
    n = ecrire_tables(data, json.loads(chemin.read_text(encoding="utf-8")), log)
    log(f"Rumeurs et messages de l'EBOOT : {n} textes")
    return n
