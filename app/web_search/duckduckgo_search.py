import re
import time
from urllib.parse import urlparse, urlunparse

from ddgs import DDGS


class DuckDuckGoSearch:

    STOP_WORDS = {
        "what", "is", "are", "the", "a", "an", "of",
        "for", "to", "in", "on", "and", "or", "about",
        "explain", "research", "find", "search", "me",
        "tell", "give", "show", "information"
    }

    def _clean_url(self, url):

        if not url:
            return None

        try:
            parsed = urlparse(url.strip())
            hostname = (parsed.hostname or "").lower()

            if parsed.scheme not in ("http", "https"):
                return None

            if not hostname:
                return None

            blocked_domains = (
                "bing.com",
                "duckduckgo.com",
            )

            if any(
                hostname == domain or hostname.endswith("." + domain)
                for domain in blocked_domains
            ):
                return None

            cleaned = parsed._replace(
                fragment="",
                query=""
            )

            return urlunparse(cleaned)

        except Exception:
            return None

    def _tokens(self, text):

        words = re.findall(r"[a-zA-Z0-9]+", text.lower())

        return {
            word for word in words
            if word not in self.STOP_WORDS and len(word) > 1
        }

    def _relevance_score(self, query, title, snippet):

        query_tokens = self._tokens(query)

        if not query_tokens:
            return 0

        title_tokens = self._tokens(title)
        snippet_tokens = self._tokens(snippet)

        title_matches = query_tokens.intersection(title_tokens)
        snippet_matches = query_tokens.intersection(snippet_tokens)

        score = (
            len(title_matches) * 3
            + len(snippet_matches)
        )

        # Recognize common terminology related to AI.
        query_lower = query.lower()
        content_lower = f"{title} {snippet}".lower()

        if "artificial intelligence" in query_lower:
            related_terms = (
                "artificial intelligence",
                "machine learning",
                "deep learning",
                "neural network",
                "generative ai",
            )

            if any(term in content_lower for term in related_terms):
                score += 3

        if "machine learning" in query_lower:
            if "machine learning" in content_lower:
                score += 3

        return score

    def _is_valid_result(self, title, snippet, url):

        if not title or not snippet or not url:
            return False

        if len(title) > 180 or len(snippet) > 3000:
            return False

        if len(title.split()) < 2:
            return False

        return True

    def search(self, query, max_results=10):

        if not query or not query.strip():
            raise ValueError("Search query cannot be empty.")

        if (
            not isinstance(max_results, int)
            or isinstance(max_results, bool)
            or max_results < 1
        ):
            raise ValueError(
                "max_results must be a positive integer."
            )

        query = query.strip()

        search_queries = [
            query,
            f"{query} overview",
            f"what is {query}",
        ]

        collected_results = {}
        last_error = None

        for search_query in search_queries:

            for attempt in range(2):

                try:
                    with DDGS() as ddgs:
                        results = list(
                            ddgs.text(
                                search_query,
                                max_results=max_results * 3
                            )
                        )

                    for item in results:

                        title = (item.get("title") or "").strip()
                        snippet = (item.get("body") or "").strip()
                        url = self._clean_url(item.get("href"))

                        if not self._is_valid_result(
                            title,
                            snippet,
                            url
                        ):
                            continue

                        score = self._relevance_score(
                            query,
                            title,
                            snippet
                        )

                        if score < 2:
                            continue

                        parsed = urlparse(url)

                        normalized_url = (
                            parsed.netloc.lower()
                            + parsed.path.rstrip("/")
                        )

                        if normalized_url not in collected_results:

                            collected_results[normalized_url] = {
                                "title": title,
                                "url": url,
                                "snippet": snippet,
                                "relevance_score": score
                            }

                        elif score > collected_results[
                            normalized_url
                        ]["relevance_score"]:

                            collected_results[normalized_url][
                                "relevance_score"
                            ] = score

                    break

                except Exception as error:

                    last_error = error

                    if attempt == 0:
                        time.sleep(2)

        ranked_results = sorted(
            collected_results.values(),
            key=lambda result: result["relevance_score"],
            reverse=True
        )

        # Remove the internal scoring field before returning.
        final_results = []

        for result in ranked_results[:max_results]:

            final_results.append({
                "title": result["title"],
                "url": result["url"],
                "snippet": result["snippet"]
            })

        if not final_results and last_error:
            raise RuntimeError(
                f"DuckDuckGo search failed: {last_error}"
            ) from last_error

        return final_results
