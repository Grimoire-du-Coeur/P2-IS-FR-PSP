"""
P2IS Video Lab - sous-titrer les cinématiques du jeu.
Sert l'API et l'interface web (labs/video/web/index.html) sur le port 8003.
Nécessite FFmpeg (avec libx264 et libass) dans le PATH pour l'aperçu et le sous-titrage.

    python -m labs.video.server.server_video
"""
from pathlib import Path

from fastapi import FastAPI

from labs.commun.serveur import lancer, servir_interface
from labs.video.server.api.routes import router

app = FastAPI(title="P2IS Video Lab")
app.include_router(router, prefix="/api")
servir_interface(app, Path(__file__).resolve().parents[1] / "web")

if __name__ == "__main__":
    lancer(app, 8003)
