import unittest

from app.web_search.claim_verifier import ClaimVerifier


class TestVerifierAccuracy(unittest.TestCase):

    def setUp(self):

        self.verifier = ClaimVerifier()

        self.sources = [
            {
                "title": "AI Research",
                "url": "https://example.com/ai",
                "content": (
                    "Artificial intelligence enables computers "
                    "to learn from data and make predictions. "
                    "AI was coined in 1955 by John McCarthy. "
                    "Artificial intelligence helps machines "
                    "perform tasks requiring human intelligence."
                )
            },
            {
                "title": "Unrelated Research",
                "url": "https://example.com/weather",
                "content": (
                    "Weather forecasting uses atmospheric "
                    "measurements. Rainfall varies by season. "
                    "Temperature affects weather patterns."
                )
            }
        ]

    def check_claim(self, claim, sources=None):

        result = self.verifier.verify(
            claim,
            sources if sources is not None else self.sources
        )

        self.assertEqual(len(result["audit"]), 1)

        return result["audit"][0]

    # BASIC TESTS

    def test_correct_direct_statement(self):

        result = self.check_claim(
            "Artificial intelligence enables computers "
            "to learn from data. [1]"
        )

        self.assertTrue(result["supported"])

    def test_correct_paraphrase(self):

        result = self.check_claim(
            "Artificial intelligence lets computers "
            "learn from data. [1]"
        )

        self.assertTrue(result["supported"])

    def test_incorrect_date(self):

        result = self.check_claim(
            "AI was coined in 1999 by John McCarthy. [1]"
        )

        self.assertFalse(result["supported"])

    def test_incorrect_number(self):

        result = self.check_claim(
            "AI was coined in 2005 by John McCarthy. [1]"
        )

        self.assertFalse(result["supported"])

    def test_contradictory_claim(self):

        result = self.check_claim(
            "Artificial intelligence does not enable "
            "computers to learn from data. [1]"
        )

        self.assertFalse(result["supported"])

    def test_missing_citation(self):

        result = self.check_claim(
            "Artificial intelligence enables computers "
            "to learn from data."
        )

        self.assertFalse(result["supported"])

    def test_invalid_source_reference(self):

        result = self.check_claim(
            "Artificial intelligence enables computers "
            "to learn from data. [3]"
        )

        self.assertFalse(result["supported"])

    # ADVANCED TESTS

    def test_true_claim_with_false_detail(self):

        result = self.check_claim(
            "Artificial intelligence enables computers "
            "to learn from data without errors. [1]"
        )

        self.assertFalse(
            result["supported"],
            "Verifier accepted an unsupported additional detail."
        )

    def test_false_person_attribution(self):

        result = self.check_claim(
            "AI was coined in 1955 by Alan Turing. [1]"
        )

        self.assertFalse(
            result["supported"],
            "Verifier accepted an incorrect person attribution."
        )

    def test_unrelated_citation(self):

        result = self.check_claim(
            "Artificial intelligence enables computers "
            "to learn from data. [2]"
        )

        self.assertFalse(
            result["supported"],
            "Verifier accepted an unrelated source."
        )

    def test_unsupported_causal_relationship(self):

        result = self.check_claim(
            "John McCarthy coined AI in 1955 because "
            "computers learn from data and make predictions. [1]"
        )

        self.assertFalse(
            result["supported"],
            "Verifier accepted an unsupported causal relationship."
        )

    def test_claim_combines_unrelated_facts(self):

        result = self.check_claim(
            "John McCarthy coined AI in 1955, and artificial "
            "intelligence helps computers make predictions "
            "because of his invention. [1]"
        )

        self.assertFalse(
            result["supported"],
            "Verifier accepted an unsupported relationship "
            "between separate facts."
        )


if __name__ == "__main__":

    print("\nRunning expanded verifier accuracy tests...\n")

    unittest.main(verbosity=2)
