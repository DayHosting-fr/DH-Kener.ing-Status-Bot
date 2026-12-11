/* Réglages du bot : liste des modules, formulaire rendu depuis champs[], aperçu Discord, enregistrement par module.
   Données : GET /api/reglages. Écriture : PUT /api/reglages/{cle}. Retour aux valeurs du fichier : POST /api/reglages/{cle}/reinitialiser. */
"use strict";
const ICO = {"hand":"<path d=\"M18 11V6a2 2 0 0 0-2-2a2 2 0 0 0-2 2\"/><path d=\"M14 10V4a2 2 0 0 0-2-2a2 2 0 0 0-2 2v2\"/><path d=\"M10 10.5V6a2 2 0 0 0-2-2a2 2 0 0 0-2 2v8\"/><path d=\"M18 8a2 2 0 1 1 4 0v6a8 8 0 0 1-8 8h-2c-2.8 0-4.5-.86-5.99-2.34l-3.6-3.6a2 2 0 0 1 2.83-2.82L7 15\"/>","infinity":"<path d=\"M6 16c5 0 7-8 12-8a4 4 0 0 1 0 8c-5 0-7-8-12-8a4 4 0 1 0 0 8\"/>","shield":"<path d=\"M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z\"/>","scroll-text":"<path d=\"M15 12h-5\"/><path d=\"M15 8h-5\"/><path d=\"M19 17V5a2 2 0 0 0-2-2H4\"/><path d=\"M8 21h12a2 2 0 0 0 2-2v-1a1 1 0 0 0-1-1H11a1 1 0 0 0-1 1v1a2 2 0 1 1-4 0V5a2 2 0 1 0-4 0v2a1 1 0 0 0 1 1h3\"/>","gavel":"<path d=\"m14 13-8.381 8.38a1 1 0 0 1-3.001-3l8.384-8.381\"/><path d=\"m16 16 6-6\"/><path d=\"m21.5 10.5-8-8\"/><path d=\"m8 8 6-6\"/><path d=\"m8.5 7.5 8 8\"/>","book-open":"<path d=\"M12 5v16\"/><path d=\"M20.001 19A2 2 0 0022 17V5a2 2 0 00-1.999-2L16 3.002A5 5 0 0012 5a5 5 0 00-4-2H4a2 2 0 00-2 2v12a2 2 0 001.999 2H8a5 5 0 014 2 5 5 0 014-2z\"/>","activity":"<path d=\"M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2\"/>","megaphone":"<path d=\"M11 6a13 13 0 0 0 8.4-2.8A1 1 0 0 1 21 4v12a1 1 0 0 1-1.6.8A13 13 0 0 0 11 14H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2z\"/><path d=\"M6 14a12 12 0 0 0 2.4 7.2 2 2 0 0 0 3.2-2.4A8 8 0 0 1 10 14\"/><path d=\"M8 6v8\"/>","bot":"<path d=\"M12 8V4H8\"/><rect width=\"16\" height=\"12\" x=\"4\" y=\"8\" rx=\"2\"/><path d=\"M2 14h2\"/><path d=\"M20 14h2\"/><path d=\"M15 13v2\"/><path d=\"M9 13v2\"/>","hash":"<line x1=\"4\" x2=\"20\" y1=\"9\" y2=\"9\"/><line x1=\"4\" x2=\"20\" y1=\"15\" y2=\"15\"/><line x1=\"10\" x2=\"8\" y1=\"3\" y2=\"21\"/><line x1=\"16\" x2=\"14\" y1=\"3\" y2=\"21\"/>","x":"<path d=\"M18 6 6 18\"/><path d=\"m6 6 12 12\"/>","plus":"<path d=\"M5 12h14\"/><path d=\"M12 5v14\"/>","trash":"<path d=\"M10 11v6\"/><path d=\"M14 11v6\"/><path d=\"M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6\"/><path d=\"M3 6h18\"/><path d=\"M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2\"/>","save":"<path d=\"M15.2 3a2 2 0 0 1 1.4.6l3.8 3.8a2 2 0 0 1 .6 1.4V19a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z\"/><path d=\"M17 21v-7a1 1 0 0 0-1-1H8a1 1 0 0 0-1 1v7\"/><path d=\"M7 3v4a1 1 0 0 0 1 1h7\"/>","circle-alert":"<circle cx=\"12\" cy=\"12\" r=\"10\"/><line x1=\"12\" x2=\"12\" y1=\"8\" y2=\"12\"/><line x1=\"12\" x2=\"12.01\" y1=\"16\" y2=\"16\"/>","circle-check":"<circle cx=\"12\" cy=\"12\" r=\"10\"/><path d=\"m16 9-5.5 5.5L8 12\"/>","shield-check":"<path d=\"M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z\"/><path d=\"m9 12 2 2 4-4\"/>","check":"<path d=\"M20 6 9 17l-5-5\"/>","triangle-alert":"<path d=\"m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3\"/><path d=\"M12 9v4\"/><path d=\"M12 17h.01\"/>","volume-2":"<path d=\"M11 4.702a.705.705 0 0 0-1.203-.498L6.413 7.587A1.4 1.4 0 0 1 5.416 8H3a1 1 0 0 0-1 1v6a1 1 0 0 0 1 1h2.416a1.4 1.4 0 0 1 .997.413l3.383 3.384A.705.705 0 0 0 11 19.298z\"/><path d=\"M16 9a5 5 0 0 1 0 6\"/><path d=\"M19.364 18.364a9 9 0 0 0 0-12.728\"/>","message-square":"<path d=\"M22 17a2 2 0 0 1-2 2H6.828a2 2 0 0 0-1.414.586l-2.202 2.202A.71.71 0 0 1 2 21.286V5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2z\"/>","message-circle":"<path d=\"M2.992 16.342a2 2 0 0 1 .094 1.167l-1.065 3.29a1 1 0 0 0 1.236 1.168l3.413-.998a2 2 0 0 1 1.099.092 10 10 0 1 0-4.777-4.719\"/>","undo-2":"<path d=\"M9 14 4 9l5-5\"/><path d=\"M4 9h10.5a5.5 5.5 0 0 1 5.5 5.5a5.5 5.5 0 0 1-5.5 5.5H11\"/>","rotate-ccw":"<path d=\"M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8\"/><path d=\"M3 3v5h5\"/>","wifi-off":"<path d=\"M12 20h.01\"/><path d=\"M8.5 16.429a5 5 0 0 1 7 0\"/><path d=\"M5 12.859a10 10 0 0 1 5.17-2.69\"/><path d=\"M19 12.859a10 10 0 0 0-2.007-1.523\"/><path d=\"M2 8.82a15 15 0 0 1 4.177-2.643\"/><path d=\"M22 8.82a15 15 0 0 0-11.288-3.764\"/><path d=\"m2 2 20 20\"/>","chevron-down":"<path d=\"m6 9 6 6 6-6\"/>","settings":"<path d=\"M9.671 4.136a2.34 2.34 0 0 1 4.659 0 2.34 2.34 0 0 0 3.319 1.915 2.34 2.34 0 0 1 2.33 4.033 2.34 2.34 0 0 0 0 3.831 2.34 2.34 0 0 1-2.33 4.033 2.34 2.34 0 0 0-3.319 1.915 2.34 2.34 0 0 1-4.659 0 2.34 2.34 0 0 0-3.32-1.915 2.34 2.34 0 0 1-2.33-4.033 2.34 2.34 0 0 0 0-3.831A2.34 2.34 0 0 1 6.35 6.051a2.34 2.34 0 0 0 3.319-1.915\"/><circle cx=\"12\" cy=\"12\" r=\"3\"/>","lock":"<rect width=\"18\" height=\"11\" x=\"3\" y=\"11\" rx=\"2\" ry=\"2\"/><path d=\"M7 11V7a5 5 0 0 1 10 0v4\"/>","user":"<path d=\"M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2\"/><circle cx=\"12\" cy=\"7\" r=\"4\"/>","users":"<path d=\"M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2\"/><path d=\"M16 3.128a4 4 0 0 1 0 7.744\"/><path d=\"M22 21v-2a4 4 0 0 0-3-3.87\"/><circle cx=\"9\" cy=\"7\" r=\"4\"/>","door-open":"<path d=\"M10 21H2\"/><path d=\"M10 3H7a2 2 0 00-2 2v16\"/><path d=\"M14 12h.01\"/><path d=\"M19 21V5a2 2 0 00-1.675-1.974l-6.163-1.013A1 1 0 0010 3v18a1 1 0 001.124.992z\"/><path d=\"M22 21h-3\"/>","server":"<rect width=\"20\" height=\"8\" x=\"2\" y=\"2\" rx=\"2\" ry=\"2\"/><rect width=\"20\" height=\"8\" x=\"2\" y=\"14\" rx=\"2\" ry=\"2\"/><line x1=\"6\" x2=\"6.01\" y1=\"6\" y2=\"6\"/><line x1=\"6\" x2=\"6.01\" y1=\"18\" y2=\"18\"/>","bell":"<path d=\"M10.268 21a2 2 0 0 0 3.464 0\"/><path d=\"M3.262 15.326A1 1 0 0 0 4 17h16a1 1 0 0 0 .74-1.673C19.41 13.956 18 12.499 18 8A6 6 0 0 0 6 8c0 4.499-1.411 5.956-2.738 7.326\"/>","at-sign":"<circle cx=\"12\" cy=\"12\" r=\"4\"/><path d=\"M16 8v5a3 3 0 0 0 6 0v-1a10 10 0 1 0-4 8\"/>","arrow-left":"<path d=\"m12 19-7-7 7-7\"/><path d=\"M19 12H5\"/>","list":"<path d=\"M3 5h.01\"/><path d=\"M3 12h.01\"/><path d=\"M3 19h.01\"/><path d=\"M8 5h13\"/><path d=\"M8 12h13\"/><path d=\"M8 19h13\"/>","type":"<path d=\"M12 4v16\"/><path d=\"M4 7V5a1 1 0 0 1 1-1h14a1 1 0 0 1 1 1v2\"/><path d=\"M9 20h6\"/>","sliders-horizontal":"<path d=\"M10 5H3\"/><path d=\"M12 19H3\"/><path d=\"M14 3v4\"/><path d=\"M16 17v4\"/><path d=\"M21 12h-9\"/><path d=\"M21 19h-5\"/><path d=\"M21 5h-7\"/><path d=\"M8 10v4\"/><path d=\"M8 12H3\"/>","log-out":"<path d=\"m16 17 5-5-5-5\"/><path d=\"M21 12H9\"/><path d=\"M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4\"/>","external-link":"<path d=\"M15 3h6v6\"/><path d=\"M10 14 21 3\"/><path d=\"M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6\"/>","cloud-off":"<path d=\"M10.94 5.274A7 7 0 0 1 15.71 10h1.79a4.5 4.5 0 0 1 4.222 6.057\"/><path d=\"M18.796 18.81A4.5 4.5 0 0 1 17.5 19H9A7 7 0 0 1 5.79 5.78\"/><path d=\"m2 2 20 20\"/>","circle-x":"<circle cx=\"12\" cy=\"12\" r=\"10\"/><path d=\"m15 9-6 6\"/><path d=\"m9 9 6 6\"/>","flag":"<path d=\"M4 22V4a1 1 0 0 1 .4-.8A6 6 0 0 1 8 2c3 0 5 2 7.333 2q2 0 3.067-.8A1 1 0 0 1 20 4v10a1 1 0 0 1-.4.8A6 6 0 0 1 16 16c-3 0-5-2-8-2a6 6 0 0 0-4 1.528\"/>","ban":"<circle cx=\"12\" cy=\"12\" r=\"10\"/><path d=\"M4.929 4.929 19.07 19.071\"/>","mic-off":"<path d=\"M12 19v3\"/><path d=\"M15 9.34V5a3 3 0 0 0-5.68-1.33\"/><path d=\"M16.95 16.95A7 7 0 0 1 5 12v-2\"/><path d=\"M18.89 13.23A7 7 0 0 0 19 12v-2\"/><path d=\"m2 2 20 20\"/><path d=\"M9 9v3a3 3 0 0 0 5.12 2.12\"/>","file-text":"<path d=\"M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z\"/><path d=\"M14 2v5a1 1 0 0 0 1 1h5\"/><path d=\"M10 9H8\"/><path d=\"M16 13H8\"/><path d=\"M16 17H8\"/>","layout-list":"<rect width=\"7\" height=\"7\" x=\"3\" y=\"3\" rx=\"1\"/><rect width=\"7\" height=\"7\" x=\"3\" y=\"14\" rx=\"1\"/><path d=\"M14 4h7\"/><path d=\"M14 9h7\"/><path d=\"M14 15h7\"/><path d=\"M14 20h7\"/>","messages-square":"<path d=\"M16 10a2 2 0 0 1-2 2H6.828a2 2 0 0 0-1.414.586l-2.202 2.202A.71.71 0 0 1 2 14.286V4a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z\"/><path d=\"M20 9a2 2 0 0 1 2 2v10.286a.71.71 0 0 1-1.212.502l-2.202-2.202A2 2 0 0 0 17.172 19H10a2 2 0 0 1-2-2v-1\"/>","newspaper":"<path d=\"M15 18h-5\"/><path d=\"M18 14h-8\"/><path d=\"M4 22h16a2 2 0 0 0 2-2V4a2 2 0 0 0-2-2H8a2 2 0 0 0-2 2v16a2 2 0 0 1-4 0v-9a2 2 0 0 1 2-2h2\"/><rect width=\"8\" height=\"4\" x=\"10\" y=\"6\" rx=\"1\"/>"};
const $ = s => document.querySelector(s);
const $$ = s => [...document.querySelectorAll(s)];
const esc = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
function ico(n, t) { t = t || 16; return '<svg class="ico" width="' + t + '" height="' + t + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + (ICO[n] || ICO.settings || "") + "</svg>"; }
const clone = x => JSON.parse(JSON.stringify(x));
const initiale = s => ((s || "?").replace(/^[^A-Za-zÀ-ÿ0-9]+/, "").charAt(0) || "?").toUpperCase();
const pluriel = (n, un, plusieurs) => n + " " + (n > 1 ? plusieurs : un);

