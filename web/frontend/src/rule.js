// The decision rule, the same as in src/decide.py and web/backend/fraud/rules.py.
// When both costs are equal, the payment is blocked.
export const FALSE_BLOCK_COST = 20;

export function threshold(amount) {
  return FALSE_BLOCK_COST / (FALSE_BLOCK_COST + amount);
}

export function decide(probability, limit) {
  return probability >= limit ? 'block' : 'approve';
}
