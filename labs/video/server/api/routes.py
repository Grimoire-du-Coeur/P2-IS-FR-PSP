"""API de l'atelier vidéo : sous-titrer les cinématiques (.pmf) du jeu."""
import os
import threading
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from labs.video.server.core import sous_titres, video
from p2is.outils.soustitrer_cinematique import soustitrer

router = APIRouter()

REPO_CINEMATIQUES = Path(__file__).resolve().parents[4] / "traduction" / "cinematiques"
_verrou = threading.Lock()  # un seul encodage FFmpeg à la fois


def _films(travail: str) -> Path:
    return Path(travail) / "films"


def _films_fr(travail: str) -> Path:
    return Path(travail) / "films_fr"


def _apercus(travail: str) -> Path:
    return Path(travail) / "apercus"


def _nom_valide(nom: str) -> str:
    if not nom.replace("_", "").isalnum():
        raise HTTPException(400, f"Nom de film invalide : {nom}")
    return nom


class Projet(BaseModel):
    iso_path: str = ""
    work_dir: str


class BrowseRequest(BaseModel):
    type: str
    ext: str = ""


@router.post("/browse")
def browse(req: BrowseRequest):
    import tkinter as tk
    from tkinter import filedialog
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    if req.type == "dir":
        path = filedialog.askdirectory()
    else:
        ft = [(f"{req.ext} files", f"*{req.ext}")] if req.ext else [("All files", "*.*")]
        path = filedialog.askopenfilename(filetypes=ft)
    root.destroy()
    return {"path": path.replace("/", "\\")}


class OpenFolderRequest(BaseModel):
    path: str


@router.post("/open-folder")
def open_folder(req: OpenFolderRequest):
    if not os.path.isdir(req.path):
        raise HTTPException(404, "Dossier introuvable.")
    os.startfile(req.path)
    return {"status": "ok"}


@router.post("/films")
def films(req: Projet):
    """État de chaque cinématique : extraite ? sous-titres ? version FR ?"""
    dossier = _films(req.work_dir)
    if not dossier.is_dir():
        return {"ffmpeg": video.ffmpeg_disponible(), "films": []}
    out = []
    for pmf_path in sorted(dossier.glob("*.pmf")):
        nom = pmf_path.stem
        json_path = REPO_CINEMATIQUES / f"{nom}.json"
        nb = len(sous_titres.lire(REPO_CINEMATIQUES, nom)["sous_titres"]) if json_path.exists() else 0
        out.append({
            "nom": nom,
            "taille": pmf_path.stat().st_size,
            "sous_titres": nb,
            "fr": (_films_fr(req.work_dir) / f"{nom}.pmf").exists(),
        })
    return {"ffmpeg": video.ffmpeg_disponible(), "films": out}


@router.post("/extraire")
def extraire(req: Projet):
    if not os.path.isfile(req.iso_path):
        raise HTTPException(404, "ISO introuvable.")
    journal = []
    noms = video.extraire_films(req.iso_path, _films(req.work_dir), log=journal.append)
    return {"status": "ok", "msg": f"{len(noms)} cinématique(s) dans {_films(req.work_dir)}", "journal": journal}


@router.get("/apercu/{nom}")
def apercu(nom: str, work_dir: str, version: str = "orig"):
    """MP4 muet de la cinématique (version « orig » ou « fr »), pour le lecteur web."""
    nom = _nom_valide(nom)
    source = (_films_fr if version == "fr" else _films)(work_dir) / f"{nom}.pmf"
    if not source.exists():
        raise HTTPException(404, f"{source.name} introuvable ({version}).")
    if not video.ffmpeg_disponible():
        raise HTTPException(500, "FFmpeg introuvable dans le PATH.")
    try:
        mp4 = video.apercu_mp4(source, _apercus(work_dir) / f"{nom}_{version}.mp4")
    except RuntimeError as e:
        raise HTTPException(500, f"Aperçu impossible : {e}")
    return FileResponse(mp4, media_type="video/mp4")


@router.get("/sous-titres/{nom}")
def lire_sous_titres(nom: str):
    nom = _nom_valide(nom)
    return {"existe": (REPO_CINEMATIQUES / f"{nom}.json").exists(), "donnees": sous_titres.lire(REPO_CINEMATIQUES, nom)}


@router.put("/sous-titres/{nom}")
def ecrire_sous_titres(nom: str, cfg: dict):
    nom = _nom_valide(nom)
    try:
        chemin = sous_titres.ecrire(REPO_CINEMATIQUES, nom, cfg)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"status": "ok", "msg": f"Enregistré dans {chemin}"}


class SousTitrer(BaseModel):
    work_dir: str
    nom: str


@router.post("/soustitrer")
def lancer_soustitrage(req: SousTitrer):
    """Incruste les sous-titres FR dans la cinématique (films_fr/<nom>.pmf, même taille)."""
    nom = _nom_valide(req.nom)
    json_path = REPO_CINEMATIQUES / f"{nom}.json"
    source = _films(req.work_dir) / f"{nom}.pmf"
    if not json_path.exists():
        raise HTTPException(400, "Enregistre d'abord des sous-titres pour ce film.")
    if not source.exists():
        raise HTTPException(404, f"{source.name} introuvable : extrais d'abord les cinématiques.")
    if not video.ffmpeg_disponible():
        raise HTTPException(500, "FFmpeg (avec libx264 et libass) est nécessaire et introuvable dans le PATH.")
    if not _verrou.acquire(blocking=False):
        raise HTTPException(409, "Un sous-titrage est déjà en cours.")
    journal = []
    try:
        sortie = _films_fr(req.work_dir) / f"{nom}.pmf"
        sortie.parent.mkdir(parents=True, exist_ok=True)
        soustitrer(str(json_path), str(source), str(sortie), log=journal.append)
    except Exception as e:
        raise HTTPException(500, f"Échec du sous-titrage : {e}")
    finally:
        _verrou.release()
    return {"status": "ok", "msg": f"{nom}.pmf sous-titré", "journal": journal}


class Construire(BaseModel):
    work_dir: str
    iso_base: str


@router.post("/construire")
def construire(req: Construire):
    """Copie l'ISO de base et y remet les cinématiques sous-titrées (même taille, sur place)."""
    if not os.path.isfile(req.iso_base):
        raise HTTPException(404, "ISO de base introuvable.")
    fr = {p.stem: str(p) for p in sorted(_films_fr(req.work_dir).glob("*.pmf"))}
    if not fr:
        raise HTTPException(400, "Aucune cinématique sous-titrée : lance d'abord le sous-titrage.")
    sortie = str(Path(req.work_dir) / "P2IS_VIDEO.iso")
    journal = []
    try:
        video.remplacer_dans_iso(req.iso_base, sortie, fr, log=journal.append)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"status": "ok", "msg": f"ISO construite : {sortie}", "out_iso": sortie, "journal": journal}
