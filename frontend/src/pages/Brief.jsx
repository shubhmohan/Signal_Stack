import {useState, useEffect} from "react"; import ReactMarkdown from "react-markdown"; import remarkGfm from "remark-gfm"; import {api, job} from "../api"
export default function Brief({cid, run}) {
  const [list, setList] = useState([]), [cur, setCur] = useState(null)
  const load = async () => setList(await api(`/company/${cid}/briefs`)); useEffect(() => { cid && load() }, [cid])
  const open = async id => setCur(await api(`/brief/${id}`))
  const dl = () => { const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([cur.brief.markdown])); a.download = `brief-${cur.brief.id}.md`; a.click() }
  return <div><h2>Monday Brief</h2><p className="sub">Decision-ready intelligence with evidence links.</p>
    <button className="b p" onClick={() => run("Writing brief", async () => { const r = await job(cid, "brief"); await load(); open(r.brief_id) })}>Generate now (fast)</button>
    <button className="b" onClick={() => run("Refreshing data & writing brief", async () => { const r = await job(cid, "brief", "?full=1"); await load(); open(r.brief_id) })}>Refresh data + generate</button>
    <button className="b" onClick={() => run("Auditing sources", async () => { await api(`/company/${cid}/audit`, "POST"); load() })}>Run source audit</button>
    <div>{list.map(b => <button className="b" key={b.id} onClick={() => open(b.id)}>#{b.id} {b.kind} {b.ts}</button>)}</div>
    {cur && <><button className="b" onClick={dl}>⬇ Export .md</button><button className="b" onClick={() => window.print()}>Print / PDF</button>
      <div className="md"><ReactMarkdown remarkPlugins={[remarkGfm]}>{cur.brief.markdown}</ReactMarkdown></div>
      <h3>Action tracking</h3>{cur.actions.map(a => <div key={a.id}><input type="checkbox" defaultChecked={!!a.done} onChange={() => api(`/action/${a.id}/toggle`, "POST")}/> {a.text} <i>({a.owner})</i></div>)}</>}</div>
}
