"""Checks on the calibration, the costs and the blocking rules."""

import unittest

import numpy as np

from src.decide import (
    CALIBRATIONS,
    best_threshold,
    block_within_limit,
    bootstrap_total_costs,
    choose_with_review,
    decision_summary,
    fit_calibration,
    learn_rule,
    review_summary,
    risk_level,
    threshold_by_amount,
    transaction_cost,
)


class Costs(unittest.TestCase):
    def test_cost_of_each_kind_of_decision(self):
        y = np.array([1, 1, 0, 0])
        blocked = np.array([False, True, True, False])
        cost = transaction_cost(y, [80, 80, 80, 80], blocked, false_block_cost=5)
        np.testing.assert_array_equal(cost, [80, 0, 5, 0])

    def test_summary(self):
        found = decision_summary([1, 1, 0, 0], [30, 70, 10, 10], np.array([False, True, True, False]), 5)
        self.assertEqual(found["cost"], 35)
        self.assertEqual(found["precision"], 0.5)
        self.assertEqual(found["recall"], 0.5)
        self.assertEqual(found["amount_recall"], 0.7)

    def test_bootstrap_draws_whole_cards(self):
        totals = bootstrap_total_costs([1, 1, 2, 2], [[1], [1], [0], [0]], repetitions=50)
        self.assertTrue(set(totals.ravel()) <= {0, 2, 4})


class Thresholds(unittest.TestCase):
    def test_best_threshold_matches_a_full_search(self):
        rng = np.random.default_rng(3)
        p = np.round(rng.random(400), 2)
        y = rng.binomial(1, p * 0.3)
        amount = rng.gamma(2, 40, 400)
        found = best_threshold(y, amount, p)
        costs = [transaction_cost(y, amount, p >= t).sum() for t in np.unique(p)]
        self.assertAlmostEqual(transaction_cost(y, amount, p >= found).sum(), min(costs))

    def test_nothing_is_blocked_without_fraud(self):
        self.assertEqual(best_threshold([0, 0], [10, 10], np.array([0.2, 0.9])), np.inf)

    def test_costs_are_equal_at_the_threshold_by_amount(self):
        t = threshold_by_amount(95, false_block_cost=5)
        self.assertAlmostEqual(t, 0.05)
        self.assertAlmostEqual(t * 95, (1 - t) * 5)


class Rules(unittest.TestCase):
    def test_rule_by_amount_blocks_the_larger_of_two_equal_risks(self):
        rng = np.random.default_rng(7)
        score = rng.random(5_000) * 0.2
        y = rng.binomial(1, score)
        rule = learn_rule("amount", y, np.full(5_000, 50.0), score, method="none")
        _, blocked = rule(np.array([20.0, 500.0]), np.array([0.05, 0.05]))
        self.assertEqual(blocked.tolist(), [False, True])

    def test_equal_costs_block(self):
        rule = learn_rule("amount", [0, 1], [20.0, 20.0], np.array([0.1, 0.9]), method="none", false_block_cost=20)
        _, blocked = rule(np.array([20.0, 20.0, 20.0]), np.array([0.49, 0.50, 0.51]))
        self.assertEqual(blocked.tolist(), [False, True, True])

    def test_limit_keeps_the_largest_expected_savings(self):
        blocked = block_within_limit([10, 100, 1000, 1], np.full(4, 0.5), share=0.5)
        self.assertEqual(blocked.tolist(), [False, True, True, False])

    def test_limit_does_not_force_blocks_that_lose_money(self):
        self.assertFalse(block_within_limit([1, 1], np.array([0.01, 0.01]), share=1).any())


class Review(unittest.TestCase):
    def test_only_doubtful_transactions_are_reviewed(self):
        option = choose_with_review([100, 100, 100], [0.01, 0.2, 0.95], review_cost=5, accuracy=1)
        self.assertEqual(option.tolist(), [0, 2, 1])

    def test_an_expensive_review_leaves_the_rule_by_amount(self):
        rng = np.random.default_rng(4)
        amount, p = rng.gamma(1, 200, 5_000), rng.random(5_000)
        option = choose_with_review(amount, p, review_cost=1e6, accuracy=1)
        np.testing.assert_array_equal(option == 1, p > threshold_by_amount(amount))

    def test_summary_counts_the_errors_of_the_analysts(self):
        found = review_summary([1, 0, 0, 1], [100, 100, 50, 30], [2, 2, 1, 0], review_cost=5, accuracy=0.8)
        self.assertAlmostEqual(found["cost"], (5 + 20) + (5 + 4) + 20 + 30)
        self.assertAlmostEqual(found["wrong_blocks"], 1.2)


class RiskLevels(unittest.TestCase):
    def test_limits(self):
        self.assertEqual(risk_level([100, 100, 100], [0.04, 0.05, 0.2]).tolist(), ["low", "medium", "high"])

    def test_high_risk_is_always_blocked(self):
        rng = np.random.default_rng(9)
        amount, p = rng.gamma(1, 200, 5_000), rng.random(5_000)
        high = risk_level(amount, p) == "high"
        self.assertTrue((p[high] >= threshold_by_amount(amount[high])).all())


class Calibration(unittest.TestCase):
    def test_inflated_scores_are_corrected_and_keep_their_order(self):
        rng = np.random.default_rng(5)
        real = rng.beta(1, 20, 40_000)
        y = rng.binomial(1, real)
        inflated = 10 * real / (10 * real + 1 - real)
        for method in CALIBRATIONS[1:]:
            fixed = fit_calibration(method, y, inflated)(inflated)
            self.assertAlmostEqual(fixed.mean(), y.mean(), places=3)
            self.assertTrue((np.diff(fixed[np.argsort(inflated)]) >= -1e-12).all())


if __name__ == "__main__":
    unittest.main()
