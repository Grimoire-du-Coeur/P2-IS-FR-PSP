// Fonctions partagées des ateliers : appels à l'API, journal, réglages mémorisés.

/** POST JSON vers l'API de l'atelier ; lève une Error lisible si le serveur répond une erreur. */
export async function api(chemin, corps = undefined, methode = corps === undefined ? "GET" : "POST") {
  const options = { method: methode, headers: {} };
  if (corps !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(corps);
  }
  const rep = await fetch(chemin, options);
  const texte = await rep.text();
  let donnees;
  try { donnees = texte ? JSON.parse(texte) : {}; } catch { donnees = { detail: texte }; }
  if (!rep.ok) {
    const detail = typeof donnees.detail === "string" ? donnees.detail : JSON.stringify(donnees.detail ?? donnees);
    throw new Error(detail || `Erreur ${rep.status}`);
  }
  return donnees;
}

/** Ajoute une ligne au journal (#journal). niveau : info | ok | warn | error. */
export function journal(message, niveau = "info") {
  const boite = document.getElementById("journal");
  if (!boite) return;
  const ligne = document.createElement("div");
  ligne.className = niveau.toLowerCase();
  ligne.textContent = `[${new Date().toLocaleTimeString()}] ${message}`;
  boite.appendChild(ligne);
  boite.scrollTop = boite.scrollHeight;
}

/** Champ texte dont la valeur est gardée d'une visite à l'autre (localStorage). */
export function champMemorise(id, cle, defaut = "") {
  const champ = document.getElementById(id);
  champ.value = localStorage.getItem(cle) ?? defaut;
  champ.addEventListener("change", () => localStorage.setItem(cle, champ.value));
  return champ;
}

/** Ouvre la boîte de dialogue Windows (côté serveur) et remplit le champ. */
export async function parcourir(champ, type = "dir", ext = "") {
  try {
    const { path } = await api("/api/browse", { type, ext });
    if (path) {
      champ.value = path;
      champ.dispatchEvent(new Event("change"));
    }
  } catch (e) {
    journal(`Parcourir : ${e.message}`, "error");
  }
}

/** Exécute une action en désactivant le bouton, avec journal des erreurs. */
export async function action(bouton, fn) {
  const boutons = document.querySelectorAll("button");
  boutons.forEach((b) => (b.disabled = true));
  try {
    return await fn();
  } catch (e) {
    journal(e.message, "error");
    return undefined;
  } finally {
    boutons.forEach((b) => (b.disabled = false));
  }
}
