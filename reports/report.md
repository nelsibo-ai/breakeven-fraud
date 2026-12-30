# Breakeven: cost-based fraud blocking

Short report, December 2026. Nelson Lemos, Data Science student at ISCTE.

## Summary

This project decides which card payments to block when a missed fraud costs its amount and a wrong block costs 20 dollars, an assumed value. A Gradient Boosting model (LightGBM) gives the fraud probability and each payment has its own threshold. In the 32 days after the training period the decisions cost $206,335, against $340,435 with a simple rule based on past fraud rates, a reduction of 39% (95% interval 34% to 45%). The gain over a Random Forest is small and uncertain. About 72% of the blocked payments are legitimate, and the result is probably optimistic, because frauds are treated as confirmed at once. An earlier analysis had already looked at this period, so the test is not fully independent (section 8).

## 1. Question

A payment company has to decide, for each online payment, whether to approve or block it. A missed fraud costs the amount of the payment. A wrong block costs time, fees and sometimes the client. Accuracy says little about this decision, because only 3.5% of the transactions are frauds and a missed fraud of 1,000 dollars is not the same as one of 10.

The question is which transactions should be blocked, given their fraud probability and the cost of each error, and how much that reduces the total cost compared with a simple rule, in a period later than the one used for training.

## 2. Data

The data are the labelled part of the IEEE-CIS Fraud Detection dataset, published on Kaggle with data from Vesta Corporation (IEEE Computational Intelligence Society & Vesta Corporation, 2019). It has 590,540 online card transactions over six months. The amount, product, card type and device have a public meaning. The groups C (counts), D (time gaps), M (matches) and V are described only in general terms.

The first five months (498,113 transactions) are for development and the last 32 days (92,427 transactions, 3,213 frauds) are the final test. The split is by time, because a model in use always predicts the future. The development months are numbered from 0 to 4.

The months differ from each other. Month 0 has the most transactions and the lowest fraud rate, 2.5% against 3.4% to 4.0% in the others. The product mix does not explain it, and the cause could not be identified. Month 3 has 26% more fraud value than month 2 with only 5% more frauds, because it has twice as many frauds above 500 dollars.

## 3. Method

Each of months 2, 3 and 4 is predicted by models trained only on the months before it. Imputation, scaling and category grouping are learned inside the training part.

The reference estimates fraud risk from past payments with the same product, device, card type and time of day. It is compared with a logistic regression, a decision tree, a Random Forest and Gradient Boosting (LightGBM). Each of them, including the reference, has four configurations, and the one with the highest mean Average Precision in the three validation months is kept. Throughout this report, PR-AUC (Average Precision) is the sum of precision values weighted by the increase in recall at each threshold.

The scores are calibrated with a logistic function learned from earlier months. A payment is blocked when its expected loss is at least as large as the expected cost of blocking it:

$$p \geq \frac{c}{c + \text{amount}}$$

Here $p$ is the fraud probability and $c$ is the cost of a wrong block, set at 20 dollars. The threshold falls as the amount rises: 50% for a payment of 20 dollars and 6% for one of 300. The value of $c$ is an assumption made before the test was opened, and results with 5 and 50 dollars are also reported.

Uncertainty comes from 1,000 bootstrap samples of cards, because the payments of a card are not independent.

## 4. Results

All choices were fixed before the final test, which was run once. Table 1 has the results and Figure 1 compares the costs.

Table 1. Results in the final test, with 20 dollars per wrong block.

| Rule | PR-AUC (95% interval) | Cost | Blocked | Fraud value stopped |
|---|---:|---:|---:|---:|
| Approve everything | | $487,462 | 0% | 0% |
| Simple reference | 0.123 (0.102 to 0.147) | $340,435 | 4.9% | 47% |
| Logistic regression | 0.429 (0.369 to 0.489) | $252,381 | 7.4% | 70% |
| Random Forest | 0.531 (0.480 to 0.585) | $214,869 | 6.8% | 75% |
| Gradient Boosting | 0.558 (0.508 to 0.608) | $206,335 | 7.1% | 77% |

All the rules in Table 1, except the first, use the threshold by amount. The decision tree had a PR-AUC of 0.403 in the test and was left out of the cost comparison.

![Total cost of each rule in the test period](../docs/images/test_costs.png)

Figure 1. Total cost in the test period. The simple reference is also shown with one threshold for all payments, which costs almost the same as approving everything.

The $206,335 of Gradient Boosting are $111,815 of missed frauds and $94,520 of wrong blocks (4,726 at 20 dollars each). It costs 39% less than the simple reference (95% interval 34% to 45%). The difference to Random Forest is 4% and its interval, from -2% to 10%, includes zero. At this cost the test does not show that one is cheaper than the other.

About 72% of the blocked payments are legitimate. With 5 dollars per wrong block the reduction against the reference is 44% (40% to 47%), but the rule blocks 18.6% of the payments. With 50 dollars it is 35% (28% to 41%).

The model relies mostly on the C counts. Shuffling them lowers the PR-AUC by 0.43, against 0.13 for the time gaps. Among the variables with a public meaning, product C, credit cards, mobile devices and the hours from 8 to 11 are associated with higher odds of fraud.

## 5. What did not work

Heavier weights on frauds and undersampling, tried because frauds are rare, lowered the PR-AUC of the logistic regression, the Random Forest and Gradient Boosting. They also raised the probabilities far above the real fraud rate, and the rule needs probabilities that are close to it. Moderate weights helped only the decision tree.

A single threshold for all payments, with the same Gradient Boosting scores, cost 32% more in validation than the threshold by amount.

