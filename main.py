"""API + serveur des interfaces. Lancer : uvicorn main:app --reload"""
import os, secrets, pathlib, bcrypt
from dotenv import load_dotenv; load_dotenv()
import datetime as dt
from fastapi import FastAPI, BackgroundTasks, Depends, HTTPException, UploadFile, File, Form
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from jose import jwt, JWTError
from pydantic import BaseModel
from db import *
from orchestrator import run_workflow

SECRET = os.getenv('JWT_SECRET', 'dev-secret-change-me')
oauth = OAuth2PasswordBearer(tokenUrl='/auth/login')
app = FastAPI(title='RecrutIA')
hp = lambda p: bcrypt.hashpw(p.encode(), bcrypt.gensalt()).decode()
ck = lambda p, h: bcrypt.checkpw(p.encode(), h.encode())
row = lambda o: {c.name: getattr(o, c.name) for c in o.__table__.columns}

@app.on_event('startup')
def init():
    Base.metadata.create_all(engine); db = SessionLocal()
    if not db.query(User).filter_by(role='admin').first():
        db.add(User(nom='Admin', prenom='Recruteur', role='admin',
                    email=os.getenv('ADMIN_EMAIL', 'admin@test.com'),
                    password_hash=hp(os.getenv('ADMIN_PASSWORD', 'Admin123!'))))
        db.commit()
    db.close()

def user(tok=Depends(oauth), db=Depends(get_db)):
    try: u = db.get(User, int(jwt.decode(tok, SECRET, ['HS256'])['sub']))
    except (JWTError, ValueError): u = None
    if not u: raise HTTPException(401, 'Non authentifié')
    return u
def admin(u=Depends(user)):
    if u.role != 'admin': raise HTTPException(403, 'Accès réservé à l\'administrateur')
    return u

# ---------- Authentification ----------
class RegIn(BaseModel): nom: str; prenom: str; email: str; password: str; telephone: str = ''
@app.post('/auth/register')
def register(d: RegIn, db=Depends(get_db)):
    if len(d.password) < 8: raise HTTPException(400, 'Mot de passe : 8 caractères minimum')
    if db.query(User).filter_by(email=d.email.lower()).first(): raise HTTPException(400, 'Email déjà utilisé')
    db.add(User(nom=d.nom, prenom=d.prenom, email=d.email.lower(), telephone=d.telephone,
                password_hash=hp(d.password), role='candidat')); db.commit(); return {'ok': True}

@app.post('/auth/login')
def login(f: OAuth2PasswordRequestForm = Depends(), db=Depends(get_db)):
    u = db.query(User).filter_by(email=f.username.lower()).first()
    if not u or not ck(f.password, u.password_hash): raise HTTPException(401, 'Identifiants incorrects')
    exp = dt.datetime.utcnow() + dt.timedelta(hours=8)
    return {'access_token': jwt.encode({'sub': str(u.id), 'exp': exp}, SECRET, 'HS256'), 'role': u.role}

class ProfIn(BaseModel): nom: str; prenom: str; telephone: str = ''
@app.get('/auth/me')
def me(u=Depends(user)): return {k: getattr(u, k) for k in ('nom', 'prenom', 'email', 'telephone', 'role')}
@app.put('/auth/me')
def me_up(d: ProfIn, db=Depends(get_db), u=Depends(user)):
    u.nom, u.prenom, u.telephone = d.nom, d.prenom, d.telephone; db.commit(); return {'ok': True}

# ---------- Site public ----------
@app.get('/offers')
def offers(q: str = '', db=Depends(get_db)):
    qs = db.query(Offer).filter(Offer.statut == 'publiée')
    if q: qs = qs.filter(Offer.titre.ilike(f'%{q}%'))
    return [row(o) for o in qs.order_by(Offer.id.desc())]
@app.get('/offers/{oid}')
def offer(oid: int, db=Depends(get_db)):
    o = db.get(Offer, oid)
    if not o or o.statut != 'publiée': raise HTTPException(404, 'Offre introuvable')
    return row(o)

# ---------- Admin : offres ----------
class OfferIn(BaseModel):
    titre: str; description: str; diplome_demande: str; experience_annees: float = 0
    competences_obligatoires: list[str]; competences_souhaitees: list[str] = []
    langues: list[str] = []; localisation: str = ''
@app.get('/admin/offers')
def a_offers(db=Depends(get_db), a=Depends(admin)): return [row(o) for o in db.query(Offer).order_by(Offer.id.desc())]
@app.post('/admin/offers')
def o_new(d: OfferIn, db=Depends(get_db), a=Depends(admin)):
    o = Offer(**d.model_dump()); db.add(o); db.commit(); return row(o)
@app.put('/admin/offers/{oid}')
def o_up(oid: int, d: OfferIn, db=Depends(get_db), a=Depends(admin)):
    o = db.get(Offer, oid)
    for k, v in d.model_dump().items(): setattr(o, k, v)
    db.commit(); return row(o)
@app.post('/admin/offers/{oid}/{act}')   # publish | close | draft
def o_act(oid: int, act: str, db=Depends(get_db), a=Depends(admin)):
    db.get(Offer, oid).statut = {'publish': 'publiée', 'close': 'clôturée', 'draft': 'brouillon'}[act]
    db.commit(); return {'ok': True}

