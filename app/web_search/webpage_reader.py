import ipaddress
import socket
import requests

from html.parser import HTMLParser
from urllib.parse import urlparse, urljoin


class ArticleTextExtractor(HTMLParser):

    SKIP_TAGS = {
        "script", "style", "noscript", "svg",
        "nav", "footer", "header", "aside",
        "form", "button", "iframe"
    }

    BLOCK_TAGS = {
        "p", "div", "article", "section",
        "h1", "h2", "h3", "h4", "h5",
        "li", "br", "tr", "blockquote"
    }

    def __init__(self):
        super().__init__()
        self.text_parts = []
        self.skip_depth = 0

    def handle_starttag(self, tag, attrs):

        if tag in self.SKIP_TAGS:
            self.skip_depth += 1
            return

        if self.skip_depth == 0 and tag in self.BLOCK_TAGS:
            self.text_parts.append("\n")

    def handle_endtag(self, tag):

        if tag in self.SKIP_TAGS:
            if self.skip_depth > 0:
                self.skip_depth -= 1
            return

        if self.skip_depth == 0 and tag in self.BLOCK_TAGS:
            self.text_parts.append("\n")

    def handle_data(self, data):

        if self.skip_depth == 0:
            text = data.strip()

            if text:
                self.text_parts.append(text)

    def get_text(self):

        text = " ".join(self.text_parts)

        lines = [
            line.strip()
            for line in text.splitlines()
            if line.strip()
        ]

        return "\n".join(lines)


class WebpageReader:

    def __init__(
        self,
        timeout=15,
        max_bytes=2_000_000,
        max_chars=12000
    ):

        self.timeout = timeout
        self.max_bytes = max_bytes
        self.max_chars = max_chars

        self.session = requests.Session()

        self.session.headers.update({
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
            )
        })

    def _validate_url(self, url):

        try:

            parsed = urlparse(url)

            if parsed.scheme not in ("http", "https"):
                raise ValueError("Only HTTP and HTTPS URLs are allowed.")

            hostname = parsed.hostname

            if not hostname:
                raise ValueError("URL has no hostname.")

            if hostname.lower() == "localhost":
                raise ValueError("Localhost URLs are blocked.")

            addresses = socket.getaddrinfo(
                hostname,
                parsed.port or (443 if parsed.scheme == "https" else 80),
                type=socket.SOCK_STREAM
            )

            for address in addresses:

                ip = ipaddress.ip_address(address[4][0])

                if not ip.is_global:
                    raise ValueError(
                        "Private or non-public network addresses are blocked."
                    )

            return True

        except ValueError:
            raise

        except Exception as error:
            raise RuntimeError(
                f"Could not validate webpage URL: {error}"
            ) from error

    def read(self, url):

        if not url or not url.strip():
            raise ValueError("Webpage URL cannot be empty.")

        current_url = url.strip()

        try:

            for redirect_count in range(6):

                self._validate_url(current_url)

                response = self.session.get(
                    current_url,
                    timeout=self.timeout,
                    stream=True,
                    allow_redirects=False
                )

                if response.is_redirect:

                    location = response.headers.get("Location")
                    response.close()

                    if not location:
                        raise RuntimeError(
                            "Redirect did not provide a destination."
                        )

                    if redirect_count == 5:
                        raise RuntimeError(
                            "Too many webpage redirects."
                        )

                    current_url = urljoin(current_url, location)
                    continue

                response.raise_for_status()

                content_type = response.headers.get(
                    "Content-Type", ""
                ).lower()

                if (
                    "text/html" not in content_type
                    and "application/xhtml+xml" not in content_type
                ):
                    response.close()
                    raise RuntimeError(
                        "The URL does not return an HTML webpage."
                    )

                content_length = response.headers.get(
                    "Content-Length"
                )

                if content_length:
                    if int(content_length) > self.max_bytes:
                        response.close()
                        raise RuntimeError(
                            "Webpage exceeds the download size limit."
                        )

                chunks = []
                total_bytes = 0

                for chunk in response.iter_content(
                    chunk_size=8192
                ):

                    if not chunk:
                        continue

                    total_bytes += len(chunk)

                    if total_bytes > self.max_bytes:
                        raise RuntimeError(
                            "Webpage exceeds the download size limit."
                        )

                    chunks.append(chunk)

                html_content = b"".join(chunks)

                encoding = response.encoding or "utf-8"

                response.close()

                html_text = html_content.decode(
                    encoding,
                    errors="replace"
                )

                parser = ArticleTextExtractor()
                parser.feed(html_text)

                extracted_text = parser.get_text()

                if len(extracted_text) < 200:
                    raise RuntimeError(
                        "The webpage contains insufficient readable text."
                    )

                return {
                    "url": current_url,
                    "text": extracted_text[:self.max_chars]
                }

            raise RuntimeError("Unable to retrieve webpage.")

        except requests.exceptions.RequestException as error:

            raise RuntimeError(
                f"Could not download webpage: {error}"
            ) from error