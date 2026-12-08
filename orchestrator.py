"""Orchestrateur : enchaînement, parallélisme (1 || 2), logs, gestion d'erreurs, score."""
import logging
from concurrent.futures import ThreadPoolExecutor
from agents import *

log = logging.getLogger("orchestrator")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")

# Pondérations indicatives de la fiche (à documenter/justifier dans le rapport)
WEIGHTS = {"competences_obligatoires": .40, "experience": .20, "diplome": .15,
           "competences_souhaitees": .10, "langues": .05, "coherence_documents": .10}

def compute_score(m: MatchResult, v: DocVerification):
    parts = {"competences_obligatoires": m.score_competences_obligatoires,
             "experience": m.score_experience, "diplome": m.score_diplome,
             "competences_souhaitees": m.score_competences_souhaitees,
             "langues": m.score_langues, "coherence_documents": v.niveau_conformite}
    details = {k: {"score": parts[k], "poids": WEIGHTS[k], "contribution": round(parts[k]*WEIGHTS[k], 2)}
               for k in WEIGHTS}
    return round(sum(d["contribution"] for d in details.values()), 2), details

def _step(name, fn, *a):
    log.info("START %s", name)
    out = fn(*a)
    log.info("OK    %s", name)
    return out

def run_workflow(offre_texte, cv_texte, diplome_texte, cin_texte) -> dict:
    """Lève une exception en cas d'erreur -> l'appelant met le statut 'Erreur de traitement'."""
    with ThreadPoolExecutor(2) as ex:  # agents 1 et 2 en parallèle
        f1 = ex.submit(_step, "1-job_requirement", job_requirement_agent, offre_texte)
        f2 = ex.submit(_step, "2-cv_extraction", cv_extraction_agent, cv_texte)
        req, profil = f1.result(), f2.result()
    verif = _step("3-document_verification", document_verification_agent, diplome_texte, cin_texte, profil)
    match = _step("4-matching", matching_agent, req, profil)
    score, details = compute_score(match, verif)
    report = _step("5-report", report_agent, req, profil, verif, match, score, details)
    return {"exigences": req.model_dump(), "profil": profil.model_dump(),
            "verification": verif.model_dump(), "score_global": score,
            "detail_score": details, "competences_correspondantes": match.competences_correspondantes,
            "competences_manquantes": match.competences_manquantes, "rapport": report.model_dump()}
