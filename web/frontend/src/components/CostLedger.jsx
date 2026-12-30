import { money } from '../format';

// The expected cost of the two options. The cheaper one is the decision of the rule.
function CostLedger({ approve, block, decision }) {
  return (
    <dl className="ledger">
      <div className={decision === 'approve' ? 'cheaper' : ''}>
        <dt>Expected cost if approved</dt>
        <dd>{money(approve)}</dd>
      </div>
      <div className={decision === 'block' ? 'cheaper' : ''}>
        <dt>Expected cost if blocked</dt>
        <dd>{money(block)}</dd>
      </div>
    </dl>
  );
}

export default CostLedger;
