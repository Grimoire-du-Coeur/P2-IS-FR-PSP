"""
Encodeur de TM_EVE.BNP (contacts avec les démons) et F_BE.BNP (répliques des
Personas en combat).

Le texte est remplacé dans les blocs DÉCOMPRESSÉS, puis chaque bloc est
recompressé à sa place (voir p2is.core.bnp_blocs). L'ancien encodeur écrivait
directement dans le flux compressé, réplique par réplique : une balise de
commande déplacée ou coupée ([120B], [120E], couleur [1432]…) suffisait à
faire planter le jeu (interview de Maya, entre autres).

TM_EVE : chaque bloc de messages a une table de pointeurs ; les messages
peuvent changer de taille, la table est recalculée. Le bloc recompressé doit
tenir dans sa place d'origine.
F_BE : pas de table ; chaque réplique garde sa taille (complétée par des
espaces si la traduction est plus courte).

Une traduction n'est injectée que si `valider` ne trouve rien à redire : mêmes
commandes dans le même ordre que l'anglais (seuls le nom du héros [1113] et
le nom du démon [120E][xxxx] peuvent changer de place), 3 lignes au plus,
pas de ligne trop longue, que des caractères de la police.
"""
import json
import struct
from pathlib import Path

from p2is.core.bnp_blocs import lire_blocs, reconstruire
from p2is.core.text import text_to_bytes
from p2is.parsers.tm_eve_parser import bulles, messages_tm_eve, zones_menu

SP, NL = 0x1120, 0x1101
LARGEUR_MIN = 46
LIGNES_MAX = 3
# Caractères accentués présents dans la police (via ACCENT_MAP ou directement)
ACCENTS = "éèêàâçÇîûôœùÉÀüÊÔÎë"
_CODES_ACCENTS = {struct.unpack("<H", text_to_bytes(c))[0] for c in ACCENTS}
# Commandes suivies d'arguments (nombre d'unités u16 à prendre avec elles)
_ARGS = {0x1431: 3, 0x1432: 3, 0x1433: 3, 0x120E: 1, 0x120B: 1, 0x120C: 1, 0x1205: 1}
_MOBILES = (0x1113, 0x120E)


def _unites(b: bytes) -> list:
    return list(struct.unpack(f"<{len(b) // 2}H", b))


def _est_texte(u: int) -> bool:
    return 0x20 <= u < 0x7F or u in (SP, NL) or u in _CODES_ACCENTS


def commandes(b: bytes) -> list:
    """Suite des commandes (balises et leurs arguments) d'un texte encodé."""
    u = _unites(b)
    res, i = [], 0
    while i < len(u):
        if _est_texte(u[i]):
            i += 1
            continue
        n = _ARGS.get(u[i], 0)
        res.append(tuple(u[i:i + 1 + n]))
        i += 1 + n
    return res


def _largeur(ligne: str) -> int:
    import re
    return len(re.sub(r"\[[^\]]*\]", "", ligne.replace("[SP]", " ")))


def valider(en: str, fr: str) -> list:
    """Problèmes qui empêchent d'injecter `fr` à la place de `en` (liste vide : OK)."""
    pb = []
    if not fr.strip():
        return ["vide"]
    try:
        b_en, b_fr = text_to_bytes(en), text_to_bytes(fr)
    except Exception as e:  # balise illisible
        return [f"encodage : {e}"]
    if len(b_fr) % 2:
        return ["octet isolé ([B_xx])"]
    en_unites = set(_unites(b_en))
    for u in _unites(b_fr):
        # un code présent dans l'anglais (symbole spécial) est permis
        if 0x7F <= u < 0x1100 and u not in _CODES_ACCENTS and u not in en_unites:
            pb.append(f"caractère hors police U+{u:04X}")
            break
    c_en, c_fr = commandes(b_en), commandes(b_fr)
    fixes_en = [c for c in c_en if c[0] not in _MOBILES]
    fixes_fr = [c for c in c_fr if c[0] not in _MOBILES]
    if fixes_en != fixes_fr:
        pb.append("commandes différentes de l'anglais")
    if sorted(c for c in c_en if c[0] in _MOBILES) != sorted(c for c in c_fr if c[0] in _MOBILES):
        pb.append("noms [1113]/[120E] différents de l'anglais")
    l_en, l_fr = en.split("\n"), fr.split("\n")
    if len(l_fr) > max(LIGNES_MAX, len(l_en)):
        pb.append(f"{len(l_fr)} lignes")
    lim = max(LARGEUR_MIN, max(_largeur(x) for x in l_en))
    if any(_largeur(x) > lim for x in l_fr):
        pb.append(f"ligne de plus de {lim} caractères")
    return pb


