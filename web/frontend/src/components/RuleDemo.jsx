import { useState } from 'react';
import { Input, Label } from 'reactstrap';
import { money, percent } from '../format';
import { FALSE_BLOCK_COST, decide, threshold } from '../rule';
import CostLedger from './CostLedger';
import DecisionPlot from './DecisionPlot';

// The visitor changes a transaction and sees the decision of the rule.
function RuleDemo() {
  const [amount, setAmount] = useState(300);
  const [risk, setRisk] = useState(12);

  const probability = risk / 100;
  const limit = threshold(amount);
  const approve = probability * amount;
  const block = (1 - probability) * FALSE_BLOCK_COST;
  const decision = decide(probability, limit);

  return (
    <div className="demo">
      <div>
        <Label for="amount" className="slider-label">
          <span>Amount</span> <span className="figure">{money(amount, 0)}</span>
        </Label>
        <Input
          id="amount"
          type="range"
          min="5"
          max="1000"
          step="5"
          value={amount}
          onChange={(e) => setAmount(Number(e.target.value))}
        />
        <Label for="risk" className="slider-label">
          <span>Fraud probability</span> <span className="figure">{`${risk}%`}</span>
        </Label>
        <Input
          id="risk"
          type="range"
          min="0"
          max="100"
          step="1"
          value={risk}
          onChange={(e) => setRisk(Number(e.target.value))}
        />
        <div aria-live="polite">
          <p className={'verdict ' + decision}>{decision === 'block' ? 'Block' : 'Approve'}</p>
          <p>{`The threshold for ${money(amount, 0)} is ${percent(limit)}.`}</p>
        </div>
        <CostLedger approve={approve} block={block} decision={decision} />
      </div>
      <figure>
        <DecisionPlot
          points={[{ amount, probability }]}
          label={`Threshold of the rule for each amount. The decision here is ${decision}.`}
        />
        <figcaption>Fraud probability (square root scale) by amount.</figcaption>
      </figure>
    </div>
  );
}

export default RuleDemo;