The calibration improved month 3 and made no difference in month 4. In the test the probabilities were too high, 4.3% on average for a real rate of 3.5%, and the raw score had a slightly lower error. It was kept because it had been fixed before.

Features on the history of each card, such as the number of earlier payments and the ratio to the usual amount, did not change the cost in validation (-0.2%, with an interval from -3.6% to 3.8%), so they are not in the project.

The rule also works poorly on large payments. Above 200 dollars it blocks one payment in four, and only 13% of those blocks are frauds.

## 6. Checks made after the test

These checks use the validation months and changed neither the model nor the rule.

A fraud is often confirmed only days or weeks later (Dal Pozzolo et al., 2018). When the last 7 days before each validation month are removed from training, as Cuervo Ramírez et al. (2026) do in this dataset, the cost rises 5% (2% to 8%). With 30 days it rises 15% (11% to 19%). The rule stays below the reference by 35% and 29%, against 38% without a gap.

In that check only the training of the model has the delay, and the calibration still uses recent frauds. With the same delay in both, the increase stays at 5% for 7 days (2% to 8%). For 30 days it can only be measured in month 4, because month 3 has no earlier predictions that are old enough. The cost of month 4 rises 22% (16% to 28%), against 14% with the delay only in training.

The simple reference also learns from past frauds. With the same delay in the model and in the reference, the model costs 35% less with 7 days (31% to 39%) and 25% less with 30 days in month 4 (21% to 30%). The delay changes the cost of the reference by less than 1%.

Without the C variables, the validation cost rises 19% (14% to 24%) but stays 27% below the reference (23% to 30%). The gain does not depend only on them. This does not settle whether the other variables, such as D and M, are available at the moment of the decision.

A company could also send the doubtful cases to an analyst, an idea close to the reject option of Chow (1970). If a review costs 5 dollars and is right 90% of the time, the cost falls 18% and the wrong blocks fall by more than half, with about 350 reviews per day. If it is right 80% of the time, the cost falls only 5%. The cost and the accuracy of a review are assumptions.

## 7. Related work

The threshold by amount is not a new idea. Bahnsen et al. (2013) use the amount of each transaction as the cost of a missed fraud and choose the decision with the lowest expected cost. Cuervo Ramírez et al. (2026) apply cost-dependent thresholds to this same dataset, with more variables and three boosting algorithms. Their PR-AUC in the test is 0.518 and the one here is 0.558, but the test periods, the variables and the gap before evaluation are different, so the two values do not show which model is better. In both projects the calibration chosen in validation had a slightly higher error in the test than the raw score. This project adds a comparison with a simple rule that uses the same costs, intervals by card, an analysis of what the model uses and an interface for the decision.

## 8. Limitations

The 20 dollars are an assumption, and a high one. Bahnsen et al. (2013) use 2.50 euros per alert, and the figures in Wedge et al. (2017) give about 1 euro in lost fees. Neither includes the client who stops using the card. A business would have to measure this value before using the rule.

The test period is later than the training data but not fully untouched. An earlier exploratory analysis of this dataset used all the transactions, and a preliminary check compared models on the last 20% of them.

Without the C variables the validation PR-AUC falls from 0.56 to 0.38. Their calculation is not disclosed, so it is not possible to confirm that they are available at the moment of the decision.

The main results assume that every fraud is confirmed at once, so they are probably optimistic. The 339 V variables reduced the validation cost by about 4%, but they have no public description and there was no clean test left to evaluate them, so they stayed out.

The data come from one company and six months. The results may not hold elsewhere or later.

## 9. Conclusion

If a wrong block costs 20 dollars, a payment should be blocked when its fraud probability is at least 20 / (20 + amount). In the final test this rule cost 39% less with the Gradient Boosting probabilities than with those of the simple reference (95% interval 34% to 45%).

The amount also matters in the threshold. In validation, with the same Gradient Boosting scores, a single threshold for all payments cost 32% more than the threshold by amount.

The test does not show that Gradient Boosting is cheaper than Random Forest at 20 dollars. A company would first have to measure the cost of a wrong block, because the number of blocked payments depends on it. It would also have to check if the C variables are available at the moment of the decision, and train with the delay of its own fraud reports.

## References

Bahnsen, A. C., Stojanovic, A., Aouada, D., & Ottersten, B. (2013). Cost sensitive credit card fraud detection using Bayes minimum risk. ICMLA 2013, 333-338.

Chow, C. K. (1970). On optimum recognition error and reject tradeoff. IEEE Transactions on Information Theory, 16(1), 41-46. https://doi.org/10.1109/TIT.1970.1054406

Cuervo Ramírez, M. A., Gutiérrez Cortina, O. D., Rendón Suaza, D. A., & Salazar Sánchez, M. B. (2026). Cost-dependent decision thresholds for blocking suspicious transactions with machine learning. arXiv:2612.04292.

Dal Pozzolo, A., Boracchi, G., Caelen, O., Alippi, C., & Bontempi, G. (2018). Credit card fraud detection: a realistic modeling and a novel learning strategy. IEEE Transactions on Neural Networks and Learning Systems, 29(8). https://doi.org/10.1109/TNNLS.2017.2736643

IEEE Computational Intelligence Society & Vesta Corporation (2019). IEEE-CIS Fraud Detection. Kaggle. https://www.kaggle.com/competitions/ieee-fraud-detection

Wedge, R., Kanter, J. M., Moral Rubio, S., Iglesias Perez, S., & Veeramachaneni, K. (2017). Solving the "false positives" problem in fraud prediction. arXiv:1710.07709.
