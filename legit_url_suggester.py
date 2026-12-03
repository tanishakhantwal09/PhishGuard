import tldextract
from duckduckgo_search import DDGS

def suggest_legitimate_url(phishing_url):
    extracted = tldextract.extract(phishing_url)
    domain_keyword = extracted.domain
    search_query = f"{domain_keyword} official site"

    with DDGS() as ddgs:
        results = ddgs.text(search_query, max_results=1)
        for result in results:
            return result['href']
    return None
