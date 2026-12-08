"""Les 5 agents : une responsabilité + un prompt dédié chacun."""
import json
from llm import call_json
from schemas import *

def job_requirement_agent(offre_texte: str) -> JobRequirements:
    sys = ("Tu es un expert RH. Extrais des exigences d'une offre d'emploi : diplôme demandé, "
           "expérience minimale (années), compétences obligatoires, compétences souhaitées, langues.")
    return call_json(sys, offre_texte, JobRequirements)

def cv_extraction_agent(cv_texte: str) -> CandidateProfile:
    sys = ("Tu extrais d'un CV un profil structuré : nom, formations, diplômes, expériences "
           "(poste, entreprise, durée en années), compétences, certifications, langues. "
           "N'invente rien. Ignore genre, âge et photo.")
    return call_json(sys, cv_texte, CandidateProfile)

def document_verification_agent(diplome_texte: str, cin_texte: str, profil: CandidateProfile) -> DocVerification:
    sys = ("Tu vérifies la cohérence entre le diplôme, la CIN et le profil issu du CV (nom, "
           "intitulé et année du diplôme, établissement...). Liste chaque incohérence précisément. "
           "niveau_conformite : 0 à 100.")
    user = (f"DIPLÔME:\n{diplome_texte}\n\nCIN:\n{cin_texte}\n\n"
            f"PROFIL CV:\n{profil.model_dump_json()}")
    return call_json(sys, user, DocVerification)

def matching_agent(req: JobRequirements, profil: CandidateProfile) -> MatchResult:
    sys = ("Tu compares un profil aux exigences d'un poste. Donne un sous-score 0-100 par critère "
           "(compétences obligatoires, expérience, diplôme, compétences souhaitées, langues), la liste "
           "des compétences correspondantes et manquantes, et une courte justification. "
           "Ne tiens compte ni du genre, ni de l'âge, ni de la photo.")
    user = f"EXIGENCES:\n{req.model_dump_json()}\n\nPROFIL:\n{profil.model_dump_json()}"
    return call_json(sys, user, MatchResult)

def report_agent(req, profil, verif, match, score_global, details) -> Report:
    sys = ("Tu rédiges un rapport RH explicable pour le recruteur : points forts, manques, "
           "incohérences, conclusion qui JUSTIFIE le score. Rappelle que le score est une aide "
           "à la décision, la décision finale revenant à l'humain.")
    user = json.dumps({"exigences": req.model_dump(), "profil": profil.model_dump(),
                       "verification": verif.model_dump(), "matching": match.model_dump(),
                       "score_global": score_global, "detail_ponderation": details},
                      ensure_ascii=False)
    return call_json(sys, user, Report)
