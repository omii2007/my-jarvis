import requests
import json
import re


class AIResearchSummarizer:

    def __init__(
        self,
        model="qwen2.5:3b",
        ollama_url="http://localhost:11434/api/chat"
    ):
        self.model = model
        self.ollama_url = ollama_url

    def validate_citations(self, answer, source_count):

        citations = re.findall(r"\[(\d+)\]", answer)

        invalid = [
            int(number)
            for number in citations
            if int(number) < 1 or int(number) > source_count
        ]

        return not invalid, sorted(set(invalid))

    def summarize(self, query, search_results):

        if not query or not query.strip():
            raise ValueError("Research query cannot be empty.")

        usable_sources = [
            result for result in search_results
            if result.get("content", "").strip()
        ]

        if len(usable_sources) < 3:
            raise ValueError(
                f"Only {len(usable_sources)} readable webpages found. "
                "At least 3 are required."
            )

        source_context = []

        for index, source in enumerate(usable_sources, start=1):

            source_context.append(
                f"""
SOURCE {index}
TITLE: {source.get('title', '')}
URL: {source.get('url', '')}

CONTENT:
{source['content'][:2000]}
"""
            )

        prompt = f"""
You are a research assistant.

Answer this question using ONLY the supplied webpage content.

QUESTION:
{query}

SOURCES:
{"".join(source_context)}

RULES:
1. Extract factual claims directly supported by the sources.
2. Do not use pretrained knowledge.
3. Do not invent dates, statistics, examples or names.
4. Avoid duplicate claims.
5. Each claim must identify the source numbers supporting it.
6. If a claim is uncertain, omit it.
7. Do not write a conclusion unsupported by the sources.

Return ONLY valid JSON in this format:

{{
    "overview": [
        {{
            "text": "A factual statement supported by the sources.",
            "sources": [1, 2]
        }}
    ],
    "key_concepts": [
        {{
            "text": "Another supported factual statement.",
            "sources": [2]
        }}
    ],
    "applications": [
        {{
            "text": "A supported application.",
            "sources": [1, 3]
        }}
    ],
    "evidence_gaps": [
        "A topic not adequately covered by the retrieved sources."
    ],
    "conclusion": [
        {{
            "text": "A conclusion supported by the sources.",
            "sources": [1, 2]
        }}
    ]
}}

Every factual statement MUST have at least one source number.
Use an empty list when a section has no supported information.
"""

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "stream": False,
            "format": "json",
            "options": {
                "temperature": 0
            }
        }

        try:

            response = requests.post(
                self.ollama_url,
                json=payload,
                timeout=180
            )

            response.raise_for_status()

            answer = response.json().get(
                "message", {}
            ).get("content", "")

            if not answer.strip():
                raise RuntimeError(
                    "The AI model returned an empty response."
                )

            data = json.loads(answer)

            sections = {
                "overview": "Overview",
                "key_concepts": "Key Concepts",
                "applications": "Applications and Importance",
                "evidence_gaps": "Limitations of Available Evidence",
                "conclusion": "Conclusion"
            }

            report_parts = []
            accepted_claims = 0

            for key, heading in sections.items():

                section_items = []
                items = data.get(key, [])

                if not isinstance(items, list):
                    continue

                for item in items:

                    # Evidence gaps are descriptive, not cited claims.
                    if key == "evidence_gaps":

                        if not isinstance(item, str):
                            continue

                        gap = item.strip()

                        # Ignore empty and generic placeholder responses.
                        if (
                            not gap
                            or gap.lower() in {
                                "a topic not adequately covered by the retrieved sources.",
                                "no evidence gaps identified.",
                                "none"
                            }
                        ):
                            continue

                        section_items.append(gap)
                        continue

                    if not isinstance(item, dict):
                        continue

                    text = item.get("text", "").strip()
                    source_numbers = item.get("sources", [])

                    if not text or not isinstance(source_numbers, list):
                        continue

                    valid_numbers = sorted(set(
                        number
                        for number in source_numbers
                        if isinstance(number, int)
                        and not isinstance(number, bool)
                        and 1 <= number <= len(usable_sources)
                    ))

                    if not valid_numbers:
                        continue

                    citations = " ".join(
                        f"[{number}]"
                        for number in valid_numbers
                    )

                    section_items.append(
                        f"{text} {citations}"
                    )

                    accepted_claims += 1

                # Only add sections that contain usable content.
                if section_items:
                    report_parts.append(f"## {heading}")
                    report_parts.extend(section_items)

            if accepted_claims == 0:
                raise RuntimeError(
                    "The model did not produce any claims "
                    "with valid source references."
                )

            report = "\n\n".join(report_parts)

            return report

        except requests.exceptions.RequestException as error:

            raise RuntimeError(
                f"Could not connect to Ollama: {error}"
            ) from error

        except json.JSONDecodeError as error:

            raise RuntimeError(
                f"The model returned invalid JSON: {error}"
            ) from error