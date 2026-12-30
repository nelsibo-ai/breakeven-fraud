"""Pseudo-random numbers for the synthetic transactions.

Everything starts from uniform numbers made by a linear congruential generator.
"""
import math
from statistics import NormalDist


class Uniform:
    """Linear congruential generator: x = (a * x + c) mod m and u = x / m.

    With these values c and m have no common factor and a - 1 is a multiple of 4, so the
    generator goes through all the m numbers before repeating.
    """

    def __init__(self, seed, a=1664525, c=1013904223, m=2 ** 32):
        self.x, self.a, self.c, self.m = seed, a, c, m

    def next(self):
        self.x = (self.a * self.x + self.c) % self.m
        return self.x / self.m


def discrete(uniform, values, probabilities):
    """Discrete inverse transform: the first value whose cumulative probability passes u."""
    u, cumulative = uniform.next(), 0
    for value, probability in zip(values, probabilities):
        cumulative += probability
        if u < cumulative:
            return value
    return values[-1]


def beta_1_b(uniform, b):
    """Beta(1, b) by inverse transform: F(x) = 1 - (1 - x)^b."""
    return 1 - (1 - uniform.next()) ** (1 / b)


def beta_2_2(uniform):
    """Beta(2, 2) by acceptance-rejection from a uniform, with f(x) = 6x(1 - x) and c = 1.5."""
    while True:
        x, u = uniform.next(), uniform.next()
        if u <= 6 * x * (1 - x) / 1.5:
            return x


def lognormal(uniform, median, sigma):
    """Exponential of a normal, and the normal by numerical inverse transform."""
    u = uniform.next()
    while u == 0:
        u = uniform.next()
    return median * math.exp(sigma * NormalDist().inv_cdf(u))


def fraud_probability(uniform, b, high_risk_share=0.05):
    """Mixture of many low probabilities, Beta(1, b), with a few from a Beta(2, 2)."""
    if uniform.next() < high_risk_share:
        return beta_2_2(uniform)
    return beta_1_b(uniform, b)