def _traductions(entries: list, log_fn=None) -> dict:
    """{id: octets FR} pour les entrées valides."""
    res, refus = {}, 0
    for e in entries:
        fr = e.get("texte_fr") or ""
        if not fr or fr == e["texte_orig"]:
            continue
        pb = valider(e["texte_orig"], fr)
        if pb:
            refus += 1
            if log_fn:
                log_fn(f"  ⚠ {e['id']} non injectée : {', '.join(pb)}", "warn")
            continue
        res[e["id"]] = text_to_bytes(fr)
    if log_fn and refus:
        log_fn(f"  {refus} répliques refusées (laissées en anglais)", "warn")
    return res


def _bloc_tm_eve(b: dict, positions: list, trad: dict, noms: dict):
    """Nouveau contenu du bloc, ou None si rien ne change."""
    x = b["data"]
    table_fin = positions[0]
    nouveau = bytearray(x[:table_fin])
    corresp, change = {}, False
    for k, p in enumerate(positions):
        q = positions[k + 1] if k + 1 < len(positions) else len(x)
        m = x[p:q]
        morceaux, cur = [], 0
        textes = [(deb, fin, str(n)) for n, (deb, fin, _nom) in enumerate(bulles(m))]
        textes += [(deb, fin, f"m{n}") for n, (deb, fin) in enumerate(zones_menu(m))]
        for deb, fin, n in textes:
            fr = trad.get(f"{b['pos']:x}:{p:x}:{n}")
            if fr is None:
                continue
            morceaux.append(m[cur:deb * 2])
            morceaux.append(fr)
            cur = fin * 2
            change = True
        morceaux.append(m[cur:])
        m2 = b"".join(morceaux)
        for ancien, neuf in noms.items():
            if ancien in m2:
                m2 = m2.replace(ancien, neuf)
                change = True
        corresp[p] = len(nouveau)
        nouveau += m2
    if not change:
        return None
    n = (table_fin - 4) // 4
    t = struct.unpack_from(f"<{n}I", x, 4)
    struct.pack_into(f"<{n}I", nouveau, 4, *[corresp[v] for v in t])
    return bytes(nouveau)


# Noms affichés en tête de bulle (après [E4][NULL][NULL]"), pour TM_EVE et F_BE
NOMS_TM_EVE = {
    "[SP]Relationship": "[SP]Relation",
    "Leo[SP]Mask[SP]1": "Masque[SP]Lion[SP]1",
    "Leo[SP]Mask[SP]2": "Masque[SP]Lion[SP]2",
    "Leo[SP]Mask[SP]3": "Masque[SP]Lion[SP]3",
    "Leo[SP]Mask[SP]Real": "Masque[SP]Lion",
    "Taurus[SP]Mask[SP]1": "Masque[SP]Taureau[SP]1",
    "Taurus[SP]Mask[SP]2": "Masque[SP]Taureau[SP]2",
    "Taurus[SP]Mask[SP]3": "Masque[SP]Taureau[SP]3",
    "Taurus[SP]Mask[SP]Real": "Masque[SP]Taureau",
    "Aquarius[SP]Mask[SP]1": "Masque[SP]Verseau[SP]1",
    "Aquarius[SP]Mask[SP]2": "Masque[SP]Verseau[SP]2",
    "Aquarius[SP]Mask[SP]3": "Masque[SP]Verseau[SP]3",
    "Aquarius[SP]Mask[SP]Real": "Masque[SP]Verseau",
    "Scorpio[SP]Mask[SP]1": "Masque[SP]Scorpion[SP]1",
    "Scorpio[SP]Mask[SP]2": "Masque[SP]Scorpion[SP]2",
    "Scorpio[SP]Mask[SP]3": "Masque[SP]Scorpion[SP]3",
    "Scorpio[SP]Mask[SP]Real": "Masque[SP]Scorpion",
    "Angel[SP]Joker": "Joker[SP]Ange",
    "Devil[SP]Joker": "Joker[SP]Démon",
    "Cerberus": "Cerbère",
    "Cursed[SP]Escort": "Escorte[SP]Maudite",
    "Cursed[SP]Taxi": "Taxi[SP]Maudit",
    "Dresser[SP]Hag": "Mégère[SP]à[SP]Commode",
    "Fuhrer": "Führer",
    "Great[SP]Father": "Père[SP]Suprême",
    "Hades": "Hadès",
    "Jumping[SP]Geezer": "Vieux[SP]Sauteur",
    "Lady[SP]Scorpio": "Dame[SP]Scorpion",
    "Metal[SP]Daddy": "Papa[SP]Métal",
    "Metal[SP]Mama": "Mama[SP]Métal",
    "Prince[SP]Taurus": "Prince[SP]Taureau",
    "Principal[SP]Hanya": "Proviseur[SP]Hanya",
    "Shadow[SP]Eikichi": "Ombre[SP]d'Eikichi",
    "Shadow[SP]Ginko": "Ombre[SP]de[SP]Ginko",
    "Shadow[SP]Maya": "Ombre[SP]de[SP]Maya",
    "Shadow[SP]Yukino": "Ombre[SP]de[SP]Yukino",
    "Shadow[SP][1113]": "Ombre[SP]de[SP][1113]",
    "Zombie[SP]DJ": "DJ[SP]Zombie",
    "Zombie[SP]Junkie": "Camelot[SP]Zombie",
    "Zombie[SP]Schoolgirl": "Lycéenne[SP]Zombie",
    "Zombie[SP]Soldier": "Soldat[SP]Zombie",
    "Venus": "Vénus",
    "Unknown[SP]voice": "Voix[SP]inconnue",
    "Reverse[SP]Apollo": "Apollo[SP]inversé",
    "Reverse[SP]Venus": "Vénus[SP]inversée",
    "Reverse[SP]Hades": "Hadès[SP]inversé",
    "Ginko[SP]&[SP]Shadow[SP]Ginko": "Ginko[SP]&[SP]son[SP]Ombre",
    "Eikichi[SP]&[SP]Shadow[SP]Eikichi": "Eikichi[SP]&[SP]son[SP]Ombre",
}


