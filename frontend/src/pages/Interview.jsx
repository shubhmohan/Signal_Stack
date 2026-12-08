import {useState, useEffect, useCallback} from "react"; import {api} from "../api"
export default function Interview({cid, run}) {
  const [d, setD] = useState(null), [a, setA] = useState(""), [edit, setEdit] = useState({})
  const load = useCallback(() => run("Generating next question", async () => setD(await api(`/company/${cid}/interview`))), [cid])
  useEffect(() => { cid && load() }, [cid])
  const send = (idx, answer, skip) => run("Saving answer", async () => { await api(`/company/${cid}/interview/answer`, "POST", {idx, answer, skip}); setA(""); await load() })
  if (!d) return null; const n = d.next, done = d.qa.filter(q => q.answer || q.skipped)
  return <div><h2>AI Interview ({done.length}/10)</h2><p className="sub">Adaptive questions generated from your company and previous answers.</p>
    {done.map(q => <div className="card" key={q.idx}><b>Q{q.idx}. {q.question}</b><br/>
      <textarea defaultValue={q.answer} onChange={e => setEdit({...edit, [q.idx]: e.target.value})}/> {q.skipped ? "(skipped)" : ""}
      <button className="b" onClick={() => send(q.idx, edit[q.idx] ?? q.answer, false)}>Update</button></div>)}
    {n.done ? <p>Interview complete ✓</p> : <div className="card"><b>Q{n.idx}. {n.question}</b> <span className="tag">{n.area}</span><br/>
      <textarea value={a} onChange={e => setA(e.target.value)}/><br/><button className="b p" onClick={() => send(n.idx, a, false)}>Submit answer</button>
      <button className="b" onClick={() => send(n.idx, "", true)}>Skip (confidential)</button></div>}</div>
}
