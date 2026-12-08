import {useState} from "react"; import {api} from "../api"
const STEPS = [["Research website", "research"], ["Build Signal Stack", "stack/build"], ["Approve all proposed", "sources/approve-all"], ["Crawl sources", "crawl"], ["Analyse", "analyze"], ["Generate brief", "brief"]]
export default function Setup({cid, run, reload, setCid, goto}) {
  const [n, setN] = useState(""), [u, setU] = useState(""), [out, setOut] = useState(null)
  return <div><h2>Company Setup</h2>
    <input placeholder="Company name" value={n} onChange={e => setN(e.target.value)}/><input placeholder="https://…" value={u} onChange={e => setU(e.target.value)}/>
    <button className="b" onClick={() => run("Creating", async () => { const r = await api("/company", "POST", {name: n, url: u}); await reload(); setCid(r.id) })}>Create</button>
    <h3>Pipeline for selected company</h3>
    {STEPS.map(([l, p], i) => <button className="b" key={p} disabled={!cid} onClick={() => run(l, async () => setOut(await api(`/company/${cid}/${p}`, "POST")))}>{i + 1}. {l}</button>)}
    <button className="b" onClick={() => goto("Interview")}>Interview →</button>
    {out && <pre>{JSON.stringify(out, null, 1)}</pre>}</div>
}
