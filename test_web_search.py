from app.web_search.duckduckgo_search import DuckDuckGoSearch

search_engine = DuckDuckGoSearch()

results = search_engine.search(
    "What is artificial intelligence?",
    max_results=5
)

for index, result in enumerate(results, start=1):
    print(f"\nRESULT {index}")
    print("Title:", result["title"])
    print("URL:", result["url"])
    print("Snippet:", result["snippet"])