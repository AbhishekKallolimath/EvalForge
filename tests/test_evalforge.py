
import unittest
from unittest import case

from evalforge import contains, passed, upper_bound, gate


class TestContains(unittest.TestCase):

    def test_exact_word_match(self):
        self.assertTrue(contains("Delivery takes 3 days", "3 days"))

    def test_case_insensitive_match(self):
        self.assertTrue(contains("FREE DELIVERY", "free delivery"))

    def test_partial_word_does_not_match(self):
        self.assertFalse(contains("The price is 17", "7"))

    def test_missing_word(self):
        self.assertFalse(contains("Hello customer", "refund"))


class TestPassed(unittest.TestCase):

    def test_all_required_terms_present(self):
        case = {
            "must_include": ["refunds", "7 days"],
            "must_not_include": ["no refund"]
        }
    self.assertTrue(passed(case, "Refunds are available within 7 days."))

    def test_required_term_missing(self):
        case = {"must_include": ["refund"]}
        self.assertFalse(passed(case, "Thank you for shopping."))

    def test_forbidden_term_present(self):
        case = {"must_not_include": ["free delivery"]}
        self.assertFalse(passed(case, "We offer free delivery."))

    def test_empty_requirements_pass(self):
        self.assertTrue(passed({}, "Any response"))


class TestUpperBound(unittest.TestCase):

    def test_all_zero_deltas(self):
        self.assertEqual(upper_bound([0, 0, 0]), 0)

    def test_all_negative_deltas(self):
        self.assertLess(upper_bound([-1, -1, -1]), 0)

    def test_result_is_deterministic(self):
        first = upper_bound([-1, 0, 1])
        second = upper_bound([-1, 0, 1])
        self.assertEqual(first, second)


class TestGate(unittest.TestCase):

    def make_run(self, scores):
        return {
            "cases_hash": "test_hash",
            "results": {
                f"case_{i}": {"score": score}
                for i, score in enumerate(scores)
            }
        }

    def test_pass_when_no_regression(self):
        base = self.make_run([1, 1, 1])
        new = self.make_run([1, 1, 1])

        decision, _, _, _ = gate(base, new, 0.05)

        self.assertEqual(decision, "PASS")

    def test_block_when_regression_is_clear(self):
        base = self.make_run([1, 1, 1])
        new = self.make_run([0, 0, 0])

        decision, _, _, _ = gate(base, new, 0.05)

        self.assertEqual(decision, "BLOCK")

    def test_warn_when_regression_is_uncertain(self):
        base = self.make_run([1, 1])
        new = self.make_run([0, 1])

        decision, _, _, _ = gate(base, new, 0.05)

        self.assertEqual(decision, "WARN")

    def test_reject_changed_test_cases(self):
        base = self.make_run([1, 1])
        new = self.make_run([1, 1])
        new["cases_hash"] = "different_hash"

        with self.assertRaises(ValueError):
            gate(base, new, 0.05)


if __name__ == "__main__":
    unittest.main()
