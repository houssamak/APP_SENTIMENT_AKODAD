"""Raccord entre l'API et le modèle entraîné au TP2.

L'API n'entraîne rien et ne connaît pas scikit-learn : elle appelle la fonction
predict() de src/predict.py, qui charge models/sentiment.joblib une seule fois.
"""
import logging
import os
from pathlib import Path
from typing import Literal, TypedDict

from sentiment_app.predict import charger_modele

logger = logging.getLogger("uvicorn.error")
MODEL_PATH = Path(
    os.getenv("MODEL_PATH", os.getenv("SENTIMENT_MODELE", "models/sentiment.joblib"))
)

SEUIL_ABSTENTION = 0.60
SentimentLabel = Literal["POSITIVE", "NEGATIVE", "INDETERMINE"]


class SentimentResult(TypedDict):
    label: SentimentLabel
    score: float
    text: str


ETIQUETTES: dict[Literal["positive", "negative"], SentimentLabel] = {
    "positive": "POSITIVE",
    "negative": "NEGATIVE",
}


class SentimentClassifier:
    """Enveloppe du modèle TP2 avec l'interface attendue par l'API."""

    model_name = "tfidf-logreg (TP2)"

    def __init__(self, model_path: Path | None = None) -> None:
        pipeline = charger_modele(model_path) if model_path is not None else charger_modele()
        classes = set(pipeline.classes_)
        if classes != set(ETIQUETTES):
            raise ValueError(f"Classes du modèle non prises en charge : {sorted(classes)}")
        self._pipeline = pipeline

    def predict(self, text: str) -> SentimentResult:
        """Renvoie l'étiquette, la confiance et un aperçu du texte."""
        if not isinstance(text, str) or not text.strip():
            raise ValueError("texte vide")
        etiquette = self._pipeline.predict([text])[0]
        score = float(self._pipeline.predict_proba([text]).max())
        label = ETIQUETTES[etiquette]
        if score < SEUIL_ABSTENTION:
            label = "INDETERMINE"
        return {"label": label, "score": round(score, 4), "text": text[:100]}


def load_model(path: Path | None = None) -> SentimentClassifier:
    """Construit le classifier depuis le chemin configuré pour l'API."""
    if path is None and not (os.getenv("MODEL_PATH") or os.getenv("SENTIMENT_MODELE")):
        return SentimentClassifier()
    chemin = Path(path) if path is not None else MODEL_PATH
    classifier = SentimentClassifier(chemin)
    logger.info("Modèle chargé depuis %s", chemin)
    return classifier
