import math

from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from . import random_numbers, rules
from .models import Profile, Review, Transaction


def ks_distance(sample, cdf):
    """Largest distance between the empirical and the theoretical distribution."""
    n = len(sample)
    return max(max((i + 1) / n - cdf(x), cdf(x) - i / n) for i, x in enumerate(sorted(sample)))


class RandomNumbers(SimpleTestCase):
    N = 5000

    def setUp(self):
        self.uniform = random_numbers.Uniform(2027)
        self.limit = 1.36 / math.sqrt(self.N)  # Kolmogorov-Smirnov, 5%

    def test_generator_follows_the_formula(self):
        small = random_numbers.Uniform(4, a=13, c=0, m=64)
        self.assertEqual([small.next() * 64 for _ in range(4)], [52, 36, 20, 4])

    def test_full_period_with_the_same_kind_of_values(self):
        small = random_numbers.Uniform(0, a=5, c=1, m=8)
        self.assertEqual(sorted(small.next() * 8 for _ in range(8)), list(range(8)))

    def test_uniform_fit_and_independence(self):
        u = [self.uniform.next() for _ in range(self.N)]
        self.assertLess(ks_distance(u, lambda x: x), self.limit)
        mean = sum(u) / self.N
        variance = sum((x - mean) ** 2 for x in u)
        for lag in range(1, 6):
            shared = sum((u[i] - mean) * (u[i - lag] - mean) for i in range(lag, self.N))
            self.assertLess(abs(shared / variance), 2.58 / math.sqrt(self.N))

    def test_beta_1_b_fit(self):
        x = [random_numbers.beta_1_b(self.uniform, 20) for _ in range(self.N)]
        self.assertLess(ks_distance(x, lambda v: 1 - (1 - v) ** 20), self.limit)

    def test_beta_2_2_fit(self):
        x = [random_numbers.beta_2_2(self.uniform) for _ in range(self.N)]
        self.assertLess(ks_distance(x, lambda v: 3 * v ** 2 - 2 * v ** 3), self.limit)

    def test_discrete_shares(self):
        x = [random_numbers.discrete(self.uniform, 'ab', [0.75, 0.25]) for _ in range(self.N)]
        self.assertAlmostEqual(x.count('a') / self.N, 0.75, delta=0.02)


class Rules(SimpleTestCase):
    def test_expected_costs(self):
        approve, block = rules.expected_costs(0.12, 300)
        self.assertAlmostEqual(approve, 36)
        self.assertAlmostEqual(block, 17.6)
        self.assertEqual(rules.decide(0.12, 300), 'block')

    def test_equal_costs_block(self):
        decisions = [rules.decide(p, 20) for p in [0.49, 0.50, 0.51]]
        self.assertEqual(decisions, ['approve', 'block', 'block'])

    def test_costs_are_equal_at_the_threshold(self):
        self.assertAlmostEqual(rules.threshold(80), 0.2)
        approve, block = rules.expected_costs(0.2, 80)
        self.assertAlmostEqual(approve, block)

    def test_risk_levels(self):
        levels = [rules.risk_level(p, 100) for p in (0.04, 0.05, 0.19, 0.2)]
        self.assertEqual(levels, ['low', 'medium', 'medium', 'high'])
        self.assertEqual(rules.decide(0.2, 100), 'block')


