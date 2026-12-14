#!/usr/bin/env python3
"""Vérificateur de fichiers JSON de traduction pour Persona 2: Innocent Sin (PSP).

Vérifie l'intégrité des fichiers JSON modifiés lors d'une Pull Request :
  1. Validité de l'encodage UTF-8 et syntaxe JSON stricte.
  2. Structure correcte des entrées (liste de dictionnaires avec 'id').
  3. Équilibre des balises de contrôle ([SP], [E1], <...>, etc.) par rapport à l'original,
     sur les entrées modifiées.
  4. EBOOT : balises de structure (<FF11>, <FF03> final...) perdues par rapport à
     l'original (voir balises_de_structure dans p2is.parsers.eboot_parser).

Code de sortie :
  - 0 : Succès (fichiers valides, aucune régression ou corruption de balises).
  - 1 : Erreur bloquante (JSON invalide, balise brisée, structure incorrecte).
"""

import glob
import json
import os
import re
import subprocess
import sys

# Assurer un affichage UTF-8 sans crash sur toutes les plateformes
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

# Amorce : `python p2is/outils/<outil>.py` ne met pas la racine du depot dans
# sys.path, contrairement a `python -m p2is.outils.<outil>`. Les deux doivent
# marcher, un contributeur tapera l'un ou l'autre.
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))

from p2is import RACINE as _RACINE  # noqa: E402
from p2is.parsers.eboot_parser import balises_de_structure  # noqa: E402

RACINE = str(_RACINE)


def get_base_data(nom_fichier_relatif):
    """Tente de récupérer la version de base du fichier depuis git (origin/main ou HEAD~1)."""
    for ref in ("origin/main", "HEAD~1", "HEAD"):
        try:
            res = subprocess.check_output(
                ["git", "show", f"{ref}:{nom_fichier_relatif}"],
                stderr=subprocess.DEVNULL,
                cwd=RACINE,
            )
            raw = res.decode("utf-8")
            data = json.loads(raw)
            if isinstance(data, list):
                return {d.get("id"): d for d in data if isinstance(d, dict) and "id" in d}
        except Exception:
            continue
    return None


def verifier_sous_titres(nom_rel, data):
    """traduction/cinematiques/*.json : sous-titres incrustés dans une vidéo."""
    if not isinstance(data, dict) or not data.get("fichier") or not isinstance(data.get("sous_titres"), list):
        return [f"{nom_rel}: attendu un objet avec 'fichier' et une liste 'sous_titres'."]
    erreurs, fin_prec = [], 0.0
    for k, s in enumerate(data["sous_titres"]):
        debut, fin, fr = s.get("debut"), s.get("fin"), s.get("fr")
        if not isinstance(debut, (int, float)) or not isinstance(fin, (int, float)) or debut >= fin:
            erreurs.append(f"{nom_rel}: sous-titre {k} : 'debut' et 'fin' invalides.")
        elif debut < fin_prec:
            erreurs.append(f"{nom_rel}: sous-titre {k} chevauche le précédent.")
        else:
            fin_prec = fin
        if not fr or not isinstance(fr, str):
            erreurs.append(f"{nom_rel}: sous-titre {k} sans texte 'fr'.")
        elif any(len(ligne) > 40 for ligne in fr.split("\n")) or fr.count("\n") > 1:
            erreurs.append(f"{nom_rel}: sous-titre {k} : 2 lignes de 40 caractères au plus.")
    return erreurs