/* ---------- Dates : le serveur envoie de l'ISO UTC, on affiche l'heure locale ---------- */
const MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."];
function dateServeur(v) {
  if (!v) return null;
  let s = String(v).replace(" ", "T");
  if (!/Z|[+-]\d\d:\d\d$/.test(s)) s += "Z";
  const d = new Date(s);
  return isNaN(d) ? null : d;
}
function quand(v) {
  const d = dateServeur(v);
  if (!d) return "";
  const h = String(d.getHours()).padStart(2, "0") + ":" + String(d.getMinutes()).padStart(2, "0");
  const jour = x => new Date(x.getFullYear(), x.getMonth(), x.getDate());
  const now = new Date(), diff = Math.round((jour(now) - jour(d)) / 864e5);
  if (diff === 0) return "aujourd'hui à " + h;
  if (diff === 1) return "hier à " + h;
  if (d.getFullYear() !== now.getFullYear()) return d.getDate() + " " + MOIS[d.getMonth()] + " " + d.getFullYear();
  return d.getDate() + " " + MOIS[d.getMonth()] + " à " + h;
}

/* ---------- Toast ---------- */
let _toastT;
function toast(texte, erreur) {
  const t = $("#toast");
  t.className = "toast" + (erreur ? " erreur" : "");
  t.textContent = texte;
  requestAnimationFrame(() => t.classList.add("visible"));
  clearTimeout(_toastT);
  _toastT = setTimeout(() => t.classList.remove("visible"), erreur ? 8000 : 5000);
}

/* ---------- État ---------- */
const S = {
  charge: false, hors: false, session: false, echecChargement: "",
  modules: [], salons: [], roles: [], salonsMap: new Map(), rolesMap: new Map(),
  base: {}, brouillon: {}, cle: null, erreurs: {}, general: {}, enCours: false, sig: "", reinit: null,
};
const mod = cle => S.modules.find(m => m.cle === cle);
const champDe = (m, cle) => m.champs.find(c => c.cle === cle);

