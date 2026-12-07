from app.web_search.search_manager import SearchManager
from app.web_search.ai_summarizer import AIResearchSummarizer


def main():

    query = "What is artificial intelligence?"

    print("\nSearching the internet...")

    search_manager = SearchManager()

    results = search_manager.search(
        query,
        max_results=5
    )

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