# ---------- Candidat : postuler ----------
def save(f, aid, t):
    ext = pathlib.Path(f.filename).suffix.lower(); data = f.file.read()
    if ext not in ('.pdf', '.docx', '.txt') or len(data) > 5_000_000:
        raise HTTPException(400, 'Fichier invalide (pdf, docx ou txt, 5 Mo max)')
    d = pathlib.Path('uploads') / str(aid); d.mkdir(parents=True, exist_ok=True)
    p = d / f'{t}_{secrets.token_hex(6)}{ext}'; p.write_bytes(data); return str(p)

@app.post('/applications')
def apply(offer_id: int = Form(), cv: UploadFile = File(), diplome: UploadFile = File(),
          cin: UploadFile = File(), db=Depends(get_db), u=Depends(user)):
    o = db.get(Offer, offer_id)
    if not o or o.statut != 'publiée': raise HTTPException(404, 'Offre indisponible')
    if u.role != 'candidat': raise HTTPException(403, 'Réservé aux candidats')
    if db.query(Application).filter_by(candidat_id=u.id, offre_id=offer_id).first():
        raise HTTPException(400, 'Vous avez déjà postulé à cette offre')
    a = Application(candidat_id=u.id, offre_id=offer_id); db.add(a); db.flush()
    for t, f in (('cv', cv), ('diplome', diplome), ('cin', cin)):
        db.add(Document(application_id=a.id, type=t, chemin=save(f, a.id, t)))
    db.commit()   # AUCUNE analyse IA ici : la candidature reste « En attente de traitement »
    return {'id': a.id, 'statut': a.statut}

@app.get('/applications/me')   # vue candidat : résultats LIMITÉS (pas de rapport ni d'incohérences)
def my_apps(db=Depends(get_db), u=Depends(user)):
    out = []
    for x in db.query(Application).filter_by(candidat_id=u.id).order_by(Application.id.desc()):
        r = x.resultat.data if x.resultat else None
        out.append({'id': x.id, 'poste': x.offre.titre, 'date': x.date, 'statut': x.statut,
            'resultat': r and {'score_global': r['score_global'],
                'competences_correspondantes': r['competences_correspondantes'],
                'competences_manquantes': r['competences_manquantes'],
                'conformite': r['verification']['niveau_conformite']}})
    return out

# ---------- Admin : candidatures et traitement IA ----------
@app.get('/admin/applications')
def a_apps(db=Depends(get_db), a=Depends(admin)):
    return [{'id': x.id, 'candidat': f'{x.candidat.prenom} {x.candidat.nom}', 'poste': x.offre.titre,
             'date': x.date, 'statut': x.statut, 'erreur': x.erreur,
             'score': x.resultat.score if x.resultat else None}
            for x in db.query(Application).order_by(Application.id.desc())]

def extract(path):
    p = pathlib.Path(path)
    if p.suffix == '.pdf':
        from pypdf import PdfReader
        return '\n'.join(x.extract_text() or '' for x in PdfReader(str(p)).pages)
    if p.suffix == '.docx':
        import docx; return '\n'.join(x.text for x in docx.Document(str(p)).paragraphs)
    return p.read_text(encoding='utf-8', errors='ignore')   # TODO OCR/vision pour scans

def process(aid: int):   # tâche de fond : session DB propre
    db = SessionLocal(); a = db.get(Application, aid)
    try:
        o = db.get(Offer, a.offre_id); d = {x.type: extract(x.chemin) for x in a.documents}
        txt = (f'{o.titre}\n{o.description}\nDiplôme: {o.diplome_demande}\nExpérience: {o.experience_annees} ans\n'
               f'Obligatoires: {o.competences_obligatoires}\nSouhaitées: {o.competences_souhaitees}\nLangues: {o.langues}')
        r = run_workflow(txt, d['cv'], d['diplome'], d['cin'])
        res = db.get(Result, aid) or Result(application_id=aid); res.score, res.data = r['score_global'], r
        db.add(res); a.statut, a.erreur = 'Analyse terminée', None
    except Exception as e:
        a.statut, a.erreur = 'Erreur de traitement', str(e)[:300]
    db.commit(); db.close()

@app.post('/admin/process')   # SEUL déclencheur de l'IA ; relance aussi les candidatures en erreur
def launch(ids: list[int], bg: BackgroundTasks, db=Depends(get_db), a=Depends(admin)):
    for i in ids:
        x = db.get(Application, i)
        if x and x.statut in ('En attente de traitement', 'Erreur de traitement'):
            x.statut = 'En cours de traitement'; bg.add_task(process, i)
    db.commit(); return {'lancées': ids}

@app.get('/admin/applications/{aid}/result')
def a_result(aid: int, db=Depends(get_db), a=Depends(admin)):
    r = db.get(Result, aid)
    if not r: raise HTTPException(404, 'Pas encore analysée')
    return r.data

app.mount('/', StaticFiles(directory='static', html=True), name='static')   # doit rester en dernier
