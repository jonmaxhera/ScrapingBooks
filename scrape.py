
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import time
import json
from pathlib import Path
BASE_URL = "https://books.toscrape.com/"
URL_PREFIX = "https://books.toscrape.com/catalogue/"
DATA_FILE = Path("books.json")

def fetch(url:str):
	response=requests.get(url,timeout=15)
	response.raise_for_status()
	response.encoding="utf-8"
	return response.text
def parse(html:str):
	soup=BeautifulSoup(html, "html.parser")
	books=soup.select("article.product_pod")
	return books	
def parse_book(book, page_url:str)->dict:
	link=book.select_one("h3 a")
	price_el=book.select_one("p.price_color")
	rating_el=book.select_one("p.star-rating")
	availability_el=book.select_one("p.availability")
	return {
        "title": link["title"],
        "url": urljoin(page_url, link["href"]),
        "price": price_el.get_text(strip=True),
        "availability": availability_el.get_text(strip=True),
        "rating": rating_el["class"][1],
    }
def find_next_url(html:str ,page_url:str):
	soup=BeautifulSoup(html, "html.parser")
	next_link=soup.select_one("li.next a")
	if next_link is None:
		return None	
	return urljoin( page_url ,next_link["href"])

    
def crawl(start_url: str, max_pages: int = 60) -> list[dict]:
    records = []                                   # 4 spaces: inside crawl
    url = start_url
    pages_seen = 0

    while url is not None:                         # 4 spaces: inside crawl
        if pages_seen >= max_pages:                # 8 spaces: inside the while
            raise RuntimeError("too many pages - possible loop")
        html = fetch(url)
        for book in parse(html):
            records.append(parse_book(book, url))  # 12 spaces: inside the for
        pages_seen += 1
        url = find_next_url(html, url)
        time.sleep(1)

    return records     
def clean_price(text: str) -> tuple:
    currency = text[0]        # first character
    amount = float(text[1:])  # the rest as a number
    return currency, amount

Rating={"One":1,"Two":2,"Three":3,"Four":4,"Five":5}
def clean_rating(word:str)->int:
      rating=Rating.get(word)
      if rating is None:
            raise ValueError(f"Unkown rating: {word}")
      return rating
def clean_record(raw:dict)->dict:
      currency,amount=clean_price(raw["price"])
      title=raw["title"].strip()
      if not title:
            raise ValueError("Empty title")
      if not raw["url"].startswith(URL_PREFIX):
        raise ValueError(f"unexpected url: {raw['url']!r}")

      if raw["availability"] != "In stock":
         raise ValueError(f"unexpected availability: {raw['availability']!r}")
        
        
      return {
        "title": title,
        "url": raw["url"],
        "currency": currency,
        "price": amount,
        "rating": clean_rating(raw["rating"]),        # blank: use clean_rating on the raw rating word
        "in_stock": True,
    }

EXPECTED_BOOKS = 1000

def validate_records(records: list[dict]) -> None:
    problems = []

    if len(records) != EXPECTED_BOOKS:
        problems.append(f"expected {EXPECTED_BOOKS} records, got {len(records)}")

    urls = [r["url"] for r in records]
    if len(set(urls)) != len(urls):
        problems.append("duplicate urls found")

    currencies = {r["currency"] for r in records}
    if len(currencies) != 1:
        problems.append(f"mixed currencies: {currencies}")

    for r in records:
        if r["price"] <= 0:
            problems.append(f"bad price: {r['url']}")
        if r["rating"] < 1 or r["rating"] > 5:
            problems.append(f"bad rating: {r['url']}")

    if problems:
        raise ValueError(f"{len(problems)} problem(s): {problems[:5]}")
	
def load_store(path: Path)->None:
        if not path.exists():
            return{}
        return json.loads(path.read_text(encoding="utf-8"))

def save_records(records: list[dict], path: Path) -> None:
    store = load_store(path)
    for r in records:
        store[r["url"]] = r
    path.write_text(
        json.dumps(store, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

if __name__== "__main__":
                #records = crawl(BASE_URL, 60)
#print("records:", len(records))
#print("unique urls:", len(set(r["url"] for r in records)))
#print(records[0]["title"])
#print(records[-1]["title"])
   #html = fetch(BASE_URL)
#books = parse(html)
#raw = parse_book(books[0], BASE_URL)
#print(clean_record(raw))
#print(clean_price("£51.77"))
#print(clean_price("$12.99"))
#print(clean_rating("Three"))
 raw_records = crawl(BASE_URL, 60)
clean = [clean_record(r) for r in raw_records]
validate_records(clean)
print("validation passed:", len(clean), "clean records")
print(clean[0])
save_records(clean, DATA_FILE)
print("saved:", len(load_store(DATA_FILE)), "books in", DATA_FILE)