"""Incruste des sous-titres français dans une cinématique PSP (.pmf).

    py -m p2is.outils.soustitrer_cinematique traduction/cinematiques/F0157.json \\
        F0157_original.pmf F0157_fr.pmf

Étapes :
1. décode toute la vidéo (ffmpeg) et y incruste les sous-titres (libass) ;
2. réencode avec x264 seulement les GOP où un sous-titre apparaît, avec les
   réglages du flux d'origine (Main 2.1, CABAC, 1 référence, sans B-frames) ;
3. chaque image réencodée doit tenir dans la taille de l'image d'origine : si
   elle dépasse, on augmente son QP et on recommence ; puis on la complète
   jusqu'à la taille exacte (voir p2is.core.pmf.bourrer) ;
4. réécrit le flux dans les mêmes paquets : le fichier garde sa taille, son
   en-tête PSMF, son audio et ses horodatages. Il remplace l'original en place
   dans l'ISO.

Nécessite ffmpeg (avec libx264 et libass) dans le PATH.
"""

import json
import os
import subprocess
import sys
import tempfile

from p2is.core import pmf

FPS_NUM, FPS_DEN = 30000, 1001
QP_DEPART, QP_MAX, ESSAIS = 20, 51, 20
# Les cinématiques sont en 15 images/s doublées : une image complète, puis une
# copie presque identique codée sur quelques dizaines d'octets. On garde ce rythme.
GRANDE = 4000  # octets : au-dessus, image complète ; en dessous, quasi-copie
COPIE = 400  # octets : en dessous, on encode une copie exacte de l'image précédente
QP_GRANDE, QP_PETITE = 12, 40


# Le jeu étale la vidéo sur la largeur de l'écran (480x272) et coupe ce qui dépasse
# en haut et en bas : sur 320x240, seules les 181 lignes du milieu sont visibles.
ECRAN_L, ECRAN_H = 480, 272


def marge_basse(largeur: int, hauteur: int) -> int:
    """Distance entre le bas de l'image et le bas du texte, pour qu'il reste à l'écran."""
    coupe = max(0, hauteur - largeur * ECRAN_H // ECRAN_L)
    return (coupe + 1) // 2 + hauteur // 24


def _ts(t: float) -> str:
    h, r = divmod(t, 3600)
    m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def ecrire_ass(subs, chemin, largeur, hauteur):
    taille = max(12, hauteur // 15)
    lignes = [
        "[Script Info]", "ScriptType: v4.00+",
        f"PlayResX: {largeur}", f"PlayResY: {hauteur}", "WrapStyle: 2", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, "
        "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV",
        f"Style: Default,Arial,{taille},&H00FFFFFF,&H00000000,&H80000000,-1,1,1.5,0.5,2,8,8,{marge_basse(largeur, hauteur)}",
        "", "[Events]", "Format: Layer, Start, End, Style, Text",
    ]
    for s in subs:
        txt = s["fr"].replace("\n", "\\N")
        lignes.append(f"Dialogue: 0,{_ts(s['debut'])},{_ts(s['fin'])},Default,{txt}")
    with open(chemin, "w", encoding="utf-8") as f:
        f.write("\n".join(lignes) + "\n")


def _ffmpeg(*args, entree=None):
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", *args], input=entree, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode(errors="replace"))
    return r.stdout


def decoder_avec_sous_titres(es, ass, largeur, hauteur, tmp):
    src = os.path.join(tmp, "orig.h264")
    with open(src, "wb") as f:
        f.write(es)
    # libass lit un chemin dans le filtre : on se place dans le dossier pour éviter « C:\ »
    vf = f"subtitles={os.path.basename(ass)}"
    out = subprocess.run(
        ["ffmpeg", "-v", "error", "-r", f"{FPS_NUM}/{FPS_DEN}", "-f", "h264", "-i", "orig.h264",
         "-vf", vf, "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"],
        cwd=tmp, capture_output=True,
    )
    if out.returncode != 0:
        raise RuntimeError(out.stderr.decode(errors="replace"))
    t = largeur * hauteur * 3 // 2
    return [out.stdout[i:i + t] for i in range(0, len(out.stdout), t)]


def encoder_gop(images, qps, largeur, hauteur, tmp):
    """Encode une suite d'images (un GOP : une IDR puis des P) avec un QP par image."""
    qpfile = os.path.join(tmp, "qp.txt")
    with open(qpfile, "w") as f:
        for k, q in enumerate(qps):
            f.write(f"{k} {'I' if k == 0 else 'P'} {q}\n")
    n = len(images)
    params = ":".join([
        f"keyint={n + 1}", f"min-keyint={n + 1}", "scenecut=0", "bframes=0", "ref=1",
        "cabac=1", "8x8dct=0", "aud=1", "weightp=0", "repeat-headers=1", "aq-mode=0", "psy=0", "deadzone-inter=32", "deadzone-intra=32",
        f"qpfile={os.path.basename(qpfile)}",
    ])
    es = subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{largeur}x{hauteur}",
         "-r", f"{FPS_NUM}/{FPS_DEN}", "-i", "-", "-c:v", "libx264", "-profile:v", "main", "-level", "2.1",
         "-qp", str(QP_DEPART), "-x264-params", params, "-bsf:v", "filter_units=remove_types=6",
         "-f", "h264", "-"],
        input=b"".join(images), cwd=tmp, capture_output=True,
    )
    if es.returncode != 0:
        raise RuntimeError(es.stderr.decode(errors="replace"))
    aus = pmf.unites_acces(es.stdout)
    if len(aus) != n:
        raise RuntimeError(f"x264 a produit {len(aus)} images au lieu de {n}")
    return [es.stdout[a["debut"]:a["fin"]] for a in aus]


