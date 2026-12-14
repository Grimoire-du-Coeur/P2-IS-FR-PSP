"""Le controle des balises se juge par rapport a l'original, pas dans l'absolu.

Le controle exigeait auparavant autant de `[` que de `]` dans chaque champ
traduit. Les pages d'aide du casino designent les touches de la PSP par des
caracteres ASCII (`[`, `>`, `b`, `` ` ``) : elles sont donc volontairement
desequilibrees des l'anglais, et toute traduction fidele l'etait aussi. Le
controle refusait du texte correct, et c'est l'inverse qu'il faut : signaler
la traduction qui s'ecarte de son original.
"""

import json

from p2is.outils.verify_json import verifier_fichier


def _ecrire(tmp_path, entrees, nom="extrait.json"):
    chemin = tmp_path / nom
    chemin.write_text(json.dumps(entrees, ensure_ascii=False), encoding="utf-8")
    return str(chemin)


def test_desequilibre_herite_de_l_original_accepte(tmp_path):
    """« Touche [ » vient de l'anglais : la traduction a le droit de le garder."""
    chemin = _ecrire(tmp_path, [{
        "id": 1,
        "texte_orig": "Press the [ button to Stand",
        "texte_fr": "Touche [ pour Rester",
    }])

    erreurs, _ = verifier_fichier(chemin)

    assert erreurs == []


def test_balise_perdue_signalee(tmp_path):
    """Perdre un glyphe present dans l'original reste une erreur."""
    chemin = _ecrire(tmp_path, [{
        "id": 1,
        "texte_orig": "Press the [ button to Stand",
        "texte_fr": "Touche carree pour Rester",
    }])

    erreurs, _ = verifier_fichier(chemin)

    assert len(erreurs) == 1
    assert "Crochets" in erreurs[0]


def test_balise_ajoutee_signalee(tmp_path):
    """Introduire un crochet orphelin absent de l'original est une erreur."""
    chemin = _ecrire(tmp_path, [{
        "id": 1,
        "texte_orig": "Stand with this hand",
        "texte_fr": "Rester avec [ cette main",
    }])

    erreurs, _ = verifier_fichier(chemin)

    assert len(erreurs) == 1
    assert "Crochets" in erreurs[0]


def test_balises_appairees_acceptees(tmp_path):
    """Le cas courant : des balises de controle bien formees des deux cotes."""
    chemin = _ecrire(tmp_path, [{
        "id": 1,
        "texte_orig": "Hello[SP]there[E4]",
        "texte_fr": "Salut[SP]toi[E4]",
    }])

    erreurs, _ = verifier_fichier(chemin)

    assert erreurs == []


def test_chevrons_juges_pareil(tmp_path):
    """Meme regle pour les chevrons, qui portent les balises de l'EBOOT."""
    garde = _ecrire(tmp_path, [{
        "id": 1,
        "texte_orig": "A<6 in any order",
        "texte_fr": "A<6 dans tout ordre",
    }], nom="garde.json")
    perdu = _ecrire(tmp_path, [{
        "id": 2,
        "texte_orig": "A<6 in any order",
        "texte_fr": "A a 6 dans tout ordre",
    }], nom="perdu.json")

    assert verifier_fichier(garde)[0] == []
    assert len(verifier_fichier(perdu)[0]) == 1


def test_eboot_trait_d_union_n_est_pas_un_chevron(tmp_path):
    """Dans l'EBOOT, la police des menus est décalée : « Walkie<talkie » est
    « Walkie-talkie ». Le traduire sans trait d'union n'enlève aucune balise."""
    (tmp_path / "EBOOT_decoupe").mkdir()
    chemin = _ecrire(tmp_path, [
        {"id": 1, "texte_orig": "Walkie<talkie", "texte_fr": "Talkie-walkie"},
        {"id": 2, "texte_orig": "Part<timer", "texte_fr": "Intérim"},
        {"id": 3, "texte_orig": "1<5[SP]minutes<0004>", "texte_fr": "1-5 minutes<0004>"},
        # « face » ressemble à 4 chiffres hexadécimaux : seules les majuscules comptent
        {"id": 4, "texte_orig": "A[SP]red<faced<0003>[SP]youkai", "texte_fr": "Yokai au visage rouge<0003>"},
    ], nom="EBOOT_decoupe/EBOOT_Part9.json")
    erreurs, avertissements = verifier_fichier(chemin)
    assert erreurs == [] and avertissements == []


def test_eboot_balise_perdue_reste_signalee(tmp_path):
    (tmp_path / "EBOOT_decoupe").mkdir()
    chemin = _ecrire(tmp_path, [
        {"id": 1, "texte_orig": "Yes<FF03>No", "texte_fr": "OK<FF03Non"},
    ], nom="EBOOT_decoupe/EBOOT_Part9.json")
    erreurs, avertissements = verifier_fichier(chemin)
    assert erreurs or avertissements


def _eboot(tmp_path, orig, fr, dossier="EBOOT_decoupe"):
    chemin = tmp_path / dossier / "x.json"
    chemin.parent.mkdir()
    chemin.write_text(
        json.dumps([{"id": 1, "texte_orig": orig, "texte_fr": fr}], ensure_ascii=False),
        encoding="utf-8",
    )
    return str(chemin)


def test_eboot_balise_structure_perdue_bloque(tmp_path):
    erreurs, _ = verifier_fichier(_eboot(tmp_path, "Hi<FF11>there<FF03>", "Salut toi<FF03>"))

    assert len(erreurs) == 1
    assert "FF11" in erreurs[0]


def test_eboot_ff03_final_perdu_bloque(tmp_path):
    erreurs, _ = verifier_fichier(_eboot(tmp_path, "Hi<FF03>there<FF03>", "Salut<FF03>toi"))

    assert len(erreurs) == 1
    assert "FF03" in erreurs[0]


def test_eboot_ponctuation_regeneree_acceptee(tmp_path):
    erreurs, _ = verifier_fichier(_eboot(tmp_path, "Mr<0004>[SP]Tomi", "M. Tomi"))

    assert erreurs == []


def test_eboot_reflux_ff03_internes_accepte(tmp_path):
    erreurs, _ = verifier_fichier(_eboot(tmp_path, "A<FF03>B<FF03>C<FF03>", "A B<FF03>C<FF03>"))

    assert erreurs == []


def test_non_eboot_perte_ignoree_par_la_nouvelle_regle(tmp_path):
    erreurs, _ = verifier_fichier(_eboot(tmp_path, "Hi<FF11>there<FF03>", "Salut toi<FF03>", dossier="autre"))

    assert erreurs == []

