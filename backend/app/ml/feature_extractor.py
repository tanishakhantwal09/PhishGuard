import ipaddress
import re
from urllib.parse import urlparse
import pandas as pd

# Regular expressions for known URL shortening services
SHORTENERS_REGEX = re.compile(
    r"(bit\.ly|goo\.gl|tinyurl|t\.co|ow\.ly|is\.gd|buff\.ly|adf\.ly|bitly\.com|bl\.ink|tiny\.cc|bit\.do|shorte\.st|clk\.im)",
    re.IGNORECASE
)

# IPv4 regex validation
IP_REGEX = re.compile(
    r"^(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$"
)

# Canonical 14 features matching feature_order.pkl exactly
EXPECTED_FEATURE_ORDER = [
    'url_length',
    'hostname_length',
    'path_length',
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

def check_domain_in_path(domain: str, path: str, raw_url: str = "") -> int:
    if not domain and not raw_url:
        return 0
    # Check if domain string occurs within the path component
    if domain and path:
        parts = domain.split('.')
        core_domain = parts[-2] if len(parts) >= 2 else domain
        if len(core_domain) > 3 and core_domain.lower() in path.lower():
            return 1

    # Check path segments if raw URL has > 3 parts
    if raw_url:
        url_parts = raw_url.split('/')
        if len(url_parts) > 3:
            netloc_part = url_parts[2]
            path_part = "/".join(url_parts[3:])
            if netloc_part and netloc_part.lower() in path_part.lower():
                return 1

    return 0

def extract_url_features(url: str, feature_order: list = None) -> pd.DataFrame:
    """
    Extracts the structural URL features, returning only the columns in feature_order
    (14 features, matching feature_order.pkl). has_https is still computed so that the
    old 15-feature model keeps working, but the current model does not use it.
    """
    target_order = list(feature_order) if feature_order is not None else EXPECTED_FEATURE_ORDER
    url_clean = url.strip()

    # Prepend scheme if missing so urlparse can reliably extract hostname and path
    if not (url_clean.startswith("http://") or url_clean.startswith("https://")):
        url_parsed = "http://" + url_clean
    else:
        url_parsed = url_clean

    parsed = urlparse(url_parsed)
    hostname = parsed.hostname or parsed.netloc or ""
    path = parsed.path or ""

    features_dict = {
        "url_length": len(url_clean),
        "hostname_length": len(hostname),
        "path_length": len(path),
        "has_https": 1 if parsed.scheme == "https" or url_clean.lower().startswith("https://") else 0,
        "has_ip": check_ip(hostname),
        "count_dots": url_clean.count("."),
        "count_hyphens": url_clean.count("-"),
        "count_at": url_clean.count("@"),
        "count_question": url_clean.count("?"),
        "count_equals": url_clean.count("="),
        "count_percent": url_clean.count("%"),
        "count_digits": sum(c.isdigit() for c in url_clean),
        "count_special_chars": sum(1 for c in url_clean if not c.isalnum()),
        "uses_shortener": 1 if SHORTENERS_REGEX.search(hostname) or SHORTENERS_REGEX.search(url_clean) else 0,
        "domain_in_path": check_domain_in_path(hostname, path, url_clean)
    }

    df = pd.DataFrame([features_dict])
    # Ensure exact column order and return
    return df[target_order]