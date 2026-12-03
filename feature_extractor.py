import ipaddress
import re
from urllib.parse import urlparse
import pandas as pd

# Regular expressions for known URL shortening services
SHORTENERS_REGEX = re.compile(
    r"(bit\.ly|goo\.gl|tinyurl|t\.co|ow\.ly|is\.gd|buff\.ly|adf\.ly|bitly\.com|bl\.ink|tiny\.cc)",
    re.IGNORECASE
)

# IPv4 regex validation
IP_REGEX = re.compile(
    r"^(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$"
)

# Canonical 15 features matching feature_order.pkl exactly
EXPECTED_FEATURE_ORDER = [
    'url_length',
    'hostname_length',
    'path_length',
    'has_https',
    'has_ip',
    'count_dots',
    'count_hyphens',
    'count_at',
    'count_question',
    'count_equals',
    'count_percent',
    'count_digits',
    'count_special_chars',
    'uses_shortener',
    'domain_in_path'
]

def check_ip(hostname: str) -> int:
    if not hostname:
        return 0
    clean_host = hostname.split(':')[0]
    if IP_REGEX.match(clean_host):
        return 1
    try:
        ipaddress.ip_address(clean_host)
        return 1
    except ValueError:
        return 0

def check_domain_in_path(domain: str, path: str) -> int:
    if not domain or not path:
        return 0
    parts = domain.split('.')
    core_domain = parts[-2] if len(parts) >= 2 else domain
    return 1 if (len(core_domain) > 3 and core_domain.lower() in path.lower()) else 0

def extract_url_features(url: str, feature_order: list = None) -> pd.DataFrame:
    """
    Extracts all 15 structural URL features, matching feature_order.pkl.
    """
    target_order = feature_order or EXPECTED_FEATURE_ORDER
    url_clean = url.strip()
    if not (url_clean.startswith("http://") or url_clean.startswith("https://")):
        url_clean = "http://" + url_clean

    parsed = urlparse(url_clean)
    hostname = parsed.hostname or ""
    path = parsed.path or ""

    features_dict = {
        "url_length": len(url_clean),
        "hostname_length": len(hostname),
        "path_length": len(path),
        "has_https": 1 if parsed.scheme == "https" else 0,
        "has_ip": check_ip(hostname),
        "count_dots": url_clean.count("."),
        "count_hyphens": url_clean.count("-"),
        "count_at": url_clean.count("@"),
        "count_question": url_clean.count("?"),
        "count_equals": url_clean.count("="),
        "count_percent": url_clean.count("%"),
        "count_digits": sum(c.isdigit() for c in url_clean),
        "count_special_chars": len(re.findall(r"[\/\?=\-_@\.]", url_clean)),
        "uses_shortener": 1 if SHORTENERS_REGEX.search(hostname) else 0,
        "domain_in_path": check_domain_in_path(hostname, path)
    }

    df = pd.DataFrame([features_dict])
    return df[target_order]