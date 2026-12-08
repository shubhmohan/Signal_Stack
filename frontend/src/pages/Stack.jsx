import {useState, useEffect, useCallback} from "react"; import {api, job} from "../api"; import Pretty from "../Pretty"
export default function Stack({cid, run}) {
  const [s, setS] = useState([]), [f, setF] = useState({category: "Market", kind: "page", name: "", url: "", reason: ""}), [hist, setHist] = useState(null), [out, setOut] = useState("")
  const load = useCallback(async () => setS(await api(`/company/${cid}/sources`)), [cid]); useEffect(() => { cid && load() }, [cid])
  const act = (l, fn) => run(l, async () => { await fn(); await load() })
  const upload = async e => { const fd = new FormData(); fd.append("f", e.target.files[0]); run("Analysing upload", async () => { const r = await fetch(`/api/company/${cid}/upload`, {method: "POST", body: fd}); setOut(await r.json()) }) }
  return <div><h2>Signal Stack — {s.length} sources</h2><p className="sub">Every source has a reason for being monitored.</p>
    <button className="b" onClick={() => act("Approving", () => api(`/company/${cid}/sources/approve-all`, "POST"))}>Approve all proposed</button>
    <button className="b" onClick={() => act("Crawling sources", () => job(cid, "crawl"))}>Crawl now</button>
    <div className="card">Add source: <select value={f.category} onChange={e => setF({...f, category: e.target.value})}>{["Customers", "Competitors", "Market"].map(x => <option key={x}>{x}</option>)}</select>
      <select value={f.kind} onChange={e => setF({...f, kind: e.target.value})}><option>page</option><option>rss</option></select>
      {["name", "url", "reason"].map(k => <input key={k} placeholder={k} value={f[k]} onChange={e => setF({...f, [k]: e.target.value})}/>)}
      <button className="b" onClick={() => act("Adding", () => api(`/company/${cid}/sources`, "POST", f))}>Add</button></div>
    {["Customers", "Competitors", "Market", "Internal"].map(c => <div key={c}><h3>{c}</h3><table><thead><tr><th>Source</th><th>Why included</th><th>Status</th><th>Health</th><th>Cred.</th><th></th></tr></thead><tbody>
      {s.filter(x => x.category === c).map(x => <tr key={x.id}><td><a href={x.url} target="_blank">{x.name}</a></td><td>{x.reason}</td><td>{x.status}</td><td>{x.health} ({x.fail_count} fails)</td><td>{x.credibility}</td>
        <td><button onClick={() => act("", () => api(`/source/${x.id}/approved`, "POST"))}>✓</button><button onClick={() => act("", () => api(`/source/${x.id}/rejected`, "POST"))}>✗</button>
          <button onClick={async () => setHist(await api(`/source/${x.id}/history`))}>history</button><button onClick={() => act("", () => api(`/source/${x.id}`, "DELETE"))}>🗑</button></td></tr>)}</tbody></table></div>)}
    {hist && <div className="card"><b>Crawl history</b> <button onClick={() => setHist(null)}>close</button><table><tbody>{hist.map(h => <tr key={h.id}><td>{h.ts}</td><td>{h.ok ? "ok" : "FAIL"}</td><td>{h.n_new} new</td><td>{h.note}</td></tr>)}</tbody></table></div>}
    <h3>Internal upload (CSV / XLSX / PDF / TXT)</h3><input type="file" onChange={upload}/>{out && <div className="card"><Pretty data={out.findings !== undefined ? {"New internal findings added": out.findings} : out}/></div>}</div>
}
