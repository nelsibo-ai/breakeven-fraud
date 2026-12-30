<img src="docs/images/logo.svg" width="72" alt="Breakeven logo">

# Breakeven: cost-based fraud blocking

Which card payments should be blocked when a missed fraud costs the full payment amount and a wrong block costs a fixed amount? Breakeven uses Gradient Boosting (LightGBM) to estimate the probability of fraud, then compares the expected costs of approving and blocking each payment.

In the 32 days after the training period, fraud and wrong blocks cost $206,335 with the model and $340,435 with a simple rule based on past fraud rates. The reduction is 39%, with a 95% interval from 34% to 45%, and it assumes 20 dollars for each wrong block. These costs are estimated on past data. An earlier analysis had already looked at this period, so the test is later than the training data but not fully independent.

![Results page with the cost of each payment decision](docs/images/results.png)

## How it works

A payment is blocked when its expected loss is at least as large as the expected cost of blocking it, which gives a different threshold for each amount:

$$p \geq \frac{c}{c + \text{amount}}$$

With $c$ at 20 dollars, the threshold is 50% for a payment of 20 dollars and 6% for one of 300. The probability $p$ comes from a Gradient Boosting model trained on 498,113 transactions. The model is compared with a simple reference, a logistic regression, a decision tree and a Random Forest. Every validation month is predicted only from the months before it.

## Results in the final test

| Rule | PR-AUC (Average Precision) | Cost | Payments blocked |
|---|---:|---:|---:|
| Approve everything | | $487,462 | 0% |
| Simple reference (past fraud rate) | 0.123 | $340,435 | 4.9% |
| Logistic regression | 0.429 | $252,381 | 7.4% |
| Random Forest | 0.531 | $214,869 | 6.8% |
| Gradient Boosting | 0.558 | $206,335 | 7.1% |

The cost difference to Random Forest is only 4% and its interval includes zero.

## Limitations

- About 72% of the blocked payments are legitimate.
- The 20 dollars are an assumption, higher than the 1 to 5 euros found in two published studies. With 5 dollars the model still has the lowest cost, but it blocks 18.6% of the payments.
- Frauds are treated as confirmed at once. In validation, a delay of 7 days raised the cost by about 5%. With 30 days, the only month that could be measured in full cost 22% more.
- The model depends strongly on the C variables, counts whose calculation is not disclosed. Without them, the validation cost is 19% higher but still 27% below the simple reference.

The [report](reports/report.md) explains the method, what did not work and the related work.

## The interface

Visitors see the results and try the rule. Analysts review transactions and can disagree with the rule, and the manager compares costs. It was built with React, Django REST and SQLite.

![Transactions seen by an analyst](docs/images/transactions.png)

The transactions are synthetic, because the real ones cannot be shared. Their probabilities are synthetic too, so the interface does not run the trained model.

## Run the interface

It needs Python 3.12 or later and Node.js, and it does not need the Kaggle data. The commands are for Windows PowerShell. In the folder `web/backend`:

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py shell -c "exec(open('create_data.py').read())"
.\venv\Scripts\python.exe manage.py runserver localhost:8000
```

`create_data.py` fills an empty database. If there are already reviews, it changes nothing.

In a second terminal, in the folder `web/frontend`:

```powershell
npm install
npm run dev
```

Open <http://localhost:5173>. These accounts exist only in the local demonstration:

| User | Profile | Password |
|---|---|---|
| sofia | analyst | `demo-breakeven-2027` |
| miguel | analyst | `demo-breakeven-2027` |
| nelson | manager | `demo-breakeven-2027` |

## Run the analysis

The [notebooks](notebooks) are saved with their results, so they can be read without running anything. To run them, in the main folder:

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

1. Accept the rules of the [Kaggle competition](https://www.kaggle.com/competitions/ieee-fraud-detection) and put `train_transaction.csv` and `train_identity.csv` in `data/raw`. The rules allow academic use and do not allow the data to be shared, so they are not in this repository.
2. Train the models and save their predictions with `run_all.ps1`:

```powershell
powershell -ExecutionPolicy Bypass -File run_all.ps1
```

3. Open the notebooks with `.\venv\Scripts\jupyter-lab.exe` and run them in order.

## Tests

In the main folder, and then in `web/backend`:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -t .
```

```powershell
.\venv\Scripts\python.exe manage.py test
```

There are 43 tests of the analysis and 23 of the interface backend.

## Structure

```text
notebooks/   six notebooks, from the question to the explanation of the model
src/         data split, preparation, models, validation, decision and final test
tests/       tests of the analysis code
reports/     short report
web/         Django API and React pages
docs/        images of this page
```

## License

The code has the [MIT license](LICENSE). It does not cover the IEEE-CIS data, which follow the rules of the Kaggle competition and are not in this repository.

## Author

Nelson Lemos, Data Science student at ISCTE, Lisbon. [github.com/nelsibo-ai](https://github.com/nelsibo-ai)