def verifier_fichier(chemin_fichier):
    nom_rel = os.path.relpath(chemin_fichier, RACINE).replace("\\", "/")
    erreurs_bloquantes = []
    avertissements = []

    # 1. Syntaxe JSON & UTF-8
    try:
        with open(chemin_fichier, "r", encoding="utf-8") as f:
            data = json.load(f)
    except UnicodeDecodeError as e:
        erreurs_bloquantes.append(f"{nom_rel}: Erreur d'encodage UTF-8 : {e}")
        return erreurs_bloquantes, avertissements
    except json.JSONDecodeError as e:
        erreurs_bloquantes.append(f"{nom_rel}: Syntaxe JSON invalide (ligne {e.lineno}, col {e.colno}) : {e.msg}")
        return erreurs_bloquantes, avertissements
    except Exception as e:
        erreurs_bloquantes.append(f"{nom_rel}: Impossible d'ouvrir le fichier : {e}")
        return erreurs_bloquantes, avertissements

    if "/cinematiques/" in nom_rel:
        return verifier_sous_titres(nom_rel, data), avertissements

    if not isinstance(data, list):
        erreurs_bloquantes.append(f"{nom_rel}: La racine du JSON doit être une liste.")
        return erreurs_bloquantes, avertissements

    base_entries = get_base_data(nom_rel)

    # 2. Examen de chaque entrée
    entrees_verifiees = 0
    entrees_modifiees = 0

    for idx, d in enumerate(data):
        if not isinstance(d, dict):
            erreurs_bloquantes.append(f"{nom_rel}[{idx}]: L'élément n'est pas un dictionnaire.")
            continue

        ident = d.get("id", f"idx_{idx}")
        entrees_verifiees += 1

        # Déterminer si l'entrée a été modifiée par rapport à la base
        is_modified = True
        if base_entries is not None:
            old_entry = base_entries.get(ident)
            if old_entry is not None:
                if (
                    old_entry.get("texte_fr") == d.get("texte_fr")
                    and old_entry.get("nom_fr") == d.get("nom_fr")
                    and old_entry.get("choix_fr") == d.get("choix_fr")
                    and old_entry.get("question_fr") == d.get("question_fr")
                ):
                    is_modified = False

        if is_modified:
            entrees_modifiees += 1

        # Chaque champ traduit est confronte a son original : c'est l'ecart
        # entre les deux qui compte, pas un equilibre absolu. Les pages d'aide
        # du casino affichent les touches de la PSP au moyen de caracteres ASCII
        # ([ > b `) et sont donc volontairement desequilibrees des l'anglais.
        champs = [
            ("texte_fr", d.get("texte_fr"), d.get("texte_orig")),
            ("nom_fr", d.get("nom_fr"), d.get("nom_orig")),
            ("question_fr", d.get("question_fr"), d.get("question_orig")),
        ]
        choix = d.get("choix_fr")
        choix_orig = d.get("choix_orig")
        if isinstance(choix, list):
            for c_i, c_val in enumerate(choix):
                reference = (
                    choix_orig[c_i]
                    if isinstance(choix_orig, list) and c_i < len(choix_orig)
                    else None
                )
                champs.append((f"choix_fr[{c_i}]", c_val, reference))

        eboot = "EBOOT_decoupe" in nom_rel

        def ecart(texte, ouvrant, fermant):
            if eboot and ouvrant == "<":
                # Police des menus décalée : un « < » hors balise <XXXX> est un
                # trait d'union (« Walkie<talkie »), pas une balise ouverte.
                texte = re.sub(r"<(?!S?[0-9A-F]{4})", "", texte)  # balises toujours en majuscules
            return texte.count(ouvrant) - texte.count(fermant)

        for champ, val, original in champs:
            if not val or not isinstance(val, str):
                continue
            reference = original if isinstance(original, str) else ""

            for ouvrant, fermant, libelle in (
                ("[", "]", "Crochets"),
                ("<", ">", "Chevrons"),
            ):
                attendu = ecart(reference, ouvrant, fermant)
                constate = ecart(val, ouvrant, fermant)
                if constate == attendu:
                    continue
                msg = (
                    f"{nom_rel} (id {ident}, {champ}): {libelle} déséquilibrés "
                    f"('{ouvrant}': {val.count(ouvrant)}, '{fermant}': {val.count(fermant)}) "
                    f"-> {val!r}"
                )
                if is_modified:
                    erreurs_bloquantes.append(msg)
                else:
                    avertissements.append(f"[Pré-existant] {msg}")

            # EBOOT : une balise de structure supprimée du français n'est vue
            # par aucun des contrôles de chevrons ci-dessus. Bloquent :
            #  (a) tout code de structure autre que <FF03> moins nombreux ;
            #  (b) un <FF03> final de l'original absent du français.
            # Ne bloquent pas :
            #  - les codes de ponctuation (exclus par balises_de_structure) :
            #    l'encodeur les régénère depuis la ponctuation tapée ;
            #  - le nombre de <FF03> internes : le recoupage des lignes le
            #    change légitimement (275 entrées livrées) ;
            #  - les codes ajoutés : 53 entrées écrivent des codes de glyphes
            #    (<0061>, <0044>...) en balises à dessein.
            if eboot and champ == "texte_fr" and reference and reference != val:
                perdues = []
                avant = balises_de_structure(reference)
                apres = balises_de_structure(val)
                for balise, n in sorted(avant.items()):
                    if balise != "<FF03>" and apres[balise] < n:
                        perdues.append(f"{balise} x{n - apres[balise]}")
                if reference.rstrip().endswith("<FF03>") and not val.rstrip().endswith("<FF03>"):
                    perdues.append("<FF03> final")
                if perdues:
                    msg = f"{nom_rel} (id {ident}, texte_fr): Balise(s) EBOOT perdue(s) : {', '.join(perdues)}"
                    if is_modified:
                        erreurs_bloquantes.append(msg)
                    else:
                        avertissements.append(f"[Pré-existant] {msg}")

    return erreurs_bloquantes, avertissements


def main():
    fichiers = sys.argv[1:]

    if not fichiers or "--all" in fichiers:
        if "--all" in fichiers:
            fichiers.remove("--all")
        if not fichiers:
            fichiers = sorted(glob.glob(os.path.join(RACINE, "traduction", "**", "*.json"), recursive=True))

    total_fichiers = 0
    toutes_erreurs = []
    tous_avertissements = []

    for f in fichiers:
        f_norm = f.strip().strip("'\"")
        if not f_norm:
            continue
        chemin = f_norm if os.path.isabs(f_norm) else os.path.join(RACINE, f_norm)
        if not os.path.isfile(chemin) or not chemin.endswith(".json"):
            continue

        total_fichiers += 1
        errs, warns = verifier_fichier(chemin)
        toutes_erreurs.extend(errs)
        tous_avertissements.extend(warns)

    print(f"=== Validation des scripts Persona 2 IS : {total_fichiers} fichier(s) vérifié(s) ===")

    if tous_avertissements:
        print(f"\n[INFO] {len(tous_avertissements)} avertissement(s) pré-existant(s) dans le projet :")
        for w in tous_avertissements[:10]:
            print(f"  {w}")
        if len(tous_avertissements) > 10:
            print(f"  ... et {len(tous_avertissements) - 10} autre(s) avertissement(s).")

    if toutes_erreurs:
        print(f"\n❌ {len(toutes_erreurs)} erreur(s) bloquante(s) :")
        for e in toutes_erreurs:
            print(f"  - {e}")
        return 1

    print("\n✓ Tous les fichiers vérifiés sont 100% valides.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

