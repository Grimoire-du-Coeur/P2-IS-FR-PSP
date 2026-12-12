"""Fichiers de sous-titres traduction/cinematiques/<FILM>.json.

Format (celui de F0157.json, une ligne par sous-titre pour des diffs lisibles) :

    {
      "fichier": "PSP_GAME/USRDIR/pack/movie/F0157.pmf",
      "description": "…",
      "sous_titres": [
        {"debut": 10.55, "fin": 13.80, "perso": "Eikichi", "en": "…", "fr": "…"},
        …
      ]
    }
"""
import json
from pathlib import Path

CHAMPS = ("debut", "fin", "perso", "en", "fr")


def modele(nom: str) -> dict:
    return {"fichier": f"PSP_GAME/USRDIR/pack/movie/{nom}.pmf", "description": "", "sous_titres": []}


def valider(cfg: dict) -> dict:
    """Vérifie et normalise ; lève ValueError avec un message lisible."""
    if not isinstance(cfg.get("sous_titres"), list):
        raise ValueError("« sous_titres » doit être une liste")
    propres = []
    for n, s in enumerate(cfg["sous_titres"], 1):
        try:
            debut, fin = float(s["debut"]), float(s["fin"])
        except (KeyError, TypeError, ValueError):
            raise ValueError(f"Sous-titre {n} : début et fin doivent être des nombres (secondes)")
        if fin <= debut:
            raise ValueError(f"Sous-titre {n} : la fin ({fin}) doit être après le début ({debut})")
        if not str(s.get("fr", "")).strip():
            raise ValueError(f"Sous-titre {n} : le texte français est vide")
        propres.append({"debut": round(debut, 2), "fin": round(fin, 2),
                        "perso": str(s.get("perso", "")), "en": str(s.get("en", "")), "fr": str(s["fr"])})
    propres.sort(key=lambda s: s["debut"])
    for a, b in zip(propres, propres[1:]):
        if b["debut"] < a["fin"]:
            raise ValueError(f"Les sous-titres à {a['debut']:.2f} s et {b['debut']:.2f} s se chevauchent")
    return {"fichier": str(cfg.get("fichier", "")), "description": str(cfg.get("description", "")),
            "sous_titres": propres}


def formater(cfg: dict) -> str:
    j = lambda v: json.dumps(v, ensure_ascii=False)  # noqa: E731
    lignes = [
        "{",
        f'  "fichier": {j(cfg["fichier"])},',
        f'  "description": {j(cfg["description"])},',
        '  "sous_titres": [',
    ]
    subs = cfg["sous_titres"]
    for k, s in enumerate(subs):
        virgule = "," if k + 1 < len(subs) else ""
        lignes.append(
            f'    {{"debut": {s["debut"]:.2f}, "fin": {s["fin"]:.2f}, "perso": {j(s["perso"])}, '
            f'"en": {j(s["en"])}, "fr": {j(s["fr"])}}}{virgule}'
        )
    lignes += ["  ]", "}"]
    return "\r\n".join(lignes) + "\r\n"


def lire(dossier: Path, nom: str) -> dict:
    chemin = dossier / f"{nom}.json"
    if not chemin.exists():
        return modele(nom)
    with open(chemin, encoding="utf-8") as f:
        return json.load(f)


def ecrire(dossier: Path, nom: str, cfg: dict) -> Path:
    cfg = valider(cfg)
    dossier.mkdir(parents=True, exist_ok=True)
    chemin = dossier / f"{nom}.json"
    with open(chemin, "w", encoding="utf-8", newline="") as f:
        f.write(formater(cfg))
    return chemin
