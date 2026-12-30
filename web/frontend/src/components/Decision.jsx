function Decision({ value }) {
  if (!value) return <span className="text-secondary">Not reviewed</span>;
  return <span className={'decision ' + value}>{value === 'block' ? 'Block' : 'Approve'}</span>;
}

export default Decision;
