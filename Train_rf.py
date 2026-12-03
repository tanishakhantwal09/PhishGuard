import pandas as pd
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report

# === Load cleaned dataset ===
df = pd.read_csv("cleaned_dataset.csv")

# === Define target and LOCAL feature columns ===
target_column = 'status'
# NOTE: 'has_https' is left out on purpose. In this dataset it was copied from
# 'https_token', which does not mean "the URL uses HTTPS" (training-serving skew).
top_features = [
    'url_length', 'hostname_length', 'path_length', 'has_ip',
    'count_dots', 'count_hyphens', 'count_at', 'count_question',
    'count_equals', 'count_percent', 'count_digits', 'count_special_chars',
    'uses_shortener', 'domain_in_path'
]

X = df[top_features]
y = df[target_column]

# === Split data ===
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# === Train Random Forest Classifier ===
rf = RandomForestClassifier(n_estimators=100, random_state=42)
rf.fit(X_train, y_train)

# === Evaluate model ===
y_pred = rf.predict(X_test)
print("\n📋 Classification Report:")
print(classification_report(y_test, y_pred))

# === Save model ===
with open("rf_model.pkl", "wb") as f:
    joblib.dump(rf, f)

# === Save feature order ===
with open("feature_order.pkl", "wb") as f:
    joblib.dump(top_features, f)

print("\n✅ Model saved as 'rf_model.pkl'")
print("✅ Feature order saved as 'feature_order.pkl'")
