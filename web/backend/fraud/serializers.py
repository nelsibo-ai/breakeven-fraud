from rest_framework import serializers

from .models import Result, Review, Transaction


class ResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = Result
        fields = ('id', 'name', 'pr_auc', 'pr_auc_low', 'pr_auc_high', 'cost_5', 'cost_20',
                  'cost_50', 'blocked_percent', 'amount_stopped_percent')


class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = ('id', 'code', 'date', 'product', 'card_type', 'device', 'amount',
                  'probability', 'threshold', 'rule_decision', 'cost_if_approved',
                  'cost_if_blocked', 'reviewed_decision', 'risk_level')


class ReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = ('id', 'transaction', 'transaction_code', 'analyst_name', 'decision',
                  'rule_decision', 'comment', 'date')
