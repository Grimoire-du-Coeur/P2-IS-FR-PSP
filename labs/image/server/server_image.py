"""
P2IS Image Lab - Serveur auto-contenu
Sert l'API FastAPI et l'interface web (labs/image/web/index.html) sur le port 8002.
L'utilisateur n'a besoin que de Python - pas de Node.js.

    python -m labs.image.server.server_image
"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from labs.commun.serveur import lancer, servir_interface
from labs.image.server.api.routes import router

app = FastAPI(title="P2IS Image Web Tool")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")
servir_interface(app, Path(__file__).resolve().parents[1] / "web")

if __name__ == "__main__":
    lancer(app, 8002)