def decoder_es(es, largeur, hauteur):
    brut = _ffmpeg("-f", "h264", "-i", "-", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-", entree=es)
    t = largeur * hauteur * 3 // 2
    return [brut[i:i + t] for i in range(0, len(brut), t)]


def reencoder_gop(images, budgets, largeur, hauteur, tmp):
    """Réencode un GOP en faisant tenir chaque image dans son budget d'octets.

    Les répétitions (budget < COPIE) reçoivent comme source la reconstruction de
    l'image précédente telle que x264 vient de la coder : source et référence sont
    alors identiques, et x264 code « rien n'a changé » en quelques octets. Comme
    chaque passe peut modifier ces reconstructions, on recommence jusqu'à ce que
    tout tienne."""
    images = list(images)
    copies = [k for k in range(1, len(images)) if budgets[k] < COPIE]
    for k in copies:
        images[k] = images[k - 1]
    qps = [QP_GRANDE if b >= GRANDE else QP_MAX if b < COPIE else QP_PETITE for b in budgets]
    for _ in range(ESSAIS):
        aus = encoder_gop(images, qps, largeur, hauteur, tmp)
        trop = [k for k, (a, b) in enumerate(zip(aus, budgets)) if len(a) > b]
        if not trop:
            return aus, qps
        recon = decoder_es(b"".join(aus), largeur, hauteur)
        for k in copies:
            images[k] = recon[k - 1]
        for k in trop:
            if k in copies:
                continue  # réglé par la nouvelle source à la passe suivante
            ratio = len(aus[k]) / budgets[k]
            qps[k] = min(QP_MAX, qps[k] + (6 if ratio > 2 else 3 if ratio > 1.3 else 1))
    detail = [(k, len(aus[k]), budgets[k], qps[k]) for k in trop[:5]]
    raise RuntimeError(f"impossible de tenir dans les tailles d'origine (image, taille, budget, qp) : {detail}")


def caler_sur_grandes_images(subs, budgets, fps):
    """Fait apparaître et disparaître chaque sous-titre sur une image complète.

    Un changement de texte sur une quasi-copie coûterait des octets qu'elle n'a
    pas ; l'écart est d'une image au plus (33 ms)."""
    grandes = [k for k, b in enumerate(budgets) if b >= GRANDE]

    def caler(t):
        k = min(grandes, key=lambda g: abs(g - t * fps))
        return (k - 0.3) / fps  # l'image k est incluse, la précédente non

    return [dict(s, debut=caler(s["debut"]), fin=caler(s["fin"])) for s in subs]


def soustitrer(json_path, pmf_in, pmf_out, log=print):
    cfg = json.load(open(json_path, encoding="utf-8"))
    subs = cfg["sous_titres"]
    data = open(pmf_in, "rb").read()
    es = pmf.video_es(data)
    aus = pmf.unites_acces(es)
    # Dimensions dans l'en-tête PSMF, en macroblocs de 16 pixels
    largeur, hauteur = data[0x8E] * 16, data[0x8F] * 16
    fps = FPS_NUM / FPS_DEN
    subs = caler_sur_grandes_images(subs, [a["fin"] - a["debut"] for a in aus], fps)

    with tempfile.TemporaryDirectory() as tmp:
        ass = os.path.join(tmp, "st.ass")
        ecrire_ass(subs, ass, largeur, hauteur)
        images = decoder_avec_sous_titres(es, ass, largeur, hauteur, tmp)
        if len(images) != len(aus):
            raise RuntimeError(f"{len(images)} images décodées pour {len(aus)} unités d'accès")

        a_refaire = [
            g for g in pmf.gops(aus)
            if any(s["debut"] - 0.1 <= (k + 1) / fps and k / fps <= s["fin"] + 0.1 for s in subs for k in (g[0], g[-1]))
            or any(g[0] / fps <= s["debut"] <= (g[-1] + 1) / fps for s in subs)
        ]
        nouveau = bytearray(es)
        for n, g in enumerate(a_refaire, 1):
            budgets = [aus[k]["fin"] - aus[k]["debut"] for k in g]
            neuves, qps = reencoder_gop([images[k] for k in g], budgets, largeur, hauteur, tmp)
            for k, au, b in zip(g, neuves, budgets):
                nouveau[aus[k]["debut"]:aus[k]["fin"]] = pmf.bourrer(au, b)
            log(f"  GOP {n}/{len(a_refaire)} : images {g[0]}-{g[-1]}, QP {min(qps)}-{max(qps)}")

    out = pmf.remplacer_video(data, bytes(nouveau))
    with open(pmf_out, "wb") as f:
        f.write(out)
    log(f"{pmf_out} : {len(a_refaire)} GOP réencodés, taille identique ({len(out)} octets)")
    return out


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    soustitrer(*sys.argv[1:4])
