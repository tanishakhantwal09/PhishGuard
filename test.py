from feature_ext_new import extract_features
print(extract_features("https://www.google.com"))
import pickle

# Load and print feature order
with open("feature_order.pkl", "rb") as f:
    feature_order = pickle.load(f)

print("\n🧾 Feature Order from feature_order.pkl:")
for i, feat in enumerate(feature_order, 1):
    print(f"{i:2d}. {feat}")
