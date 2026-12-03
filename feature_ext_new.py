import pandas as pd
import re
import socket
from urllib.parse import urlparse
import pickle

# === Load top 15 feature order ===
with open("feature_order.pkl", "rb") as f:
    feature_order = pickle.load(f)

# === Main feature extraction function ===
def extract_features(url):
    # Normalize URL
    url = url.strip().lower()

    features = {}

    # Parse URL
    parsed = urlparse(url)
    hostname = parsed.netloc
    path = parsed.path
    query = parsed.query

    # === Feature calculations ===
    features['url_length'] = len(url)
    features['hostname_length'] = len(hostname)
    features['path_length'] = len(path)
    features['has_https'] = 1 if parsed.scheme == 'https' else 0
    features['has_ip'] = 1 if hostname and has_ip_address(hostname) else 0
    features['count_dots'] = url.count('.')
    features['count_hyphens'] = url.count('-')
    features['count_at'] = url.count('@')
    features['count_question'] = url.count('?')
    features['count_equals'] = url.count('=')
    features['count_percent'] = url.count('%')
    features['count_digits'] = sum(c.isdigit() for c in url)
    features['count_special_chars'] = sum(1 for c in url if not c.isalnum())
    features['uses_shortener'] = 1 if is_url_shortened(url) else 0
    features['domain_in_path'] = 1 if hostname in path else 0

    # Match feature order with model
    reduced_features = {k: features.get(k, 0) for k in feature_order}

    # Check for any missing keys
    if len(reduced_features) != len(feature_order):
        print("⚠️ Warning: Some expected features were not extracted properly!")

    return pd.DataFrame([reduced_features])


# === Helper: Check if hostname is an IP address ===
def has_ip_address(hostname):
    try:
        socket.inet_aton(hostname)
        return True
    except socket.error:
        return False


# === Helper: Enhanced URL shortener detection ===
def is_url_shortened(url):
    shortener_pattern = re.compile(
        r"(bit\.ly|tinyurl\.com|goo\.gl|ow\.ly|t\.co|bit\.do|shorte\.st|clk\.im|is\.gd|buff\.ly|adf\.ly)"
    )
    return bool(shortener_pattern.search(url))


# === CLI Usage ===
if __name__ == "__main__":
    user_url = input("🔗 Enter URL to analyze: ").strip()
    features_df = extract_features(user_url)
    print("\n🧠 Extracted Features (Top 15):")
    print(features_df.to_string(index=False))
