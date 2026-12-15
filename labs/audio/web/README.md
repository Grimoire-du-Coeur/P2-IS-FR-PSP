# Audio Lab : interface web

Sources React (Vite + Tailwind) de l'Audio Lab. Le build va dans `../server/dist/`,
le dossier servi par `server_audio.py` (ignoré par git).

```bash
cd labs/audio/web
npm install
npm run build
```

`npm run lint` (oxlint) vérifie le code. La CI (`.github/workflows/web.yml`) lance `npm ci`,
`npm run lint` et `npm run build` sur chaque PR qui touche ce dossier.

Tous les textes affichés sont dans `src/dict.js` (FR et EN) et passent par `t('clé')`.
Une chaîne écrite en dur dans un composant ne change pas de langue avec le bouton FR/EN.

Le serveur n'accepte que des origines connues (CORS). `npm run dev` (port 5173) et
`vite preview` (port 4173) fonctionnent sans réglage. Pour un autre port ou un autre hôte,
ajoutez l'origine complète dans la variable d'environnement `P2IS_LABS_CORS_ORIGINS`
(voir le README principal, section « La chaîne d'outils »).
