from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from app.core.config import settings

MAX_EXPLANATION_WORDS = 10


class TextPhishingClassifier:
    def __init__(self, model_path: str = None):
        model_path = model_path or settings.TEXT_MODEL_PATH

        if Path(model_path).exists():
            # Trained by train_text_model.py (TF-IDF + Logistic Regression pipeline)
            pipeline = joblib.load(model_path)
            self.vectorizer = pipeline.named_steps["tfidf"]
            self.model = pipeline.named_steps["clf"]
            print(f"✅ Text model loaded from {model_path}")
        else:
            print(
                f"⚠️ WARNING: text model not found at {model_path}. "
                "Using the small 6-sentence fallback model, so text and audio results "
                "will be unreliable. Run train_text_model.py to create it."
            )
            self.vectorizer = TfidfVectorizer(stop_words='english', max_features=5000)
            self.model = LogisticRegression()
            self._bootstrap_model()

        self.phishing_idx = list(self.model.classes_).index(1)  # 1 = Phishing/Spam

    def _bootstrap_model(self):
        sample_texts = [
            "URGENT! Your bank account has been locked. Verify immediately at http://secure-bank-login.com",
            "Hey mom, are we still meeting for dinner tonight at 7 PM?",
            "CONGRATULATIONS! You have won a $1000 gift card. Click here to claim your prize now.",
            "Your monthly subscription invoice #4920 is attached. Thank you for your business.",
            "SECURITY ALERT: Someone tried logging into your PayPal from an unknown device. Reset password here.",
            "Reminder: Your dentist appointment is scheduled for tomorrow morning."
        ]
        sample_labels = [1, 0, 1, 0, 1, 0] # 1 = Phishing/Spam, 0 = Legitimate

        X_vec = self.vectorizer.fit_transform(sample_texts)
        self.model.fit(X_vec, sample_labels)

    def _explain(self, text: str) -> dict:
        """Words from the message with their learned weights, strongest first (max 10).
        Positive weight = pushes towards Phishing, negative = towards Legitimate."""
        vocabulary = self.vectorizer.vocabulary_
        coefficients = self.model.coef_[0]
        # Same word splitting as training; two-word phrases are skipped to show words only
        words = {t for t in self.vectorizer.build_analyzer()(text) if " " not in t and t in vocabulary}
        weights = {w: float(coefficients[vocabulary[w]]) for w in words}
        ranked = sorted(weights.items(), key=lambda item: (-abs(item[1]), item[0]))
        return dict(ranked[:MAX_EXPLANATION_WORDS])

    def predict_text(self, text: str) -> dict:
        cleaned_text = text.strip()
        vec = self.vectorizer.transform([cleaned_text])
        phishing_prob = float(self.model.predict_proba(vec)[0][self.phishing_idx])
        is_phishing = phishing_prob >= 0.5
        confidence = (phishing_prob if is_phishing else (1.0 - phishing_prob)) * 100.0

        return {
            "prediction": "Phishing" if is_phishing else "Legitimate",
            "phishing_probability": round(phishing_prob, 4),
            "confidence": round(confidence, 2),
            "explanation": self._explain(cleaned_text)
        }
