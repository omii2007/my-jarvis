from app.web_search.search_manager import SearchManager
from app.web_search.ai_summarizer import AIResearchSummarizer


def main():

    query = (
        "Research SpaceX, focusing on Falcon 9 development, "
        "reusable rocket technology, Starship, and Mars exploration plans."
    )
    
    print("\nSearching the internet...")

    search_manager = SearchManager()

    results = search_manager.search(
        
        query,
        max_results=10,
        max_pages=10
    )
    
    print("\nSOURCE READING STATUS:")

    for index, result in enumerate(results, start=1):
        print(f"\nSource {index}: {result.get('title')}")
        print(f"URL: {result.get('url')}")
        print(f"Readable: {bool(result.get('content', '').strip())}")
        print(f"Error: {result.get('content_error')}")
    
    

    print(f"Retrieved {len(results)} search results.")

    print("\nGenerating AI summary using local Qwen...")

    summarizer = AIResearchSummarizer()

    summary = summarizer.summarize(
        query,
        results
    )

    print("\n" + "=" * 60)
    print("JARVIS RESEARCH SUMMARY")
    print("=" * 60)

    print(summary)

    print("\n" + "=" * 60)
    print("SOURCES")
    print("=" * 60)

    for index, result in enumerate(results, start=1):
        print(f"\n[{index}] {result['title']}")
        print(result["url"])


if __name__ == "__main__":
    main()