class Api(TestCase):
    @classmethod
    def setUpTestData(cls):
        for name, role in [('ana', 'analyst'), ('rui', 'analyst'), ('mia', 'manager')]:
            user = User.objects.create_user(name, password='test-pass')
            Profile.objects.create(user=user, role=role)
        User.objects.create_user('noprofile', password='test-pass')
        # The rule blocks the first one and approves the second one.
        cls.risky = Transaction.objects.create(
            code='T1', date=timezone.now(), product='Retail', card_type='credit',
            device='mobile', amount=300, probability=0.12)
        cls.safe = Transaction.objects.create(
            code='T2', date=timezone.now(), product='Retail', card_type='debit',
            device='desktop', amount=50, probability=0.01)

    def client_for(self, name=None):
        client = APIClient()
        if name:
            client.force_authenticate(User.objects.get(username=name))
        return client

    def add_review(self, name='ana', transaction=None, decision='block', comment=''):
        data = {'transaction': (transaction or self.risky).id, 'decision': decision,
                'comment': comment}
        return self.client_for(name).post('/fraud/api/reviews/', data, format='json')

    def test_visitor_sees_only_the_results(self):
        visitor = self.client_for()
        self.assertEqual(visitor.get('/fraud/api/results/').status_code, 200)
        for url in ['user/', 'transactions/', f'transaction/{self.risky.id}', 'reviews/',
                    'summary/20']:
            self.assertEqual(visitor.get('/fraud/api/' + url).status_code, 403, url)

    def test_user_without_profile_has_no_access(self):
        client = self.client_for('noprofile')
        for url in ['transactions/', f'transaction/{self.risky.id}', 'reviews/', 'summary/20']:
            self.assertEqual(client.get('/fraud/api/' + url).status_code, 403, url)

    def test_only_the_manager_sees_the_summary(self):
        self.assertEqual(self.client_for('ana').get('/fraud/api/summary/20').status_code, 403)
        self.assertEqual(self.client_for('mia').get('/fraud/api/summary/0').status_code, 400)

    def test_manager_does_not_write_reviews(self):
        self.assertEqual(self.add_review('mia').status_code, 403)

    def test_review_belongs_to_who_wrote_it(self):
        data = {'transaction': self.risky.id, 'decision': 'block', 'analyst': 2,
                'analyst_name': 'rui'}
        answer = self.client_for('ana').post('/fraud/api/reviews/', data, format='json')
        self.assertEqual(answer.status_code, 201)
        self.assertEqual(Review.objects.get().analyst.username, 'ana')

    def test_one_review_per_transaction(self):
        self.assertEqual(self.add_review().status_code, 201)
        self.assertEqual(self.add_review('rui').status_code, 400)

    def test_changing_the_rule_needs_a_reason(self):
        self.assertEqual(self.add_review(decision='approve').status_code, 400)
        self.assertEqual(self.add_review(decision='approve', comment='  ').status_code, 400)
        self.assertEqual(self.add_review(decision='approve', comment='Known client').status_code, 201)

    def test_risk_level_of_a_transaction(self):
        data = self.client_for('ana').get(f'/fraud/api/transaction/{self.risky.id}').data
        self.assertEqual(data['risk_level'], 'high')

    def test_invalid_decision(self):
        self.assertEqual(self.add_review(decision='maybe', comment='x').status_code, 400)

    def test_only_the_author_edits_and_deletes(self):
        url = f"/fraud/api/review/{self.add_review().data['id']}"
        change = {'decision': 'approve', 'comment': 'Confirmed by phone',
                  'transaction': self.safe.id}
        for name in ['rui', 'mia']:
            self.assertEqual(self.client_for(name).put(url, change, format='json').status_code, 403)
            self.assertEqual(self.client_for(name).delete(url).status_code, 403)
        self.assertEqual(self.client_for('ana').put(url, change, format='json').status_code, 200)
        review = Review.objects.get()
        self.assertEqual((review.decision, review.transaction), ('approve', self.risky))
        self.assertEqual(self.client_for('ana').delete(url).status_code, 204)

    def test_analyst_lists_own_reviews_and_manager_lists_all(self):
        self.add_review('ana')
        self.add_review('rui', self.safe, 'approve')
        self.assertEqual(len(self.client_for('ana').get('/fraud/api/reviews/').data), 1)
        self.assertEqual(len(self.client_for('mia').get('/fraud/api/reviews/').data), 2)

    def test_summary_values(self):
        self.add_review(decision='approve', comment='Known client')
        data = self.client_for('mia').get('/fraud/api/summary/20').data
        self.assertEqual((data['transactions'], data['blocked'], data['changed']), (2, 1, 1))
        self.assertAlmostEqual(data['cost_approve_all'], 36.5)
        self.assertAlmostEqual(data['cost_rule'], 18.1)
        self.assertAlmostEqual(data['cost_after_reviews'], 36.5)

    def test_login_session_and_csrf(self):
        client = APIClient(enforce_csrf_checks=True)
        wrong = {'username': 'ana', 'password': 'wrong'}
        self.assertEqual(client.post('/fraud/api/login/', wrong, format='json').status_code, 401)
        right = {'username': 'ana', 'password': 'test-pass'}
        self.assertEqual(client.post('/fraud/api/login/', right, format='json').data['role'], 'analyst')
        self.assertEqual(client.get('/fraud/api/user/').data['username'], 'ana')
        self.assertEqual(client.post('/fraud/api/logout/').status_code, 403)
        token = client.cookies['csrftoken'].value
        self.assertEqual(client.post('/fraud/api/logout/', HTTP_X_CSRFTOKEN=token).status_code, 200)
        self.assertEqual(client.get('/fraud/api/user/').status_code, 403)
