export default function KeyFacts({ facts, extractedFacts }) {
  let items = [];
  try { items = typeof facts === "string" ? JSON.parse(facts) : facts; } catch {}
  
  const allFacts = [...(items || []), ...(extractedFacts || [])];
  
  if (allFacts.length === 0) return null;
  return <ul className="key-facts">{allFacts.map((f, i) => <li key={i}>{f}</li>)}</ul>;
}
