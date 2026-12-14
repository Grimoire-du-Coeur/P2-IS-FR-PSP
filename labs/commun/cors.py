"""CORS des serveurs d'ateliers : une liste d'origines explicite, jamais `*`.

Les ateliers (audio 8001, image 8002, tool 8000) écoutent en local, mais leur API
lit et écrit des fichiers et des ISO. Sans liste blanche, n'importe quel site ouvert
dans le navigateur pourrait la piloter depuis une page web. On n'autorise donc que
les origines des interfaces : le serveur lui-même (127.0.0.1 et localhost) et les
serveurs Vite (développement 5173, aperçu 4173). Aucun cookie ni authentification :
`allow_credentials` reste à False.

Pour ouvrir d'autres origines (par exemple une interface servie depuis le réseau
local), définir la variable d'environnement `P2IS_LABS_CORS_ORIGINS` avec des
origines complètes séparées par des virgules ou des espaces :
    P2IS_LABS_CORS_ORIGINS="http://192.168.1.20:5173 https://atelier.exemple.fr"
Les entrées invalides (`*`, `null`, chemin, schéma autre que http/https) sont ignorées
avec un avertissement.

Ce module n'importe pas fastapi à l'import : seul `configurer_cors` en a besoin.
"""
import os
import re
import warnings
from urllib.parse import urlsplit

VARIABLE = "P2IS_LABS_CORS_ORIGINS"
PORTS_VITE = (5173, 4173)


def _extra_valide(entree: str) -> bool:
    if "*" in entree:
        return False
    try:
        morceaux = urlsplit(entree)
        morceaux.port  # noqa: B018 - lève ValueError si le port est invalide
    except ValueError:
        return False
    return (
        morceaux.scheme in ("http", "https")
        and bool(morceaux.netloc)
        and not morceaux.path
        and not morceaux.query
        and not morceaux.fragment
    )


def origines_autorisees(port: int, ports_dev: tuple[int, ...] = (), env: str | None = None) -> list[str]:
    """Origines autorisées : défauts locaux pour `port` et `ports_dev`, plus la variable d'environnement."""
    origines = []
    for p in (port, *ports_dev):
        origines += [f"http://127.0.0.1:{p}", f"http://localhost:{p}"]

    brut = env if env is not None else os.environ.get(VARIABLE, "")
    for entree in re.split(r"[,\s]+", brut):
        entree = entree.strip()
        if not entree:
            continue
        if entree.endswith("/"):
            entree = entree[:-1]
        if _extra_valide(entree):
            origines.append(entree)
        else:
            warnings.warn(f"{VARIABLE} : origine ignorée {entree!r} (attendu http(s)://hôte[:port], sans *)",
                          UserWarning, stacklevel=2)
    return list(dict.fromkeys(origines))


def configurer_cors(app, port: int, ports_dev: tuple[int, ...] = ()) -> None:
    """Ajoute le middleware CORS restreint à `app` (FastAPI)."""
    from fastapi.middleware.cors import CORSMiddleware

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origines_autorisees(port, ports_dev),
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "OPTIONS"],
        allow_headers=["Content-Type"],
    )
