import {useState, useEffect} from "react"; import {Search, Layers, CheckCheck, Globe, Brain, FileText, Play, Rocket, Database, Newspaper, Sparkles} from "lucide-react"; import {api, job} from "../api"; import Pretty from "../Pretty"
const STEPS = [["Research website", "research", Search, "Facts vs assumptions"], ["Build Signal Stack", "stack/build", Layers, "Competitors & sources"], ["Approve sources", "sources/approve-all", CheckCheck, "Human-in-the-loop"], ["Crawl sources", "crawl", Globe, "Respects robots.txt"], ["Analyse signals", "analyze", Brain, "Rank & interpret"], ["Generate brief", "brief", FileText, "Monday Morning Brief"]]
export default function Home({cid, run, reload, setCid, goto}) {
  const [n, setN] = useState(""), [u, setU] = useState(""), [st, setSt] = useState(null), [cur, setCur] = useState(-1), [out, setOut] = useState(null)
  const refresh = () => cid && api(`/company/${cid}/stats`).then(setSt); useEffect(() => { refresh() }, [cid])
  const step = async i => { setCur(i); try { const k = STEPS[i][1]; const r = ["crawl", "analyze", "brief"].includes(k) ? await job(cid, k) : await api(`/company/${cid}/${k}`, "POST"); setOut({step: STEPS[i][0], r}) } finally { setCur(-1); refresh() } }
  const all = () => run("Running full pipeline", async () => { for (let i = 0; i < STEPS.length; i++) await step(i); goto("Monday Brief") })
  return <div>
    <div className="hero"><h2>Turn any company into a monitored business</h2><p className="sub" style={{margin:0}}>Research → interview → signal stack → crawl → analysis → Monday Morning Brief. Every claim is traceable to a source.</p></div>
    <div className="card"><b>New company</b><br/><input placeholder="Company name" value={n} onChange={e => setN(e.target.value)}/><input style={{minWidth:280}} placeholder="https://company.com" value={u} onChange={e => setU(e.target.value)}/>
      <button className="b p" disabled={!n || !u} onClick={() => run("Creating company", async () => { const r = await api("/company", "POST", {name: n, url: u}); await reload(); setCid(r.id); setN(""); setU("") })}><Rocket size={15}/>Create</button></div>
    {cid && st && <>
      <h3>Overview</h3><div className="grid">
        {[["Approved sources", st.sources, Database], ["Proposed sources", st.proposed, Layers], ["Records collected", st.records, Newspaper], ["Analysed signals", st.analysed, Sparkles], ["Briefs generated", st.briefs, FileText], ["Interview answers", st.qa + "/10", Brain]].map(([l, v, I]) => <div className="stat" key={l}><I size={46}/><b>{v}</b><span>{l}</span></div>)}</div>
      <h3>Pipeline <button className="b p" style={{marginLeft:12}} onClick={all}><Play size={14}/>Run full pipeline</button><button className="b" onClick={() => goto("AI Interview")}>Start interview →</button></h3>
      <div className="steps">{STEPS.map(([l, , I, d], i) => <button key={l} className={"step " + (cur === i ? "run" : "")} onClick={() => run(l, () => step(i))}><span className="n"><I size={18} color="#06101a"/></span><span>{i + 1}. {l}<small>{d}</small></span></button>)}</div>
      {out && <><h3>Last result — {out.step}</h3><div className="card"><Pretty data={out.r}/></div></>}</>}
  </div>
}
