"""Cinématiques (.pmf) : lister, extraire, prévisualiser et remettre dans l'ISO.

Les cinématiques sont des fichiers à part dans l'ISO (PSP_GAME/USRDIR/pack/movie),
hors du CPK. Le sous-titrage (p2is.outils.soustitrer_cinematique) garde la taille
exacte de chaque fichier : on peut donc les réécrire sur place dans l'ISO.
"""
import io
import shutil
import subprocess
from pathlib import Path

import pycdlib

from p2is.core import pmf

DOSSIER_FILMS = "/PSP_GAME/USRDIR/pack/movie"
FPS = "30000/1001"


def _ouvrir(iso_path: str) -> pycdlib.PyCdlib:
    iso = pycdlib.PyCdlib()
    iso.open(iso_path)
    return iso


def lister_films(iso_path: str) -> list:
    """[{nom, taille, lba}] des .pmf de l'ISO, triés par nom."""
    iso = _ouvrir(iso_path)
    try:
        films = []
        for racine, _, fichiers in iso.walk(iso_path=DOSSIER_FILMS):
            for f in fichiers:
                if f.lower().endswith(".pmf"):
                    rec = iso.get_record(iso_path=f"{racine}/{f}")
                    films.append({"nom": Path(f).stem, "taille": rec.get_data_length(), "lba": rec.extent_location()})
        return sorted(films, key=lambda f: f["nom"])
    finally:
        iso.close()


def extraire_films(iso_path: str, dest: Path, log=print) -> list:
    """Copie chaque .pmf de l'ISO dans `dest` (une seule fois)."""
    dest.mkdir(parents=True, exist_ok=True)
    iso = _ouvrir(iso_path)
    noms = []
    try:
        for f in lister_films(iso_path):
            cible = dest / f"{f['nom']}.pmf"
            if not cible.exists():
                with open(cible, "wb") as out:
                    iso.get_file_from_iso_fp(out, iso_path=f"{DOSSIER_FILMS}/{f['nom']}.pmf")
                log(f"  {cible.name} extrait ({f['taille'] // 1024} Ko)")
            noms.append(f["nom"])
    finally:
        iso.close()
    return noms


def apercu_mp4(pmf_path: Path, mp4_path: Path) -> Path:
    """Vidéo seule (H.264 recopié sans réencodage) lisible par le navigateur.

    L'audio des .pmf est en ATRAC3+, que FFmpeg ne sait pas lire dans ce
    conteneur : l'aperçu est muet, mais les horodatages sont ceux du jeu."""
    if mp4_path.exists() and mp4_path.stat().st_mtime >= pmf_path.stat().st_mtime:
        return mp4_path
    es = pmf.video_es(pmf_path.read_bytes())
    mp4_path.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-r", FPS, "-f", "h264", "-i", "-", "-c:v", "copy",
         "-movflags", "+faststart", str(mp4_path)],
        input=es, capture_output=True,
    )
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode(errors="replace"))
    return mp4_path


def ffmpeg_disponible() -> bool:
    return shutil.which("ffmpeg") is not None


def remplacer_dans_iso(iso_base: str, iso_sortie: str, films: dict, log=print) -> list:
    """Copie `iso_base` vers `iso_sortie` et y réécrit sur place chaque film
    {nom: chemin du .pmf}. Chaque film doit avoir la taille de l'original."""
    places = {f["nom"]: f for f in lister_films(iso_base)}
    for nom, chemin in films.items():
        if nom not in places:
            raise ValueError(f"{nom}.pmf absent de l'ISO de base")
        if Path(chemin).stat().st_size != places[nom]["taille"]:
            raise ValueError(f"{nom}.pmf n'a pas la taille de l'original : il ne peut pas être remis sur place")
    if Path(iso_base).resolve() != Path(iso_sortie).resolve():
        log(f"Copie de l'ISO de base vers {iso_sortie}…")
        shutil.copyfile(iso_base, iso_sortie)
    with open(iso_sortie, "r+b") as iso:
        for nom, chemin in films.items():
            iso.seek(places[nom]["lba"] * 2048)
            iso.write(Path(chemin).read_bytes())
            log(f"  {nom}.pmf remplacé")
    return sorted(films)


def lire_film_iso(iso_path: str, nom: str) -> bytes:
    iso = _ouvrir(iso_path)
    try:
        buf = io.BytesIO()
        iso.get_file_from_iso_fp(buf, iso_path=f"{DOSSIER_FILMS}/{nom}.pmf")
        return buf.getvalue()
    finally:
        iso.close()
