<p align="center">
  <img src="docs/assets/banniere.svg" alt="Persona 2: Innocent Sin, traduction française (PSP)" width="100%">
</p>

<p align="center">
  <a href="https://github.com/Grimoire-du-Coeur/P2-IS-FR-PSP/releases"><img src="https://img.shields.io/github/v/release/Grimoire-du-Coeur/P2-IS-FR-PSP?include_prereleases&style=for-the-badge&label=t%C3%A9l%C3%A9charger&color=e0391a&labelColor=0D0D0D&logo=github&logoColor=white" alt="Télécharger la dernière version du patch"></a>
  <a href="https://personalegrimoireducoeur.fr/patcher/"><img src="https://img.shields.io/badge/patcher%20en%20ligne-sans%20installation-f2b544?style=for-the-badge&labelColor=0D0D0D&logo=webassembly&logoColor=white" alt="Patcher en ligne"></a>
  <a href="https://discord.gg/rd4ckSWHNm"><img src="https://img.shields.io/badge/discord-Grimoire%20du%20C%C5%93ur-CE1126?style=for-the-badge&logo=discord&logoColor=white&labelColor=0D0D0D" alt="Discord du Grimoire du Cœur"></a>
  <img src="https://img.shields.io/badge/PSP-ULES01557-F7ECE4?style=for-the-badge&labelColor=0D0D0D" alt="PSP, version européenne ULES01557">
</p>

<p align="center">
  <a href="https://github.com/Grimoire-du-Coeur/P2-IS-FR-PSP/actions/workflows/qualite.yml"><img src="https://img.shields.io/github/actions/workflow/status/Grimoire-du-Coeur/P2-IS-FR-PSP/qualite.yml?branch=main&style=flat-square&label=qualit%C3%A9&labelColor=0D0D0D" alt="Qualité"></a>
  <a href="https://github.com/Grimoire-du-Coeur/P2-IS-FR-PSP/commits/main"><img src="https://img.shields.io/github/last-commit/Grimoire-du-Coeur/P2-IS-FR-PSP?style=flat-square&color=e0391a&labelColor=0D0D0D&label=dernier%20commit" alt="Dernier commit"></a>
  <a href="https://github.com/Grimoire-du-Coeur/P2-IS-FR-PSP/issues"><img src="https://img.shields.io/github/issues/Grimoire-du-Coeur/P2-IS-FR-PSP?style=flat-square&color=e0391a&labelColor=0D0D0D&label=issues" alt="Issues ouvertes"></a>
  <a href="https://github.com/Grimoire-du-Coeur/P2-IS-FR-PSP/stargazers"><img src="https://img.shields.io/github/stars/Grimoire-du-Coeur/P2-IS-FR-PSP?style=flat-square&color=f2b544&labelColor=0D0D0D&label=%C3%A9toiles" alt="Étoiles"></a>
  <a href="./LICENSE"><img src="https://img.shields.io/badge/licence-CC%20BY--NC--SA%204.0-F7ECE4?style=flat-square&labelColor=0D0D0D" alt="Licence CC BY-NC-SA 4.0"></a>
</p>

