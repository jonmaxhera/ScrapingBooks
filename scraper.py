import requests

BASE_URL = "https://books.toscrape.com/"

def fetch(url: str) -> str:
    response = requests.get(url, timeout=15)
    response.raise_for_status()
    response.encoding = "utf-8"
    return response.text

if __name__ == "__main__":
    html = fetch(BASE_URL)
    print("status ok, length:", len(html))
    print(html[:300])