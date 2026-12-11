/* Panel Modération (option C, vue serveur). Routes : /api/mod/*. Navigation par hash : #a-traiter, #muets, #bans, #journal, #membre/<id>. */
"use strict";
const ICONES = {
  "search": "<path d=\"m21 21-4.34-4.34\"/><circle cx=\"11\" cy=\"11\" r=\"8\"/>",
  "flag": "<path d=\"M4 22V4a1 1 0 0 1 .4-.8A6 6 0 0 1 8 2c3 0 5 2 7.333 2q2 0 3.067-.8A1 1 0 0 1 20 4v10a1 1 0 0 1-.4.8A6 6 0 0 1 16 16c-3 0-5-2-8-2a6 6 0 0 0-4 1.528\"/>",
  "mic-off": "<path d=\"M12 19v3\"/><path d=\"M15 9.34V5a3 3 0 0 0-5.68-1.33\"/><path d=\"M16.95 16.95A7 7 0 0 1 5 12v-2\"/><path d=\"M18.89 13.23A7 7 0 0 0 19 12v-2\"/><path d=\"m2 2 20 20\"/><path d=\"M9 9v3a3 3 0 0 0 5.12 2.12\"/>",
  "mic": "<path d=\"M12 19v3\"/><path d=\"M19 10v2a7 7 0 0 1-14 0v-2\"/><rect x=\"9\" y=\"2\" width=\"6\" height=\"13\" rx=\"3\"/>",
  "ban": "<circle cx=\"12\" cy=\"12\" r=\"10\"/><path d=\"M4.929 4.929 19.07 19.071\"/>",
  "scroll-text": "<path d=\"M15 12h-5\"/><path d=\"M15 8h-5\"/><path d=\"M19 17V5a2 2 0 0 0-2-2H4\"/><path d=\"M8 21h12a2 2 0 0 0 2-2v-1a1 1 0 0 0-1-1H11a1 1 0 0 0-1 1v1a2 2 0 1 1-4 0V5a2 2 0 1 0-4 0v2a1 1 0 0 0 1 1h3\"/>",
  "chevron-down": "<path d=\"m6 9 6 6 6-6\"/>",
  "arrow-left": "<path d=\"m12 19-7-7 7-7\"/><path d=\"M19 12H5\"/>",
  "user": "<path d=\"M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2\"/><circle cx=\"12\" cy=\"7\" r=\"4\"/>",
  "check": "<path d=\"M20 6 9 17l-5-5\"/>",
  "user-x": "<path d=\"M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2\"/><circle cx=\"9\" cy=\"7\" r=\"4\"/><line x1=\"17\" x2=\"22\" y1=\"8\" y2=\"13\"/><line x1=\"22\" x2=\"17\" y1=\"8\" y2=\"13\"/>",
  "door-open": "<path d=\"M10 21H2\"/><path d=\"M10 3H7a2 2 0 00-2 2v16\"/><path d=\"M14 12h.01\"/><path d=\"M19 21V5a2 2 0 00-1.675-1.974l-6.163-1.013A1 1 0 0010 3v18a1 1 0 001.124.992z\"/><path d=\"M22 21h-3\"/>",
  "shield": "<path d=\"M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z\"/>",
  "hash": "<line x1=\"4\" x2=\"20\" y1=\"9\" y2=\"9\"/><line x1=\"4\" x2=\"20\" y1=\"15\" y2=\"15\"/><line x1=\"10\" x2=\"8\" y1=\"3\" y2=\"21\"/><line x1=\"16\" x2=\"14\" y1=\"3\" y2=\"21\"/>",
  "triangle-alert": "<path d=\"m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3\"/><path d=\"M12 9v4\"/><path d=\"M12 17h.01\"/>",
  "undo-2": "<path d=\"M9 14 4 9l5-5\"/><path d=\"M4 9h10.5a5.5 5.5 0 0 1 5.5 5.5a5.5 5.5 0 0 1-5.5 5.5H11\"/>",
  "sticky-note": "<path d=\"M21 9a2.4 2.4 0 0 0-.706-1.706l-3.588-3.588A2.4 2.4 0 0 0 15 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2z\"/><path d=\"M15 3v5a1 1 0 0 0 1 1h5\"/>",
  "user-check": "<path d=\"m16 11 2 2 4-4\"/><path d=\"M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2\"/><circle cx=\"9\" cy=\"7\" r=\"4\"/>",
  "copy": "<rect width=\"14\" height=\"14\" x=\"8\" y=\"8\" rx=\"2\" ry=\"2\"/><path d=\"M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2\"/>",
  "shield-off": "<path d=\"m2 2 20 20\"/><path d=\"M5 5a1 1 0 0 0-1 1v7c0 5 3.5 7.5 7.67 8.94a1 1 0 0 0 .67.01c2.35-.82 4.48-1.97 5.9-3.71\"/><path d=\"M9.309 3.652A12.252 12.252 0 0 0 11.24 2.28a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1v7a9.784 9.784 0 0 1-.08 1.264\"/>",
  "command": "<path d=\"M15 6v12a3 3 0 1 0 3-3H6a3 3 0 1 0 3 3V6a3 3 0 1 0-3 3h12a3 3 0 1 0-3-3\"/>",
  "corner-down-left": "<path d=\"M20 4v7a4 4 0 0 1-4 4H4\"/><path d=\"m9 10-5 5 5 5\"/>",
  "circle-alert": "<circle cx=\"12\" cy=\"12\" r=\"10\"/><line x1=\"12\" x2=\"12\" y1=\"8\" y2=\"12\"/><line x1=\"12\" x2=\"12.01\" y1=\"16\" y2=\"16\"/>",
  "megaphone": "<path d=\"M11 6a13 13 0 0 0 8.4-2.8A1 1 0 0 1 21 4v12a1 1 0 0 1-1.6.8A13 13 0 0 0 11 14H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2z\"/><path d=\"M6 14a12 12 0 0 0 2.4 7.2 2 2 0 0 0 3.2-2.4A8 8 0 0 1 10 14\"/><path d=\"M8 6v8\"/>",
  "x": "<path d=\"M18 6 6 18\"/><path d=\"m6 6 12 12\"/>",
  "gavel": "<path d=\"m14 13-8.381 8.38a1 1 0 0 1-3.001-3l8.384-8.381\"/><path d=\"m16 16 6-6\"/><path d=\"m21.5 10.5-8-8\"/><path d=\"m8 8 6-6\"/><path d=\"m8.5 7.5 8 8\"/>",
  "trash": "<path d=\"M10 11v6\"/><path d=\"M14 11v6\"/><path d=\"M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6\"/><path d=\"M3 6h18\"/><path d=\"M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2\"/>",
  "layout-dashboard": "<rect width=\"7\" height=\"9\" x=\"3\" y=\"3\" rx=\"1\"/><rect width=\"7\" height=\"5\" x=\"14\" y=\"3\" rx=\"1\"/><rect width=\"7\" height=\"9\" x=\"14\" y=\"12\" rx=\"1\"/><rect width=\"7\" height=\"5\" x=\"3\" y=\"16\" rx=\"1\"/>",
  "external-link": "<path d=\"M15 3h6v6\"/><path d=\"M10 14 21 3\"/><path d=\"M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6\"/>",
};

