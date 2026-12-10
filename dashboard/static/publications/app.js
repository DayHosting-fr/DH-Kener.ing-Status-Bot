/* Panel des publications Discord : calendrier du mois et rédaction en direct dans l'aperçu.
   Données : /api/publications/tout ; chaque action appelle une route /api/publications/... puis recharge. */
"use strict";
const JOURS=["dim.","lun.","mar.","mer.","jeu.","ven.","sam."],MOIS=["janv.","févr.","mars","avr.","mai","juin","juil.","août","sept.","oct.","nov.","déc."],MOIS_L=["janvier","février","mars","avril","mai","juin","juillet","août","septembre","octobre","novembre","décembre"];
const ETAT={idee:"Idée reçue",a_rediger:"Le Rédacteur rédige",a_valider:"À valider",validee:"Programmée",publiee:"Publiée",refusee:"Refusée"};
const QUOI={creation:"Créée",modification:"Modifiée",date:"Date changée",validation:"Validée",refus:"Refusée",retouche:"Retouche demandée",remise:"Remise à valider","envoi au Rédacteur":"Envoyée au Rédacteur"};
const GROUPES=[["a_valider","À valider"],["a_rediger","Le Rédacteur rédige"],["idee","Idées reçues"],["validee","Programmées"],["publiee","Publiées"],["refusee","Refusées"]];
const ICO={
 check:'<path d="M20 6 9 17l-5-5"/>',x:'<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
 msg:'<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
 edit:'<path d="M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497z"/><path d="m15 5 4 4"/>',
 cal:'<path d="M8 2v4"/><path d="M16 2v4"/><rect width="18" height="18" x="3" y="4" rx="2"/><path d="M3 10h18"/>',
 news:'<path d="M4 22h16a2 2 0 0 0 2-2V4a2 2 0 0 0-2-2H8a2 2 0 0 0-2 2v16a2 2 0 0 1-2 2Zm0 0a2 2 0 0 1-2-2v-9c0-1.1.9-2 2-2h2"/><path d="M18 14h-8"/><path d="M15 18h-5"/><path d="M10 6h8v4h-8V6Z"/>',
 mega:'<path d="m3 11 18-5v12L3 14v-3z"/><path d="M11.6 16.8a3 3 0 1 1-5.8-1.6"/>',
 idee:'<path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/><path d="M9 18h6"/><path d="M10 22h4"/>',
 regl:'<path d="M20 7h-9"/><path d="M14 17H5"/><circle cx="17" cy="17" r="3"/><circle cx="7" cy="7" r="3"/>',
 chl:'<path d="m15 18-6-6 6-6"/>',chr:'<path d="m9 18 6-6-6-6"/>',
 send:'<path d="M14.536 21.686a.5.5 0 0 0 .937-.024l6.5-19a.497.497 0 0 0-.635-.635l-19 6.5a.5.5 0 0 0-.024.937l7.93 3.18a2 2 0 0 1 1.112 1.11z"/><path d="m21.854 2.147-10.94 10.939"/>',
 ext:'<path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
 clock:'<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
 link:'<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>',
 hash:'<path d="M4 9h16"/><path d="M4 15h16"/><path d="M10 3 8 21"/><path d="M16 3l-2 18"/>',
 hist:'<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l4 2"/>',
 plus:'<path d="M5 12h14"/><path d="M12 5v14"/>',undo:'<path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/>',
 out:'<path d="m12 19-7-7 7-7"/><path d="M19 12H5"/>',
 phone:'<rect width="14" height="20" x="5" y="2" rx="2"/><path d="M12 18h.01"/>',
 desk:'<rect width="20" height="14" x="2" y="3" rx="2"/><path d="M8 21h8"/><path d="M12 17v4"/>'
};
const $=id=>document.getElementById(id);
function ico(n,s){return '<svg class="ico" width="'+(s||16)+'" height="'+(s||16)+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+(ICO[n]||"")+'</svg>'}
function esc(t){return String(t==null?"":t).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;")}
function md(t){return esc(t).replace(/\*\*(.+?)\*\*/g,"<b>$1</b>")}
function cle(d){return d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0")}
function d8(s){const [y,m,d]=s.split("-").map(Number);return new Date(y,m-1,d)}
function dateServeur(v){if(!v)return null;let s=String(v).replace(" ","T");if(!/Z|[+-]\d\d:\d\d$/.test(s))s+="Z";const d=new Date(s);return isNaN(d)?null:d}
function hm(d){return String(d.getHours()).padStart(2,"0")+":"+String(d.getMinutes()).padStart(2,"0")}
function jourTxt(d){return JOURS[d.getDay()]+" "+d.getDate()+" "+MOIS[d.getMonth()]}
function court(p){return p.quand?jourTxt(p.quand)+" à "+hm(p.quand):"sans date"}
function quandTxt(v){const d=dateServeur(v);return d?d.getDate()+" "+MOIS[d.getMonth()]+" à "+hm(d):""}
function isoLocal(jour,heure){const [y,m,d]=jour.split("-").map(Number);const [h,mi]=(heure||"18:00").split(":").map(Number);return new Date(y,m-1,d,h,mi).toISOString()}

let P=[],R={},vue="cal",filtre="tout",mois=new Date(),choix=null,mode=null,glisse=null,avant=null,chargeA=0;
mois=new Date(mois.getFullYear(),mois.getMonth(),1);
const AUJ=()=>{const d=new Date();d.setHours(0,0,0,0);return d};

async function api(url,corps,methode){
 const r=await fetch(url,{method:methode||(corps===undefined?"GET":"POST"),headers:{"Content-Type":"application/json"},body:corps===undefined?undefined:JSON.stringify(corps),credentials:"same-origin"});
 if(r.status===401){location.href="/login";throw new Error("Session expirée.")}
 const j=await r.json().catch(()=>({}));if(!r.ok)throw new Error(j.detail&&typeof j.detail==="string"?j.detail:"Erreur "+r.status);return j}
function toast(t,err,annuler){const e=$("toast");e.textContent=t;e.className="toast visible"+(err?" err":"");
 if(annuler){const b=document.createElement("button");b.type="button";b.textContent="Annuler";b.onclick=()=>{e.className="toast";annuler()};e.appendChild(b)}
 clearTimeout(toast.t);toast.t=setTimeout(()=>{e.className="toast"},annuler?8000:4000)}

function adapter(x){const c=x.contenu||null;return {id:x.id,type:x.type,etat:x.etat,brut:x,contenu:c,titre:(c&&c.titre)||x.titre||(x.idee||"Sans titre").split(/\s+/).slice(0,7).join(" "),
 quand:dateServeur(x.date_prevue),idee:x.idee||"",origine:x.cree_par==="agent"?"Newsletter du Rédacteur":(x.auteur?"Idée de "+x.auteur:""),
 ping:!!x.role_ping_id,motif:x.motif||"",retouches:x.retouches||[],hist:x.historique||[],sources:(c&&c.sources)||[],erreur:x.erreur||"",message_id:x.message_id,salon_id:x.salon_id}}
async function charger(){try{const [liste,reg]=await Promise.all([api("/api/publications/tout"),R.moi?Promise.resolve(R):api("/api/publications/reglages")]);R=reg;P=liste.map(adapter);chargeA=Date.now();
 if(choix===null||!P.some(p=>p.id===choix)){const p=P.find(p=>p.etat==="a_valider")||P[0];choix=p?p.id:null}rendre()}catch(e){toast(e.message,true)}}
function occupe(){return !!avant||!!mode||$("dlgIdee").open||glisse!==null||document.activeElement&&document.activeElement.closest&&document.activeElement.closest("#dossier input,#dossier textarea")}
setInterval(()=>{if(!document.hidden&&!occupe())charger()},30000);
document.addEventListener("visibilitychange",()=>{if(!document.hidden&&!occupe()&&Date.now()-chargeA>10000)charger()});

function vis(){return filtre==="tout"?P:P.filter(p=>p.type===filtre)}
const editable=p=>(p.etat==="a_valider"||p.etat==="validee")&&!!p.contenu;
function salonNom(p){return p.type==="newsletter"?R.salon_newsletter:R.salon_annonces}
function rendre(){rendCompteur();if(vue==="cal")rendCal();if(vue==="red")rendRed();if(vue==="regl")rendRegl()}
function rendCompteur(){const n=P.filter(p=>p.etat==="a_valider").length;$("compteur").textContent=n?n+" à valider":"Rien à valider";$("ptRed").textContent=n||"";$("ptRed").hidden=!n}

/* Carte Discord : même ordre que utils/message_publication.construire */
function carte(p){const c=p.contenu;const t=p.quand||new Date();
 let h='<div class="dc"><div class="msg"><div class="ava"></div><div class="body"><div class="hd"><b>DayHosting</b><span class="tag">APP</span><time>'+jourTxt(t)+' à '+hm(t)+'</time></div>';
 if(!c)return h+'<div class="attente">'+(p.etat==="a_rediger"?"Le Rédacteur prépare ce message.":p.etat==="idee"?"Idée reçue. Envoie-la au Rédacteur pour qu'il l'écrive.":"Pas de message écrit.")+'</div></div></div></div>';
 h+='<div class="v2">';
 if(p.ping)h+='<div class="tx"><span class="mention">@'+esc(R.role_ping||"rôle")+'</span></div>';
 if(c.image)h+='<img class="img" src="/api/publications/medias/'+encodeURIComponent(c.image)+'" alt="">';
 else if(c.bandeau&&c.bandeau.titre)h+='<div class="ban"><div class="lg"><img src="/static/publications/logo-clair.png" alt=""><span class="pill" data-k="bandeau.etiquette">'+esc(c.bandeau.etiquette||"")+'</span></div><h1 data-k="bandeau.titre">'+esc(c.bandeau.titre)+'</h1><p data-k="bandeau.sous_titre">'+esc(c.bandeau.sous_titre||"")+'</p><span class="trait"></span></div>';
 h+='<h3 data-k="titre">'+esc(c.titre||p.titre)+'</h3><div class="tx" data-k="texte" data-md="1">'+md(c.texte||"")+'</div>';
 (c.sujets||[]).forEach((s,i)=>{if(s.garde===false)return;h+='<div class="sep"></div><div class="sec"><div><b data-k="sujets.'+i+'.titre">'+esc(s.titre)+'</b><div class="sm" data-k="sujets.'+i+'.texte">'+esc(s.texte||"")+'</div></div>'+(s.url?'<a class="bt" href="'+esc(s.url)+'" target="_blank" rel="noopener">Lire'+ico("ext",14)+'</a>':'')+'</div>'});
 if((c.champs||[]).length){h+='<div class="sep"></div>';c.champs.forEach((f,i)=>{h+='<div class="sec"><div><b data-k="champs.'+i+'.nom">'+esc(f.nom)+'</b><div class="sm" data-k="champs.'+i+'.valeur">'+esc(f.valeur||"")+'</div></div></div>'})}
 if((c.boutons||[]).length){h+='<div class="sep"></div>';c.boutons.forEach((b,i)=>{h+='<div class="sec"><div class="sm" data-k="boutons.'+i+'.description">'+esc(b.description||b.libelle)+'</div><a class="bt" href="'+esc(b.url)+'" target="_blank" rel="noopener"><span data-k="boutons.'+i+'.libelle">'+esc(b.libelle||"Lien")+'</span>'+ico("ext",14)+'</a></div>'})}
 h+='<div class="sep"></div><div class="sec"><div class="sm">Une idée de sujet ? On lit tout.</div><span class="bt">Proposer un sujet</span></div>';
 return h+'</div></div></div></div>'}

function rendCal(){$("moisNom").textContent=MOIS_L[mois.getMonth()]+" "+mois.getFullYear();
 const debut=new Date(mois);const dec=(debut.getDay()+6)%7;debut.setDate(1-dec);const fin=new Date(mois.getFullYear(),mois.getMonth()+1,0);const nb=Math.ceil((dec+fin.getDate())/7)*7;const auj=cle(new Date());let h="";
 for(let i=0;i<nb;i++){const d=new Date(debut);d.setDate(debut.getDate()+i);const k=cle(d);const ps=vis().filter(p=>p.quand&&cle(p.quand)===k).sort((a,b)=>a.quand-b.quand);
  h+='<div class="case'+(d.getMonth()!==mois.getMonth()?" hors":"")+(k===auj?" auj":"")+'" data-k="'+k+'"><span class="num">'+d.getDate()+'</span>'+ps.map(p=>'<button type="button" class="puce '+p.etat+'" data-id="'+p.id+'" draggable="'+(p.etat!=="publiee")+'" title="'+esc(p.titre)+', '+ETAT[p.etat]+'">'+ico(p.type==="newsletter"?"news":"mega",12)+'<span><b>'+esc(p.titre)+'</b><small>'+hm(p.quand)+', '+ETAT[p.etat].toLowerCase()+'</small></span></button>').join("")+'</div>'}
 $("grille").innerHTML=h;
 const sans=vis().filter(p=>!p.quand&&p.etat!=="refusee"&&p.etat!=="publiee");$("sansDate").hidden=!sans.length;
 $("sansDate").innerHTML=sans.length?ico("clock",14)+'<span>'+sans.length+(sans.length>1?" publications sans date, dans":" publication sans date, dans")+' Rédaction : </span>'+sans.map(p=>'<button type="button" class="lien" data-id="'+p.id+'">'+esc(p.titre)+'</button>').join(", "):""}

function rendRed(){if(!P.length){$("liste").innerHTML="";$("cadre").innerHTML='<div class="vide">Aucune publication. Clique sur « Nouvelle idée » pour en proposer une.</div>';$("dossier").innerHTML="";$("astuce").innerHTML="";$("salon").innerHTML="";return}
 if(!vis().some(p=>p.id===choix)&&vis().length)choix=vis()[0].id;rendListe();rendScene();rendDossier()}
function rendListe(){$("liste").innerHTML=GROUPES.map(([e,nom])=>{const L=vis().filter(p=>p.etat===e).sort((a,b)=>e==="publiee"?(b.quand||0)-(a.quand||0):(a.quand||Infinity)-(b.quand||Infinity));if(!L.length)return"";
 return '<div class="groupe"><h2>'+nom+'<span>'+L.length+'</span></h2>'+L.map(p=>'<button type="button" class="item '+p.etat+'" data-id="'+p.id+'" aria-current="'+(p.id===choix)+'">'+ico(p.type==="newsletter"?"news":"mega")+'<div><b>'+esc(p.titre)+'</b><span>'+(p.type==="newsletter"?"Newsletter":"Annonce")+', '+court(p)+'</span></div></button>').join("")+'</div>'}).join("")}
function chemin(o,k){const c=k.split(".");for(let i=0;i<c.length-1;i++)o=o[c[i]];return [o,c[c.length-1]]}
function lire(c,k){const [o,n]=chemin(c,k);return o[n]==null?"":String(o[n])}
function ecrire(c,k,v){const [o,n]=chemin(c,k);o[n]=v}
function rendScene(){const p=P.find(x=>x.id===choix);if(!p)return;$("salon").innerHTML=ico("hash")+esc(salonNom(p)||"");$("salonSujet").textContent=p.type==="newsletter"?"La newsletter":"Les nouveautés DayHosting";
 $("cadre").innerHTML=carte(p);
 $("astuce").innerHTML=editable(p)?ico("edit",15)+'<span><b>Clique sur un texte du message pour le modifier.</b> Bandeau compris. **mot** met en gras, Échap annule.</span>':ico("clock",15)+'<span>'+(p.contenu?"Lecture seule : "+ETAT[p.etat].toLowerCase()+".":"Le message apparaît ici quand le Rédacteur l'a écrit.")+'</span>';
 if(editable(p))$("cadre").querySelectorAll("[data-k]").forEach(el=>{el.setAttribute("contenteditable","plaintext-only");el.setAttribute("spellcheck","true")})}
function histo(x){return '<li><b>'+esc(x.qui)+'</b> : '+esc(QUOI[x.quoi]||x.quoi)+(x.quand?', '+esc(quandTxt(x.quand)):'')+'</li>'}
function rendDossier(){const p=P.find(x=>x.id===choix);if(!p)return;let h='<div class="haut"><span class="etat '+p.etat+'">'+ETAT[p.etat]+'</span><h2>'+esc(p.titre)+'</h2>';
 if(p.etat!=="publiee"&&p.etat!=="refusee")h+='<div class="sect"><h3>'+ico("cal",14)+'Quand</h3><div class="duo"><input type="date" data-q="date" value="'+(p.quand?cle(p.quand):"")+'" aria-label="Date"><input type="time" data-q="heure" value="'+(p.quand?hm(p.quand):"18:00")+'" aria-label="Heure"></div>'+(p.quand?'':'<p class="modif">Choisis une date pour pouvoir valider.</p>')+'</div>';
 else if(p.quand)h+='<div class="sect"><h3>'+ico("cal",14)+(p.etat==="publiee"?"Partie":"Prévue")+'</h3><p class="citation">'+court(p)+' dans #'+esc(salonNom(p))+'</p></div>';
 if(p.erreur&&p.etat==="validee")h+='<p class="erreur">Envoi en échec : '+esc(p.erreur)+'</p>';
 if(p.idee)h+='<div class="sect"><h3>'+ico("idee",14)+'Idée de départ</h3><p class="citation">'+esc(p.idee)+(p.origine?'<small>'+esc(p.origine)+'</small>':'')+'</p></div>';
 if(p.contenu&&p.contenu.note_equipe)h+='<div class="sect"><h3>'+ico("msg",14)+'Note du Rédacteur</h3><p class="citation">'+esc(p.contenu.note_equipe)+'</p></div>';
 if(p.motif)h+='<div class="sect"><h3>'+ico("x",14)+'Motif du refus</h3><p class="citation">'+esc(p.motif)+'</p></div>';
 if(p.retouches.length)h+='<div class="sect"><h3>'+ico("msg",14)+'Retouches demandées</h3>'+p.retouches.map(r=>'<p class="citation">'+esc(r.texte)+'<small>'+esc(r.qui)+', '+esc(quandTxt(r.quand))+'</small></p>').join("")+'</div>';
 const sj=(p.contenu&&p.contenu.sujets)||[];
 if(p.type==="newsletter"&&sj.length)h+='<div class="sect"><h3>'+ico("news",14)+'Sujets de la semaine</h3>'+sj.map((s,i)=>'<label class="sujet'+(s.garde===false?' off':'')+'"><input type="checkbox" data-s="'+i+'"'+(s.garde===false?'':' checked')+(editable(p)?'':' disabled')+'><div><b>'+esc(s.titre)+'</b><span>'+(s.source?'Source : '+esc(s.source):'')+'</span></div></label>').join("")
  +(editable(p)?'<div class="ajout"><input id="nvSujet" placeholder="Demander un sujet en plus"><button class="btn" type="button" data-a="ajouterSujet" aria-label="Demander ce sujet">'+ico("plus")+'</button></div>':'')+'</div>';
 if(p.sources.length)h+='<div class="sect"><h3>'+ico("link",14)+'Sources vérifiées par le Rédacteur</h3><div class="srcs">'+p.sources.map(s=>{const u=typeof s==="string"?s:s.url,n=typeof s==="string"?s.replace(/^https?:\/\//,"").split("/")[0]:(s.nom||s.url);return /^https?:\/\//.test(u||"")?'<a href="'+esc(u)+'" target="_blank" rel="noopener">'+ico("check",14)+esc(n)+ico("ext",13)+'</a>':'<span>'+ico("check",14)+esc(n)+'</span>'}).join("")+'</div></div>';
 h+='<div class="sect"><h3>'+ico("hist",14)+'Historique</h3><ul class="hist">'+p.hist.map(histo).join("")+'</ul></div></div><div class="bas">';
 if(mode)h+='<div class="saisie"><p>'+(mode==="retouche"?"Que doit changer le Rédacteur ?":"Pourquoi refuser ? Le Rédacteur en tient compte.")+'</p><textarea id="saisie" maxlength="2000"></textarea></div><div class="rang"><button class="btn" data-a="annuler" type="button">Annuler</button><button class="btn '+(mode==="retouche"?"prim":"neg")+'" data-a="'+(mode==="retouche"?"envoyer":"confirmer")+'" type="button">'+(mode==="retouche"?ico("send")+"Envoyer":ico("x")+"Refuser")+'</button></div>';
 else if(p.etat==="a_valider")h+='<button class="btn prim" data-a="valider" type="button"'+(p.quand?'':' disabled')+'>'+ico("check")+(p.quand?'Valider pour le '+court(p):'Valider')+'</button><div class="rang"><button class="btn" data-a="retouche" type="button">'+ico("msg")+'Retouche</button><button class="btn neg" data-a="refuser" type="button">'+ico("x")+'Refuser</button></div>';
 else if(p.etat==="validee")h+='<p class="attente">Part tout seul le '+court(p)+'.</p><div class="rang"><button class="btn" data-a="remettre" type="button">'+ico("undo")+'Retirer la validation</button><button class="btn" data-a="retouche" type="button">'+ico("msg")+'Retouche</button></div>';
 else if(p.etat==="refusee")h+='<button class="btn" data-a="remettre" type="button">'+ico("undo")+'Reprendre</button>';
 else if(p.etat==="publiee")h+=(p.message_id?'<a class="btn" target="_blank" rel="noopener" href="https://discord.com/channels/'+esc(R.guild_id)+'/'+esc(p.salon_id||(p.type==="newsletter"?R.salon_newsletter_id:R.salon_annonces_id))+'/'+esc(p.message_id)+'">'+ico("ext")+'Voir le message sur Discord</a>':'');
 else if(p.etat==="idee")h+='<button class="btn prim" data-a="rediger" type="button">'+ico("send")+'Envoyer au Rédacteur</button><button class="btn neg" data-a="refuser" type="button">'+ico("x")+'Refuser</button>';
 else h+='<p class="attente">Le brouillon arrive ici dès que le Rédacteur l\'a fini.</p>';
 $("dossier").innerHTML=h+'</div>'}
function rendRegl(){const l=(t,s,v)=>'<div class="ligne"><div class="t"><b>'+t+'</b><span>'+s+'</span></div><strong>'+v+'</strong></div>';
 $("reglages").innerHTML=l("Salon des annonces","Où partent les annonces validées","#"+esc(R.salon_annonces||"?"))+l("Salon de la newsletter","PUBLICATIONS.SALON_NEWSLETTER_ID, sinon celui des annonces","#"+esc(R.salon_newsletter||"?"))
  +l("Rôle mentionné","Seulement pour les annonces",R.role_ping?"@"+esc(R.role_ping):"Personne")+l("Rédacteur","Jeton de l'agent (PANEL.JETON_AGENT)",R.agent_configure?'<span class="etat validee">Configuré</span>':'<span class="etat">Absent</span>')
  +l("Connecté","Ton compte Discord",esc(R.moi||""))}

function ouvrir(id){choix=id;mode=null;montrer("red")}
function montrer(v){vue=v;document.querySelectorAll(".tabs [data-v]").forEach(x=>x.setAttribute("aria-selected",x.dataset.v===v));["cal","red","regl"].forEach(x=>$("v-"+x).hidden=x!==v);$("navmois").hidden=v!=="cal";rendre()}

/* Enregistrement : titre et contenu complets, la validation de l'équipe est gardée côté serveur */
async function enregistrer(p,contenu,ancien,message){try{await api("/api/publications/"+p.id,{titre:contenu.titre||p.titre,contenu},"PUT");
 toast(message||("Enregistré. "+(p.etat==="validee"?"La validation est gardée.":"Pense à valider.")),false,ancien?async()=>{try{await api("/api/publications/"+p.id,{titre:ancien.titre||p.titre,contenu:ancien},"PUT");toast("Modification annulée.")}catch(e){toast(e.message,true)}charger()}:null)}
 catch(e){toast(e.message,true)}charger()}
async function action(p,route,corps,ok){try{await api("/api/publications/"+p.id+"/"+route,corps||{});if(ok)toast(ok);mode=null}catch(e){toast(e.message,true)}await charger()}

/* Édition directe dans la fenêtre Discord */
$("cadre").addEventListener("focusin",e=>{const el=e.target.closest("[data-k]");if(!el)return;const p=P.find(x=>x.id===choix);avant={k:el.dataset.k,v:lire(p.contenu,el.dataset.k),copie:JSON.parse(JSON.stringify(p.contenu))};if(el.dataset.md)el.textContent=p.contenu.texte||""});
$("cadre").addEventListener("input",e=>{const el=e.target.closest("[data-k]");if(!el||!avant)return;const p=P.find(x=>x.id===choix);ecrire(p.contenu,el.dataset.k,el.textContent);if(el.dataset.k==="titre"){p.titre=el.textContent;rendListe()}});
$("cadre").addEventListener("keydown",e=>{const el=e.target.closest("[data-k]");if(!el)return;
 if(e.key==="Escape"){const p=P.find(x=>x.id===choix);ecrire(p.contenu,avant.k,avant.v);avant=null;el.blur();rendScene()}
 else if(e.key==="Enter"&&!el.dataset.md){e.preventDefault();el.blur()}});
$("cadre").addEventListener("focusout",e=>{const el=e.target.closest("[data-k]");if(!el||!avant)return;const p=P.find(x=>x.id===choix);const a=avant;avant=null;const v=lire(p.contenu,a.k);
 if(!v.trim()&&!/sous_titre|etiquette|texte|valeur|description/.test(a.k)){ecrire(p.contenu,a.k,a.v);el.textContent=a.v;return toast("Ce texte ne peut pas être vide, l'ancien est remis.",true)}
 if(el.dataset.md)el.innerHTML=md(p.contenu.texte||"");
 if(v!==a.v)enregistrer(p,p.contenu,a.copie)});
$("cadre").addEventListener("click",e=>{if(e.target.closest("[contenteditable]"))e.preventDefault()});

/* Calendrier : ouvrir, glisser pour changer la date (l'heure est gardée) */
$("grille").addEventListener("click",e=>{const b=e.target.closest(".puce");if(b)ouvrir(+b.dataset.id)});
$("sansDate").addEventListener("click",e=>{const b=e.target.closest("[data-id]");if(b)ouvrir(+b.dataset.id)});
$("grille").addEventListener("dragstart",e=>{const b=e.target.closest(".puce");if(!b||b.getAttribute("draggable")!=="true")return;glisse=+b.dataset.id;e.dataTransfer.effectAllowed="move";e.dataTransfer.setData("text/plain",String(glisse))});
$("grille").addEventListener("dragover",e=>{const c=e.target.closest(".case");if(!c||glisse===null)return;e.preventDefault();document.querySelectorAll(".case.cible").forEach(x=>x.classList.remove("cible"));c.classList.add("cible")});
$("grille").addEventListener("drop",async e=>{e.preventDefault();const c=e.target.closest(".case");const id=glisse;glisse=null;document.querySelectorAll(".case.cible").forEach(x=>x.classList.remove("cible"));if(!c||id===null)return;
 const p=P.find(x=>x.id===id);const k=c.dataset.k;if(cle(p.quand)===k)return;if(d8(k)<AUJ())return toast("Pas de date passée.",true);
 const ancien=p.quand.toISOString();try{await api("/api/publications/"+id,{date_prevue:isoLocal(k,hm(p.quand))},"PUT");
  toast("Déplacée au "+jourTxt(d8(k))+(p.etat==="validee"?", toujours validée.":"."),false,async()=>{try{await api("/api/publications/"+id,{date_prevue:ancien},"PUT")}catch(er){toast(er.message,true)}charger()})}catch(er){toast(er.message,true)}charger()});
$("grille").addEventListener("dragend",()=>{glisse=null;document.querySelectorAll(".case.cible").forEach(x=>x.classList.remove("cible"))});

/* Rédaction : liste et dossier */
$("liste").addEventListener("click",e=>{const b=e.target.closest(".item");if(!b)return;choix=+b.dataset.id;mode=null;rendRed()});
$("dossier").addEventListener("change",async e=>{const p=P.find(x=>x.id===choix);
 if(e.target.dataset.s!=null){const ancien=JSON.parse(JSON.stringify(p.contenu));p.contenu.sujets[e.target.dataset.s].garde=e.target.checked;rendScene();return enregistrer(p,p.contenu,ancien,e.target.checked?"Sujet remis dans la newsletter.":"Sujet retiré de la newsletter.")}
 if(!e.target.dataset.q)return;const box=$("dossier");const j=box.querySelector("[data-q=date]").value,h=box.querySelector("[data-q=heure]").value||"18:00";if(!j)return;
 if(d8(j)<AUJ()){toast("Pas de date passée.",true);return rendDossier()}
 try{await api("/api/publications/"+p.id,{date_prevue:isoLocal(j,h)},"PUT");toast("Date enregistrée.")}catch(er){toast(er.message,true)}charger()});
$("dossier").addEventListener("click",e=>{const b=e.target.closest("[data-a]");if(!b)return;const p=P.find(x=>x.id===choix);const a=b.dataset.a;
 if(a==="valider")return action(p,"valider",{},"Validée. Part le "+court(p)+".").then(()=>{const n=vis().find(x=>x.etat==="a_valider");if(n){choix=n.id;rendre()}});
 if(a==="retouche"||a==="refuser"){mode=a;rendDossier();$("saisie").focus();return}
 if(a==="annuler"){mode=null;return rendDossier()}
 if(a==="envoyer"){const t=$("saisie").value.trim();if(!t)return toast("Écris ce qu'il faut changer.",true);return action(p,"retouche",{texte:t},"Retouche envoyée au Rédacteur.")}
 if(a==="confirmer")return action(p,"refuser",{texte:$("saisie").value.trim()},"Refusée. Le Rédacteur garde ton motif pour la suite.");
 if(a==="remettre")return action(p,"remettre",{},p.etat==="validee"?"Validation retirée.":"Reprise.");
 if(a==="rediger")return action(p,"rediger",{},"Envoyée au Rédacteur.");
 if(a==="ajouterSujet"){const v=$("nvSujet").value.trim();if(!v)return toast("Écris le sujet à ajouter.",true);return action(p,"retouche",{texte:"Ajouter le sujet : "+v},"Demandé au Rédacteur : la newsletter repasse en rédaction.")}});

document.querySelector(".tabs").addEventListener("click",e=>{const b=e.target.closest("[data-v]");if(b){mode=null;montrer(b.dataset.v)}});
document.querySelector(".filtre").addEventListener("click",e=>{const b=e.target.closest("[data-f]");if(!b)return;filtre=b.dataset.f;document.querySelectorAll(".filtre button").forEach(x=>x.setAttribute("aria-pressed",x===b));rendre()});
$("prec").onclick=()=>{mois=new Date(mois.getFullYear(),mois.getMonth()-1,1);rendre()};$("suiv").onclick=()=>{mois=new Date(mois.getFullYear(),mois.getMonth()+1,1);rendre()};
document.querySelector(".bascule").addEventListener("click",e=>{const b=e.target.closest("[data-t]");if(!b)return;document.querySelectorAll(".bascule button").forEach(x=>x.setAttribute("aria-pressed",x===b));$("ecran").classList.toggle("tel",b.dataset.t==="tel")});
$("btnIdee").onclick=()=>{const d=new Date();d.setDate(d.getDate()+7);$("iDate").value=cle(d);$("iDate").min=cle(new Date());$("dlgIdee").returnValue="";$("dlgIdee").showModal();$("iTexte").focus()};
$("dlgIdee").addEventListener("close",async()=>{if($("dlgIdee").returnValue!=="ok")return;const t=$("iTexte").value.trim();if(!t)return toast("Idée vide, rien n'a été envoyé.",true);
 const j=$("iDate").value;try{const r=await api("/api/publications",{type:document.querySelector('[name=type]:checked').value,idee:t,date_prevue:j?isoLocal(j,$("iHeure").value):null});
  $("iTexte").value="";choix=r.id;toast("Envoyée au Rédacteur.")}catch(e){toast(e.message,true)}charger()});
document.querySelectorAll("[data-i]").forEach(el=>{el.outerHTML=ico(el.dataset.i)});
montrer("cal");charger();
