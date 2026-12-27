<div align="center">

# Guide de Contribution et Relecture

**Persona 2: Innocent Sin FR - PSP (ULES01557)**

<br/>

<img src="https://img.shields.io/badge/Statut-Ouvert_aux_contributions-2ea043?style=for-the-badge" alt="Statut" />
<a href="https://discord.gg/rd4ckSWHNm"><img src="https://img.shields.io/discord/1400909421609095323?color=5865F2&label=Discord&logo=discord&logoColor=white&style=flat-square" alt="Discord" /></a>
<a href="https://codebyhaamza.github.io/p2is-relecture/"><img src="https://img.shields.io/badge/Outil_de_Relecture-En_Ligne-009688?style=for-the-badge" alt="Outil de Relecture" /></a>

</div>

<br/>

> [!NOTE]
> Bienvenue ! Que tu veuilles aider à traduire, relire des dialogues, ou juste comprendre comment le projet est organisé, tout est ici. On a essayé de tout documenter clairement pour que ce soit accessible même si tu n'as jamais fait de romhacking.

<br/>

---

## Sommaire

1. [Tableau d'Avancement Détaillé](#tableau-davancement-détaillé)
2. [L'Outil de Relecture en Ligne](#loutil-de-relecture-en-ligne)
3. [Soumettre vos Contributions](#soumettre-vos-contributions)
4. [La Contrainte Critique de Longueur](#la-contrainte-critique-de-longueur)
5. [Règles de Traduction et de Style](#règles-de-traduction-et-de-style)
6. [Référence des Balises In-Game](#référence-des-balises-in-game)

<br/>

---

## Tableau d'Avancement Détaillé

### Scénario et Dialogues

| Fichier / Composant | Contenu | Progression | Statut |
|:---|:---|:---:|:---|
| `event.bin` | 399 scripts d'histoire | 100% | ![](https://img.shields.io/badge/-Terminé-2ea043?style=flat-square) |
| `MMAP01` à `MMAP06` | Dialogues sur les cartes | 100% | ![](https://img.shields.io/badge/-Terminé-2ea043?style=flat-square) |
| `CD_SHOP.BNP` | Boutique de CD / musique | 100% | ![](https://img.shields.io/badge/-Terminé-2ea043?style=flat-square) |
| `DNGSCN.BNP` | PNJ du lycée et des donjons | 481/495 | ![](https://img.shields.io/badge/-En%20cours-0366d6?style=flat-square) |
| `P_DEMO.BNP` | Textes de démonstration | 100% | ![](https://img.shields.io/badge/-Terminé-2ea043?style=flat-square) |
| `F_BE.BNP` | Répliques de combat | 163/163 | ![](https://img.shields.io/badge/-Terminé-2ea043?style=flat-square) |
| `TM_EVE.BNP` | Réponses des démons (Contacts) | 9517/9532 | ![](https://img.shields.io/badge/-En%20cours-0366d6?style=flat-square) |
| Cinématiques (`.pmf`) | Cinématique doublée (F0157) sous-titrée ; poème de F0142 et générique de F0141 à faire | 1/3 | ![](https://img.shields.io/badge/-En%20cours-0366d6?style=flat-square) |
| `q00.bin` | Climax Theater (mode Quête) | 0% | ![](https://img.shields.io/badge/-Prévu%20avec%20les%20DLC-lightgrey?style=flat-square) |

### EBOOT.BIN - Textes Système

Le fichier est découpé en 7 parties (~1 000 entrées chacune) dans le dossier `EBOOT_decoupe/` pour éviter les limitations GitHub.

| Fichier | Entrées | Traduites | Progression | Statut |
|:---|:---:|:---:|:---:|:---:|
| `Part1` | 1000 | 996 | **99,6 %** | ![](https://img.shields.io/badge/-En%20cours-0366d6?style=flat-square) |
| `Part2` | 1000 | 1000 | **100 %** | ![](https://img.shields.io/badge/-Terminé-2ea043?style=flat-square) |
| `Part3` | 1000 | 1000 | **100 %** | ![](https://img.shields.io/badge/-Terminé-2ea043?style=flat-square) |
| `Part4` | 1000 | 1000 | **100 %** | ![](https://img.shields.io/badge/-Terminé-2ea043?style=flat-square) |
| `Part5` | 1000 | 1000 | **100 %** | ![](https://img.shields.io/badge/-Terminé-2ea043?style=flat-square) |
| `Part6` | 1000 | 1000 | **100 %** | ![](https://img.shields.io/badge/-Terminé-2ea043?style=flat-square) |
| `Part7` | 576 | 576 | **100 %** | ![](https://img.shields.io/badge/-Terminé-2ea043?style=flat-square) |
| **Total EBOOT** | **6576** | **6572** | **99,9 %** | |

> Les quatre entrées non traduites de `Part1` (IDs 139 à 142) sont des faux positifs
> de l'extracteur : des octets binaires qui contenaient par hasard les lettres `NPC`.
> Elles sont volontairement laissées vides, pour que l'injecteur les ignore.

- Conservez chaque balise `<XXXX>` du texte source, sauf la ponctuation (`<0003>`, `<0004>`, `<0006>` à `<0009>`), ainsi que le `<FF03>` final.
- La CI (`verify_json`) bloque toute entrée modifiée qui perd l'un de ces codes. Détails dans `docs/DEVELOPER.md`.

> [!TIP]
> Ce tableau se périme vite. Les chiffres à jour sont recalculés depuis `traduction/`
> par `python docs/assets/generer_progression.py`, et affichés dans le README.

### Éléments Graphiques

| Composant | Intégration | Accents supportés | Progression | Statut |
|:---|:---:|:---|:---:|:---|
| Pack HD (PPSSPP, facultatif) | Oui | - | v1.0 | ![](https://img.shields.io/badge/-Terminé-2ea043?style=flat-square) |
| Police HD (Accents FR) | Oui | é à ê è ç î ï ù ô + majuscules | 100% | ![](https://img.shields.io/badge/-Terminé%20(Bugs)-e1ad01?style=flat-square) |
| Images natives (ISO) | Oui | - | 31 images | ![](https://img.shields.io/badge/-Terminé-2ea043?style=flat-square) |
| Police native (PSP, PS Vita, PPSSPP) | Oui | les mêmes, dessinés dans la police de l'ISO : le Pack HD n'est plus nécessaire | 100% | ![](https://img.shields.io/badge/-Terminé-2ea043?style=flat-square) |

<br/>

---

## L'Outil de Relecture en Ligne

Pour éviter que les contributeurs ne manipulent directement les fichiers JSON bruts, une application web dédiée a été développée par **[@CodeByHaamza](https://github.com/CodeByHaamza)**.

> [!IMPORTANT]
> **Accéder à l'outil :** [Site de Relecture P2IS FR](https://codebyhaamza.github.io/p2is-relecture/)  
> **Le Glossaire Officiel :** [Dictionnaire P2IS FR](https://codebyhaamza.github.io/p2is-relecture/dictionnaire.html)

Cet outil est obligatoire pour toute contribution car il :

- Affiche simultanément le texte anglais original et votre proposition française
- Intègre un compteur dynamique d'octets qui vous alerte si votre texte dépasse la limite du moteur
- Vérifie automatiquement la terminologie par rapport au [Dictionnaire.md](docs/Dictionnaire.md)
- Génère un bloc de texte prêt à être soumis sans manipuler de fichiers JSON manuellement

<br/>

---

## Soumettre vos Contributions

Une fois votre travail terminé sur le site de relecture, deux méthodes pour le soumettre :

**Via Discord (méthode recommandée)**

Copiez le bloc généré par l'outil et collez-le dans le salon `#scripts` sur le [serveur Discord officiel](https://discord.gg/rd4ckSWHNm). Un développeur prendra en charge l'injection.

**Via GitHub (contributeurs avancés)**

Forkez ce dépôt, modifiez les fichiers `.json` concernés dans le dossier `traduction/`, et ouvrez une Pull Request avec le titre `[Script XXX] Traduction/Relecture`.

<br/>

---

## La Contrainte Critique de Longueur

> [!WARNING]
> Le français est structurellement 20 à 30 % plus long que l'anglais. L'architecture mémoire de la PSP est stricte : un dépassement de la taille allouée provoque un crash `Invalid Memory Access`.

**La règle d'or : la concision.**

Privilégiez toujours une adaptation naturelle et percutante plutôt qu'une traduction littérale.

- **Pour l'histoire (`event.bin`)** : L'outil recalcule l'espace dynamiquement, mais l'écran de la PSP ne grandit pas. Ne dépassez jamais **3 lignes par boîte de dialogue**.
- **Pour les combats et menus (`F_BE.BNP`, `EBOOT.BIN`)** : La contrainte est absolue. Si le texte traduit dépasse le nombre d'octets de l'original, le jeu plantera. L'outil de relecture vous avertit - respectez toujours ses limites.

<br/>

---

## Règles de Traduction et de Style

### Accents Français

Les accents sont entièrement supportés : `é à ê è ç î ï ù ô` et leurs majuscules. L'encodeur gère automatiquement leur conversion vers les glyphes PSP compatibles. Tapez normalement avec votre clavier français.

### Espaces et Balises

- La balise `[SP]` dans le texte original représente un espace pleine chasse japonais. Dans votre traduction, **remplacez-la par un espace ordinaire**.
- Le retour à la ligne `\n` structure les paragraphes. Utilisez-le pour aérer les boîtes longues.
- Les points de suspension `...` peuvent être tapés directement, l'encodeur les gère.

### Style et Registre

- Registre : familier ou neutre selon le personnage. Évitez le registre soutenu sauf pour les personnages qui l'exigent (Philémon, certains antagonistes).
- Noms propres : respectez scrupuleusement le [Dictionnaire.md](docs/Dictionnaire.md). Aucune traduction alternative sans validation de l'équipe.
- Ponctuation : appliquer les règles typographiques françaises (espace insécable avant `?`, `!`, `:`, `;`).

<br/>

---

## Référence des Balises In-Game

Les textes bruts contiennent des balises entre crochets représentant des opcodes hexadécimaux du moteur Atlus. Ces balises envoient des instructions directes au CPU de la PSP.

> [!CAUTION]
> Ne jamais supprimer une balise. Si une balise disparaît lors de la traduction, le jeu crashera au moment où le moteur tentera de l'exécuter.

| Balise | Fonction | Exemple d'utilisation |
|:---|:---|:---|
| `[1205][001E]` | Pause dramatique (~30 frames) | `Tu penses vraiment...[1205][001E] que c'est fini ?` |
| `[1113]` | Prénom du héros (variable dynamique) | `Salut [1113], tu vas bien ?` |
| `[1112]` | Nom de famille du héros (variable dynamique) | `Le cadet de la famille [1112].` |
| `[1208][0002]` | Déclencheur de menu de choix | Toujours présent avant une liste d'options |
| `[0014]` | Séparateur entre deux options de choix | `[0014]Oui[0014]Non` |
| `[1108]` | Affichage d'un portrait de personnage (Bust-up) | En début ou fin de réplique |
| `[1107]` | Nettoyage du buffer d'affichage | Clôture une fenêtre de dialogue |
| `[NL]` / `\n` | Saut de ligne | Structure les blocs de texte longs |
| `[U+XXXX]` | Opcode inconnu (fallback) | Laisser exactement à sa position originale |

Pour la liste complète des opcodes et leur description technique, voir [DEVELOPER.md](docs/DEVELOPER.md).
