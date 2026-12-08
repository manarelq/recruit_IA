document.head.insertAdjacentHTML('beforeend','<meta name="viewport" content="width=device-width,initial-scale=1"><link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">');
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const COL={'En attente de traitement':'secondary','En cours de traitement':'warning','Analyse terminée':'success','Erreur de traitement':'danger','publiée':'success','brouillon':'secondary','clôturée':'dark'};
const badge=s=>`<span class="badge text-bg-${COL[s]||'light'}">${esc(s)}</span>`;
const ul=a=>'<ul>'+(a||[]).map(x=>`<li>${esc(x)}</li>`).join('')+'</ul>';
const fdate=d=>new Date(d).toLocaleDateString('fr-FR');
async function api(url,o={}){const h={...(o.headers||{})},t=localStorage.getItem('token');
 if(t)h.Authorization='Bearer '+t;
 if(o.json){o.body=JSON.stringify(o.json);h['Content-Type']='application/json';o.method=o.method||'POST'}
 const r=await fetch(url,{...o,headers:h});
 if(r.status===401&&t){localStorage.clear();location='/login.html'}
 const d=await r.json().catch(()=>({}));
 if(!r.ok)throw new Error(typeof d.detail==='string'?d.detail:'Erreur');return d}
function guard(role){if(localStorage.getItem('role')!==role)location='/login.html?next='+encodeURIComponent(location.pathname)}
function nav(){const r=localStorage.getItem('role');
 document.body.insertAdjacentHTML('afterbegin',`<nav class="navbar navbar-dark bg-primary px-3"><a class="navbar-brand" href="/">RecrutIA</a><div>`+
 (r==='admin'?'<a class="btn btn-light btn-sm me-2" href="/admin.html">Espace admin</a>':r?'<a class="btn btn-light btn-sm me-2" href="/candidat.html">Mon espace</a>':'')+
 (r?'<button class="btn btn-outline-light btn-sm" onclick="localStorage.clear();location=\'/\'">Déconnexion</button>':'<a class="btn btn-outline-light btn-sm" href="/login.html">Connexion</a>')+'</div></nav>')}
