"""
Extraction des répliques de TM_EVE.BNP (contacts avec les démons) et F_BE.BNP
(répliques des Personas en combat) depuis les blocs décompressés.

Un message contient une ou plusieurs bulles :
    [codes] [E4][NULL][NULL] "Nom \\n  texte  \\n [E1][E2][E3] ...
(sans nom pour la narration). Seul le texte est traduit ; tout le reste est
recopié tel quel à l'encodage.

Un message peut aussi finir par un menu ([1208][n] puis une réponse par ligne,
jusqu'à [1109]) ou n'être qu'un libellé (nom d'une action de contact, terminé
par [E3]) : voir `zones_menu`.
"""
import json
import struct
from pathlib import Path

from p2is.core.bnp_blocs import lire_blocs, table_messages
from p2is.core.text import decode_text, text_to_bytes
from p2is.parsers.eboot_tables import texte_hexa

NL, E1, GUILL, E4 = 0x1101, 0x1106, 0x0022, 0x1431


def _unites(b: bytes) -> list:
    return list(struct.unpack(f"<{len(b) // 2}H", b[:len(b) // 2 * 2]))


def bulles(m: bytes) -> list:
    """Découpe un message en bulles : liste de (début, fin, nom) en unités u16.

    Une bulle va de la fin de l'en-tête [E4][NULL][NULL]"Nom\\n (ou de la fin de
    la bulle précédente) jusqu'au [E1] suivant, saut de ligne final exclu.
    """
    if len(m) % 2:
        return []
    u = _unites(m)
    res, cur = [], 0
    while True:
        try:
            e = u.index(E1, cur)
        except ValueError:
            break
        debut, nom = cur, ""
        for i in range(cur, e - 3):
            if u[i] == E4 and u[i + 1] == 0 and u[i + 2] == 0 and u[i + 3] == GUILL:
                if NL in u[i + 4:e]:
                    j = u.index(NL, i + 4)
                    debut, nom = j + 1, decode_text(m[(i + 4) * 2:j * 2])
        fin = e - 1 if e > debut and u[e - 1] == NL else e
        if fin > debut and any(0x20 < v < 0x7F for v in u[debut:fin]):
            res.append((debut, fin, nom))
        cur = e + 1
        while cur < len(u) and u[cur] in (0x1102, 0x1103):
            cur += 1
    return res


# Commandes placées devant une réponse (condition, valeur, icône) et leurs arguments
_AVANT_REPONSE = {0x1210: 1, 0x1211: 1, 0x1433: 3}


def zones_menu(m: bytes) -> list:
    """Textes d'un message situés après sa dernière bulle : (début, fin) en unités u16.

    Question d'un menu, réponses au choix, ou libellé seul. Les commandes placées
    devant une réponse ne font pas partie du texte.
    """
    if len(m) % 2:
        return []
    u = _unites(m)
    i = len(u) - u[::-1].index(E1) if E1 in u else 0
    while i and i < len(u) and u[i] in (0x1102, 0x1103):
        i += 1
    reste = u[i:]
    if 0x1109 in reste:
        fins = [k for k in range(i, len(u)) if u[k] == 0x1109]
        fin = fins[-1]
        if len(fins) > 1:  # nom seul, clos par [1109], avant la question
            i = fins[-2] + 1
            while u[i] in (0x1102, 0x1103):
                i += 1
    elif 0x1103 in reste:
        fin = u.index(0x1103, i)
    else:
        return []
    for k in range(i, fin - 3):
        if u[k] == E4 and u[k + 1] == 0 and u[k + 2] == 0 and u[k + 3] == GUILL and NL in u[k + 4:fin]:
            i = u.index(NL, k + 4) + 1
    brut = []
    if 0x1208 in u[i:fin]:
        j = u.index(0x1208, i)
        brut.append((i, j - 1 if j > i and u[j - 1] == NL else j))
        i = j + 2
    while i < fin:
        e = u.index(NL, i) if NL in u[i:fin] else fin
        brut.append((i, e))
        i = e + 1
    res = []
    for a, e in brut:
        while a < e and u[a] in _AVANT_REPONSE:
            a += 1 + _AVANT_REPONSE[u[a]]
        if any(0x41 <= v < 0x7B for v in u[a:e]):
            res.append((a, e))
    return res


def _texte(corps: bytes):
    """Texte d'une zone, ou None s'il ne se réencode pas à l'identique."""
    for t in (decode_text(corps), texte_hexa(corps)):
        if text_to_bytes(t) == corps:
            return t
    return None


def messages_tm_eve(d: bytes):
    """Pour chaque bloc de messages : (bloc, positions triées des messages)."""
    res = []
    for b in lire_blocs(d):
        if b["typ"] != 1:
            continue
        t = table_messages(b["data"])
        if t:
            res.append((b, sorted(set(t))))
    return res


def extraire_tm_eve(d: bytes) -> list:
    """Bulles de TM_EVE, avec leur texte anglais."""
    sortie = []
    for b, pos in messages_tm_eve(d):
        x = b["data"]
        for k, p in enumerate(pos):
            q = pos[k + 1] if k + 1 < len(pos) else len(x)
            m = x[p:q]
            for n, (deb, fin, nom) in enumerate(bulles(m)):
                corps = m[deb * 2:fin * 2]
                texte = _texte(corps)
                if texte is None:
                    continue  # pas représentable à l'identique : on n'y touche pas
                sortie.append({
                    "id": f"{b['pos']:x}:{p:x}:{n}",
                    "nom": nom,
                    "texte_orig": texte,
                    "texte_fr": "",
                })
            for n, (deb, fin) in enumerate(zones_menu(m)):
                corps = m[deb * 2:fin * 2]
                texte = _texte(corps)
                if texte is not None:
                    sortie.append({
                        "id": f"{b['pos']:x}:{p:x}:m{n}",
                        "nom": "",
                        "texte_orig": texte,
                        "texte_fr": "",
                    })
    return sortie


def extraire_f_be(d: bytes) -> list:
    """Répliques de F_BE : repérées par l'en-tête [E4][NULL][NULL]"Nom (pas de table)."""
    sortie = []
    for b in lire_blocs(d):
        if b["typ"] != 1:
            continue
        x = b["data"]
        u = _unites(x)
        i = 0
        while i < len(u) - 4:
            if u[i] == E4 and u[i + 1] == 0 and u[i + 2] == 0 and u[i + 3] == GUILL:
                j = i + 4
                while j < len(u) and u[j] != NL and j - i < 40:
                    j += 1
                k = j + 1
                while k < len(u) and u[k] != E1 and k - j < 400:
                    k += 1
                if j < len(u) and u[j] == NL and k < len(u) and u[k] == E1:
                    fin = k - 1 if u[k - 1] == NL else k
                    corps = x[(j + 1) * 2:fin * 2]
                    texte = decode_text(corps)
                    if corps and text_to_bytes(texte) == corps:
                        sortie.append({
                            "id": f"{b['pos']:x}:{(j + 1) * 2:x}",
                            "taille": len(corps),
                            "nom": decode_text(x[(i + 4) * 2:j * 2]),
                            "texte_orig": texte,
                            "texte_fr": "",
                        })
                    i = k
            i += 1
    return sortie


def scan_tm_eve(data: bytes, stem: str, out_dir: Path, log_fn=None) -> int:
    ent = extraire_tm_eve(data) if stem.lower() == "tm_eve" else extraire_f_be(data)
    out = Path(out_dir) / f"{stem.upper()}.json"
    out.write_text(json.dumps(ent, ensure_ascii=False, indent=2), encoding="utf-8")
    if log_fn:
        log_fn(f"  {stem.upper()} : {len(ent)} répliques", "info")
    return len(ent)
