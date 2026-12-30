"""The decision rule of the project, the same as in src/decide.py."""

FALSE_BLOCK_COST = 20
RISK_LIMITS = (5, 20)


def expected_costs(probability, amount, false_block_cost=FALSE_BLOCK_COST):
    """Average cost of approving and of blocking a transaction."""
    approve = probability * float(amount)
    block = (1 - probability) * false_block_cost
    return approve, block


def threshold(amount, false_block_cost=FALSE_BLOCK_COST):
    return false_block_cost / (false_block_cost + float(amount))


def decide(probability, amount, false_block_cost=FALSE_BLOCK_COST):
    if probability >= threshold(amount, false_block_cost):
        return 'block'
    return 'approve'

def risk_level(probability, amount):
    """Low, medium or high, by the expected loss if approved. It does not change the decision."""
    loss = probability * float(amount)
    if loss < RISK_LIMITS[0]:
        return 'low'
    if loss < RISK_LIMITS[1]:
        return 'medium'
    return 'high'
