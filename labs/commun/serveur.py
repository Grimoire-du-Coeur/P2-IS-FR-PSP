"""Démarrage commun des ateliers web (texte, images, vidéo).

Chaque atelier sert son interface `web/index.html` telle quelle (HTML + JS, sans
étape de build ni Node.js) et les fichiers partagés de `labs/commun/` sous /commun.
"""
import threading
import time
import webbrowser
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

COMMUN = Path(__file__).resolve().parent


def servir_interface(app: FastAPI, web_dir: Path) -> None:
    """À appeler après avoir déclaré les routes /api : sert l'interface et /commun."""
    app.mount("/commun", StaticFiles(directory=str(COMMUN)), name="commun")

    @app.get("/{chemin:path}", include_in_schema=False)
    async def interface(chemin: str):
        if chemin.startswith("api/"):
            raise HTTPException(status_code=404, detail="Route API inconnue")
        fichier = (web_dir / chemin).resolve()
        if chemin and fichier.is_file() and web_dir.resolve() in fichier.parents:
            return FileResponse(fichier)
        return FileResponse(web_dir / "index.html")


def lancer(app: FastAPI, port: int) -> None:
    """Ouvre le navigateur et lance le serveur (l'objet app, pas une chaîne
    « module:app » : celle-ci ne se résolvait pas avec `python -m labs...`)."""
    import uvicorn

    def ouvrir():
        time.sleep(1.5)
        webbrowser.open(f"http://127.0.0.1:{port}")

    threading.Thread(target=ouvrir, daemon=True).start()
    uvicorn.run(app, host="127.0.0.1", port=port)
