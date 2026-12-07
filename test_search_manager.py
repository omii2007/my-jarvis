from app.web_search.search_manager import SearchManager

manager = SearchManager()

results = manager.search(
    "Latest developments in artificial intelligence",
    max_results=5
)

print("\nSEARCH PROVIDER:", manager.current_provider)

for index, result in enumerate(results, start=1):

    print(f"\nRESULT {index}")
    print("Title:", result["title"])
    print("URL:", result["url"])
    print("Snippet:", result["snippet"])