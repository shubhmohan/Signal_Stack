import {useState, useEffect} from "react"; import {api} from "../api"; import Pretty, {label} from "../Pretty"
export default function Profile({cid, run}) {
  const [c, setC] = useState(null), [p, setP] = useState({}), [ch, setCh] = useState(""), [out, setOut] = useState(null)
  const load = () => api(`/company/${cid}`).then(x => { setC(x); setP(JSON.parse(x.profile || "{}")) })
  useEffect(() => { cid && load() }, [cid])
  if (!c) return null; const r = JSON.parse(c.research || "{}"), {facts, assumptions, ...rest} = r
  const text = v => Array.isArray(v) ? v.join("\n") : String(v ?? "")
  const save = () => { const o = {}; for (const [k, v] of Object.entries(p)) o[k] = v; run("Saving", async () => { await api(`/company/${cid}/profile`, "PUT", o); load() }) }
  const edit = (k, v, orig) => setP({...p, [k]: Array.isArray(orig) ? v.split("\n").map(s => s.trim()).filter(Boolean) : v})
  return <div><h2>Company Intelligence Profile</h2><p className="sub">Verified facts, assumptions and the profile built from your interview. Edit any field and save.</p>
    {!c.research && <div className="card">No research yet — run “Research website” from the Overview page.</div>}
    {facts?.length > 0 && <><h3>✅ Verified facts (stated on the website)</h3>{facts.map((f, i) => <div key={i} className="card">{f.claim} {f.source_url && <a href={f.source_url} target="_blank" rel="noreferrer">source ↗</a>}</div>)}</>}
    {assumptions?.length > 0 && <><h3>⚠️ Assumptions (not verified)</h3><div className="card"><Pretty data={assumptions}/></div></>}
    {Object.keys(rest).length > 0 && <><h3>Research summary</h3><div className="card"><Pretty data={rest}/></div></>}
    <h3>Profile from interview <span className="mut">(editable — one item per line for lists)</span></h3>
    {Object.entries(p).filter(([k]) => k !== "competitors").map(([k, v]) => (typeof v === "object" && !Array.isArray(v)) ? null :
      <div className="card" key={k}><b>{label(k)}</b><br/><textarea rows={Math.min(8, Math.max(2, text(v).split("\n").length))} value={text(v)} onChange={e => edit(k, e.target.value, v)}/></div>)}
    {Object.keys(p).length > 0 && <button className="b p" onClick={save}>Save profile</button>}
    {p.competitors?.length > 0 && <><h3>Competitors & substitutes</h3><div className="grid">{p.competitors.map((x, i) => <div className="card" key={i}><b>{x.name}</b><br/>{x.url && <a href={x.url} target="_blank" rel="noreferrer">{x.url}</a>}<p>{x.why}</p>{x.threat && <p className="mut">Threat: {x.threat}</p>}</div>)}</div></>}
    <h3>Business context changed?</h3><div className="card"><textarea placeholder="e.g. We now focus on Indian students applying to US universities" value={ch} onChange={e => setCh(e.target.value)}/>
      <button className="b p" disabled={!ch} onClick={() => run("Reassessing Signal Stack", async () => { setOut(await api(`/company/${cid}/context-change`, "POST", {change: ch})); load() })}>Reassess Signal Stack</button></div>
    {out && <div className="card"><h3 style={{marginTop:0}}>What changed</h3><b>Flagged as no longer useful</b><ul className="pl">{out.flagged_as_no_longer_useful.length ? out.flagged_as_no_longer_useful.map(f => <li key={f.id}>Source #{f.id}: {f.why}</li>) : <li className="mut">None</li>}</ul><b>Newly proposed sources</b><ul className="pl">{out.newly_proposed.length ? out.newly_proposed.map(x => <li key={x}>{x}</li>) : <li className="mut">None</li>}</ul></div>}</div>
}
