import pickle
from feature_ext_new import extract_features

# === Load trained Random Forest model ===
try:
    with open("rf_model.pkl", "rb") as f:
        model = pickle.load(f)
except Exception as e:
    print(f"❌ Failed to load model: {e}")
    exit()

# === Take URL input from user ===
url = input("🔗 Enter a URL to check if it's phishing or legitimate:\n").strip()

# === Extract features using your extractor ===
try:
    features_df = extract_features(url)
except Exception as e:
    print(f"❌ Error extracting features: {e}")
    exit()

# === Sanity Check: Feature Shape ===
expected_features = model.n_features_in_
if features_df.shape[1] != expected_features:
    print("⚠️ Feature mismatch: model expects", expected_features, "features.")
    print("Extracted features:", features_df.shape[1])
    exit()

# === Predict using trained model ===
try:
    prediction = model.predict(features_df)[0]
    proba = model.predict_proba(features_df)[0]
except Exception as e:
    print(f"❌ Prediction failed: {e}")
    exit()

# === Display Input Features (Optional Debugging) ===
print("\n🧠 Feature Vector Used for Prediction:")
for col, val in zip(features_df.columns, features_df.iloc[0]):
    print(f" - {col}: {val}")

# === Display Result ===
print("\n🔍 Prediction Result:")
if prediction.lower() == "phishing":
    print(f"🚨 This URL is likely a PHISHING link.\nConfidence: {proba[1]*100:.2f}%")
else:
    print(f"✅ This URL appears to be LEGITIMATE.\nConfidence: {proba[0]*100:.2f}%")
