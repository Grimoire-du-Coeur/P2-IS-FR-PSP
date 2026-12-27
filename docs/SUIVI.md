<div align="center">

# Journal des Versions - Persona 2: Innocent Sin FR

**Suivi des releases, corrections techniques et historique du projet**

<br/>

<img src="https://img.shields.io/badge/Version_Actuelle-v1.2.1-e0391a?style=for-the-badge" alt="Version actuelle" />
<img src="https://img.shields.io/badge/Statut-Relecture_en_cours-e0391a?style=for-the-badge" alt="Statut" />

</div>

<br/>

> [!NOTE]
> Ce document résume chaque version publiée. Les notes complètes sont sur la page
> [Releases](https://github.com/Grimoire-du-Coeur/P2-IS-FR-PSP/releases).
> Pour contribuer, voir [CONTRIBUTING.md](../CONTRIBUTING.md).

> [!IMPORTANT]
> **Prenez toujours la dernière version.** Les v0.3.1 et antérieures ont des
> plantages connus (chargement infini au parc d'Aoba, PC de Baofu) corrigés depuis la v0.3.2.

<br/>

---

## État d'Avancement

| Fichier / Composant | Contenu | Progression |
|:---|:---|:---:|
| `event.bin` | 399 scripts d'histoire | **100 %** |
| `MMAP01` à `MMAP06` | Dialogues des PNJ sur les cartes | **100 %** |
| `DNGSCN.BNP` | PNJ du lycée et des donjons | **481 / 495** |
| `P_DEMO.BNP` | Textes de démonstration | **100 %** |
| `CD_SHOP.BNP` | Boutique de CD | **100 %** |
| `F_BE.BNP` | Répliques de combat | **163 / 163** |
| `TM_EVE.BNP` | Réponses des démons (Contacts) | **9 517 / 9 532** |
| `EBOOT.BIN` | Menus, noms, descriptions (6 576 entrées) | **~100 %** |
| Images natives (ISO) | Menus, combat, boutiques | **31 images** |
| Cinématiques (`.pmf`) | La seule cinématique doublée (F0157) | **sous-titrée** |
| Pack HD (PPSSPP) | Interface haute définition, facultative | **v1.0** |
| `q00.bin` | Climax Theater (mode Quête) | **Prévu avec les quêtes DLC** |

<br/>

---

## Frise Chronologique

```mermaid
timeline
    title Historique du Projet
    Mars 2026 : Création du projet et du dépôt
              : 63,7 % du jeu traduit
    Avril 2026 : Premier aperçu de gameplay
               : 78 % de traduction
    Mai 2026 : Pack HD FR v0.1
    Juin 2026 : 100 % de l'histoire traduite
              : Outil de relecture collaboratif
    Juillet 2026 : BÊTA v0.1 (jouable à 100 %)
                 : v0.1.1 à v0.1.3
    Août 2026 : v0.2.0 (début de l'EBOOT, outils 100 % Python)
              : v0.2.1 à v0.2.4
    Septembre 2026 : v0.2.5 à v0.2.7 (histoire débloquée, menus système)
    Octobre 2026 : v0.2.8 (0 dépassement mémoire)
    Novembre 2026 : v0.3.0 (images natives, combats, Contacts)
                  : v0.3.1 (PNJ des donjons) et v0.3.2 (correctifs de plantage)
    Décembre 2026 : v0.3.3 (plantage au Ramen Shiraishi) et v0.3.4 (cinématique sous-titrée)
                  : v1.0 (jouable en français du début à la fin)
                  : v1.1, v1.2 et v1.2.1 (textes, plantages, affichage)
```

<br/>

---

## Historique des Versions

### v1.2.1 - *22 Décembre 2026*
Les sous-titres de la cinématique de fin s'affichent en entier. Descriptions des rumeurs de l'agence Kuzunoha et derniers menus traduits. Espaces manquants, noms et descriptions coupés corrigés.

### v1.2 - *17 Décembre 2026*
Plantages pendant certains contacts avec les démons corrigés (dont l'interview de Maya), menus de choix abîmés réparés (CD, Tony, vêtements). Dernières répliques en anglais traduites. Les bulles tiennent toutes sur 3 lignes.

### v1.1 - *14 Décembre 2026*
Descriptions des compétences et des objets réécrites pour tenir en entier. Menus de la carte, des objets clés et des rumeurs traduits. Caractères bizarres retirés des dialogues.

### v1.0 - *12 Décembre 2026*
**Première version complète, jouable en français du début à la fin.** Profils de personnages, écran du nom, menu Config, avertissement de démarrage et écrans de chargement traduits, directement dans l'ISO. Le Pack HD devient facultatif.

### BÊTA v0.3.4 - *Décembre 2026*
La seule cinématique doublée du jeu est sous-titrée en français (sous-titres incrustés, visibles sur PSP). 75 descriptions de démons et de Personae restées à moitié en anglais sont retraduites. Outils de vérification réparés.

### BÊTA v0.3.3 - *Décembre 2026*
Plantage au chargement en sortant du Ramen Shiraishi corrigé (citation jamais refermée dans `MMAP01`). Nom du héros rendu à 7 répliques, structure d'une réplique de Mitsugi restaurée. Un test empêche désormais qu'une traduction perde ces balises.

### BÊTA v0.3.2 - *Novembre 2026*
**Correctif critique, regroupe les versions de test 0.3.2 à 0.3.5.** L'outil des menus écrasait des données du jeu juste après certains textes : chargement infini au parc d'Aoba, sauvegardes qui ne se rechargent pas, plantage après Igor. Plantage du **PC de Baofu** corrigé, menus du PC traduits. Plus aucune réplique de l'histoire coupée, 94 réponses de démons en français, 159 répliques de combat sur 160.

### BÊTA v0.3.1 - *7 Novembre 2026*
PNJ du lycée et des donjons traduits (`DNGSCN.BNP`), énigme de la forêt des divinités gardiennes jouable en français, Personae et profils. *Contient les plantages corrigés en v0.3.2.*

### BÊTA v0.3.0 + Pack HD beta 0.3 - *6 Novembre 2026*
31 images traduites directement dans l'ISO (visibles sur vraie PSP), nouveau Pack HD, 95 répliques de combat (`F_BE`) traduites avec un encodeur réécrit, Contacts (`TM_EVE`) et CD Shop traduits.

### BÊTA v0.2.8 - *10 Octobre 2026*
0 dépassement mémoire sur 100 % des scripts d'histoire (393 répliques condensées), suppression de textes parasites collés dans les dialogues (Concierge, Jun dans les temples...).

### BÊTA v0.2.7 - *27 Septembre 2026*
Fin des caractères glitchés entre les répliques (`LL"`, `ΓΓ"`), boutique de Tony nettoyée, coupures et débordements corrigés.

### BÊTA v0.2.6 - *19 Septembre 2026*
Menus de base et réglages traduits (EBOOT), 62 boutiques nettoyées, écran titre complet.

### BÊTA v0.2.5 - *15 Septembre 2026*
Crashs du Musée et de Baofu corrigés (histoire débloquée), word-wrap limité à 3 lignes sur les 399 scripts.

### BÊTA v0.2.4 - *30 Août 2026*
303 menus de boutiques réparés, `]Acheter` supprimé, noms des Sœurs harmonisés, débordements corrigés.

### BÊTA v0.2.3 - *30 Août 2026*
L'encodeur gère le format `EBOOT_decoupe`, choix de menus plus tronqués, 34 menus corrompus réparés, ponctuation harmonisée.

### BÊTA v0.2.2 - *22 Août 2026*
Menus de rumeurs réparés (pointeurs absolus), noms de PNJ nettoyés, pagination refaite sur 1 018 boîtes.

### BÊTA v0.2.1 - *21 Août 2026*
Balises inversées corrigées sur 1 800 lignes, alignement mémoire, `É` majuscule, points de suspension automatiques.

### BÊTA v0.2.0 - *19 Août 2026*
Début de la traduction de l'EBOOT (14 %), 690 balises repositionnées, plus besoin d'outils Windows externes : tout est en Python.

### BÊTA v0.1.3 - *24 Juillet 2026*
Révision du scénario sur les 399 scripts, sauts de ligne corrigés.

### BÊTA v0.1.2 - *21 Juillet 2026*
Correction des crashs mémoire (padding `[SP]` au lieu d'octets nuls), boîtes de choix stabilisées.

### BÊTA v0.1.1 - *17 Juillet 2026*
Retour à la ligne automatique, révision typographique.

### BÊTA v0.1 - *10 Juillet 2026*
Première bêta publique, jouable du début à la fin.

### Pack HD FR v0.1 - *6 Mai 2026*
Premières textures françaises, à superposer sur le pack HD anglais de Karasu.
