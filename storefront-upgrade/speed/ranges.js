// The saved IDs only partition the ordered collection. New IDs and deletions
// are covered by the same disjoint half-open ranges, including both ends.
async function loadRanges(catalog, ids, onBatch) {
  const sorted = [...new Set(ids)].sort();
  const starts = [null];
  for (let i = 18; i < sorted.length; i += 18) starts.push(sorted[i]);
  const pages = starts.map(() => []);
  let next = 0;
  async function worker() {
    while (next < starts.length) {
      const index = next++;
      let cursor;
      for (;;) {
        const bounds = [orderBy(documentId())];
        if (cursor) bounds.push(startAfter(cursor));
        else if (starts[index]) bounds.push(startAt(starts[index]));
        if (starts[index + 1]) bounds.push(endBefore(starts[index + 1]));
        const page = await getDocsFromServer(query(catalog, ...bounds, limit(20)));
        pages[index].push(...page.docs);
        onBatch(page.docs);
        if (page.size < 20) break;
        cursor = page.docs[page.size - 1];
      }
    }
  }
  await Promise.all(Array.from({length: Math.min(3, starts.length)}, worker));
  return pages.flat();
}
