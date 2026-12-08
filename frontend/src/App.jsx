import {useState, useEffect, useCallback} from "react"
import {Radar, Home as HomeI, MessagesSquare, UserRound, Layers, Rss, FileText, Settings as SetI, Loader2} from "lucide-react"
import {api} from "./api"
import Home from "./pages/Home"; import Interview from "./pages/Interview"; import Profile from "./pages/Profile"
import Stack from "./pages/Stack"; import Feed from "./pages/Feed"; import Brief from "./pages/Brief"; import Settings from "./pages/Settings"
const TABS = [["Overview", Home, HomeI], ["AI Interview", Interview, MessagesSquare], ["Intelligence Profile", Profile, UserRound], ["Signal Stack", Stack, Layers], ["Intelligence Feed", Feed, Rss], ["Monday Brief", Brief, FileText], ["Settings", Settings, SetI]]
export default function App() {
  const [tab, setTab] = useState(0), [cos, setCos] = useState([]), [cid, setCid] = useState(null), [busy, setBusy] = useState(""), [err, setErr] = useState(""), [llm, setLlm] = useState(null), [prog, setProg] = useState("")
  const load = useCallback(async () => { const l = await api("/companies"); setCos(l); setCid(c => c ?? l[0]?.id ?? null); return l }, [])
  useEffect(() => { load(); api("/health").then(setLlm).catch(() => {}) }, [load])
  useEffect(() => { if (!busy || !cid) { setProg(""); return } const t = setInterval(() => api(`/company/${cid}/progress`).then(p => setProg(p.running ? p.msg : "")).catch(() => {}), 1500); return () => clearInterval(t) }, [busy, cid])
  const run = async (label, fn) => { setBusy(label); setErr(""); try { return await fn() } catch (e) { setErr(e.message) } finally { setBusy("") } }
  const Page = TABS[tab][1]
  return <div className="app"><nav>
    <div className="logo"><i><Radar size={19}/></i>Signal Stack</div>
    {cos.length > 0 && <select value={cid ?? ""} onChange={e => setCid(+e.target.value)}>{cos.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select>}
    {TABS.map(([n, , I], i) => <button key={n} className={"tab " + (i === tab ? "on" : "")} onClick={() => setTab(i)}><I size={17}/>{n}</button>)}
    {llm && <div className="chip"><span className={"dot " + (llm.provider !== "ollama" && llm.key_set ? "ok" : "")}/>{llm.provider !== "ollama" && llm.key_set ? `${llm.provider} · ${llm.model}` : "LLM not configured (.env)"}</div>}
  </nav>
  <main>{busy && <div className="status"><span className="spin"/>{busy}…{prog && <b> {prog}</b>}</div>}{err && <div className="status err">⚠ {err}</div>}
    <Page key={tab + "-" + cid} cid={cid} run={run} reload={load} goto={n => setTab(TABS.findIndex(t => t[0] === n))} setCid={setCid}/></main></div>
}
