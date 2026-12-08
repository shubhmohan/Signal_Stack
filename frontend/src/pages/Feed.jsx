import {useState, useEffect} from "react"; import {api} from "../api"
export default function Feed({cid}) {
  const [f, setF] = useState({category: "", min_score: 0, verified: "", entity: "", since: ""}), [items, setItems] = useState([])
  useEffect(() => { cid && api(`/company/${cid}/feed?` + new URLSearchParams(f)).then(setItems) }, [cid, f])
  const set = k => e => setF({...f, [k]: e.target.value})
  return <div><h2>Intelligence Feed</h2><p className="sub">Every development with evidence, interpretation and ranking rationale.</p>
    <select onChange={set("category")}><option value="">all categories</option>{["Customers", "Competitors", "Market", "Internal"].map(x => <option key={x}>{x}</option>)}</select>
    <select onChange={set("verified")}><option value="">any verification</option><option>verified</option><option>unverified</option><option>rumour</option></select>
    min score <input type="number" step=".1" value={f.min_score} onChange={set("min_score")} style={{width: 70}}/> competitor <input onChange={set("entity")} style={{width: 120}}/> since <input type="date" onChange={set("since")}/>
    {items.map(r => <div key={r.id} className={"card feed " + (r.a.type || "")}><span className={"tag " + r.category}>{r.category}</span><span className="tag">score {r.score.toFixed(2)}<span className="bar"><i style={{width: Math.min(100, r.score * 100) + "%"}}/></span></span><span className="tag">{r.a.type || "unanalysed"}</span><span className="tag">{r.a.verified}</span><br/>
      <a href={r.url} target="_blank">{r.title}</a><br/><small>{r.sname} · {r.published || r.discovered}</small>
      {r.a.why_it_matters && <p><b>Interpretation:</b> {r.a.why_it_matters}<br/><small>{r.a.why_ranked}</small></p>}</div>)}
    {!items.length && <p>No items yet — crawl and analyse first.</p>}</div>
}
