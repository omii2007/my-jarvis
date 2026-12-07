from app.web_search.duckduckgo_search import DuckDuckGoSearch
from app.web_search.webpage_reader import WebpageReader


class SearchManager:

    def __init__(self, provider="duckduckgo"):

        # Search providers can be added here.
        self.providers = {
            "duckduckgo": DuckDuckGoSearch()
        }

        self.webpage_reader = WebpageReader()

        self.set_provider(provider)

    def set_provider(self, provider):

        if provider not in self.providers:
            raise ValueError(
                f"Unsupported search provider: {provider}"
            )

        self.current_provider = provider
        self.search_engine = self.providers[provider]

    def search(
        self,
        query,
        max_results=5,
        read_pages=True,
        max_pages=5
    ):

        if not query or not query.strip():
            raise ValueError("Search query cannot be empty.")

        if (
            not isinstance(max_pages, int)
            or isinstance(max_pages, bool)
            or max_pages < 1
        ):
            raise ValueError(
                "max_pages must be a positive integer."
            )

        # Search the internet.
        results = self.search_engine.search(
            query,
            max_results=max_results
        )

        if not read_pages:
            return results

        # Retrieve the actual webpage content.
        for index, result in enumerate(results):

            if index >= max_pages:
                result["content"] = ""
                result["content_error"] = (
                    "Page reading limit reached."
                )
                continue

            try:

                webpage = self.webpage_reader.read(
                    result["url"]
                )

                result["content"] = webpage["text"]
                result["url"] = webpage["url"]
                result["content_error"] = None

            except Exception as error:

                result["content"] = ""
                result["content_error"] = str(error)

        return results