/* ---------- Appels au serveur ---------- */
class ErreurApi extends Error {
  constructor(statut, detail, champ) { super(detail); this.statut = statut; this.detail = detail; this.champ = champ || null; }
}
async function api(url, methode, corps) {
  let r;
  try {
    r = await fetch(url, {method: methode || "GET", credentials: "same-origin", headers: corps !== undefined ? {"Content-Type": "application/json"} : {}, body: corps !== undefined ? JSON.stringify(corps) : undefined});
  } catch (e) {
    throw new ErreurApi(0, "Le panel ne répond pas. Vérifie la connexion puis réessaie.");
  }
  let data = null;
  try { data = await r.json(); } catch (e) { /* corps vide ou illisible */ }
  if (r.ok) { if (S.session) { S.session = false; rendreBandeaux(); } return data || {}; }
  if (r.status === 401 || r.status === 403) {
    S.session = true; rendreBandeaux();
    throw new ErreurApi(r.status, "Session expirée, reconnecte-toi.");
  }
  const detail = data && typeof data.detail === "string" ? data.detail
    : (r.status === 400 || r.status === 422 ? "Les valeurs envoyées ne sont pas valides." : "Le panel a répondu avec une erreur (code " + r.status + ").");
  throw new ErreurApi(r.status, detail, data && typeof data.champ === "string" ? data.champ : null);
}

/* ---------- Valeurs ---------- */
const LOGS = {automod: "Automod", moderation: "Sanctions", membres: "Arrivées et départs", messages: "Messages modifiés ou supprimés", roles: "Rôles", salons: "Salons"};
const SANCTIONS = [["avertir", "Avertir"], ["muet", "Rendre muet"], ["expulser", "Expulser"], ["bannir", "Bannir"]];
const DUREES = [["10m", "10 minutes"], ["1h", "1 heure"], ["6h", "6 heures"], ["1j", "1 jour"], ["7j", "7 jours"], ["28j", "28 jours"]];
const TYPES_SALON = {annonces: "annonces", forum: "forum", vocal: "vocal"};
const vide = v => v === null || v === undefined || v === "";
const egal = (a, b) => (vide(a) && vide(b)) || JSON.stringify(a) === JSON.stringify(b);

function normaliser(m) {
  const v = m.valeurs = m.valeurs || {};
  for (const c of m.champs) {
    const x = v[c.cle];
    if (["salons", "roles", "liste_texte", "motifs"].includes(c.type)) { if (!Array.isArray(x)) v[c.cle] = []; }
    else if (c.type === "logs") {
      const o = x && typeof x === "object" && !Array.isArray(x) ? x : {};
      for (const k of Object.keys(LOGS)) if (!(k in o)) o[k] = null;
      v[c.cle] = o;
    } else if (c.type === "bool") v[c.cle] = !!x;
    else if (x === undefined) v[c.cle] = null;
  }
  return m;
}
function diffs(m) {
  const b = S.base[m.cle], d = S.brouillon[m.cle];
  if (!b || !d) return [];
  const out = [];
  if (m.peut_couper && b.actif !== d.actif) out.push("actif");
  for (const c of m.champs) {
    const x = b.valeurs[c.cle], y = d.valeurs[c.cle];
    if (c.type === "logs") {
      for (const k of new Set([...Object.keys(x || {}), ...Object.keys(y || {})])) if (!egal((x || {})[k], (y || {})[k])) out.push(c.cle + "." + k);
    } else if (!egal(x, y)) out.push(c.cle);
  }
  return out;
}
const totalModifs = () => S.modules.reduce((n, m) => n + diffs(m).length, 0);

