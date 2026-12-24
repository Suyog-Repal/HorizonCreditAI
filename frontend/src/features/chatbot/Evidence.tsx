type RecordItem = { tool: string; result: unknown }

function label(value: string): string {
  return value.replace(/^(get|analyse|calculate)_/, '').replaceAll('_', ' ').replace(/\b\w/g, letter => letter.toUpperCase())
}

function EvidenceValue({ value }: { value: unknown }) {
  if (Array.isArray(value)) {
    return <ul className="list-disc pl-5 space-y-2">{value.map((item, index) => <li key={index}><EvidenceValue value={item}/></li>)}</ul>
  }
  if (value && typeof value === 'object') {
    return <dl className="space-y-2">{Object.entries(value).map(([key, item]) => <div key={key} className="break-words"><dt className="font-semibold inline">{label(key)}: </dt><dd className="inline"><EvidenceValue value={item}/></dd></div>)}</dl>
  }
  return <>{value == null ? '—' : String(value)}</>
}

export default function Evidence({ results }: { results: RecordItem[] }) {
  return <div className="space-y-4 mt-3 text-xs text-slate-600">{results.map((item, index) => <div key={`${item.tool}-${index}`} className="border border-line rounded-lg p-3"><div className="font-bold text-ink mb-2">{label(item.tool)}</div><EvidenceValue value={item.result}/></div>)}</div>
}
