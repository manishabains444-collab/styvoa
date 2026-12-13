// A previous tab draft must never replace the current cart or Buy Now selection.
function sameOrderLines(lines, saved) {
  return Array.isArray(lines) && lines.length > 0 && Array.isArray(saved) &&
    lines.length === saved.length && new Set(lines.map(x => x.id)).size === lines.length &&
    lines.every(line => saved.some(item => item && item.id === line.id &&
      item.qty === line.qty && item.unit === line.unit));
}

function canResumeOrder(order, lines) {
  return Boolean(order && !order.complete && /^[a-f0-9]{32}$/.test(order.requestId || '') &&
    order.live === true && order.method === 'payu' && order.address && order.quote &&
    sameOrderLines(lines, order.items));
}