def _noms_octets(noms: dict) -> dict:
    g = b'\x31\x14\x00\x00\x00\x00"\x00'
    return {g + text_to_bytes(a) + b"\x01\x11": g + text_to_bytes(b) + b"\x01\x11"
            for a, b in noms.items()}


def encoder_tm_eve(d: bytes, entries: list, log_fn=None) -> bytes:
    trad = _traductions(entries, log_fn)
    noms = _noms_octets(NOMS_TM_EVE)
    nouveaux = {}
    for b, positions in messages_tm_eve(d):
        x2 = _bloc_tm_eve(b, positions, trad, noms)
        if x2 is not None:
            nouveaux[b["pos"]] = x2
    sortie = d
    for pos, x2 in nouveaux.items():  # bloc par bloc : un bloc trop gros reste en anglais
        try:
            sortie = reconstruire(sortie, {pos: x2})
        except ValueError as e:
            if log_fn:
                log_fn(f"  ✗ TM_EVE {e} : bloc laissé en anglais", "err")
    return sortie


def encoder_f_be(d: bytes, entries: list, log_fn=None) -> bytes:
    trad = _traductions(entries, log_fn)
    tailles = {e["id"]: e["taille"] for e in entries}
    noms = {e["id"]: e["nom"] for e in entries}
    par_bloc = {}
    for i, fr in trad.items():
        pos, off = (int(v, 16) for v in i.split(":"))
        if len(fr) > tailles[i]:
            if log_fn:
                log_fn(f"  ⚠ F_BE {i} trop longue ({len(fr)} > {tailles[i]} octets)", "warn")
            continue
        # Le nom, juste avant la réplique, peut prendre la place laissée libre par le texte
        en, neuf = (text_to_bytes(n) for n in (noms[i], NOMS_TM_EVE.get(noms[i], noms[i])))
        if len(neuf) + len(fr) > len(en) + tailles[i]:
            neuf = en
        saut = struct.pack("<H", NL)
        libre = len(en) + tailles[i] - len(neuf) - len(fr)
        par_bloc.setdefault(pos, []).append(
            (off - len(saut) - len(en), neuf + saut + fr + struct.pack("<H", SP) * (libre // 2)))
    nouveaux = {}
    for b in lire_blocs(d):
        if b["pos"] in par_bloc:
            x = bytearray(b["data"])
            for off, fr in par_bloc[b["pos"]]:
                x[off:off + len(fr)] = fr
            nouveaux[b["pos"]] = bytes(x)
    return reconstruire(d, nouveaux)


def encode_fbe_bnp_from_json(bin_path: str, json_path: str, log_fn=None, out_path: str = None) -> str:
    """Point d'entrée du pipeline (F_BE.BNP et TM_EVE.BNP)."""
    d = Path(bin_path).read_bytes()
    entries = json.loads(Path(json_path).read_text(encoding="utf-8"))
    if Path(bin_path).stem.lower() == "tm_eve":
        out = encoder_tm_eve(d, entries, log_fn)
    else:
        out = encoder_f_be(d, entries, log_fn)
    assert len(out) == len(d)
    dest = out_path or bin_path
    Path(dest).write_bytes(out)
    if log_fn:
        log_fn(f"  ✓ {Path(bin_path).name} encodé", "ok")
    return dest
