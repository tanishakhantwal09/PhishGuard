import io
import joblib
import numpy as np
import pandas as pd
import shap
import torch
import torchvision.models as models
import torchvision.transforms as transforms
from PIL import Image
from app.ml.text_classifier import TextPhishingClassifier
from app.ml.audio_whisper import AudioWhisperService

IMAGE_TRANSFORMS = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
])

class MLService:
    def __init__(self, rf_path: str, feature_order_path: str, mobilenet_path: str):
        # 1. Random Forest URL Classifier
        print(f"Loading Random Forest model from {rf_path}...")
        self.rf_model = joblib.load(rf_path)
        
        # Load canonical feature ordering
        raw_feature_order = joblib.load(feature_order_path)
        self.feature_order = list(raw_feature_order)

        self.classes = list(self.rf_model.classes_)
        if "phishing" in [str(c).lower() for c in self.classes]:
            self.phishing_idx = [str(c).lower() for c in self.classes].index("phishing")
        elif 1 in self.classes:
            self.phishing_idx = self.classes.index(1)
        else:
            self.phishing_idx = 1

        # TreeExplainer for SHAP explanations
        try:
            self.explainer = shap.TreeExplainer(self.rf_model)
        except Exception as e:
            print(f"⚠️ SHAP TreeExplainer initialization warning: {e}")
            self.explainer = None

        # 2. MobileNetV2 Vision Model
        print(f"Loading MobileNetV2 screenshot model from {mobilenet_path}...")
        self.vision_model = models.mobilenet_v2()
        self.vision_model.classifier[1] = torch.nn.Linear(self.vision_model.last_channel, 2)
        try:
            state_dict = torch.load(mobilenet_path, map_location="cpu", weights_only=True)
        except Exception:
            state_dict = torch.load(mobilenet_path, map_location="cpu", weights_only=False)
        self.vision_model.load_state_dict(state_dict)
        self.vision_model.eval()

        # 3. TF-IDF Text/SMS Classifier
        self.text_classifier = TextPhishingClassifier()
        
        # 4. OpenAI Whisper Audio Transcription Service
        self.audio_service = AudioWhisperService(model_name="base")

    def predict_url(self, feature_df: pd.DataFrame) -> dict:
        probabilities = self.rf_model.predict_proba(feature_df)[0]
        phishing_prob = float(probabilities[self.phishing_idx])
        is_phishing = phishing_prob >= 0.5
        confidence = (phishing_prob if is_phishing else (1.0 - phishing_prob)) * 100.0

        # SHAP attribution calculation with robust fallback
        values = None
        if self.explainer is not None:
            try:
                raw_shap = self.explainer.shap_values(feature_df)
                if isinstance(raw_shap, list):
                    values = raw_shap[self.phishing_idx][0]
                elif isinstance(raw_shap, np.ndarray) and raw_shap.ndim == 3:
                    values = raw_shap[0, :, self.phishing_idx]
                elif isinstance(raw_shap, np.ndarray) and raw_shap.ndim == 2:
                    values = raw_shap[0]
                elif hasattr(raw_shap, "values"):
                    exp_vals = raw_shap.values
                    if exp_vals.ndim == 3:
                        values = exp_vals[0, :, self.phishing_idx]
                    elif exp_vals.ndim == 2:
                        values = exp_vals[0]
                    else:
                        values = exp_vals
            except Exception as e:
                print(f"⚠️ Warning: SHAP computation failed ({e}), using feature importances.")

        if values is None:
            if hasattr(self.rf_model, "feature_importances_"):
                values = self.rf_model.feature_importances_
            else:
                values = [0.0] * len(feature_df.columns)

        shap_attributions = {
            str(col): round(float(v), 5) for col, v in zip(feature_df.columns, values)
        }

        return {
            "prediction": "Phishing" if is_phishing else "Legitimate",
            "phishing_probability": round(float(phishing_prob), 4),
            "confidence": round(float(confidence), 2),
            "shap_attributions": shap_attributions
        }

    def predict_screenshot(self, image_bytes: bytes) -> dict:
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        tensor = IMAGE_TRANSFORMS(image).unsqueeze(0)

        with torch.no_grad():
            outputs = self.vision_model(tensor)
            probs = torch.softmax(outputs, dim=1)[0]
            confidence, predicted_idx = torch.max(probs, dim=0)

        # Index 0 is Phishing, Index 1 is Legitimate in trained MobileNetV2 head
        is_phishing = (predicted_idx.item() == 0)
        phishing_prob = float(probs[0].item())
        conf_val = float(confidence.item()) * 100.0

        return {
            "prediction": "Phishing" if is_phishing else "Legitimate",
            "phishing_probability": round(phishing_prob, 4),
            "confidence": round(conf_val, 2)
        }

    def predict_text(self, text: str) -> dict:
        return self.text_classifier.predict_text(text)

    def predict_audio(self, audio_bytes: bytes) -> dict:
        transcript = self.audio_service.transcribe_audio(audio_bytes=audio_bytes)
        text_result = self.text_classifier.predict_text(transcript)
        
        return {
            "transcript": transcript,
            "prediction": text_result["prediction"],
            "phishing_probability": text_result["phishing_probability"],
            "confidence": text_result["confidence"],
            "explanation": text_result["explanation"]
        }