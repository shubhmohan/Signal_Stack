const label = k => k.replace(/_/g, " ").replace(/^./, c => c.toUpperCase())
const isUrl = s => typeof s === "string" && /^https?:\/\//.test(s)
// Renders any JSON as readable labelled sections / bullet lists (no braces or quotes)
export default function Pretty({data}) {
  if (data == null || data === "") return <span className="mut">—</span>
  if (typeof data === "boolean") return <span>{data ? "Yes" : "No"}</span>
  if (typeof data !== "object") return isUrl(data) ? <a href={data} target="_blank" rel="noreferrer">{data}</a> : <span>{String(data)}</span>
  if (Array.isArray(data)) return data.length ? <ul className="pl">{data.map((x, i) => <li key={i}><Pretty data={x}/></li>)}</ul> : <span className="mut">None</span>
  return <dl className="kv">{Object.entries(data).map(([k, v]) => <div key={k}><dt>{label(k)}</dt><dd><Pretty data={v}/></dd></div>)}</dl>
}
export {label}