**Page du projet : [personalegrimoireducoeur.fr/p2is](https://personalegrimoireducoeur.fr/p2is/)**

<img src="docs/assets/jaquette.webp" align="right" width="200" alt="Jaquette de Persona 2: Innocent Sin">

**Fan-traduction française de *Persona 2: Innocent Sin*** sur PSP
(version européenne, `ULES01557`).

Sorti au Japon en 1999, puis refait sur PSP en 2011, *Innocent Sin* n'a
jamais eu de version française officielle. Ce dépôt réunit tout le projet :
le patch jouable, les outils de romhacking écrits pour l'occasion, et la
documentation accumulée en démontant le moteur Atlus.

À Sumaru, une rumeur court les couloirs du lycée Seven Sisters : il
suffirait d'appeler son propre numéro pour que le Joker apparaisse et
exauce un vœu. Tatsuya Suou va vite comprendre que dans cette ville, **les
rumeurs deviennent réalité**, et qu'il a déjà rencontré, enfant, ceux qui
se battront à ses côtés.

Le projet a été **créé et mené par [chene](https://github.com/chenetulipe)** :
reverse-engineering du moteur, outils d'extraction et de réinjection,
patcher. **[Hamza](https://github.com/CodeByHaamza)** a porté la traduction
de l'histoire jusqu'à 100 %, harmonisé la terminologie et bâti la
[plateforme de relecture](https://codebyhaamza.github.io/p2is-relecture/) ;
**[Garloulou](https://github.com/Garloulou)** a intégré les premières
contributions. Il est porté par la communauté du
**[Grimoire du Cœur](https://github.com/Grimoire-du-Coeur)**.
Tous les noms sont dans les [crédits](docs/CREDITS.md).

<br clear="right">

> [!IMPORTANT]
> **Le scénario, les menus, les objets et les combats sont traduits.** Le
> patch reste en bêta : il s'agit maintenant de relire en jeu, pas de
> traduire. Une coquille, un texte coupé, un plantage ?
> [Ouvre une issue](https://github.com/Grimoire-du-Coeur/P2-IS-FR-PSP/issues/new/choose).

<img src="docs/assets/separateur.svg" width="100%" alt="">

<a name="le-jeu-en-francais"></a>
## Le jeu en français

<table>
  <tr>
    <td width="33%"><img src="docs/assets/captures/ecran-titre.webp" alt="L'écran-titre en français"></td>
    <td width="33%"><img src="docs/assets/captures/maya.webp" alt="Maya : « Hein ? On n'a rien dit de spécial… Qu'y a-t-il, Lisa ? »"></td>
    <td width="33%"><img src="docs/assets/captures/rumeurs.webp" alt="Commère Chikarin : Parlons rumeurs"></td>
  </tr>
  <tr>
    <td><img src="docs/assets/captures/combat.webp" alt="Combat : Attaq., Comp., Obj., Persona, Régler l'ordre, Statut, Garde"></td>
    <td><img src="docs/assets/captures/philemon.webp" alt="Philémon : « Ce pouvoir s'appelle Persona. »"></td>
    <td><img src="docs/assets/captures/joker.webp" alt="Joker : « Je suis le Joker… »"></td>
  </tr>
</table>

<p align="center">
  <a href="https://youtu.be/rGHRMPw-bbo"><img src="https://img.youtube.com/vi/rGHRMPw-bbo/mqdefault.jpg" alt="Persona 2 Innocent Sin traduit en français" width="380"></a>
  <a href="https://youtu.be/_MAqA4xnxDQ"><img src="https://img.youtube.com/vi/_MAqA4xnxDQ/mqdefault.jpg" alt="Tutoriel : installer le patch FR sur PPSSPP (patch FR + pack HD)" width="380"></a>
  <br>
  <sub>À gauche, le jeu en français ; à droite, le tutoriel d'installation. Plus de captures sur
  <a href="https://personalegrimoireducoeur.fr/p2is/">la page du projet</a>.</sub>
</p>

<img src="docs/assets/separateur.svg" width="100%" alt="">

<a name="installation"></a>
## Installation

> [!NOTE]
> Le patch cible **uniquement** la version européenne `ULES01557`. Aucune
> image du jeu n'est distribuée ici : il faut ta propre ISO, extraite de ton UMD.

Le pas-à-pas illustré est sur [la page du patch](https://personalegrimoireducoeur.fr/p2is/#installer), et le patch
s'applique aussi dans [le patcher en ligne](https://personalegrimoireducoeur.fr/patcher/), sans rien installer.
Pour régler PPSSPP, il y a le [guide PPSSPP](https://personalegrimoireducoeur.fr/guide-ppsspp/).

**1. Patcher l'ISO**

1. Récupère le `.xdelta` de la [dernière version](https://github.com/Grimoire-du-Coeur/P2-IS-FR-PSP/releases).
2. Ouvre le **[patcher en ligne](https://personalegrimoireducoeur.fr/patcher/)** : rien à
   installer, et ton ISO ne quitte jamais ton ordinateur.
3. Dépose ton ISO et le `.xdelta`, puis télécharge l'ISO traduite.

**2. Jouer**

L'ISO patchée se joue telle quelle sur [PPSSPP](https://www.ppsspp.org/), sur PSP et sur
PS Vita (Adrenaline) : les lettres accentuées et les menus traduits sont dans le jeu.

**3. Le pack HD** (facultatif, PPSSPP seulement) : une interface plus nette sur grand écran.

1. Télécharge le pack HD de base : [HD UI for Persona 2](https://gamebanana.com/mods/308752).
2. Place-le dans `TEXTURES/ULES01557/` de ton dossier PPSSPP.
3. Ajoute par-dessus le **pack de textures FR** des [releases](https://github.com/Grimoire-du-Coeur/P2-IS-FR-PSP/releases).
4. Active *Remplacer les textures* dans les paramètres de PPSSPP.

> [!WARNING]
> Un caractère japonais à la place d'une lettre accentuée est un bug :
> [ouvre une issue](https://github.com/Grimoire-du-Coeur/P2-IS-FR-PSP/issues/new/choose)
> avec une capture et l'endroit où tu étais. Et lancer *Install Data* depuis le
> menu du jeu réinstalle les fichiers d'origine : le jeu repasse en anglais.

<img src="docs/assets/separateur.svg" width="100%" alt="">

<a name="avancement"></a>
## Avancement

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/progression-sombre.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/progression-clair.svg">
    <img src="docs/assets/progression-clair.svg" alt="Avancement de la traduction, par partie du jeu" width="100%">
  </picture>
  <sub>Recompté depuis <code>traduction/</code> par <a href="docs/assets/generer_progression.py"><code>generer_progression.py</code></a> : rien n'est saisi à la main.</sub>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/dialogue-sombre.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/dialogue-clair.svg">
    <img src="docs/assets/dialogue-clair.svg" alt="Extraits de dialogues traduits en français" width="100%">
  </picture>
  <sub>De vraies répliques, tirées telles quelles de <code>traduction/event_scripts/</code>.</sub>
</p>

L'historique des versions et les notes de patch sont dans [SUIVI.md](docs/SUIVI.md).

<img src="docs/assets/separateur.svg" width="100%" alt="">

<a name="participer"></a>
## Participer

Tout est traduit, tout reste à vérifier en jeu : **la relecture est l'aide
la plus utile aujourd'hui.**

1. **Rejoins le [Discord du Grimoire du Cœur](https://discord.gg/rd4ckSWHNm)** :
   c'est là qu'on se répartit les relectures et qu'on discute des tournures.
2. **Signale** une coquille, un texte coupé ou un plantage dans les
   [issues](https://github.com/Grimoire-du-Coeur/P2-IS-FR-PSP/issues/new/choose),
   avec une capture si possible.
3. **Propose une correction** : lis le [guide de contribution](CONTRIBUTING.md),
   puis ouvre une Pull Request. Le [Dictionnaire](docs/Dictionnaire.md) fait
   référence pour le vocabulaire, avant les préférences de chacun.

> [!CAUTION]
> **La place est comptée.** Un texte plus long que la case prévue dans le jeu
> le fait planter. `verify_json` et `check_overflows` tournent sur chaque Pull
> Request, et en local avec `pre-commit install`.

<img src="docs/assets/separateur.svg" width="100%" alt="">

<a name="organisation-du-depot"></a>
## Organisation du dépôt

```text
P2-IS-FR-PSP/
├── traduction/        ← le texte du jeu, en JSON : le cœur du projet
│   ├── event_scripts/   399 scripts d'évènement
│   ├── EBOOT_decoupe/   menus et système, en 7 parties
│   └── *.json           cartes (MMAP), combats (F_BE), cinématiques (TM_EVE), boutique de CD
├── p2is/              ← le noyau, importable partout
│   ├── core/            formats du jeu : CPK, ISO, CRILAYLA, moteur de texte
│   ├── parsers/         lecture des conteneurs (EBOOT, F_BE, .BIN)
│   ├── encoders/        réinjection, reconstruction des tables de pointeurs
│   └── outils/          vérifications et correctifs en ligne de commande
├── labs/              ← les ateliers : traduction (web), images GIM, audio ATRAC3
├── patcher/           ← le patcher web (xdelta3 en WebAssembly)
├── docs/              ← documentation technique, dictionnaire, crédits
└── tests/             ← suite pytest du noyau
```

> [!NOTE]
> `index.html` et `patcher/` restent à la racine : **GitHub Pages publie ce
> dépôt depuis `main:/`**. Les déplacer casserait le site et le patcher en ligne.

<a name="la-chaine-doutils"></a>
### La chaîne d'outils

Aucun outil existant ne gérait les particularités du moteur Atlus sur PSP :
pointeurs absolus, cases de taille fixe, archives CPK, compression CRILAYLA.
Tout a donc été écrit ici.

```bash
pip install -r requirements.txt    # dépendances des ateliers
pip install -e .                   # le noyau p2is seul
```

Les ateliers n'écoutent que sur `127.0.0.1`. Leurs serveurs n'acceptent que les pages
venues de leur propre port sur `http://localhost` et `http://127.0.0.1`, plus les ports
Vite 5173 (`npm run dev`) et 4173 (`vite preview`) pour l'Audio Lab. Pour autoriser une
autre origine, listez-la (origine complète, séparée par des virgules ou des espaces)
dans `P2IS_LABS_CORS_ORIGINS` avant de lancer l'atelier :

```bat
set P2IS_LABS_CORS_ORIGINS=http://localhost:3000
```

```powershell
$env:P2IS_LABS_CORS_ORIGINS = "http://localhost:3000"
```

Le joker `*` (comme `null`, un chemin ou un schéma autre que http/https) est refusé avec un
avertissement ; l'atelier démarre quand même. Ajouter une origine du réseau local
n'expose pas l'API : les serveurs restent sur `127.0.0.1`.

<details>
<summary><b>labs/tool</b> : l'atelier de traduction &nbsp;·&nbsp; <code>FastAPI</code> &nbsp;·&nbsp; port 8000</summary>

<br>

Application web locale pour extraire, traduire et réinjecter les scripts à
plusieurs : extraction depuis l'ISO, décodage du bytecode Atlus,
reconstruction des tables de pointeurs absolus, réinjection dans le CPK.
« Importer la traduction du dépôt » reprend le travail en cours de
`traduction/` ; « Exporter vers le dépôt » y recopie tes modifications,
prêtes pour une pull request.

```bash
python -m labs.tool.server.server     # ou labs/tool/start.bat
```

</details>

<details>
<summary><b>labs/image</b> : l'atelier d'images &nbsp;·&nbsp; <code>FastAPI</code> &nbsp;·&nbsp; port 8002</summary>

<br>

Images au format GIM compressé CRILAYLA (écrans de chargement, interface).
Embarque un compresseur CRILAYLA en Python pur, pour réinjecter une image
sans dépasser la place prévue dans l'ISO. « Tout extraire » écrit chaque
image en PNG ; « Tout réinjecter » ne réencode que les PNG retouchés.

```bash
python -m labs.image.server.server_image     # ou labs/image/start.bat
```

</details>

<details>
<summary><b>labs/audio</b> : l'atelier audio &nbsp;·&nbsp; <code>FastAPI · React</code></summary>

<br>

Écoute, notes et remplacement des pistes de `BGMALL.BIN` et `VOICEALL.BIN`
(conversion avec FFmpeg et ATRACTool-Reloaded), puis reconstruction de l'ISO.
L'interface est dans `labs/audio/web/` (`npm install`, puis `npm run build`).

```bash
python -m labs.audio.server.server_audio
```

</details>

<details>
<summary><b>labs/video</b> : l'atelier vidéo &nbsp;·&nbsp; <code>FastAPI · FFmpeg</code> &nbsp;·&nbsp; port 8003</summary>

<br>

Sous-titrage des cinématiques (`.pmf`) : lecteur avec aperçu des
sous-titres en direct, calage des répliques sur le temps de la vidéo,
incrustation (seules les images concernées sont réencodées, le fichier garde
sa taille) et remise dans l'ISO. Les sous-titres sont dans
`traduction/cinematiques/`. Nécessite FFmpeg (avec libx264 et libass).

```bash
python -m labs.video.server.server_video     # ou labs/video/start.bat
```

</details>

<details>
<summary><b>Refaire l'ISO complète</b> : l'ordre des ateliers</summary>

<br>

Les ateliers texte, images et vidéo n'ont besoin que de Python : leur
interface est un simple `web/index.html`, sans étape de build.

1. **Atelier texte** : « Tout enchaîner » sur l'ISO européenne d'origine
   donne `P2IS_FR.iso`, avec les textes du dépôt.
2. **Atelier images** : projet initialisé sur l'ISO d'origine, images
   retouchées, puis « Construire l'ISO » avec `P2IS_FR.iso` comme base : les
   textes traduits sont conservés. Résultat : `P2IS_MOD.iso`.
3. **Atelier vidéo** : cinématiques sous-titrées, puis « Construire l'ISO »
   avec `P2IS_MOD.iso` comme base. Résultat : `P2IS_VIDEO.iso`, l'ISO finale.

Le `.xdelta` d'une version se fait ensuite entre l'ISO d'origine et l'ISO finale.

</details>

<details>
<summary><b>patcher</b> : le patcher web &nbsp;·&nbsp; <code>WebAssembly</code></summary>

<br>

xdelta3 compilé en WebAssembly, qui tourne entièrement dans le navigateur :
rien à installer, et l'ISO ne quitte jamais la machine.

</details>

<details>
<summary><b>p2is/outils</b> : les vérifications en ligne de commande</summary>

<br>

| Commande | Rôle |
|:---|:---|
| `python -m p2is.outils.verify_json <fichiers>` | vérifie que les balises de contrôle survivent à la traduction |
| `python -m p2is.outils.check_overflows` | liste les textes trop longs pour leur case |
| `python -m p2is.outils.audit_eboot` | audit des entrées de l'EBOOT |
| `python -m p2is.outils.auto_wrap` | recoupe les retours à la ligne selon les contraintes du jeu |
| `python -m p2is.outils.verify_integrity` | contrôle d'intégrité des fichiers de traduction |
| `python -m p2is.outils.soustitrer_cinematique <json> <entrée.pmf> <sortie.pmf>` | incruste les sous-titres de `traduction/cinematiques/` dans une cinématique (FFmpeg requis) |

</details>

<img src="docs/assets/separateur.svg" width="100%" alt="">

<a name="documentation"></a>
## Documentation

| Document | Contenu |
|:---|:---|
| [Accueil.md](docs/Accueil.md) | point d'entrée de la doc (s'ouvre aussi comme coffre Obsidian) |
| [CONTRIBUTING.md](CONTRIBUTING.md) | guide de contribution et règles de traduction |
| [Dictionnaire.md](docs/Dictionnaire.md) | glossaire officiel : la référence |
| [DEVELOPER.md](docs/DEVELOPER.md) | architecture, reverse-engineering du moteur, formats, opcodes |
| [ANALYSE.md](docs/ANALYSE.md) | audit du dépôt d'octobre 2026 (archive) |
| [SUIVI.md](docs/SUIVI.md) | historique des versions et notes de patch |
| [CREDITS.md](docs/CREDITS.md) | l'équipe et les contributeurs |

Une question ? La **[FAQ](https://personalegrimoireducoeur.fr/faq.html#persona-2)** ou le
**[Discord](https://discord.gg/rd4ckSWHNm)**.

<img src="docs/assets/separateur.svg" width="100%" alt="">

<a name="licences-et-responsabilite"></a>
## Licences et responsabilité

> [!WARNING]
> Ce projet ne distribue **aucun fichier du jeu**. Il faut extraire
> soi-même son image disque depuis un UMD que l'on possède.
> *Persona 2: Innocent Sin* est une propriété d'Atlus / SEGA. L'équipe décline
> toute responsabilité en cas de perte de données.

Le patch, les outils (`p2is`, `labs/*`) et le patcher web sont publiés sous
**[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)** :
réutilisation et modification permises en créditant l'équipe, sans usage
commercial, et sous la même licence. **Les créateurs de contenu (YouTube,
Twitch) peuvent utiliser ce patch et monétiser leurs vidéos normalement.**

| Dépendance tierce | Rôle | Licence |
|:---|:---|:---|
| [`pycdlib`](https://github.com/clalancette/pycdlib) | lecture ISO 9660, importée à la demande | LGPL-2.1 |
| [`ATRACTool-Reloaded`](https://github.com/XyLe-GBP/ATRACTool-Reloaded) | conversion audio AT3, appelé en externe | voir le dépôt |
| [`FFmpeg`](https://ffmpeg.org) (avec libx264 et libass) | audio de l'Audio Lab, sous-titres des cinématiques, appelé en externe | LGPL / GPL |
| `xdelta3` (WebAssembly) | application du patch dans le navigateur | GPL-2.0 |

<img src="docs/assets/separateur.svg" width="100%" alt="">

<a name="liens"></a>
## Liens

- [Page du projet](https://personalegrimoireducoeur.fr/p2is/)
- [Installation pas à pas](https://personalegrimoireducoeur.fr/p2is/#installer)
- [Notes de version](https://personalegrimoireducoeur.fr/p2is/patch-notes.html)
- [Patcher en ligne](https://personalegrimoireducoeur.fr/patcher/)
- [FAQ](https://personalegrimoireducoeur.fr/faq.html#persona-2)
- [Guide PPSSPP](https://personalegrimoireducoeur.fr/guide-ppsspp/)
- [Page en anglais](https://personalegrimoireducoeur.fr/en/)

<br>

<p align="center">
  <img src="docs/assets/separateur.svg" width="60%" alt="">
  <br>
  <sub>Un projet du <b>Grimoire du Cœur</b> · <a href="https://personalegrimoireducoeur.fr/">personalegrimoireducoeur.fr</a></sub>
</p>
