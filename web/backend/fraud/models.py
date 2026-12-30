from django.contrib.auth.models import User
from django.db import models

from . import rules

DECISIONS = [('approve', 'Approve'), ('block', 'Block')]


class Profile(models.Model):
    ROLES = [('analyst', 'Analyst'), ('manager', 'Manager')]

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=10, choices=ROLES)

    def __str__(self):
        return f'{self.user.username} ({self.role})'


class Transaction(models.Model):
    """Synthetic transaction with a fraud probability that was already calculated."""

    code = models.CharField(max_length=20, unique=True)
    date = models.DateTimeField()
    product = models.CharField(max_length=20)
    card_type = models.CharField(max_length=10)
    device = models.CharField(max_length=10)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    probability = models.FloatField()

    def __str__(self):
        return self.code

    def threshold(self):
        return rules.threshold(self.amount)

    def rule_decision(self):
        return rules.decide(self.probability, self.amount)

    def risk_level(self):
        return rules.risk_level(self.probability, self.amount)

    def cost_if_approved(self):
        return rules.expected_costs(self.probability, self.amount)[0]

    def cost_if_blocked(self):
        return rules.expected_costs(self.probability, self.amount)[1]

    def reviewed_decision(self):
        return self.review.decision if hasattr(self, 'review') else None


class Review(models.Model):
    """Decision of an analyst. Each transaction has one review at most."""

    transaction = models.OneToOneField(Transaction, on_delete=models.CASCADE)
    analyst = models.ForeignKey(User, on_delete=models.CASCADE)
    decision = models.CharField(max_length=10, choices=DECISIONS)
    comment = models.CharField(max_length=300, blank=True)
    date = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.transaction.code}: {self.decision}'

    def transaction_code(self):
        return self.transaction.code

    def rule_decision(self):
        return self.transaction.rule_decision()

    def analyst_name(self):
        return self.analyst.username


class Result(models.Model):
    """Real result of the final test for one option. It has no individual transactions."""

    name = models.CharField(max_length=50)
    position = models.IntegerField()
    pr_auc = models.FloatField(null=True)
    pr_auc_low = models.FloatField(null=True)
    pr_auc_high = models.FloatField(null=True)
    cost_5 = models.IntegerField()
    cost_20 = models.IntegerField()
    cost_50 = models.IntegerField()
    blocked_percent = models.FloatField()
    amount_stopped_percent = models.FloatField()

    def __str__(self):
        return self.name
