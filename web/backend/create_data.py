"""Fills the database with synthetic transactions, demo users and the real test results.

Run it after the migrations:
    python manage.py shell -c "exec(open('create_data.py').read())"

The transactions are invented here with the generators of fraud/random_numbers.py,
and the values of the distributions were chosen by hand. None comes from the dataset of
the project, which cannot be shared. The passwords are only for this local demonstration.
"""
import datetime
import json

from django.contrib.auth.models import User

from fraud import random_numbers
from fraud.models import Profile, Result, Review, Transaction

# Product: (share of the transactions, median amount, b of the Beta(1, b) of low probabilities)
PRODUCTS = {
    'Retail': (0.55, 80, 67),
    'Digital': (0.20, 35, 20),
    'Travel': (0.10, 180, 33),
    'Services': (0.15, 55, 50),
}
USERS = [('sofia', 'analyst'), ('miguel', 'analyst'), ('nelson', 'manager')]
DEMO_PASSWORD = 'demo-breakeven-2027'


def create_transactions(number=400, seed=2027):
    uniform = random_numbers.Uniform(seed)
    start = datetime.datetime(2026, 11, 1, tzinfo=datetime.timezone.utc)
    names = list(PRODUCTS)
    shares = [PRODUCTS[name][0] for name in names]
    for i in range(1, number + 1):
        product = random_numbers.discrete(uniform, names, shares)
        _, median_amount, b = PRODUCTS[product]
        amount = max(1, random_numbers.lognormal(uniform, median_amount, 0.9))
        Transaction.objects.create(
            code=f'SYN-{i:04d}',
            date=start + datetime.timedelta(minutes=int(uniform.next() * 30 * 24 * 60)),
            product=product,
            card_type=random_numbers.discrete(uniform, ['debit', 'credit'], [0.75, 0.25]),
            device=random_numbers.discrete(
                uniform, ['desktop', 'mobile', 'unknown'], [0.35, 0.25, 0.40]),
            amount=round(amount, 2),
            probability=round(random_numbers.fraud_probability(uniform, b), 4),
        )


def create_users():
    for username, role in USERS:
        user = User.objects.create_user(username, password=DEMO_PASSWORD)
        Profile.objects.create(user=user, role=role)


def create_results():
    with open('results.json') as file:
        for row in json.load(file):
            Result.objects.create(**row)


def create_all():
    Review.objects.all().delete()
    Transaction.objects.all().delete()
    Result.objects.all().delete()
    User.objects.filter(username__in=[username for username, _ in USERS]).delete()
    create_transactions()
    create_users()
    create_results()
    print(Transaction.objects.count(), 'transactions,', Result.objects.count(), 'results,',
          Profile.objects.count(), 'users')


if Review.objects.exists():
    print('Nothing was changed, because this database has reviews.')
    print('To start again, stop the API, delete db.sqlite3 and run migrate before this file.')
else:
    create_all()
