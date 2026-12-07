import re
from collections import Counter


class ClaimVerifier:

    STOPWORDS = {
        "a", "an", "the", "is", "are", "was", "were",
        "be", "been", "being", "to", "of", "in", "on",
        "at", "for", "from", "by", "with", "and", "or",
        "but", "as", "it", "its", "this", "that", "these",
        "those", "which", "who", "what", "when", "where",
        "how", "why", "can", "could", "may", "might",
        "will", "would", "should", "do", "does", "did",
        "has", "have", "had", "not", "no", "into",
        "than", "then", "such", "their", "they", "them",
        "we", "our", "you", "your", "he", "she", "his",
        "her", "i", "me", "my", "also", "more", "most",
        "some", "many", "various", "including"
    }

    NEGATIONS = {
        "not", "no", "never", "neither", "nor",
        "without", "cannot", "can't", "isn't",
        "aren't", "doesn't", "don't", "won't",
        "fails", "lack", "lacks"
    }

    def _tokens(self, text):

        return re.findall(
            r"[a-z0-9]+",
            text.lower()
        )

    def _important_tokens(self, text):

        return [
            token
            for token in self._tokens(text)
            if token not in self.STOPWORDS
            and len(token) > 1
        ]

    def _extract_citations(self, text):

        return sorted(set(
            int(number)
            for number in re.findall(
                r"\[(\d+)\]",
                text
            )
        ))

    def _split_report(self, report):

        paragraphs = []
        current = []

        for line in report.splitlines():

            line = line.strip()

            if not line:

                if current:
                    paragraphs.append(" ".join(current))
                    current = []

                continue

            if line.startswith("#"):

                if current:
                    paragraphs.append(" ".join(current))
                    current = []

                paragraphs.append(line)
                continue

            if re.match(r"^(\d+[\.)]\s+|[-*]\s+)", line):

                if current:
                    paragraphs.append(" ".join(current))
                    current = []

                paragraphs.append(line)
                continue

            current.append(line)

        if current:
            paragraphs.append(" ".join(current))

        return paragraphs

    def _get_evidence_windows(self, content):

        sentences = re.split(
            r"(?<=[.!?])\s+",
            content
        )

        windows = []

        for index in range(len(sentences)):

            windows.append(sentences[index])

            if index + 1 < len(sentences):

                windows.append(
                    sentences[index] + " " +
                    sentences[index + 1]
                )

            if index + 2 < len(sentences):

                windows.append(
                    sentences[index] + " " +
                    sentences[index + 1] + " " +
                    sentences[index + 2]
                )

        return windows
    
    def _check_numbers(self, claim, evidence):

        claim_numbers = set(
            re.findall(r"\b\d+(?:\.\d+)?%?\b", claim)
        )

        evidence_numbers = set(
            re.findall(r"\b\d+(?:\.\d+)?%?\b", evidence)
        )

        return claim_numbers.issubset(evidence_numbers)

    def _check_negation(self, claim, evidence):

        claim_negations = (
            set(self._tokens(claim))
            & self.NEGATIONS
        )

        evidence_negations = (
            set(self._tokens(evidence))
            & self.NEGATIONS
        )

        # Reject a claim that introduces a negation
        # absent from the supporting evidence.
        if claim_negations and not evidence_negations:
            return False

        return True

    def _score_evidence(self, claim, evidence):

        claim_tokens = self._important_tokens(claim)
        evidence_tokens = set(
            self._important_tokens(evidence)
        )

        if not claim_tokens:
            return 0.0

        # Count how many important claim terms appear in evidence.
        matched = sum(
            1
            for token in claim_tokens
            if token in evidence_tokens
        )

        # Give extra importance to names, dates and numbers.
        critical_tokens = [
            token
            for token in claim_tokens
            if token.isdigit()
        ]

        if critical_tokens:
            critical_matches = sum(
                1
                for token in critical_tokens
                if token in evidence_tokens
            )

            if critical_matches != len(critical_tokens):
                return 0.0

        return matched / len(claim_tokens)
    
    def _check_unsupported_relationships(self, claim, evidence):
        
        claim_lower = claim.lower()
        evidence_lower = evidence.lower()
        
        causal_phrases = [
            "because",
            "therefore",
            "as a result",
            "due to",
            "caused by",
            "which caused",
            "resulting in",
            "leads to",
            "led to",
            "owing to"
        ]
        for phrase in causal_phrases:

            if phrase in claim_lower and phrase not in evidence_lower:
                return False
            
        return True


    def _check_combined_claims(self, claim, evidence):

        # Reject multiple factual clauses joined by a relationship
        # unless the relationship is explicitly present in evidence.

        patterns = [
            r"\band\b.*\bbecause\b",
            r"\bwhich means\b",
            r"\btherefore\b",
            r"\bas a result\b",
            r"\bconsequently\b",
            r"\bso that\b"
        ]

        claim_lower = claim.lower()
        evidence_lower = evidence.lower()

        for pattern in patterns:

            if re.search(pattern, claim_lower):

                if not re.search(pattern, evidence_lower):
                    return False

        return True

    def _verify_paragraph(self, paragraph, sources):

        citations = self._extract_citations(paragraph)

        if not citations:
            return {
                "supported": False,
                "reason": "No source citations were provided.",
                "evidence": ""
            }

        claim = re.sub(
            r"\[\d+\]",
            "",
            paragraph
        ).strip()

        claim_tokens = self._important_tokens(claim)

        if not claim_tokens:
            return {
                "supported": False,
                "reason": "No factual content found.",
                "evidence": ""
            }

        evidence_parts = []

        for citation in citations:

            if citation < 1 or citation > len(sources):
                return {
                    "supported": False,
                    "reason": f"Invalid citation [{citation}].",
                    "evidence": ""
                }

            content = sources[citation - 1].get(
                "content", ""
            ).strip()

            if content:
                evidence_parts.append(content)

        if not evidence_parts:
            return {
                "supported": False,
                "reason": "Cited webpages contain no readable text.",
                "evidence": ""
            }

        combined_evidence = " ".join(evidence_parts)

        evidence_tokens = set(
            self._important_tokens(combined_evidence)
        )

        matched_tokens = [
            token
            for token in claim_tokens
            if token in evidence_tokens
        ]

        score = len(matched_tokens) / len(claim_tokens)
        
        if not self._check_unsupported_relationships(
            claim,
            combined_evidence
        ):
            return {
                "supported": False,
                "reason": "Claim contains an unsupported causal relationship.",
                "evidence": ""
            }

        if not self._check_combined_claims(
            claim,
            combined_evidence
        ):
            return {
                "supported": False,
                "reason": "Claim combines facts using an unsupported relationship.",
                "evidence": ""
            }

        if not self._check_numbers(claim, combined_evidence):
            return {
                "supported": False,
                "reason": "Claim contains numbers absent from cited sources.",
                "evidence": ""
            }

        if not self._check_negation(claim, combined_evidence):
            return {
                "supported": False,
                "reason": "Claim and cited evidence differ in negation.",
                "evidence": ""
            }

        if score < 0.80:
            return {
                "supported": False,
                "reason": (
                    f"Insufficient textual evidence. "
                    f"Evidence match: {score:.0%}."
                ),
                "evidence": ""
            }

        return {
            "supported": True,
            "reason": (
                f"Textual evidence match: {score:.0%} "
                f"across cited sources."
            ),
            "evidence": combined_evidence[:1500]
        }

    def verify(self, report, sources):

        if not report or not report.strip():
            raise ValueError("Research report cannot be empty.")

        if not sources:
            raise ValueError("No sources provided.")

        paragraphs = self._split_report(report)

        verified_paragraphs = []
        audit_results = []

        for paragraph in paragraphs:

            if paragraph.startswith("#"):

                verified_paragraphs.append(paragraph)
                continue

            result = self._verify_paragraph(
                paragraph,
                sources
            )

            audit_results.append({
                "paragraph": paragraph,
                "supported": result["supported"],
                "reason": result["reason"],
                "evidence": result["evidence"]
            })

            if result["supported"]:

                verified_paragraphs.append(paragraph)
                
                # Remove headings that have no supported content beneath them.
        filtered_paragraphs = []

        for index, paragraph in enumerate(verified_paragraphs):

            if paragraph.startswith("#"):
                has_content = False

                for following in verified_paragraphs[index + 1:]:
                    if following.startswith("#"):
                        break

                    has_content = True
                    break

                if has_content:
                    filtered_paragraphs.append(paragraph)

            else:
                filtered_paragraphs.append(paragraph)

        verified_paragraphs = filtered_paragraphs

        return {
            "report": "\n\n".join(verified_paragraphs),

            "audit": audit_results,

            "verified_count": sum(
                item["supported"]
                for item in audit_results
            ),

            "rejected_count": sum(
                not item["supported"]
                for item in audit_results
            )
        }