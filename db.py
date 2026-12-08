import datetime as dt
from sqlalchemy import *
from sqlalchemy.orm import sessionmaker, declarative_base, relationship
engine = create_engine('sqlite:///recruit.db', connect_args={'check_same_thread': False})
SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()
def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()

class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True)
    nom = Column(String); prenom = Column(String); telephone = Column(String, default='')
    email = Column(String, unique=True, index=True); password_hash = Column(String)
    role = Column(String, default='candidat')            # admin / candidat
class Offer(Base):
    __tablename__ = 'offers'
    id = Column(Integer, primary_key=True)
    titre = Column(String); description = Column(Text); diplome_demande = Column(String)
    experience_annees = Column(Float, default=0); localisation = Column(String, default='')
    competences_obligatoires = Column(JSON); competences_souhaitees = Column(JSON); langues = Column(JSON)
    statut = Column(String, default='brouillon')         # brouillon / publiée / clôturée
    created_at = Column(DateTime, default=dt.datetime.utcnow)
class Application(Base):
    __tablename__ = 'applications'
    id = Column(Integer, primary_key=True)
    candidat_id = Column(ForeignKey('users.id')); offre_id = Column(ForeignKey('offers.id'))
    date = Column(DateTime, default=dt.datetime.utcnow)
    statut = Column(String, default='En attente de traitement'); erreur = Column(Text)
    candidat = relationship('User'); offre = relationship('Offer')
    documents = relationship('Document'); resultat = relationship('Result', uselist=False)
class Document(Base):
    __tablename__ = 'documents'
    id = Column(Integer, primary_key=True)
    application_id = Column(ForeignKey('applications.id')); type = Column(String); chemin = Column(String)
class Result(Base):   # sortie complète du workflow (exigences, profil, vérification, score, rapport)
    __tablename__ = 'results'
    application_id = Column(ForeignKey('applications.id'), primary_key=True)
    score = Column(Float); data = Column(JSON); date = Column(DateTime, default=dt.datetime.utcnow)
