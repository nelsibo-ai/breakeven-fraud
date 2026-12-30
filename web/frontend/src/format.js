export const money = (value, decimals = 2) =>
  '$' +
  Number(value).toLocaleString('en-US', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });

export const percent = (value, decimals = 1) => (100 * value).toFixed(decimals) + '%';
