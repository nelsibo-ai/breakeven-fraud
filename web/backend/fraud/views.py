from django.contrib.auth import authenticate, login, logout
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from . import rules
from .models import Profile, Result, Review, Transaction
from .serializers import ResultSerializer, ReviewSerializer, TransactionSerializer


def get_role(user):
    try:
        return Profile.objects.get(user=user).role
    except Profile.DoesNotExist:
        return None


def forbidden():
    return Response({'msg': 'Your profile cannot do this.'}, status=status.HTTP_403_FORBIDDEN)


# Users

@api_view(['POST'])
def login_view(request):
    username = request.data.get('username')
    password = request.data.get('password')
    user = authenticate(request, username=username, password=password)
    if user is None:
        return Response({'msg': 'Wrong username or password.'}, status=status.HTTP_401_UNAUTHORIZED)
    login(request, user)
    return Response({'username': user.username, 'role': get_role(user)})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_view(request):
    logout(request)
    return Response({'msg': 'Logged out.'})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_view(request):
    return Response({'username': request.user.username, 'role': get_role(request.user)})


# Results of the final test, open to everyone

@api_view(['GET'])
def results(request):
    serializer = ResultSerializer(Result.objects.order_by('position'), many=True)
    return Response(serializer.data)


# Transactions, for analysts and managers

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def transactions(request):
    if get_role(request.user) is None:
        return forbidden()
    transaction_list = Transaction.objects.select_related('review').order_by('-date')
    serializer = TransactionSerializer(transaction_list, many=True)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def transaction_detail(request, transaction_id):
    if get_role(request.user) is None:
        return forbidden()
    try:
        transaction = Transaction.objects.get(pk=transaction_id)
    except Transaction.DoesNotExist:
        return Response(status=status.HTTP_404_NOT_FOUND)
    data = TransactionSerializer(transaction).data
    review = Review.objects.filter(transaction=transaction).first()
    data['review'] = ReviewSerializer(review).data if review else None
    return Response(data)


# Reviews. Analysts write their own and managers read all of them.

def missing_reason(transaction, data):
    changes_rule = data.get('decision') != transaction.rule_decision()
    return changes_rule and not str(data.get('comment') or '').strip()


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def reviews(request):
    role = get_role(request.user)
    if request.method == 'GET':
        if role is None:
            return forbidden()
        review_list = Review.objects.select_related('transaction', 'analyst').order_by('-date')
        if role == 'analyst':
            review_list = review_list.filter(analyst=request.user)
        return Response(ReviewSerializer(review_list, many=True).data)

    if role != 'analyst':
        return forbidden()
    serializer = ReviewSerializer(data=request.data)
    if not serializer.is_valid():
        return Response({'msg': 'Invalid review.', 'errors': serializer.errors},
                        status=status.HTTP_400_BAD_REQUEST)
    if missing_reason(serializer.validated_data['transaction'], request.data):
        return Response({'msg': 'Write the reason for not following the rule.'},
                        status=status.HTTP_400_BAD_REQUEST)
    serializer.save(analyst=request.user)
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(['PUT', 'DELETE'])
@permission_classes([IsAuthenticated])
def review_detail(request, review_id):
    try:
        review = Review.objects.get(pk=review_id)
    except Review.DoesNotExist:
        return Response(status=status.HTTP_404_NOT_FOUND)
    if get_role(request.user) != 'analyst' or review.analyst != request.user:
        return forbidden()

    if request.method == 'DELETE':
        review.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    data = {'transaction': review.transaction.id, 'decision': request.data.get('decision'),
            'comment': request.data.get('comment', '')}
    serializer = ReviewSerializer(review, data=data)
    if not serializer.is_valid():
        return Response({'msg': 'Invalid review.', 'errors': serializer.errors},
                        status=status.HTTP_400_BAD_REQUEST)
    if missing_reason(review.transaction, data):
        return Response({'msg': 'Write the reason for not following the rule.'},
                        status=status.HTTP_400_BAD_REQUEST)
    serializer.save()
    return Response(serializer.data)


# Summary for the manager

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def summary(request, false_block_cost):
    if get_role(request.user) != 'manager':
        return forbidden()
    if not 1 <= false_block_cost <= 1000:
        return Response({'msg': 'The cost must be between 1 and 1000.'},
                        status=status.HTTP_400_BAD_REQUEST)

    totals = {'transactions': 0, 'blocked': 0, 'reviewed': 0, 'changed': 0,
              'cost_approve_all': 0, 'cost_rule': 0, 'cost_after_reviews': 0}
    products = {}
    for t in Transaction.objects.select_related('review'):
        approve, block = rules.expected_costs(t.probability, t.amount, false_block_cost)
        decision = rules.decide(t.probability, t.amount, false_block_cost)
        final = t.reviewed_decision() or decision
        costs = {'approve': approve, 'block': block}

        totals['transactions'] += 1
        totals['blocked'] += decision == 'block'
        totals['reviewed'] += t.reviewed_decision() is not None
        totals['changed'] += final != decision
        totals['cost_approve_all'] += approve
        totals['cost_rule'] += costs[decision]
        totals['cost_after_reviews'] += costs[final]

        row = products.setdefault(t.product, {'product': t.product, 'transactions': 0,
                                              'blocked': 0, 'cost_approve_all': 0, 'cost_rule': 0})
        row['transactions'] += 1
        row['blocked'] += decision == 'block'
        row['cost_approve_all'] += approve
        row['cost_rule'] += costs[decision]

    totals['false_block_cost'] = false_block_cost
    totals['products'] = sorted(products.values(), key=lambda row: row['product'])
    return Response(totals)
