from app.web_search.search_manager import SearchManager
from app.web_search.ai_summarizer import AIResearchSummarizer
from app.web_search.claim_verifier import ClaimVerifier


def main():

    query = "What is artificial intelligence?"

    print("\nSearching and reading webpages...")

    search_manager = SearchManager()

    results = search_manager.search(
        query,
        max_results=5
    )

    usable_sources = [
        result for result in results
        if result.get("content", "").strip()
    ]

    print(
        f"Successfully read {len(usable_sources)} webpages."
    )

    if len(usable_sources) < 3:
        print("Not enough readable webpages. At least 3 are required.")
        return

    print("\nGenerating research report...")

    summarizer = AIResearchSummarizer()

    summary = summarizer.summarize(
        query,
        usable_sources
    )

    print("\nVerifying factual claims...")

    verifier = ClaimVerifier()

    verification = verifier.verify(
        summary,
        usable_sources
    )

    print("\n" + "=" * 60)
    print("VERIFIED RESEARCH REPORT")
    print("=" * 60)

    print(verification["report"])

    print("\n" + "=" * 60)
    print("VERIFICATION AUDIT")
    print("=" * 60)

    for index, item in enumerate(
        verification["audit"],
        start=1
    ):

        status = (
            "SUPPORTED"
            if item["supported"]
            else "REJECTED"
        )

        print(f"\nCLAIM {index}: {status}")
        print("Reason:", item["reason"])

    print("\n" + "=" * 60)
    print("VERIFICATION SUMMARY")
    print("=" * 60)

    print(
        "Supported paragraphs:",
        verification["verified_count"]
    )

    print(
        "Rejected paragraphs:",
        verification["rejected_count"]
    )


if __name__ == "__main__":
    main()