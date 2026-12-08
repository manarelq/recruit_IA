# RecrutIA – Recrutement Agentic AI
## Lancement
    python -m venv venv && source venv/bin/activate   # Windows : venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env     # puis renseigner ANTHROPIC_API_KEY
    uvicorn main:app --reload
Ouvrir http://localhost:8000 (site public) · /login.html · /docs (API).
Admin créé au premier démarrage : admin@test.com / Admin123! (modifiable dans .env).
## Scénario de démo
1. Admin : créer une offre puis « Publier ». 2. Candidat : créer un compte, postuler (CV, diplôme, CIN fictifs).
3. Admin : la candidature est « En attente » (aucune IA). 4. Cocher + « Lancer le traitement » → « En cours » → « Analyse terminée ».
5. Admin : bouton « Résultat » (score, incohérences, rapport). Candidat : vue limitée dans « Mon espace ».
