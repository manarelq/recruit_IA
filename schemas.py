"""Schémas Pydantic : contrats JSON entre les agents."""
from pydantic import BaseModel, Field
from typing import List, Optional

class JobRequirements(BaseModel):
    diplome_demande: str
    experience_min_annees: float = 0
    competences_obligatoires: List[str]
    competences_souhaitees: List[str] = []
    langues: List[str] = []

class Experience(BaseModel):
    poste: str
    entreprise: str = ""
    duree_annees: float = 0

class CandidateProfile(BaseModel):
    nom: str = ""
    formations: List[str] = []
    diplomes: List[str] = []
    experiences: List[Experience] = []
    competences: List[str] = []
    certifications: List[str] = []
    langues: List[str] = []

class DocVerification(BaseModel):
    infos_diplome: dict = {}
    infos_cin: dict = {}
    incoherences: List[str] = []
    niveau_conformite: float = Field(ge=0, le=100)  # 0-100

class MatchResult(BaseModel):
    # sous-scores 0-100 donnés par le LLM ; le score global est calculé en code
    score_competences_obligatoires: float = Field(ge=0, le=100)
    score_experience: float = Field(ge=0, le=100)
    score_diplome: float = Field(ge=0, le=100)
    score_competences_souhaitees: float = Field(ge=0, le=100)
    score_langues: float = Field(ge=0, le=100)
    competences_correspondantes: List[str]
    competences_manquantes: List[str]
    justification: str = ""

class Report(BaseModel):
    points_forts: List[str]
    manques: List[str]
    incoherences: List[str]
    conclusion: str