/* ===================== Outils ===================== */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
function ico(nom, taille = 16) {
  return `<svg class="ico" width="${taille}" height="${taille}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONES[nom] || ""}</svg>`;
}
const norm = s => String(s ?? "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
const p2 = n => String(n).padStart(2, "0");
const maj = t => t.replace(/^./, c => c.toUpperCase());
const bas = t => t ? t[0].toLowerCase() + t.slice(1) : t;
const initiale = p => String(p || "?").trim()[0]?.toUpperCase() || "?";
const nb = x => Array.isArray(x) ? x.length : Number(x) || 0;
const pluriel = (n, un, plus) => `${n} ${n > 1 ? plus : un}`;
const COULEURS = ["#e8590c", "#2f9e44", "#3b5bdb", "#9c36b5", "#c2255c", "#0c8599", "#868e96", "#d9480f"];
const couleur = id => COULEURS[[...String(id)].reduce((a, c) => a + c.charCodeAt(0), 0) % COULEURS.length];
const couleurRole = c => /^#[0-9a-f]{3,8}$/i.test(c || "") ? c : "#99aab5";
const urlSure = u => /^https:\/\//i.test(u || "") ? u : "";
function ava(m, cls = "") {
  const img = urlSure(m.avatar) ? `<img src="${esc(m.avatar)}" alt="" loading="lazy" referrerpolicy="no-referrer">` : "";
  return `<span class="ava ${cls}" style="--c:${couleur(m.id)}">${esc(initiale(m.pseudo || m.id))}${img}</span>`;
}
/* Si l'avatar ne charge pas, l'initiale reste visible. */
document.addEventListener("error", e => { if (e.target.tagName === "IMG" && e.target.closest(".ava,.dava")) e.target.remove(); }, true);

/* ===================== Dates (le serveur envoie de l'ISO 8601 UTC) ===================== */
const MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."];
const dateDe = iso => { const d = new Date(iso); return isNaN(d) ? null : d; };
function quand(iso, court = false) {
  const d = dateDe(iso); if (!d) return "";
  const n = new Date();
  const jour = x => new Date(x.getFullYear(), x.getMonth(), x.getDate());
  const ecart = Math.round((jour(d) - jour(n)) / 864e5);
  const h = `${p2(d.getHours())}:${p2(d.getMinutes())}`;
  if (ecart === 0) return court ? h : "aujourd'hui à " + h;
  if (ecart === -1) return "hier à " + h;
  if (ecart === 1) return "demain à " + h;
  if (d.getFullYear() !== n.getFullYear()) return `${d.getDate()} ${MOIS[d.getMonth()]} ${d.getFullYear()}`;
  return `${d.getDate()} ${MOIS[d.getMonth()]}` + (court ? "" : " à " + h);
}
function jusqua(iso) {
  const q = quand(iso);
  return /^(aujourd'hui|demain) à /.test(q) ? "jusqu'à " + q.replace(/^aujourd'hui à /, "") : "jusqu'au " + q;
}
function depuis(iso) {
  const d = dateDe(iso); if (!d) return "";
  const m = Math.floor((Date.now() - d) / 6e4);
  if (m < 1) return "à l'instant";
  if (m < 60) return `${m} min`;
  if (m < 1440) return `${Math.floor(m / 60)} h`;
  const j = Math.floor(m / 1440);
  if (j < 31) return pluriel(j, "jour", "jours");
  if (j < 365) return `${Math.floor(j / 30)} mois`;
  const a = Math.floor(j / 365); return pluriel(a, "an", "ans");
}
const ilya = iso => { const t = depuis(iso); return !t ? "" : t === "à l'instant" ? t : "il y a " + t; };
function reste(iso) {
  const d = dateDe(iso); if (!d) return "";
  const m = Math.round((d - Date.now()) / 6e4);
  if (m <= 0) return "terminé";
  if (m < 60) return `dans ${m} min`;
  if (m < 1440) { const h = Math.floor(m / 60), r = m % 60; return `dans ${h} h` + (r ? ` ${r} min` : ""); }
  const j = Math.round(m / 1440); return `dans ${pluriel(j, "jour", "jours")}`;
}
const actif = iso => { const d = dateDe(iso); return !!d && d > Date.now(); };
/* "7j" -> "7 jours" */
function dureeLongue(s) {
  const m = String(s || "").replace(/\s+/g, "").match(/^(\d+)(min|m|h|j)$/i);
  if (!m) return String(s || "");
  const n = +m[1], u = m[2].toLowerCase();
  return u === "j" ? pluriel(n, "jour", "jours") : u === "h" ? pluriel(n, "heure", "heures") : `${n} min`;
}

/* ===================== API ===================== */
class ErreurApi extends Error { constructor(statut, message) { super(message); this.statut = statut; } }
function sessionExpiree(oui) { $("#bandeau").hidden = !oui; }
function texteErreur(d, statut) {
  if (d && typeof d.detail === "string" && d.detail.trim()) return d.detail;
  if (d && Array.isArray(d.detail)) return "Les informations envoyées sont invalides.";
  return `Le serveur a répondu ${statut}.`;
}
async function api(methode, url, corps) {
  const opt = {method: methode, credentials: "same-origin", headers: {Accept: "application/json"}};
  if (corps !== undefined) { opt.headers["Content-Type"] = "application/json"; opt.body = JSON.stringify(corps); }
  let r, d = null;
  try { r = await fetch(url, opt); } catch (e) { throw new ErreurApi(0, "Le panel ne répond pas. Vérifie ta connexion puis réessaie."); }
  try { d = await r.json(); } catch (e) { d = null; }
  const avecDetail = d && typeof d.detail === "string" && d.detail.trim();
  /* 401 : session finie. 403 : session ou rôle refusé sur une lecture ; sur une action, la phrase du serveur s'affiche telle quelle. */
  if (r.status === 401 || (r.status === 403 && (methode === "GET" || !avecDetail)) || (r.redirected && /\/login/.test(r.url))) {
    sessionExpiree(true);
    throw new ErreurApi(r.status || 401, "Session expirée, reconnecte-toi.");
  }
  if (!r.ok) throw new ErreurApi(r.status, texteErreur(d, r.status));
  if (d === null) throw new ErreurApi(r.status, "Le serveur a envoyé une réponse illisible.");
  sessionExpiree(false);
  return d;
}

/* ===================== Toast ===================== */
let _toastT;
function toast(texte, {annuler, erreur} = {}) {
  let t = $(".toast");
  if (!t) { t = document.createElement("div"); t.className = "toast"; t.setAttribute("role", "status"); t.setAttribute("aria-live", "polite"); document.body.append(t); }
  t.className = "toast" + (erreur ? " err" : "");
  t.innerHTML = `<span>${esc(texte)}</span>` + (annuler ? `<button type="button">Annuler</button>` : "");
  if (annuler) t.querySelector("button").onclick = () => { t.classList.remove("visible"); annuler(); };
  requestAnimationFrame(() => t.classList.add("visible"));
  clearTimeout(_toastT); _toastT = setTimeout(() => t.classList.remove("visible"), erreur ? 9000 : annuler ? 8000 : 5000);
}

/* ===================== Dialogue de confirmation ===================== */
function demander({titre, texte = "", champ = null, placeholder = "", ok, non = "Fermer", danger = false}) {
  return new Promise(res => {
    const d = $("#dlg"); let fini = false;
    $("#dlg-t").textContent = titre; $("#dlg-p").textContent = texte; $("#dlg-p").hidden = !texte;
    $("#dlg-c").hidden = !champ; $("#dlg-l").textContent = champ || ""; $("#dlg-raison").value = ""; $("#dlg-raison").placeholder = placeholder;
    $("#dlg-ok").textContent = ok; $("#dlg-ok").className = "btn " + (danger ? "danger" : "prim");
    $("#dlg-non").textContent = non;
    const fin = v => { if (fini) return; fini = true; res(v); };
    $("#dlg-non").onclick = () => { d.close(); };
    $("#dlg-f").onsubmit = e => { e.preventDefault(); fin({raison: $("#dlg-raison").value.trim()}); d.close(); };
    d.onclose = () => fin(null);
    d.showModal(); (champ ? $("#dlg-raison") : $("#dlg-ok")).focus();
  });
}

/* ===================== État ===================== */
const S = {
  vue: "accueil", id: null, ecran: "liste",
  resume: null, lat: [], motifs: [],
  d: {sig: null, muets: null, bans: null, journal: null},
  fiche: null, erreurVue: null, filtre: "tout", ferme: {},
  occupe: false, jeton: 0,
  cmd: {texte: "", mp: null, jours: 0, masque: false, actif: 0, liste: [], erreur: "", sig: undefined},
};
const VUES = ["a-traiter", "muets", "bans", "journal"];

function lireHash() {
  const [a, b] = decodeURIComponent(location.hash.replace(/^#/, "")).split("/");
  const avant = S.id;
  if (a === "membre" && /^\d{3,25}$/.test(b || "")) { S.vue = "membre"; S.id = b; S.ecran = "detail"; }
  else if (VUES.includes(a)) { S.vue = a; S.id = null; S.ecran = "detail"; }
  else { S.vue = "accueil"; S.id = null; S.ecran = "liste"; }
  if (S.id !== avant) { S.fiche = null; S.filtre = "tout"; S.cmd = {texte: "", mp: null, jours: 0, masque: false, actif: 0, liste: [], erreur: "", sig: undefined}; }
  S.erreurVue = null;
}
function aller(h) {
  if (location.hash.replace(/^#/, "") === h) naviguer(); else location.hash = h;
}
async function naviguer() {
  lireHash(); rendre();
  await rafraichir();
}
const versMembre = id => { if ($("#pal").open) $("#pal").close(); aller("membre/" + id); };

/* ===================== Chargement ===================== */
async function chargerResume() {
  const r = await api("GET", "/api/mod/resume");
  S.resume = {a_traiter: nb(r.a_traiter), muets: nb(r.muets), bans: nb(r.bans), journal: r.journal || []};
}
async function chargerLat() { S.lat = (await api("GET", "/api/mod/membres?q=")).membres || []; }
async function chargerMotifs() { S.motifs = (await api("GET", "/api/mod/motifs")).motifs || []; }
async function chargerVue() {
  const jeton = S.jeton, id = S.id, v = S.vue;
  const ok = () => jeton === S.jeton && v === S.vue && id === S.id;
  if (v === "a-traiter") { const r = await api("GET", "/api/mod/signalements"); if (ok()) S.d.sig = r.signalements || []; }
  else if (v === "muets") { const r = await api("GET", "/api/mod/muets"); if (ok()) S.d.muets = r.muets || []; }
  else if (v === "bans") { const r = await api("GET", "/api/mod/bans"); if (ok()) S.d.bans = r.bans || []; }
  else if (v === "journal") { const r = await api("GET", "/api/mod/journal?limite=100"); if (ok()) S.d.journal = r.journal || []; }
  else if (v === "membre") { const r = await api("GET", "/api/mod/membres/" + encodeURIComponent(id)); if (ok()) S.fiche = r; }
}
async function rafraichir(silencieux = false) {
  const jeton = ++S.jeton;
  const echecs = [];
  const tache = p => p.catch(e => { echecs.push(e); });
  await Promise.all([tache(chargerResume()), tache(chargerLat()), tache(chargerVue()), S.motifs.length ? null : tache(chargerMotifs())]);
  if (jeton !== S.jeton) return;
  const e = echecs[0];
  S.erreurVue = e && !silencieux ? e.message : (e && !S.fiche && S.vue === "membre" ? e.message : null);
  if (e && S.vue === "membre" && e.statut === 404) S.fiche = null;
  rendre();
}
const occupe = () => {
  if ($$("dialog").some(d => d.open)) return true;
  const a = document.activeElement;
  if (a && (a.id === "q-accueil" || a.id === "pal-q")) return true;
  return !!a && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName) && a.id !== "cmd" && !!a.value;
};
setInterval(() => { if (!document.hidden && !S.occupe && !occupe()) rafraichir(true); }, 30000);

/* ===================== Rendu général ===================== */
const derniere = {};
function poser(el, html, sig) {
  const c = el.querySelector(".contenu,.fl");
  const st = derniere[el.id] === sig && c ? c.scrollTop : 0;
  derniere[el.id] = sig;
  el.innerHTML = html;
  const n = el.querySelector(".contenu,.fl"); if (n) n.scrollTop = st;
}
function rendre() {
  const n = S.resume ? S.resume.a_traiter : 0;
  const c = $("#compteur"); c.hidden = !S.resume; c.textContent = n ? `${n} à traiter` : "Rien à traiter";
  $("#pt").textContent = n; $("#pt").hidden = !n;
  $("#vue").dataset.ecran = S.ecran;
  document.body.classList.toggle("fiche-ouverte", S.vue === "membre" && !!S.fiche);
  rendreLat(); rendrePri();
}
const tete = (titre, sous = "") => `<div class="tete"><button type="button" class="btn discret petit retour" data-a="retour" aria-label="Retour à la liste">${ico("arrow-left", 16)}</button><div class="tt"><h2>${titre}</h2>${sous ? `<p>${sous}</p>` : ""}</div></div>`;
const chargement = () => `<div class="contenu"><p class="charge">Chargement…</p></div>`;
const erreurHTML = (msg) => `<div class="contenu"><div class="col"><div class="erreur-vue">${ico("circle-alert", 18)}<div><p>${esc(msg)}</p><button type="button" class="btn petit" data-a="reessayer">Réessayer</button></div></div></div></div>`;
function cat(cle, titre, contenu) {
  const f = S.ferme[cle];
  return `<div class="cat${f ? " ferme" : ""}"><button type="button" data-a="cat" data-k="${cle}" aria-expanded="${!f}">${ico("chevron-down", 12)}${esc(titre)}</button><div class="rangs">${contenu}</div></div>`;
}

/* ===================== Colonne de gauche ===================== */
const estMuet = m => actif(m.muet_jusqu_a);
function rendreLat() {
  const el = $("#lat"), st = el.scrollTop;
  const r = S.resume || {a_traiter: 0, muets: 0, bans: 0};
  const v = S.vue;
  const rang = (id, ic, nom, n, gris) => `<button type="button" class="rang" data-a="mod-vue" data-v="${id}"${v === id ? ' aria-current="true"' : ""}>${ico(ic, 16)}<span class="nom">${nom}</span>${n ? `<span class="pt${gris ? " g" : ""}">${n}</span>` : ""}</button>`;
  const mb = S.lat.map(m => {
    const mini = (m.banni ? ico("ban", 13) : !m.present ? ico("door-open", 13) : "") + (estMuet(m) ? ico("mic-off", 13) : "") + (m.signalements ? ico("flag", 13) : "");
    return `<button type="button" class="rang" data-a="ouvre-membre" data-id="${esc(m.id)}"${v === "membre" && S.id === m.id ? ' aria-current="true"' : ""}>${ava(m, "p")}<span class="nom">${esc(m.pseudo)}</span><span class="mini">${mini}</span></button>`;
  }).join("") || `<p class="rang-vide">Aucun membre à suivre pour le moment.</p>`;
  el.innerHTML = `
    <button type="button" class="rech" data-a="ouvre-pal">${ico("search", 16)}<span>Chercher un membre</span><span class="kbd">Ctrl K</span></button>
    ${cat("file", "Salons de modération", rang("accueil", "search", "Recherche", 0) + rang("a-traiter", "flag", "À traiter", r.a_traiter) + rang("muets", "mic-off", "Muets en cours", r.muets, true) + rang("bans", "ban", "Bans", r.bans, true) + rang("journal", "scroll-text", "Journal", 0))}
    ${cat("membres", "Membres à suivre", mb)}`;
  el.scrollTop = st;
}

/* ===================== Recherche (palette et accueil) ===================== */
function etatsMembre(m) {
  const r = [];
  if (m.banni) r.push({c: "ban", t: "Banni"}); else if (!m.present) r.push({c: "", t: "Parti"});
  if (estMuet(m)) r.push({c: "muet", t: "Muet"});
  if (m.signalements) r.push({c: "sig", t: "À traiter"});
  return r;
}
const badgesMembre = m => etatsMembre(m).map(e => `<span class="pil ${e.c}">${esc(e.t)}</span>`).join("");
function resHTML(m, i, act) {
  return `<button type="button" class="res${i === act ? " act" : ""}" data-i="${i}" role="option">${ava(m, "p")}<span class="tx"><b>${esc(m.pseudo)}</b><small>${esc(m.nom || "")}${m.nom ? ", " : ""}<span class="num-id">${esc(m.id)}</span></small></span><span class="badges">${badgesMembre(m)}</span></button>`;
}
/* Une recherche garde son état : on la rebranche sur de nouveaux éléments à chaque rendu. */
function creerRecherche() {
  const E = {q: "", items: [], i: 0, seq: 0, fini: false, inp: null, liste: null, minuteur: 0};
  const dessiner = () => {
    if (!E.liste) return;
    const q = E.q.trim();
    if (!E.fini) E.liste.innerHTML = "";
    else if (!E.items.length) E.liste.innerHTML = `<p class="res-t">Aucun membre ne correspond. Colle un identifiant Discord complet pour retrouver quelqu'un qui n'est plus sur le serveur.</p>`;
    else E.liste.innerHTML = (q ? "" : `<p class="res-t">Membres à suivre en ce moment</p>`) + E.items.map((m, k) => resHTML(m, k, E.i)).join("");
    const a = E.liste.querySelector(".res.act"); if (a) a.scrollIntoView({block: "nearest"});
  };
  const chercher = async () => {
    const seq = ++E.seq, q = E.q.trim();
    try {
      const r = await api("GET", "/api/mod/membres?q=" + encodeURIComponent(q));
      if (seq !== E.seq) return;
      E.items = r.membres || [];
    } catch (e) {
      if (seq !== E.seq) return;
      E.items = []; E.liste && (E.liste.innerHTML = `<p class="res-t">${esc(e.message)}</p>`); return;
    }
    E.fini = true; E.i = 0; dessiner();
  };
  const ouvrir = m => { if (m) versMembre(m.id); };
  E.attacher = (inp, liste) => {
    E.inp = inp; E.liste = liste; inp.value = E.q; dessiner();
    inp.addEventListener("input", () => { E.q = inp.value; clearTimeout(E.minuteur); E.minuteur = setTimeout(chercher, 180); });
    inp.addEventListener("focus", () => { if (!E.fini) chercher(); });
    inp.addEventListener("keydown", e => {
      if (e.key === "ArrowDown") { E.i = Math.min(E.items.length - 1, E.i + 1); dessiner(); e.preventDefault(); }
      else if (e.key === "ArrowUp") { E.i = Math.max(0, E.i - 1); dessiner(); e.preventDefault(); }
      else if (e.key === "Enter") { e.preventDefault(); ouvrir(E.items[E.i]); }
    });
    liste.addEventListener("click", e => { const b = e.target.closest(".res"); if (b) ouvrir(E.items[+b.dataset.i]); });
    liste.addEventListener("mousemove", e => { const b = e.target.closest(".res"); if (b && +b.dataset.i !== E.i) { E.i = +b.dataset.i; liste.querySelectorAll(".res").forEach((x, k) => x.classList.toggle("act", k === E.i)); } });
  };
  E.reset = () => { E.q = ""; E.fini = false; E.items = []; E.i = 0; if (E.inp) E.inp.value = ""; chercher(); };
  return E;
}
const rechPalette = creerRecherche(), rechAccueil = creerRecherche();
function ouvrirPalette() {
  const d = $("#pal"); if (!d.open) d.showModal();
  rechPalette.reset(); $("#pal-q").focus();
}

/* ===================== Zone principale ===================== */
function rendrePri() {
  const el = $("#pri");
  if (S.vue === "membre") {
    if (!S.fiche) { poser(el, tete("Fiche du membre") + (S.erreurVue ? erreurHTML(S.erreurVue) : chargement()), "membre-attente" + !!S.erreurVue); return; }
    rendreFiche(el); return;
  }
  const w = S.vue;
  const donnees = {"a-traiter": S.d.sig, muets: S.d.muets, bans: S.d.bans, journal: S.d.journal}[w];
  let html;
  if (w === "accueil") html = vueAccueil();
  else if (donnees === null) html = (w === "a-traiter" ? tete("À traiter") : w === "muets" ? tete("Muets en cours") : w === "bans" ? tete("Bans") : tete("Journal")) + (S.erreurVue ? erreurHTML(S.erreurVue) : chargement());
  else html = w === "a-traiter" ? vueATraiter() : w === "muets" ? vueMuets() : w === "bans" ? vueBans() : vueJournal();
  poser(el, html, "v:" + w + (S.erreurVue ? "!" : ""));
  if (w === "accueil") { const q = $("#q-accueil"); if (q) rechAccueil.attacher(q, $("#res-accueil")); }
}
function vueAccueil() {
  const r = S.resume || {a_traiter: 0, muets: 0, bans: 0, journal: []};
  return tete("Chercher un membre", "Par pseudo, nom ou identifiant Discord") + `<div class="contenu"><div class="col accueil-mod">
    <label class="grande">${ico("search", 22)}<input id="q-accueil" type="text" autocomplete="off" placeholder="Chercher un membre, un identifiant…" aria-label="Chercher un membre"><span class="kbd">Ctrl K</span></label>
    <div id="res-accueil" class="resultats" role="listbox"></div>
    <div class="trois">
      <button type="button" class="compte" data-a="mod-vue" data-v="a-traiter"><b>${r.a_traiter}</b><span>À traiter</span></button>
      <button type="button" class="compte" data-a="mod-vue" data-v="muets"><b>${r.muets}</b><span>Muets en cours</span></button>
      <button type="button" class="compte" data-a="mod-vue" data-v="bans"><b>${r.bans}</b><span>Bans actifs</span></button>
    </div>
    <h3 class="st">Dernières actions</h3>
    ${r.journal.length ? `<div class="liste jrs">${r.journal.slice(0, 5).map(jHTML).join("")}</div>` : `<div class="vide">Aucune action pour le moment.</div>`}
  </div></div>`;
}

/* Journal */
const VERBES = {avertir: "a averti", muet: "a rendu muet", lever: "a levé le muet de", expulser: "a expulsé", bannir: "a banni", debannir: "a débanni", note: "a ajouté une note sur", annuler: "a annulé la sanction de", classer: "a classé sans suite un signalement sur"};
function jHTML(j) {
  const v = VERBES[j.action] || `a fait « ${j.action} » sur`;
  const qui = /^automod$/i.test(j.auteur || "") ? "Automod" : j.auteur || "Inconnu";
  const cible = j.membre_id ? `<button type="button" class="lien" data-a="ouvre-membre" data-id="${esc(j.membre_id)}">${esc(j.pseudo || j.membre_id)}</button>` : esc(j.pseudo || "");
  const d = j.duree ? (j.action === "muet" ? " pendant " : " pour ") + esc(dureeLongue(j.duree)) : "";
  const r = j.raison ? ` (${esc(bas(j.raison))})` : "";
  const fin = j.sanction_id && j.active === false ? ` <span class="pil">Plus active</span>` : "";
  return `<div class="jr"><time>${esc(quand(j.date))}</time><span><b>${esc(qui)}</b> ${v} ${cible}${d}${r}${fin}</span></div>`;
}
function vueJournal() {
  const L = S.d.journal;
  return tete("Journal", "Actions du panel, des commandes et de l'automod") + `<div class="contenu"><div class="col">${L.length ? `<div class="liste jrs">${L.map(jHTML).join("")}</div>` : `<div class="vide">Aucune action pour le moment.</div>`}</div></div>`;
}

/* Signalements */
const salonPil = s => `<span class="salon">${ico("hash", 12)}${esc(String(s.salon_nom || s.salon_id || "salon").replace(/^#/, ""))}</span>`;
const parQui = s => `Signalement n° ${esc(s.id)}, par ${esc(Array.isArray(s.signale_par) ? s.signale_par.join(" et ") : s.signale_par || "un membre")}`;
function messageHTML(s) {
  const lien = urlSure(s.lien);
  return `<div class="dc"><div class="msg"><div class="dava" style="--c:${couleur(s.membre_id)}">${esc(initiale(s.pseudo))}</div><div class="body"><div class="hd"><b>${esc(s.pseudo || s.membre_id)}</b>${s.cree_le ? `<time>${esc(maj(quand(s.cree_le)))}</time>` : ""}</div>
    ${s.contenu ? `<div class="texte">${esc(s.contenu)}</div>` : `<div class="suppr">Contenu indisponible</div>`}${lien ? `<div style="margin-top:6px"><a href="${esc(lien)}" target="_blank" rel="noopener noreferrer">Voir le message dans Discord</a></div>` : ""}</div></div></div>`;
}
function vueATraiter() {
  const L = [...S.d.sig].sort((a, b) => String(a.cree_le).localeCompare(String(b.cree_le)));
  const corps = !L.length
    ? `<div class="vide"><p><b>Rien à traiter.</b></p><p>Les signalements des membres arriveront ici.</p><button type="button" class="btn" data-a="ouvre-pal">${ico("search", 16)} Chercher un membre</button></div>`
    : L.map(s => `<article class="sig"><div class="sig-h">${ava({id: s.membre_id, pseudo: s.pseudo})}
        <div class="tt"><b>${esc(s.pseudo || s.membre_id)}</b><div class="sm">dans ${salonPil(s)}, ${esc(quand(s.cree_le))}</div></div>
        <span class="sanc note">${ico("flag", 12)}Signalement n° ${esc(s.id)}</span></div>
        <p>Signalé par ${esc(Array.isArray(s.signale_par) ? s.signale_par.join(" et ") : s.signale_par || "un membre")} : <b>${esc(s.motif || "sans motif")}</b></p>
        ${messageHTML(s)}
        <div class="sig-a"><button type="button" class="btn prim" data-a="ouvre-membre" data-id="${esc(s.membre_id)}">${ico("user", 16)} Ouvrir la fiche de ${esc(s.pseudo || s.membre_id)}</button><button type="button" class="btn" data-a="classer" data-s="${esc(s.id)}">${ico("check", 16)} Classer sans suite</button></div></article>`).join("");
  return tete("À traiter", L.length ? `${L.length} à examiner, du plus ancien au plus récent` : "") + `<div class="contenu"><div class="col">${corps}</div></div>`;
}
async function classer(id, ouvert) {
  const r = await demander({titre: `Classer le signalement n° ${id} sans suite`, texte: "Le signalement sort de la liste à traiter, sans sanction.", champ: "Raison (facultatif)", placeholder: "Par exemple : fausse alerte", ok: "Classer sans suite", non: "Garder"});
  if (!r) return;
  try { await api("POST", `/api/mod/signalements/${encodeURIComponent(id)}/classer`, {raison: r.raison || "Classé sans suite depuis le panel"}); toast(`Signalement n° ${id} classé sans suite`); }
  catch (e) { toast(e.message, {erreur: true}); }
  await rafraichir(true);
}

/* Muets et bans */
function vueMuets() {
  const L = S.d.muets;
  const corps = L.length ? `<div class="liste">${L.map(m => `<div class="lm">${ava(m)}<div class="tx"><b>${esc(m.pseudo)}</b> <span class="sanc muet">${ico("mic-off", 12)}Muet</span><p>${esc(m.raison || "Aucun motif précisé")}. ${m.fin ? `Fin ${esc(quand(m.fin))} (${esc(reste(m.fin))}).` : ""}</p></div><div class="ac"><button type="button" class="btn petit" data-a="leve" data-m="${esc(m.id)}" data-p="${esc(m.pseudo)}">${ico("mic", 14)} Lever le muet</button><button type="button" class="btn petit discret" data-a="ouvre-membre" data-id="${esc(m.id)}">Fiche</button></div></div>`).join("")}</div>`
    : `<div class="vide"><p><b>Aucun muet en cours.</b></p></div>`;
  return tete("Muets en cours", pluriel(L.length, "membre", "membres")) + `<div class="contenu"><div class="col">${corps}</div></div>`;
}
function vueBans() {
  const tous = S.d.bans, temp = tous.filter(b => b.fin), def = tous.filter(b => !b.fin);
  const ligne = b => `<div class="lm">${ava(b)}<div class="tx"><b>${esc(b.pseudo)}</b> <span class="sanc bannir">${ico("ban", 12)}${b.fin ? "Ban temporaire" : "Définitif"}</span><p>${esc(b.raison || "Aucun motif précisé")}. ${b.fin ? `Fin ${esc(quand(b.fin))} (${esc(reste(b.fin))}).` : ""}</p></div><div class="ac"><button type="button" class="btn petit" data-a="debannir" data-m="${esc(b.id)}" data-p="${esc(b.pseudo)}">${ico("user-check", 14)} Débannir</button><button type="button" class="btn petit discret" data-a="ouvre-membre" data-id="${esc(b.id)}">Fiche</button></div></div>`;
  const bloc = (titre, L, vide) => `<h3 class="st">${titre} (${L.length})</h3>` + (L.length ? `<div class="liste">${L.map(ligne).join("")}</div>` : `<div class="vide">${vide}</div>`);
  return tete("Bans", "Pour bannir ou débannir par identifiant, utilise la recherche") + `<div class="contenu"><div class="col">${bloc("Bans temporaires", temp, "Aucun ban temporaire.")}${bloc("Bans définitifs", def, "Aucun ban définitif.")}</div></div>`;
}
/* Lever un muet ou débannir depuis une liste : on demande la raison, puis on appelle /api/mod/actions. */
async function levee(action, id, pseudo) {
  const bannir = action === "debannir";
  const r = await demander({titre: bannir ? `Débannir ${pseudo}` : `Lever le muet de ${pseudo}`, champ: "Raison (facultatif)", placeholder: "Pourquoi lève-t-on la sanction ?", ok: bannir ? "Débannir" : "Lever le muet", non: "Garder la sanction"});
  if (!r) return;
  try {
    const res = await api("POST", "/api/mod/actions", {membre_id: id, action, raison: r.raison || (bannir ? "Débanni depuis le panel" : "Muet levé depuis le panel"), duree: null, jours_messages: 0, mp: false, signalement_id: null});
    toast(res.message || (bannir ? `${pseudo} débanni` : `Muet de ${pseudo} levé`));
  } catch (e) { toast(e.message, {erreur: true}); }
  await rafraichir(true);
}

/* ===================== Fiche membre ===================== */
const FILTRES = [["tout", "Tout"], ["sanctions", "Sanctions"], ["signalements", "Signalements"], ["automod", "Automod"], ["notes", "Notes"]];
const IC_ACTION = {avertir: "triangle-alert", muet: "mic-off", expulser: "door-open", bannir: "ban"};
function classeSanction(titre) {
  const n = norm(titre);
  return n.includes("avert") ? "avertir" : n.includes("muet") ? "muet" : n.includes("expuls") ? "expulser" : n.includes("ban") ? "bannir" : "";
}
function evHTML(e) {
  const t = e.type;
  const tm = `<time>${esc(quand(e.date))}</time>`;
  const par = e.auteur ? `<span class="sm">par ${esc(e.auteur)}</span>` : "";
  let mk, cn, passe = "";
  if (t === "sanction") {
    const k = classeSanction(e.titre), cls = e.active === false ? "fini" : k;
    mk = `<span class="mk ${cls}">${ico(IC_ACTION[k] || "gavel", 17)}</span>`;
    passe = e.active === false ? " passe" : "";
    cn = `<div class="l1e"><span class="sanc ${cls}">${esc(e.titre || "Sanction")}</span>${par}${tm}</div>
      ${e.texte ? `<p class="motif">${esc(e.texte)}</p>` : ""}${e.active ? `<p class="etat">En cours</p>` : ""}
      ${e.annulable && e.sanction_id ? `<div class="bt"><button type="button" class="btn petit" data-a="annule" data-s="${esc(e.sanction_id)}" data-t="${esc(e.titre || "Sanction")}" data-q="${esc(quand(e.date))}" data-x="${esc(e.texte || "")}">${ico("undo-2", 14)} Annuler la sanction</button></div>` : ""}`;
  } else if (t === "automod") {
    mk = `<span class="mk auto">${ico("shield", 17)}</span>`;
    cn = `<div class="l1e"><b>${esc(e.titre || "Automod")}</b>${tm}</div>${e.texte ? `<p class="motif">${esc(e.texte)}</p>` : ""}${e.annulable && e.sanction_id ? `<div class="bt"><button type="button" class="btn petit" data-a="annule" data-s="${esc(e.sanction_id)}" data-t="${esc(e.titre || "Sanction de l'automod")}" data-q="${esc(quand(e.date))}" data-x="${esc(e.texte || "")}">${ico("undo-2", 14)} Annuler la sanction</button></div>` : ""}`;
  } else if (t === "note") {
    mk = `<span class="mk note">${ico("sticky-note", 17)}</span>`;
    cn = `<div class="l1e"><b>${esc(e.titre || "Note" + (e.auteur ? " de " + e.auteur : ""))}</b>${tm}</div><p class="motif">${esc(e.texte)}</p>${e.note_id ? `<div class="bt"><button type="button" class="btn petit discret" data-a="note-suppr" data-n="${esc(e.note_id)}">${ico("trash", 14)} Supprimer la note</button></div>` : ""}`;
  } else if (t === "signalement") {
    mk = `<span class="mk sig">${ico("flag", 17)}</span>`;
    cn = `<div class="l1e"><b>${esc(e.titre || "Signalement")}</b>${par}${tm}</div>${e.texte ? `<p class="motif">${esc(e.texte)}</p>` : ""}`;
  } else if (t === "annulation") {
    mk = `<span class="mk fini">${ico("undo-2", 17)}</span>`;
    cn = `<div class="l1e"><b>${esc(e.titre || "Sanction annulée")}</b>${par}${tm}</div>${e.texte ? `<p class="motif">${esc(e.texte)}</p>` : ""}`;
  } else {
    mk = `<span class="mk">${ico(t === "depart" ? "door-open" : "user-check", 17)}</span>`;
    cn = `<div class="l1e"><b>${esc(e.titre || (t === "depart" ? "A quitté le serveur" : "A rejoint le serveur"))}</b>${tm}</div>${e.texte ? `<p class="etat">${esc(e.texte)}</p>` : ""}`;
  }
  return `<li class="ev${passe}">${mk}<div class="cn">${cn}</div></li>`;
}
const filtreOk = (e, k) => k === "tout" || (k === "sanctions" && (e.type === "sanction" || e.type === "annulation")) || (k === "signalements" && e.type === "signalement") || (k === "automod" && e.type === "automod") || (k === "notes" && e.type === "note");

/* Quand ni l'avertissement, ni le muet, ni l'expulsion ne sont possibles, on affiche la raison en clair au-dessus de la chronologie. */
function blocages(f) {
  const p = f.peut || {};
  if (p.avertir && p.muet && p.expulser && !p.avertir.ok && !p.muet.ok && !p.expulser.ok) return [...new Set([p.avertir.raison].filter(Boolean))];
  return [];
}
function corpsFiche(f) {
  const ch = f.chronologie || [];
  const L = ch.filter(e => filtreOk(e, S.filtre));
  const sigs = f.signalements || [];
  const mu = estMuet(f);
  const casier = ch.filter(e => e.type === "sanction" || (e.type === "automod" && e.sanction_id)).length;
  const notes = ch.filter(e => e.type === "note").length;
  const pills = [
    mu ? `<span class="sanc muet">${ico("mic-off", 12)}Muet ${esc(jusqua(f.muet_jusqu_a))}</span>` : "",
    f.ban ? `<span class="sanc bannir">${ico("ban", 12)}${f.ban.fin ? "Banni " + esc(jusqua(f.ban.fin)) : "Banni définitivement"}</span>` : "",
    !f.present && !f.ban ? `<span class="pil">${ico("door-open", 12)}N'est plus sur le serveur</span>` : "",
    f.bot ? `<span class="pil">Bot</span>` : "",
  ].join("");
  const roles = (f.roles || []).map(r => `<span class="role" style="--c:${esc(couleurRole(r.couleur))}"><i></i>${esc(r.nom)}</span>`).join("") || `<span class="sm">Aucun rôle</span>`;
  const bloc = blocages(f);
  return `<div class="col">
    <section class="idt">${ava(f, "g")}<div>
      <h3>${esc(f.pseudo)} ${f.nom ? `<span>${esc(f.nom)}</span>` : ""}</h3>
      <div class="idt-id"><span class="num-id">${esc(f.id)}</span><button type="button" class="btn discret petit" data-a="copie" data-v="${esc(f.id)}">${ico("copy", 14)} Copier</button></div>
      ${pills ? `<div class="pills">${pills}</div>` : ""}
    </div></section>
    <dl class="faits">
      <div><dt>Compte</dt><dd title="${esc(quand(f.cree_le))}">${f.cree_le ? esc(maj(ilya(f.cree_le))) : "Inconnu"}</dd></div>
      <div><dt>Arrivée sur le serveur</dt><dd title="${esc(quand(f.arrive_le))}">${f.arrive_le ? esc(maj(ilya(f.arrive_le))) : "Pas sur le serveur"}</dd></div>
      <div><dt>Casier</dt><dd>${pluriel(casier, "sanction", "sanctions")}</dd></div>
      <div><dt>Notes</dt><dd>${pluriel(notes, "note", "notes")}</dd></div>
    </dl>
    <div class="chips" style="margin-top:12px">${roles}</div>
    ${bloc.length ? `<div class="erreur-bot">${ico("shield-off", 18)}<ul>${bloc.map(b => `<li>${esc(b)}</li>`).join("")}</ul></div>` : ""}
    ${sigs.map(s => `<section class="epingle"><div class="ent">${ico("flag", 18)}<b>${parQui(s)} : ${esc(s.motif || "sans motif")}</b><button type="button" class="btn petit" data-a="classer" data-s="${esc(s.id)}">Classer sans suite</button></div><p class="sm">Dans ${salonPil(s)}, ${esc(quand(s.cree_le))}. Une sanction posée ici peut classer le signalement.</p>${messageHTML(s)}</section>`).join("")}
    <div class="filtres"><h3 class="st">Chronologie</h3>${FILTRES.map(([k, t]) => `<button type="button" class="chip" data-a="filtre" data-k="${k}" aria-pressed="${S.filtre === k}">${t}</button>`).join("")}</div>
    ${L.length ? `<ol class="chrono">${L.map(evHTML).join("")}</ol>` : `<div class="vide">Rien à montrer avec ce filtre.</div>`}
  </div>`;
}
let barreSig = "";
function rendreFiche(el) {
  const f = S.fiche;
  let c = el.querySelector(`.fiche[data-id="${CSS.escape(f.id)}"]`);
  if (!c) {
    el.innerHTML = tete("Fiche du membre", "Chronologie et actions de modération") + `<div class="fiche" data-id="${esc(f.id)}"><div class="fl"></div><div id="barre-h"></div></div>`;
    c = el.querySelector(".fiche"); barreSig = "";
  }
  const fl = c.querySelector(".fl"), st = fl.scrollTop;
  fl.innerHTML = corpsFiche(f); fl.scrollTop = st;
  const sig = JSON.stringify([f.peut, f.present, f.id]);
  if (sig !== barreSig) {
    const avait = document.activeElement && document.activeElement.id === "cmd";
    barreSig = sig;
    $("#barre-h").innerHTML = barre(f);
    brancherBarre();
    if (avait || (!c.dataset.vu && innerWidth > 860 && !$$("dialog").some(d => d.open))) { const i = $("#cmd"); if (i) i.focus(); }
    c.dataset.vu = "1";
  }
}

/* ===================== Barre de commande ===================== */
const CMDS = [
  {k: "avertir", t: "/avertir", args: "motif", d: "Ajoute un avertissement au casier", ico: "triangle-alert", nom: "Avertir"},
  {k: "muet", t: "/muet", args: "durée motif", d: "Rend le membre muet pour une durée", ico: "mic-off", nom: "Rendre muet"},
  {k: "expulser", t: "/expulser", args: "motif", d: "Expulse le membre, il peut revenir", ico: "door-open", nom: "Expulser"},
  {k: "bannir", t: "/bannir", args: "durée motif", d: "Bannit, définitivement si aucune durée", ico: "ban", nom: "Bannir"},
  {k: "lever", t: "/lever", args: "motif", d: "Lève le muet en cours", ico: "mic", nom: "Lever le muet"},
  {k: "debannir", t: "/débannir", args: "motif", d: "Lève le ban en cours", ico: "user-check", nom: "Débannir"},
  {k: "note", t: "/note", args: "texte", d: "Ajoute une note pour l'équipe", ico: "sticky-note", nom: "Note"},
];
const ALIAS = {avertir: ["avertir", "warn"], muet: ["muet", "mute"], expulser: ["expulser", "kick"], bannir: ["bannir", "ban"], debannir: ["debannir", "unban"], lever: ["lever", "unmute"], note: ["note"]};
const SANCTIONS = ["avertir", "muet", "expulser", "bannir"];
const DUREES = ["10m", "1h", "6h", "1j", "7j", "28j"];
const peutDe = (f, k) => (f.peut && f.peut[k]) || {ok: false, raison: "Action indisponible."};
function barre(f) {
  const cur = analyser(S.cmd.texte).cmd;
  const chips = CMDS.map(c => {
    const p = peutDe(f, c.k);
    return `<button type="button" class="chip" data-a="cmd-chip" data-k="${c.k}" aria-pressed="${cur === c.k}"${p.ok ? "" : ` aria-disabled="true" title="${esc(p.raison)}"`}>${ico(c.ico, 14)}${esc(c.nom)}</button>`;
  }).join("");
  return `<div class="barre"><div class="sug" id="sug" hidden></div>
    <div class="acts" role="toolbar" aria-label="Actions sur ${esc(f.pseudo)}">${chips}</div>
    <div class="zone">${ico("command", 18)}<input id="cmd" type="text" autocomplete="off" spellcheck="false" placeholder="Tape / pour une commande, par exemple /muet 1h Spam" aria-label="Commande de modération pour ${esc(f.pseudo)}"><button type="button" class="btn prim" data-a="envoyer" id="envoyer" aria-label="Envoyer la commande">${ico("corner-down-left", 16)}<span class="txt"> Envoyer</span></button></div></div>`;
}
function parseDuree(reste, cle) {
  const d = reste.match(/^(\d{1,4})\s?(minutes?|min|m|heures?|h|jours?|j|d)\b\s*(.*)$/i);
  if (!d) return null;
  const n = +d[1], u = d[2].toLowerCase();
  const unite = u.startsWith("m") ? "min" : u.startsWith("h") ? "h" : "j";
  const minutes = n * {min: 1, h: 60, j: 1440}[unite];
  const err = n < 1 ? "La durée doit être d'au moins 1." : cle === "muet" && minutes > 28 * 1440 ? "Un muet dure 28 j au maximum." : "";
  return {label: `${n} ${unite}`, minutes, compact: `${n}${unite === "min" ? "m" : unite}`, err, reste: d[3]};
}
function analyser(t) {
  t = (t || "").trim();
  if (!t) return {vide: true};
  if (!t.startsWith("/")) return {horsCmd: true};
  const mot = t.slice(1).split(/\s+/)[0] || "";
  const cle = Object.keys(ALIAS).find(k => ALIAS[k].includes(norm(mot)));
  if (!cle) return {inconnu: mot};
  let reste = t.slice(1 + mot.length).trim();
  const a = {cmd: cle, motif: "", duree: null, definitif: false, manque: [], erreurs: []};
  if (cle === "muet" || cle === "bannir") {
    const d = parseDuree(reste, cle);
    if (d) { a.duree = d; if (d.err) a.erreurs.push(d.err); reste = d.reste; }
    else if (cle === "bannir") { const f = reste.match(/^(def|définitif|definitif|permanent)\b\s*(.*)$/i); if (f) reste = f[2]; a.definitif = true; }
    else a.manque.push("duree");
  }
  a.motif = reste.trim();
  return a;
}
function verifier(a, f) {
  if (a.erreurs && a.erreurs.length) return a.erreurs[0];
  const p = peutDe(f, a.cmd);
  if (!p.ok) return p.raison || "Action indisponible.";
  if (a.cmd === "note" && !a.motif) return "Écris le texte de la note.";
  return "";
}
const mpDefaut = f => f.mp_defaut ?? true;
const phrase = (a, f) => {
  const p = f.pseudo, mp = S.cmd.mp ?? mpDefaut(f);
  const mpTxt = f.present ? (mp ? ", MP envoyé" : ", sans MP") : "";
  const mo = a.motif ? `, motif ${a.motif}` : ", sans motif";
  switch (a.cmd) {
    case "avertir": return `Avertir ${p}${mo}${mpTxt}`;
    case "muet": return a.duree ? `Rendre ${p} muet pendant ${dureeLongue(a.duree.compact)}${mo}${mpTxt}` : `Rendre ${p} muet : indique la durée`;
    case "expulser": return `Expulser ${p}${mo}${mpTxt}`;
    case "bannir": return `Bannir ${p} ${a.duree ? "pour " + dureeLongue(a.duree.compact) : "définitivement"}${mo}` + (S.cmd.jours ? `, ${pluriel(S.cmd.jours, "jour", "jours")} de messages supprimés` : "") + mpTxt;
    case "debannir": return `Débannir ${p}${a.motif ? ", motif " + a.motif : ""}`;
    case "lever": return `Lever le muet de ${p}${a.motif ? ", motif " + a.motif : ""}`;
    default: return `Ajouter une note sur ${p} : « ${a.motif || "…"} »`;
  }
};
const courtType = p => p.type === "avertir" ? "avertissement" : p.type === "muet" ? `muet ${p.duree || ""}`.trim() : p.type === "expulser" ? "expulsion" : p.duree ? `ban ${p.duree}` : "ban définitif";
const compactDuree = d => String(d || "").replace(/\s+/g, "").replace(/^(\d+)min$/i, "$1m");
function commandesHTML(t, f) {
  const q = norm(t.slice(1));
  let L = CMDS.slice();
  const filtre = L.filter(c => ALIAS[c.k].some(x => x.startsWith(q)));
  if (filtre.length) L = filtre;
  S.cmd.liste = L; S.cmd.actif = Math.min(S.cmd.actif, L.length - 1);
  return `<p class="sug-t">${t.startsWith("/") ? "Commandes" : "Les commandes commencent par /"}</p>` + L.map((c, i) => `<button type="button" class="cmd-i${i === S.cmd.actif ? " act" : ""}" data-a="cmd-pick" data-k="${c.k}"${peutDe(f, c.k).ok ? "" : ` style="opacity:.55" title="${esc(peutDe(f, c.k).raison)}"`}>${ico(c.ico, 16)}<b>${esc(c.t)}</b><span class="sm">${esc(c.args)}</span><span class="d">${esc(c.d)}</span></button>`).join("");
}
function apercuHTML(a, f) {
  if (a.inconnu !== undefined) return `<div class="sug-c err"><div class="sug-e">${ico("circle-alert", 14)}<span>Commande inconnue : /${esc(a.inconnu)}. Essaie /avertir, /muet, /expulser, /bannir, /débannir, /lever ou /note.</span></div></div>`;
  const c = CMDS.find(x => x.k === a.cmd);
  const err = verifier(a, f);
  const sanct = SANCTIONS.includes(a.cmd);
  const mp = S.cmd.mp ?? mpDefaut(f);
  const sigs = f.signalements || [];
  const sigSel = S.cmd.sig === undefined ? (sigs.length > 1 ? "all" : sigs[0] ? String(sigs[0].id) : "") : S.cmd.sig;
  const opts = (sanct && f.present ? `<label class="inter"><input type="checkbox" data-cmdopt="mp"${mp ? " checked" : ""}>Prévenir le membre en MP</label>` : "")
    + (a.cmd === "bannir" ? `<label class="sm">Messages à supprimer <select class="saisie" data-cmdopt="jours" aria-label="Jours de messages à supprimer">${[0, 1, 2, 3, 4, 5, 6, 7].map(j => `<option value="${j}"${S.cmd.jours === j ? " selected" : ""}>${j === 0 ? "Aucun" : pluriel(j, "jour", "jours")}</option>`).join("")}</select></label>` : "")
    + (sanct && sigs.length ? `<label class="sm">Signalement <select class="saisie" data-cmdopt="sig" aria-label="Signalement à classer avec cette sanction"><option value="">Ne pas classer</option>${sigs.length > 1 ? `<option value="all"${sigSel === "all" ? " selected" : ""}>Classer les ${sigs.length} signalements</option>` : ""}${sigs.map(s => `<option value="${esc(s.id)}"${sigSel === String(s.id) ? " selected" : ""}>Classer le n° ${esc(s.id)}</option>`).join("")}</select></label>` : "");
  const motifs = sanct && !a.motif && !err ? S.motifs.filter(p => p.type === a.cmd) : [];
  return `<div class="sug-c${err || S.cmd.erreur ? " err" : ""}"><div class="sug-p">${ico(c.ico, 18)}<p><b>${esc(phrase(a, f))}</b></p></div>
    ${err ? `<p class="sug-e">${ico("circle-alert", 14)}<span>${esc(err)}</span></p>` : ""}
    ${S.cmd.erreur ? `<p class="sug-e">${ico("circle-alert", 14)}<span>${esc(S.cmd.erreur)}</span></p>` : ""}
    ${a.manque.includes("duree") ? `<div><p class="sug-t" style="padding:0 0 4px">Durée</p><div class="chips">${DUREES.map(d => `<button type="button" class="chip" data-a="cmd-duree" data-d="${d}">${esc(dureeLongue(d))}</button>`).join("")}</div></div>` : ""}
    ${opts ? `<div class="sug-o">${opts}</div>` : ""}
    ${motifs.length ? `<div><p class="sug-t" style="padding:0 0 4px">Motifs prédéfinis</p><div class="chips">${motifs.map(p => `<button type="button" class="chip" data-a="cmd-motif" data-m="${esc(p.libelle)}">${esc(p.libelle)}</button>`).join("")}</div></div>` : ""}
    <p class="sug-f">Entrée pour envoyer, Échap pour fermer.</p></div>`;
}
function majSug() {
  const inp = $("#cmd"), sug = $("#sug"); if (!inp || !sug || !S.fiche) return;
  const f = S.fiche, t = inp.value;
  if (S.cmd.masque) { sug.hidden = true; return; }
  let h = "";
  if (!t.trim()) {
    if (document.activeElement !== inp) { sug.hidden = true; return; }
    h = S.motifs.length ? `<p class="sug-t">Sanctions prédéfinies</p><div class="chips">${S.motifs.map((p, i) => `<button type="button" class="chip" data-a="cmd-pre" data-i="${i}">${esc(p.libelle)} <span class="sm">${esc(courtType(p))}</span></button>`).join("")}</div>` : "";
    h += `<p class="sug-f" style="padding:0 14px 12px">Tape / pour voir les commandes.</p>`;
  }
  else if (!t.trimStart().startsWith("/") || (!/\s/.test(t.trim()) && !/\s$/.test(t))) h = commandesHTML(t.trim(), f);
  else h = apercuHTML(analyser(t), f);
  sug.innerHTML = h; sug.hidden = !h;
}
function brancherBarre() {
  const inp = $("#cmd"), sug = $("#sug"); if (!inp) return;
  inp.value = S.cmd.texte;
  inp.addEventListener("input", () => { S.cmd.texte = inp.value; S.cmd.masque = false; S.cmd.actif = 0; S.cmd.erreur = ""; majSug(); majChips(); });
  inp.addEventListener("focus", majSug);
  inp.addEventListener("blur", () => setTimeout(() => { if (!inp.value.trim()) sug.hidden = true; }, 120));
  sug.addEventListener("mousedown", e => { if (!e.target.closest("select,input")) e.preventDefault(); });
  inp.addEventListener("keydown", e => {
    const liste = !sug.hidden && sug.querySelector(".cmd-i");
    const exact = liste && ALIAS[S.cmd.liste[S.cmd.actif].k].includes(norm(inp.value.trim().slice(1))) && ["lever", "debannir"].includes(S.cmd.liste[S.cmd.actif].k);
    if (e.key === "ArrowDown" && liste) { S.cmd.actif = (S.cmd.actif + 1) % S.cmd.liste.length; majSug(); e.preventDefault(); }
    else if (e.key === "ArrowUp" && liste) { S.cmd.actif = (S.cmd.actif - 1 + S.cmd.liste.length) % S.cmd.liste.length; majSug(); e.preventDefault(); }
    else if ((e.key === "Tab" || e.key === "Enter") && liste && !(e.key === "Enter" && exact)) { e.preventDefault(); choisirCmd(S.cmd.liste[S.cmd.actif].k); }
    else if (e.key === "Enter") { e.preventDefault(); executer(); }
    else if (e.key === "Escape") { S.cmd.masque = true; sug.hidden = true; }
  });
  majSug();
}
function majChips() { const cur = analyser(S.cmd.texte).cmd; $$(".acts .chip").forEach(c => c.setAttribute("aria-pressed", c.dataset.k === cur)); }
function ecrire(texte) { const inp = $("#cmd"); S.cmd.texte = texte; S.cmd.masque = false; S.cmd.erreur = ""; if (inp) { inp.value = texte; inp.focus(); inp.setSelectionRange(texte.length, texte.length); } majSug(); majChips(); }
function choisirCmd(k) { const c = CMDS.find(x => x.k === k); S.cmd.actif = 0; ecrire(c.t + " "); }
const recomposer = (a, dur, motif) => [CMDS.find(x => x.k === a.cmd).t, dur, motif].filter(Boolean).join(" ") + " ";

async function executer() {
  const inp = $("#cmd"), f = S.fiche; if (!inp || !f || S.occupe) return;
  const a = analyser(inp.value);
  if (a.vide) return;
  if (a.horsCmd) return toast("Commence par /, par exemple /muet 1h Spam", {erreur: true});
  if (a.inconnu !== undefined) return toast(`Commande inconnue : /${a.inconnu}`, {erreur: true});
  const err = verifier(a, f);
  if (err) { S.cmd.masque = false; majSug(); return toast(err, {erreur: true}); }
  if (a.manque.includes("duree")) { majSug(); return toast("Indique la durée du muet, par exemple /muet 1h Spam", {erreur: true}); }
  S.occupe = true; $("#envoyer").disabled = true; S.cmd.erreur = "";
  const sanct = SANCTIONS.includes(a.cmd);
  try {
    if (a.cmd === "note") {
      await api("POST", "/api/mod/notes", {membre_id: f.id, texte: a.motif});
      toast(`Note ajoutée sur ${f.pseudo}`);
    } else {
      const sigs = f.signalements || [];
      const choix = S.cmd.sig === undefined ? (sigs.length > 1 ? "all" : sigs[0] ? String(sigs[0].id) : "") : S.cmd.sig;
      const aClasser = !sanct || !choix ? [] : choix === "all" ? sigs.map(x => x.id) : [choix];
      const sigId = aClasser.length ? aClasser[0] : null;
      const r = await api("POST", "/api/mod/actions", {
        membre_id: f.id, action: a.cmd, raison: a.motif || "Aucun motif précisé",
        duree: a.duree ? a.duree.compact : null, jours_messages: a.cmd === "bannir" ? S.cmd.jours : 0,
        mp: sanct && f.present ? !!(S.cmd.mp ?? mpDefaut(f)) : false, signalement_id: sigId,
      });
      /* L'API classe un seul signalement avec l'action : les autres sont classés un par un. */
      for (const x of aClasser.slice(1)) { try { await api("POST", `/api/mod/signalements/${encodeURIComponent(x)}/classer`, {raison: "Classé avec la sanction posée sur la fiche"}); } catch (e) { toast(e.message, {erreur: true}); } }
      toast(r.message || phrase(a, f), {annuler: sanct && r.sanction_id ? () => annulerSanction(r.sanction_id) : null});
    }
    S.cmd.texte = ""; S.cmd.mp = null; S.cmd.jours = 0; S.cmd.sig = undefined; inp.value = "";
    const sug = $("#sug"); if (sug) sug.hidden = true; majChips();
  } catch (e) {
    S.cmd.erreur = e.message; majSug(); toast(e.message, {erreur: true});
  } finally {
    S.occupe = false; const b = $("#envoyer"); if (b) b.disabled = false;
  }
  await rafraichir(true);
  const fl = $(".fl"); if (fl) fl.scrollTop = 0;
  if (innerWidth > 860) { const i = $("#cmd"); if (i) i.focus(); }
}
async function annulerSanction(id, raison) {
  try {
    const r = await api("POST", `/api/mod/sanctions/${encodeURIComponent(id)}/annuler`, {raison: raison || "Annulé depuis le panel"});
    toast(r.message || "Sanction annulée");
  } catch (e) { toast(e.message, {erreur: true}); }
  await rafraichir(true);
}
async function demanderAnnulation(el) {
  const d = el.dataset;
  const r = await demander({titre: `Annuler : ${d.t}`, texte: `Posée ${d.q}${d.x ? " : " + d.x : ""}. La sanction sort du casier et son effet sur Discord est défait.`, champ: "Raison", placeholder: "Pourquoi annule-t-on cette sanction ?", ok: "Annuler la sanction", non: "Garder la sanction"});
  if (r) await annulerSanction(d.s, r.raison);
}
async function supprimerNote(id) {
  const r = await demander({titre: "Supprimer la note", texte: "La note disparaît de la fiche. Cette action ne peut pas être annulée.", ok: "Supprimer la note", non: "Garder la note", danger: true});
  if (!r) return;
  try { await api("DELETE", `/api/mod/notes/${encodeURIComponent(id)}`); toast("Note supprimée"); }
  catch (e) { toast(e.message, {erreur: true}); }
  await rafraichir(true);
}

/* ===================== Événements ===================== */
const A = {
  retour: () => { aller(""); },
  reessayer: () => { S.erreurVue = null; rendre(); rafraichir(); },
  "mod-vue": el => aller(el.dataset.v === "accueil" ? "" : el.dataset.v),
  "ouvre-membre": el => versMembre(el.dataset.id),
  "ouvre-pal": () => ouvrirPalette(),
  cat: el => { S.ferme[el.dataset.k] = !S.ferme[el.dataset.k]; rendreLat(); },
  filtre: el => { S.filtre = el.dataset.k; rendrePri(); },
  copie: el => { try { navigator.clipboard.writeText(el.dataset.v); toast("Identifiant copié"); } catch (e) { toast("Copie impossible : " + el.dataset.v, {erreur: true}); } },
  classer: el => classer(el.dataset.s),
  annule: el => demanderAnnulation(el),
  "note-suppr": el => supprimerNote(el.dataset.n),
  leve: el => levee("lever", el.dataset.m, el.dataset.p),
  debannir: el => levee("debannir", el.dataset.m, el.dataset.p),
  envoyer: () => executer(),
  "cmd-chip": el => {
    if (el.getAttribute("aria-disabled") === "true") return toast(el.title || "Action indisponible.", {erreur: true});
    const c = CMDS.find(x => x.k === el.dataset.k); S.cmd.actif = 0; ecrire(c.t + " ");
  },
  "cmd-pick": el => choisirCmd(el.dataset.k),
  "cmd-pre": el => { const p = S.motifs[+el.dataset.i]; ecrire(`/${p.type} ${p.duree ? compactDuree(p.duree) + " " : ""}${p.libelle}`); },
  "cmd-duree": el => { const a = analyser(S.cmd.texte); ecrire(recomposer(a, el.dataset.d, a.motif)); },
  "cmd-motif": el => { const a = analyser(S.cmd.texte); ecrire(recomposer(a, a.duree ? a.duree.compact : "", el.dataset.m)); },
};
document.addEventListener("click", e => {
  const el = e.target.closest("[data-a]");
  if (el && A[el.dataset.a]) A[el.dataset.a](el, e);
});
document.addEventListener("change", e => {
  const el = e.target;
  if (!el.matches("[data-cmdopt]")) return;
  const k = el.dataset.cmdopt;
  if (k === "mp") S.cmd.mp = el.checked; else if (k === "jours") S.cmd.jours = +el.value; else S.cmd.sig = el.value;
  majSug(); const c = $("#cmd"); if (c) c.focus();
});
document.addEventListener("keydown", e => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); ouvrirPalette(); }
});
$("#pal").addEventListener("click", e => { if (e.target === $("#pal")) $("#pal").close(); });

/* ===================== Démarrage ===================== */
$$("[data-i]").forEach(el => el.insertAdjacentHTML("afterbegin", ico(el.dataset.i, +el.dataset.t || 16) + (el.matches(".btn") ? " " : "")));
rechPalette.attacher($("#pal-q"), $("#pal-res"));
addEventListener("hashchange", naviguer);
naviguer();
