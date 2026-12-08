"""Appel LLM avec sortie JSON validée + relance si JSON invalide."""
import os, re
from anthropic import Anthropic

MODEL = os.getenv("LLM_MODEL", "claude-sonnet-4-6")
_client = None

def call_json(system: str, user: str, schema, retries: int = 2):
    global _client
    _client = _client or Anthropic()  # clé via variable d'env ANTHROPIC_API_KEY
    prompt = user
    for _ in range(retries + 1):
        r = _client.messages.create(
            model=MODEL, max_tokens=2000,
            system=system + "\nRéponds UNIQUEMENT par un JSON valide, sans markdown.",
            messages=[{"role": "user", "content": prompt}])
        txt = re.sub(r"^```(?:json)?|```$", "", r.content[0].text.strip()).strip()
        try:
            return schema.model_validate_json(txt)
        except Exception as e:
            prompt = f"{user}\n\nTa réponse précédente était invalide ({e}). Corrige."
    raise ValueError("Sortie JSON invalide après relances")