/* ---------- Salons et rôles ---------- */
const nomSalon = id => { const s = S.salonsMap.get(String(id)); return s ? s.nom : (S.salons.length ? "salon introuvable" : String(id)); };
const salonH = id => '<span class="salon">' + ico("hash", 13) + esc(nomSalon(id)) + "</span>";
const mention = id => '<span class="mention">#' + esc(nomSalon(id)) + "</span>";
function couleurRole(r) { return r && /^#[0-9a-f]{6}$/i.test(r.couleur || "") && r.couleur !== "#000000" ? r.couleur : "#99aab5"; }
function roleH(id) {
  const r = S.rolesMap.get(String(id));
  return '<span class="role" style="--c:' + couleurRole(r) + '"><i></i>' + esc(r ? r.nom : (S.roles.length ? "rôle introuvable" : String(id))) + "</span>";
}
const idOriginal = (liste, v) => { if (v === "" || v == null) return null; const x = liste.find(e => String(e.id) === String(v)); return x ? x.id : v; };
const libelleChoix = (c, v) => { const x = (c.choix || []).find(e => String(e.valeur) === String(v)); return x ? x.libelle : (v == null ? "" : String(v)); };

function optionsSalons(sel, libVide) {
  let h = '<option value="">' + esc(libVide) + "</option>";
  const groupes = new Map();
  for (const s of S.salons) {
    const g = s.categorie || "Sans catégorie";
    if (!groupes.has(g)) groupes.set(g, []);
    groupes.get(g).push(s);
  }
  for (const [g, liste] of groupes) {
    h += '<optgroup label="' + esc(g) + '">' + liste.map(s => '<option value="' + esc(s.id) + '"' + (String(s.id) === String(sel) ? " selected" : "") + ">" + esc(s.nom) + (TYPES_SALON[s.type] ? " (" + TYPES_SALON[s.type] + ")" : "") + "</option>").join("") + "</optgroup>";
  }
  if (!vide(sel) && !S.salonsMap.has(String(sel))) h += '<option value="' + esc(sel) + '" selected>Salon introuvable (' + esc(sel) + ")</option>";
  return h;
}
function optionsRoles(sel, libVide) {
  let h = '<option value="">' + esc(libVide) + "</option>" + S.roles.map(r => '<option value="' + esc(r.id) + '"' + (String(r.id) === String(sel) ? " selected" : "") + ">" + esc(r.nom) + "</option>").join("");
  if (!vide(sel) && !S.rolesMap.has(String(sel))) h += '<option value="' + esc(sel) + '" selected>Rôle introuvable (' + esc(sel) + ")</option>";
  return h;
}

/* ---------- Champs ---------- */
const fid = (m, c, sub) => "f-" + m.cle + "-" + c.cle + (sub ? "-" + sub : "");
const attrs = (m, c, sub) => 'id="' + fid(m, c, sub) + '" data-c="' + esc(c.cle) + '"' + (sub ? ' data-sub="' + esc(sub) + '"' : "") + ' data-k="f:' + esc(c.cle) + ":" + esc(sub || "") + '"';
const aideH = c => c.aide ? "<small>" + esc(c.aide) + "</small>" : "";

function saisieSalon(m, c, valeur, sub, libVide, label) {
  if (!S.salons.length) return '<input class="saisie" ' + attrs(m, c, sub) + ' type="text" inputmode="numeric" value="' + esc(valeur == null ? "" : valeur) + '" placeholder="Identifiant du salon" autocomplete="off" aria-label="' + esc(label) + '">';
  return '<select class="saisie" ' + attrs(m, c, sub) + ">" + optionsSalons(valeur, libVide) + "</select>";
}
function champErreur(m, c, html, aide) {
  const msg = (S.erreurs[m.cle] || {})[c.cle];
  return '<div class="champ' + (msg ? " en-erreur" : "") + '" data-champ="' + esc(c.cle) + '">' + html + (aide === false ? "" : typeof aide === "string" ? aide : aideH(c)) +
    (msg ? '<p class="msg-err" role="alert">' + ico("circle-alert", 15) + "<span>" + esc(msg) + "</span></p>" : "") + "</div>";
}
function chipsMulti(m, c, genre) {
  const cur = S.brouillon[m.cle].valeurs[c.cle];
  const chip = id => {
    const nom = genre === "roles" ? (S.rolesMap.get(String(id)) || {nom: String(id)}).nom : nomSalon(id);
    const x = '<button type="button" class="x" data-act="lst-del" data-c="' + esc(c.cle) + '" data-v="' + esc(id) + '" aria-label="Retirer ' + esc(nom) + '" data-k="x:' + esc(c.cle) + ":" + esc(id) + '">' + ico("x", 13) + "</button>";
    return genre === "roles" ? roleH(id).replace("</span>", x + "</span>") : '<span class="salon">' + ico("hash", 13) + esc(nom) + x + "</span>";
  };
  const chips = cur.map(chip).join("") || '<span class="aide">' + (genre === "roles" ? "Aucun rôle." : "Aucun salon.") + "</span>";
  const liste = genre === "roles" ? S.roles : S.salons;
  const label = genre === "roles" ? "Ajouter un rôle" : "Ajouter un salon";
  let ajout;
  if (liste.length) {
    const reste = liste.filter(e => !cur.some(x => String(x) === String(e.id)));
    ajout = reste.length ? '<select class="saisie ajout-sel" id="ajout-' + esc(c.cle) + '" data-add="' + esc(c.cle) + '" data-c="' + esc(c.cle) + '" data-k="f:' + esc(c.cle) + ':ajout" aria-label="' + label + '"><option value="">' + label + "</option>" +
      reste.map(e => '<option value="' + esc(e.id) + '">' + esc(e.nom) + "</option>").join("") + "</select>" : "";
  } else {
    ajout = '<div class="ajout"><input class="saisie" id="mot-' + esc(c.cle) + '" data-mot="' + esc(c.cle) + '" data-brut="1" inputmode="numeric" placeholder="Identifiant" aria-label="' + label + '" autocomplete="off"><button type="button" class="btn" data-act="mot-add" data-c="' + esc(c.cle) + '" data-brut="1">' + ico("plus", 16) + " Ajouter</button></div>";
  }
  return '<span class="lbl">' + esc(c.libelle) + '</span><div class="chips">' + chips + "</div>" + ajout;
}
function chipsTexte(m, c) {
  const cur = S.brouillon[m.cle].valeurs[c.cle];
  return '<span class="lbl">' + esc(c.libelle) + '</span><div class="chips">' + (cur.map(w => '<span class="chip">' + esc(w) + '<button type="button" class="x" data-act="lst-del" data-c="' + esc(c.cle) + '" data-v="' + esc(w) + '" aria-label="Retirer ' + esc(w) + '" data-k="x:' + esc(c.cle) + ":" + esc(w) + '">' + ico("x", 13) + "</button></span>").join("") || '<span class="aide">Aucun pour le moment.</span>') + "</div>" +
    '<div class="ajout"><input class="saisie" id="mot-' + esc(c.cle) + '" data-mot="' + esc(c.cle) + '" placeholder="Ajouter à la liste" aria-label="Ajouter à la liste ' + esc(c.libelle) + '" autocomplete="off"><button type="button" class="btn" data-act="mot-add" data-c="' + esc(c.cle) + '">' + ico("plus", 16) + " Ajouter</button></div>";
}
function selectDuree(m, c, i, p) {
  const t = p.type, desactive = t !== "muet" && t !== "bannir";
  const libVide = t === "bannir" ? "Définitif" : (t === "muet" ? "Choisir une durée" : "Aucune");
  let o = '<option value="">' + libVide + "</option>" + DUREES.map(([v, l]) => '<option value="' + v + '"' + (p.duree === v ? " selected" : "") + ">" + l + "</option>").join("");
  if (p.duree && !DUREES.some(d => d[0] === p.duree)) o += '<option value="' + esc(p.duree) + '" selected>' + esc(p.duree) + "</option>";
  return '<select class="saisie" id="pre-' + i + '-duree" data-pi="' + i + '" data-pf="duree" data-c="' + esc(c.cle) + '" data-k="pre:' + i + ':duree" aria-label="Durée du motif ' + (i + 1) + '"' + (desactive ? " disabled" : "") + ">" + o + "</select>";
}
function carteMotifs(m, c) {
  const cur = S.brouillon[m.cle].valeurs[c.cle];
  const msg = (S.erreurs[m.cle] || {})[c.cle];
  return '<div class="carte' + (msg ? " en-erreur" : "") + '" data-champ="' + esc(c.cle) + '"><h3>' + esc(c.libelle) + "</h3>" + (c.aide ? '<p class="aide" style="margin:-6px 0 12px">' + esc(c.aide) + "</p>" : "") +
    cur.map((p, i) => '<div class="pre"><input class="saisie" id="pre-' + i + '-libelle" value="' + esc(p.libelle) + '" data-pi="' + i + '" data-pf="libelle" data-c="' + esc(c.cle) + '" data-k="pre:' + i + ':libelle" aria-label="Motif ' + (i + 1) + '">' +
      '<select class="saisie" id="pre-' + i + '-type" data-pi="' + i + '" data-pf="type" data-c="' + esc(c.cle) + '" data-k="pre:' + i + ':type" aria-label="Sanction du motif ' + (i + 1) + '">' + SANCTIONS.map(([v, l]) => '<option value="' + v + '"' + (p.type === v ? " selected" : "") + ">" + l + "</option>").join("") + "</select>" +
      selectDuree(m, c, i, p) +
      '<button type="button" class="btn petit neg" data-act="pre-del" data-c="' + esc(c.cle) + '" data-i="' + i + '" aria-label="Supprimer le motif ' + esc(p.libelle) + '">' + ico("trash", 16) + "</button></div>").join("") +
    '<button type="button" class="btn" style="margin-top:12px" data-act="pre-add" data-c="' + esc(c.cle) + '">' + ico("plus", 16) + " Ajouter un motif</button>" +
    (msg ? '<p class="msg-err" role="alert" style="margin-top:10px">' + ico("circle-alert", 15) + "<span>" + esc(msg) + "</span></p>" : "") + "</div>";
}
function carteLogs(m, c) {
  const v = S.brouillon[m.cle].valeurs[c.cle];
  const msg = (S.erreurs[m.cle] || {})[c.cle];
  const cles = [...Object.keys(LOGS), ...Object.keys(v).filter(k => !(k in LOGS))];
  return '<div class="carte champs' + (msg ? " en-erreur" : "") + '" data-champ="' + esc(c.cle) + '"><h3>' + esc(c.libelle) + "</h3>" + (c.aide ? '<p class="aide" style="margin:-6px 0 0">' + esc(c.aide) + "</p>" : "") +
    cles.map(k => '<div class="champ"><label class="lbl" for="' + fid(m, c, k) + '">' + esc(LOGS[k] || k) + "</label>" + saisieSalon(m, c, v[k], k, "Ne pas noter", LOGS[k] || k) + "</div>").join("") +
    (msg ? '<p class="msg-err" role="alert">' + ico("circle-alert", 15) + "<span>" + esc(msg) + "</span></p>" : "") + "</div>";
}
/* Rendu d'un champ simple : renvoie {type, html} ; les cartes motifs et logs sont à part. */
function rendreChamp(m, c) {
  const d = S.brouillon[m.cle].valeurs, v = d[c.cle], id = fid(m, c);
  const lbl = '<label class="lbl" for="' + id + '">' + esc(c.libelle) + "</label>";
  switch (c.type) {
    case "salon": return champErreur(m, c, lbl + saisieSalon(m, c, v, "", "Aucun salon", c.libelle));
    case "role": return champErreur(m, c, lbl + (S.roles.length
      ? '<select class="saisie" ' + attrs(m, c) + ">" + optionsRoles(v, "Aucun rôle") + "</select>"
      : '<input class="saisie" ' + attrs(m, c) + ' type="text" inputmode="numeric" value="' + esc(v == null ? "" : v) + '" placeholder="Identifiant du rôle" autocomplete="off">'));
    case "salons": return champErreur(m, c, chipsMulti(m, c, "salons"));
    case "roles": return champErreur(m, c, chipsMulti(m, c, "roles"));
    case "bool": return champErreur(m, c, '<div class="opt"><label class="inter"><input type="checkbox" ' + attrs(m, c) + (v ? " checked" : "") + "> " + esc(c.libelle) + "</label>" + (c.aide ? "<small>" + esc(c.aide) + "</small>" : "") + "</div>", false);
    case "entier": {
      const borne = c.min != null && c.max != null ? "Entre " + c.min + " et " + c.max + "." : c.min != null ? "Au moins " + c.min + "." : c.max != null ? "Au plus " + c.max + "." : "";
      return champErreur(m, c, lbl + '<input class="saisie" type="number" inputmode="numeric" step="1"' + (c.min != null ? ' min="' + c.min + '"' : "") + (c.max != null ? ' max="' + c.max + '"' : "") + ' value="' + esc(v == null ? "" : v) + '" ' + attrs(m, c) + ">",
        c.aide ? aideH(c) : (borne ? "<small>" + borne + "</small>" : ""));
    }
    case "texte": return champErreur(m, c, lbl + '<input class="saisie" type="text" value="' + esc(v == null ? "" : v) + '" ' + attrs(m, c) + ' autocomplete="off">');
    case "liste_texte": return champErreur(m, c, chipsTexte(m, c));
    case "choix": return champErreur(m, c, lbl + '<select class="saisie" ' + attrs(m, c) + ">" + (c.choix || []).map(o => '<option value="' + esc(o.valeur) + '"' + (String(o.valeur) === String(v) ? " selected" : "") + ">" + esc(o.libelle) + "</option>").join("") +
      (!(c.choix || []).some(o => String(o.valeur) === String(v)) ? '<option value="' + esc(v) + '" selected>' + esc(v == null ? "Non défini" : v) + "</option>" : "") + "</select>");
    default: return champErreur(m, c, '<span class="aide">Champ non géré : ' + esc(c.libelle || c.cle) + "</span>", false);
  }
}
function rendreInfos(m) {
  if (!m.infos || !m.infos.length) return "";
  return '<div class="stat-ro">' + m.infos.map(i => '<div><b' + (String(i.valeur).length > 14 ? ' class="long"' : "") + ">" + esc(typeof i.valeur === "number" ? i.valeur.toLocaleString("fr-FR") : i.valeur) + "</b><span>" + esc(i.libelle) + "</span></div>").join("") + "</div>";
}
function cartes(m) {
  const out = [], pile = [];
  const vider = () => {
    if (!pile.length) return;
    const morceaux = [];
    for (let i = 0; i < pile.length; i++) {
      if (pile[i].type === "entier") {
        const run = [];
        while (i < pile.length && pile[i].type === "entier") run.push(pile[i++].html);
        i--;
        morceaux.push(run.length > 1 ? '<div class="g2">' + run.join("") + "</div>" : run[0]);
      } else morceaux.push(pile[i].html);
    }
    out.push('<div class="carte champs">' + morceaux.join("") + "</div>");
    pile.length = 0;
  };
  const infos = rendreInfos(m);
  if (infos) pile.push({type: "infos", html: infos});
  for (const c of m.champs) {
    if (c.type === "motifs") { vider(); out.push(carteMotifs(m, c)); }
    else if (c.type === "logs") { vider(); out.push(carteLogs(m, c)); }
    else pile.push({type: c.type, html: rendreChamp(m, c)});
  }
  vider();
  return out.join("") || '<div class="vide-bloc">Ce module n\'a aucun réglage à modifier.</div>';
}

/* ---------- Aperçu Discord ---------- */
function val(cle, type, re, pas) {
  const m = mod(cle), d = S.brouillon[cle];
  if (!m || !d) return undefined;
  for (const c of m.champs) {
    if (c.type !== type) continue;
    const t = (c.cle + " " + c.libelle).toLowerCase();
    if (re && !re.test(t)) continue;
    if (pas && pas.test(t)) continue;
    return d.valeurs[c.cle];
  }
  return undefined;
}
const dcUser = (nom, c, texte, h) => '<div class="msg"><span class="dava u" style="--c:' + c + '">' + esc(initiale(nom)) + '</span><div class="body"><div class="hd"><b>' + esc(nom) + "</b><time>" + h + "</time></div><div>" + texte + "</div></div></div>";
const heureMaintenant = () => { const d = new Date(); return "aujourd'hui à " + String(d.getHours()).padStart(2, "0") + ":" + String(d.getMinutes()).padStart(2, "0"); };
const dcBot = (contenu, h) => '<div class="msg"><span class="dava"></span><div class="body"><div class="hd"><b>DayHosting</b><span class="tag">BOT</span><time>' + (h || heureMaintenant()) + "</time></div>" + contenu + "</div></div>";
const emb = (titre, texte, champs, extra) => '<div class="emb"><h4>' + esc(titre) + "</h4>" + (texte ? '<div class="sm">' + texte + "</div>" : "") + (champs && champs.length ? '<div class="f">' + champs.map(([a, b]) => "<div><b>" + esc(a) + "</b>" + b + "</div>").join("") + "</div>" : "") + (extra || "") + "</div>";
const ou = (id, videTxt, debut) => !vide(id) ? '<p class="pv-ou">' + (debut || "Écrit dans") + " " + salonH(id) + "</p>" : '<p class="pv-ou">' + esc(videTxt) + "</p>";
const sep = h => h.replace('<p class="pv-ou">', '<p class="pv-ou" style="margin-top:16px">');
const nomRole = id => { const r = S.rolesMap.get(String(id)); return r ? r.nom : (vide(id) ? "" : String(id)); };

const APERCUS = {
  accueil() {
    const salon = val("accueil", "salon", null, /regl/), regl = val("accueil", "salon", /regl/), roles = val("accueil", "roles") || [], depart = val("accueil", "bool", /part|quitt|départ|depart/);
    return {pour: "Ce que voient les membres", html:
      ou(salon, "Aucun salon choisi : le bot n'écrit nulle part.") +
      '<div class="dc">' + dcBot("<div>Bienvenue <span class=\"mention\">@Kraken_77</span> ! Pense à lire " + (!vide(regl) ? mention(regl) : "le règlement") + " avant de discuter.</div>" +
        emb("Ho ! Un nouveau membre !", "Kraken_77 vient de rejoindre DayHosting.", [], '<div class="img"><span class="ava" style="--c:#5f3dc4">K</span><span>Kraken_77</span></div>')) + "</div>" +
      '<div class="pv-n"><span class="lbl">Rôles reçus automatiquement</span><div class="chips">' + (roles.length ? roles.map(roleH).join("") : '<span class="aide">Aucun rôle donné.</span>') + "</div></div>" +
      (depart ? '<p class="pv-ou" style="margin-top:16px">Quand un membre part</p><div class="dc">' + dcBot("<div>Kraken_77 a quitté le serveur.</div>") + "</div>" : "")};
  },
  reglement() {
    const salon = val("reglement", "salon", null, /partag|lien|entraide|aide/), partage = val("reglement", "salon", /partag|lien/), entraide = val("reglement", "salon", /entraide|aide/);
    return {pour: "Ce que voient les membres", html:
      ou(salon, "Aucun salon choisi.") +
      '<div class="dc">' + dcBot(emb("Règlement de DayHosting", "<ul><li>Restez respectueux, sans insultes ni harcèlement.</li><li>Pas de publicité sans l'accord de l'équipe.</li><li>Les demandes de support passent par un ticket.</li></ul>",
        [["Partager un lien", !vide(partage) ? mention(partage) : "Non affiché"], ["Besoin d'aide", !vide(entraide) ? mention(entraide) : "Non affiché"]])) + "</div>"};
  },
  etat() {
    const salon = val("etat", "salon"), role = val("etat", "role"), exclues = (val("etat", "liste_texte") || []).map(x => String(x).toLowerCase()), kener = String(val("etat", "texte", /kener|adresse|url|statut|page/) || "");
    const services = ["Serveurs de jeux", "Hébergement web", "VPS", "Panel client", "Home", "Support"].filter(s => !exclues.includes(s.toLowerCase()));
    return {pour: "Ce que voient les membres", html:
      ou(salon, "Aucun salon choisi.") +
      '<div class="dc">' + dcBot(emb("État des services DayHosting", "Mis à jour " + heureMaintenant() + (kener ? " depuis " + esc(kener.replace(/^https?:\/\//, "")) : ""), services.map(s => [s, "Opérationnel"]))) + "</div>" +
      '<p class="aide" style="margin-top:10px">' + (!vide(role) ? 'En cas d\'incident, le bot mentionne <span class="mention">@' + esc(nomRole(role)) + "</span>." : "Aucun rôle n'est prévenu en cas d'incident.") + "</p>"};
  },
  publications() {
    const annonces = val("publications", "salon", /annonce/), news = val("publications", "salon", /news|lettre/), role = val("publications", "role"), redac = val("publications", "bool", /redac|rédac|brouillon/);
    return {pour: "Ce que voient les membres", html:
      ou(annonces, "Aucun salon d'annonces : rien n'est publié.") +
      '<div class="dc">' + dcBot((!vide(role) ? '<div><span class="mention">@' + esc(nomRole(role)) + "</span></div>" : "") + emb("Maintenance du serveur Palworld", "Le serveur redémarre samedi à 4 h pour une mise à jour. Coupure d'environ 10 minutes.")) + "</div>" +
      sep(ou(news, "Newsletter coupée : aucun salon choisi.")) +
      (!vide(news) ? '<div class="dc">' + dcBot(emb("La lettre de décembre", "Nouveautés du mois, état des services et prochaines mises à jour.")) + "</div>" : "") +
      '<p class="aide" style="margin-top:10px">' + (redac ? "Le rédacteur propose un brouillon avant chaque envoi." : "Les textes sont écrits à la main par l'équipe.") + "</p>"};
  },
  bot() {
    const m = mod("bot"), activite = val("bot", "texte"), cType = m.champs.find(c => c.type === "choix"), type = cType ? libelleChoix(cType, S.brouillon.bot.valeurs[cType.cle]) : "";
    return {pour: "Ce que voient les membres", html:
      '<p class="pv-ou">Dans la liste des membres</p><div class="dc"><div class="pres"><span class="dava"></span><div><div class="hd"><b>DayHosting</b><span class="tag">BOT</span></div><div class="sm">' + esc((type + " " + (activite || "")).trim()) + "</div></div></div></div>"};
  },
  automod() {
    const mots = val("automod", "liste_texte", /mot|lien|interdit/) || val("automod", "liste_texte") || [], inv = val("automod", "bool", /invit/);
    const nb = val("automod", "entier", /mess/, /mention/), sec = val("automod", "entier", /seconde|dur|fen/), sanc = (m => m ? m.champs.find(c => c.type === "choix" && /spam|sanction/i.test(c.cle + " " + c.libelle)) : null)(mod("automod"));
    const sancVal = sanc ? S.brouillon.automod.valeurs[sanc.cle] : "aucune", sancTxt = sanc ? libelleChoix(sanc, sancVal) : "";
    const lm = mod("logs"), lc = lm && lm.champs.find(c => c.type === "logs"), logId = lc ? S.brouillon.logs.valeurs[lc.cle].automod : null;
    const aucune = !sanc || /^(aucune?|non|0|rien)$/i.test(String(sancVal));
    return {pour: "Ce que voit l'équipe dans les logs", html:
      (lc ? ou(logId, "Les logs de l'automod sont coupés : rien n'est noté.") : "") +
      '<div class="dc">' + dcBot(emb("Message supprimé", 'Mot interdit détecté dans <span class="mention">#général</span>.', [["Membre", "Kraken_77"], ["Mot", esc(mots[0] || "aucun mot configuré")], ["Action", "Message supprimé"]])) +
      (inv ? dcBot(emb("Invitation supprimée", 'Invitation Discord vers un autre serveur dans <span class="mention">#général</span>.', [["Membre", "Kraken_77"], ["Action", "Message supprimé"]])) : "") +
      (nb != null && sec != null ? dcBot(emb("Spam détecté", "Plus de " + esc(nb) + " messages en " + esc(sec) + " secondes.", [["Membre", "lea.mc"], ["Sanction", aucune ? "Message supprimé" : esc(sancTxt)]])) : "") + "</div>"};
  },
};
function formaterValeur(m, c, v) {
  switch (c.type) {
    case "salon": return !vide(v) ? salonH(v) : '<span class="mini">Aucun</span>';
    case "salons": return v.length ? v.map(salonH).join("") : '<span class="mini">Aucun</span>';
    case "role": return !vide(v) ? roleH(v) : '<span class="mini">Aucun</span>';
    case "roles": return v.length ? v.map(roleH).join("") : '<span class="mini">Aucun</span>';
    case "bool": return v ? '<span class="etat ok">Oui</span>' : '<span class="etat">Non</span>';
    case "liste_texte": return v.length ? esc(pluriel(v.length, "élément", "éléments")) : '<span class="mini">Vide</span>';
    case "motifs": return esc(pluriel(v.length, "motif", "motifs"));
    case "choix": return esc(libelleChoix(c, v));
    case "logs": return esc(pluriel(Object.values(v).filter(x => !vide(x)).length, "type noté", "types notés"));
    default: return vide(v) ? '<span class="mini">Vide</span>' : esc(v);
  }
}
function apercuResume(m) {
  const d = S.brouillon[m.cle].valeurs;
  const lignes = m.champs.map(c => '<li><span>' + esc(c.libelle) + '</span><span class="val">' + formaterValeur(m, c, d[c.cle]) + "</span></li>").join("");
  let extra = "";
  for (const c of m.champs) if (c.type === "logs") extra += '<ul class="pv-liste" style="margin-top:12px">' + Object.entries(d[c.cle]).map(([k, id]) => "<li><span>" + esc(LOGS[k] || k) + '</span><span class="val">' + (!vide(id) ? salonH(id) : '<span class="mini">Non noté</span>') + "</span></li>").join("") + "</ul>";
  return {pour: "Résumé des réglages", html: (lignes ? '<ul class="pv-liste">' + lignes + "</ul>" : '<div class="vide-bloc">Aucun réglage.</div>') + extra};
}

/* ---------- Rendu ---------- */
function garderFocus(fn) {
  const a = document.activeElement, k = a && a.dataset && a.dataset.k;
  const debut = a && "selectionStart" in a ? a.selectionStart : null, fin = a && "selectionEnd" in a ? a.selectionEnd : null;
  fn();
  if (k) {
    const n = document.querySelector('[data-k="' + CSS.escape(k) + '"]');
    if (n) { n.focus({preventScroll: true}); if (debut != null && n.setSelectionRange && /text|search|url|tel/.test(n.type || "")) { try { n.setSelectionRange(debut, fin); } catch (e) { /* type non gérable */ } } }
  }
}
function rendreBandeaux() {
  let h = "";
  if (S.charge && S.hors) h += '<div class="bandeau hors" role="status">' + ico("wifi-off", 18) + "<span>Bot hors ligne : noms des salons indisponibles</span></div>";
  if (S.session) h += '<div class="bandeau err" role="alert">' + ico("circle-alert", 18) + '<span>Session expirée, reconnecte-toi.</span><a class="btn petit" href="/login">Se reconnecter</a></div>';
  if (S.echecChargement) h += '<div class="bandeau err" role="alert">' + ico("circle-alert", 18) + "<span>" + esc(S.echecChargement) + '</span><button type="button" class="btn petit" data-act="recharger">Réessayer</button></div>';
  $("#bandeaux").innerHTML = h;
}
function rendreModules() {
  $("#mods").innerHTML = S.modules.map(o => {
    const d = S.brouillon[o.cle], n = diffs(o).length;
    return '<button type="button" class="mod" data-act="mod" data-v="' + esc(o.cle) + '" aria-current="' + (S.cle === o.cle) + '" data-k="mod-' + esc(o.cle) + '"><span class="dot' + (d.actif ? " on" : "") + '" title="' + (d.actif ? "Actif" : "Coupé") + '"></span>' + ico(o.icone, 18) +
      '<span class="tx"><b>' + esc(o.nom) + "</b><small>" + esc(o.resume) + "</small></span>" + (n ? '<span class="cnt" title="' + pluriel(n, "modification", "modifications") + '">' + n + "</span>" : "") + "</button>";
  }).join("");
  if (S.vu !== S.cle) {
    S.vu = S.cle;
    const cur = $("#mods [aria-current=true]");
    if (cur && $("#mods").scrollWidth > $("#mods").clientWidth) cur.scrollIntoView({inline: "center", block: "nearest"});
  }
}
function rendreForme() {
  const el = $("#forme");
  if (!S.charge) { el.innerHTML = S.echecChargement ? '<p class="chargement">Les réglages n\'ont pas pu être chargés.</p>' : '<p class="chargement">Chargement des réglages...</p>'; return; }
  const m = mod(S.cle);
  if (!m) { el.innerHTML = '<p class="chargement">Aucun module à afficher.</p>'; return; }
  const d = S.brouillon[m.cle], b = S.base[m.cle];
  const qui = m.modifie_par && m.modifie_le ? "Modifié par " + m.modifie_par + ", " + quand(m.modifie_le) + "." : m.modifie_le ? "Modifié " + quand(m.modifie_le) + "." : m.modifie_par ? "Modifié par " + m.modifie_par + "." : "";
  const actif = m.peut_couper
    ? '<label class="inter"><input type="checkbox" id="f-actif" data-c="actif" data-k="f:actif:" ' + (d.actif ? "checked" : "") + "> <span>" + (d.actif ? "Actif" : "Coupé") + "</span></label>"
    : '<span class="etat ok">Toujours actif</span>';
  const general = S.general[m.cle] ? '<div class="err" role="alert">' + ico("circle-alert", 18) + "<span>" + esc(S.general[m.cle]) + "</span></div>" : "";
  el.innerHTML = '<div class="fh"><div class="qui"><h2>' + esc(m.nom) + "</h2><p>" + esc(m.resume) + "</p>" + (qui ? '<span class="mini">' + esc(qui) + "</span>" : "") + "</div>" +
    '<div class="outils">' + actif + '<button type="button" class="btn petit discret" data-act="reinit"' + (S.enCours ? " disabled" : "") + ">" + ico("undo-2", 16) + " Réinitialiser</button></div></div>" +
    general +
    (d.actif ? "" : '<div class="coupe-note">Coupé : le bot ne fait rien ici. Les réglages restent enregistrés.</div>') +
    '<fieldset class="reglages"' + (d.actif ? "" : " disabled") + ">" + cartes(m) + "</fieldset>";
}
function rendreApercu() {
  const el = $("#apercu"), m = mod(S.cle);
  if (!S.charge || !m) { el.innerHTML = ""; return; }
  const d = S.brouillon[m.cle], r = APERCUS[m.cle] ? APERCUS[m.cle]() : apercuResume(m);
  el.innerHTML = '<div class="pv ' + (d.actif ? "" : "coupe") + '"><h2>' + esc(r.pour) + "</h2>" + (d.actif ? "" : '<p class="aide" style="margin:4px 0 8px">Module coupé : rien de tout cela n\'est envoyé.</p>') + '<div style="margin-top:8px">' + r.html + "</div></div>";
}
function rendreBarre() {
  const n = totalModifs();
  $("#barre-enr").innerHTML = (n
    ? '<div class="tt">' + ico("circle-alert", 18) + "<span>" + pluriel(n, "modification non enregistrée", "modifications non enregistrées") + "</span></div>"
    : '<div class="tt vide-t">Aucune modification en attente. Les changements s\'appliquent sans redémarrer le bot.</div>') +
    '<div class="btns"><button type="button" class="btn" data-act="reg-annuler"' + (n && !S.enCours ? "" : " disabled") + ">Annuler les modifications</button>" +
    '<button type="button" class="btn prim" data-act="reg-enregistrer"' + (n && !S.enCours ? "" : " disabled") + ">" + ico("save", 16) + (S.enCours ? " Enregistrement..." : " Enregistrer") + "</button></div>";
}
function renderReg() { garderFocus(() => { rendreBandeaux(); rendreModules(); rendreForme(); rendreApercu(); rendreBarre(); }); }
function majReg() { rendreModules(); rendreApercu(); rendreBarre(); }

/* ---------- Chargement ---------- */
function appliquerModule(m) {
  normaliser(m);
  const i = S.modules.findIndex(x => x.cle === m.cle);
  if (i >= 0) S.modules[i] = m; else S.modules.push(m);
  S.base[m.cle] = {actif: !!m.actif, valeurs: clone(m.valeurs)};
  S.brouillon[m.cle] = {actif: !!m.actif, valeurs: clone(m.valeurs)};
  delete S.erreurs[m.cle]; delete S.general[m.cle];
}
async function charger(silencieux) {
  let d;
  try { d = await api("/api/reglages"); }
  catch (e) {
    if (!silencieux) { S.echecChargement = e.detail; renderReg(); }
    else if (S.session) renderReg();
    return;
  }
  S.echecChargement = "";
  const sig = JSON.stringify(d);
  if (S.charge && sig === S.sig) { rendreBandeaux(); return; }
  S.sig = sig;
  S.hors = !d.bot_connecte;
  S.salons = Array.isArray(d.salons) ? d.salons : [];
  S.roles = Array.isArray(d.roles) ? d.roles : [];
  S.salonsMap = new Map(S.salons.map(s => [String(s.id), s]));
  S.rolesMap = new Map(S.roles.map(r => [String(r.id), r]));
  const anciens = S.modules;
  S.modules = [];
  for (const m of d.modules || []) {
    const avant = anciens.find(x => x.cle === m.cle);
    const sale = avant && S.base[m.cle] && diffs(avant).length > 0;
    const garde = sale ? clone(S.brouillon[m.cle]) : null, erreurs = S.erreurs[m.cle], general = S.general[m.cle];
    appliquerModule(m);
    if (garde) { S.brouillon[m.cle] = garde; if (erreurs) S.erreurs[m.cle] = erreurs; if (general) S.general[m.cle] = general; }
  }
  for (const cle of Object.keys(S.base)) if (!mod(cle)) { delete S.base[cle]; delete S.brouillon[cle]; }
  S.charge = true;
  const h = decodeURIComponent(location.hash.replace(/^#/, ""));
  if (!S.cle || !mod(S.cle)) S.cle = mod(h) ? h : (S.modules[0] ? S.modules[0].cle : null);
  renderReg();
}

/* ---------- Édition ---------- */
function oterErreur(cle, c) {
  const e = S.erreurs[cle];
  if (e && e[c]) {
    delete e[c];
    const w = document.querySelector('#forme [data-champ="' + CSS.escape(c) + '"]');
    if (w) { w.classList.remove("en-erreur"); const p = w.querySelector(":scope > .msg-err"); if (p) p.remove(); }
  }
}
function poser(t) {
  const m = mod(S.cle), c = champDe(m, t.dataset.c), d = S.brouillon[m.cle].valeurs;
  switch (c.type) {
    case "bool": d[c.cle] = t.checked; break;
    case "entier": d[c.cle] = t.value === "" ? "" : Number(t.value); break;
    case "texte": case "choix": d[c.cle] = t.value; break;
    case "salon": d[c.cle] = idOriginal(S.salons, t.value.trim()); break;
    case "role": d[c.cle] = idOriginal(S.roles, t.value.trim()); break;
    case "logs": d[c.cle][t.dataset.sub] = idOriginal(S.salons, t.value.trim()); break;
    default: return false;
  }
  oterErreur(m.cle, c.cle);
  return true;
}
function surChamp(e) {
  const t = e.target;
  if (!t.dataset || !S.charge) return;
  const m = mod(S.cle);
  if (!m) return;
  if (t.dataset.c === "actif") { if (e.type === "change") { S.brouillon[m.cle].actif = t.checked; renderReg(); } return; }
  if (t.dataset.c === undefined) return;
  const c = champDe(m, t.dataset.c);
  if (!c) return;
  const d = S.brouillon[m.cle].valeurs;
  if (t.dataset.add !== undefined) {
    if (e.type !== "change" || !t.value) return;
    const id = idOriginal(c.type === "roles" ? S.roles : S.salons, t.value);
    if (!d[c.cle].some(x => String(x) === String(id))) d[c.cle].push(id);
    oterErreur(m.cle, c.cle); renderReg(); return;
  }
  if (t.dataset.pi !== undefined) {
    const p = d[c.cle][Number(t.dataset.pi)];
    if (!p) return;
    const f = t.dataset.pf;
    p[f] = f === "duree" ? (t.value || null) : t.value;
    if (f === "type") {
      if (p.type !== "muet" && p.type !== "bannir") p.duree = null;
      else if (p.type === "muet" && !p.duree) p.duree = "1h";
    }
    oterErreur(m.cle, c.cle);
    if (f === "type") { if (e.type === "change") renderReg(); } else majReg();
    return;
  }
  if (e.type === "input" && (t.tagName === "SELECT" || t.type === "checkbox")) return;
  if (poser(t)) majReg();
}
function ajouterMot(cle, brut) {
  const m = mod(S.cle), c = champDe(m, cle);
  const inp = document.querySelector('[data-mot="' + CSS.escape(cle) + '"]');
  if (!inp) return;
  const v = inp.value.trim();
  if (!v) { inp.focus(); return; }
  const arr = S.brouillon[m.cle].valeurs[cle];
  if (!arr.some(x => String(x).toLowerCase() === v.toLowerCase())) arr.push(c.type === "liste_texte" ? v : idOriginal(c.type === "roles" ? S.roles : S.salons, v));
  oterErreur(m.cle, cle);
  renderReg();
  const n = document.querySelector('[data-mot="' + CSS.escape(cle) + '"]');
  if (n) n.focus();
}

/* ---------- Enregistrer, annuler, réinitialiser ---------- */
function verifierLocal(m) {
  const d = S.brouillon[m.cle].valeurs, e = {};
  for (const c of m.champs) {
    if (c.type !== "entier") continue;
    const v = d[c.cle];
    if (v === "" || v === null || !Number.isFinite(v)) e[c.cle] = "Entre un nombre.";
    else if (!Number.isInteger(v)) e[c.cle] = "Entre un nombre entier.";
    else if (c.min != null && v < c.min) e[c.cle] = "Entre un nombre supérieur ou égal à " + c.min + ".";
    else if (c.max != null && v > c.max) e[c.cle] = "Entre un nombre inférieur ou égal à " + c.max + ".";
  }
  return e;
}
function marquerErreur(m, e) {
  const champ = e.champ ? e.champ.split(".")[0] : null;
  S.erreurs[m.cle] = S.erreurs[m.cle] || {};
  if (champ && champDe(m, champ)) S.erreurs[m.cle][champ] = e.detail;
  else S.general[m.cle] = e.detail;
}
function montrerPremiereErreur() {
  const w = document.querySelector("#forme .en-erreur");
  if (!w) return;
  w.scrollIntoView({block: "center", behavior: "smooth"});
  const f = w.querySelector("input,select,textarea,button");
  if (f) f.focus({preventScroll: true});
}
async function enregistrer() {
  if (S.enCours) return;
  const aSauver = S.modules.filter(m => diffs(m).length);
  if (!aSauver.length) return;
  let local = null;
  for (const m of aSauver) {
    const e = verifierLocal(m);
    delete S.general[m.cle];
    S.erreurs[m.cle] = e;
    if (Object.keys(e).length && !local) local = m;
  }
  if (local) {
    S.cle = local.cle; renderReg(); montrerPremiereErreur();
    toast(local.nom + " : " + Object.values(S.erreurs[local.cle])[0], true);
    return;
  }
  S.enCours = true; renderReg();
  let reussis = 0;
  const echecs = [];
  for (const m of aSauver) {
    const n = diffs(m).length, d = S.brouillon[m.cle];
    try {
      const r = await api("/api/reglages/" + encodeURIComponent(m.cle), "PUT", {actif: d.actif, valeurs: d.valeurs});
      if (r.module) appliquerModule(r.module);
      else { S.base[m.cle] = clone(d); }
      reussis += n;
    } catch (e) {
      echecs.push({m, e});
      marquerErreur(m, e);
      if (e.statut === 401 || e.statut === 403) break;
    }
  }
  S.enCours = false;
  if (echecs.length) {
    const {m, e} = echecs[0];
    S.cle = m.cle;
    S.sig = "";
    renderReg(); montrerPremiereErreur();
    toast(m.nom + " : " + e.detail + (reussis ? " Les autres modules sont enregistrés." : ""), true);
  } else {
    S.sig = "";
    renderReg();
    toast(pluriel(reussis, "modification enregistrée, appliquée", "modifications enregistrées, appliquées") + " sans redémarrer le bot");
  }
}
function annulerTout() {
  for (const m of S.modules) { S.brouillon[m.cle] = clone(S.base[m.cle]); delete S.erreurs[m.cle]; delete S.general[m.cle]; }
  renderReg();
  toast("Modifications annulées");
}
function ouvrirReinit() {
  const m = mod(S.cle);
  if (!m) return;
  S.reinit = m.cle;
  $("#dlg-t").textContent = "Réinitialiser " + m.nom;
  $("#dlg-s").textContent = "Les réglages de ce module reviennent aux valeurs du fichier de configuration du bot." + (diffs(m).length ? " Les modifications non enregistrées de ce module sont perdues." : "");
  $("#dlg-ok").textContent = "Réinitialiser " + m.nom;
  $("#dlg-ok").disabled = false;
  const er = $("#dlg-err"); er.hidden = true; er.textContent = "";
  $("#dlg").showModal();
}
async function confirmerReinit() {
  const m = mod(S.reinit);
  if (!m) { $("#dlg").close(); return; }
  const ok = $("#dlg-ok"), er = $("#dlg-err");
  ok.disabled = true; er.hidden = true;
  try {
    const r = await api("/api/reglages/" + encodeURIComponent(m.cle) + "/reinitialiser", "POST");
    if (r.module) appliquerModule(r.module);
    $("#dlg").close();
    S.sig = "";
    renderReg();
    toast(m.nom + " réinitialisé");
  } catch (e) {
    er.innerHTML = ico("circle-alert", 18) + "<span>" + esc(e.detail) + "</span>";
    er.hidden = false; ok.disabled = false;
  }
}

/* ---------- Événements ---------- */
const ACT = {
  mod: b => { S.cle = b.dataset.v; try { history.replaceState(null, "", "#" + S.cle); } catch (e) { /* aperçu hors page */ } renderReg(); },
  "lst-del": b => {
    const m = mod(S.cle), arr = S.brouillon[m.cle].valeurs[b.dataset.c], i = arr.findIndex(x => String(x) === b.dataset.v);
    if (i >= 0) arr.splice(i, 1);
    oterErreur(m.cle, b.dataset.c); renderReg();
  },
  "mot-add": b => ajouterMot(b.dataset.c, b.dataset.brut),
  "pre-add": b => {
    const m = mod(S.cle);
    S.brouillon[m.cle].valeurs[b.dataset.c].push({libelle: "Nouveau motif", type: "avertir", duree: null});
    renderReg();
    const l = $$("[data-pf=libelle]");
    if (l.length) { l[l.length - 1].focus(); l[l.length - 1].select(); }
  },
  "pre-del": b => { const m = mod(S.cle); S.brouillon[m.cle].valeurs[b.dataset.c].splice(Number(b.dataset.i), 1); oterErreur(m.cle, b.dataset.c); renderReg(); },
  "reg-annuler": () => annulerTout(),
  "reg-enregistrer": () => enregistrer(),
  reinit: () => ouvrirReinit(),
  "dlg-fermer": () => $("#dlg").close(),
  "dlg-ok": () => confirmerReinit(),
  recharger: () => { S.echecChargement = ""; rendreBandeaux(); charger(false); },
};
document.addEventListener("click", e => {
  const b = e.target.closest("[data-act]");
  if (!b || b.disabled) return;
  const f = ACT[b.dataset.act];
  if (f) f(b, e);
});
document.addEventListener("input", surChamp);
document.addEventListener("change", surChamp);
document.addEventListener("keydown", e => {
  const t = e.target;
  if (t.dataset && t.dataset.mot && e.key === "Enter") { e.preventDefault(); ajouterMot(t.dataset.mot, t.dataset.brut); }
});
window.addEventListener("beforeunload", e => { if (totalModifs() > 0) { e.preventDefault(); e.returnValue = ""; } });
window.addEventListener("hashchange", () => {
  const h = decodeURIComponent(location.hash.replace(/^#/, ""));
  if (S.charge && mod(h) && h !== S.cle) { S.cle = h; renderReg(); }
});

/* ---------- Démarrage ---------- */
$$("i[data-i]").forEach(i => { i.outerHTML = ico(i.dataset.i, 16); });
setInterval(() => {
  const a = document.activeElement;
  const saisie = a && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName) && a.closest("#forme");
  if (document.hidden || S.enCours || $("#dlg").open || saisie) return;
  charger(true);
}, 30000);
document.addEventListener("visibilitychange", () => { if (!document.hidden && !S.enCours && !$("#dlg").open) charger(true); });
const _h = decodeURIComponent(location.hash.replace(/^#/, ""));
if (_h) S.cle = _h;
rendreBandeaux(); rendreForme(); rendreBarre();
charger(false);
