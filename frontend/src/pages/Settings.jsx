import {useState, useEffect} from "react"; import {api} from "../api"
export default function Settings({cid, run}) {
  const [s, setS] = useState(null), [jobs, setJobs] = useState([])
  const load = async () => { setS(JSON.parse((await api(`/company/${cid}`)).settings)); setJobs(await api(`/company/${cid}/jobs`)) }; useEffect(() => { cid && load() }, [cid])
  if (!s) return null; const set = k => e => setS({...s, [k]: e.target.value})
  return <div><h2>Settings</h2><p className="sub">Briefing schedule, crawl frequency and scheduled-job health.</p>Brief day <input value={s.brief_day} onChange={set("brief_day")} style={{width: 60}}/> time <input value={s.brief_time} onChange={set("brief_time")} style={{width: 70}}/>
    timezone <input value={s.tz} onChange={set("tz")}/> crawl every (h) <input type="number" value={s.crawl_hours} onChange={set("crawl_hours")} style={{width: 60}}/>
    <button className="b" onClick={() => run("Saving", async () => { await api(`/company/${cid}/settings`, "PUT", {...s, crawl_hours: +s.crawl_hours}); load() })}>Save & reschedule</button>
    <h3>Scheduled job log</h3><table><thead><tr><th>When</th><th>Job</th><th>Result</th><th>Note</th></tr></thead><tbody>
      {jobs.map(j => <tr key={j.id}><td>{j.ts}</td><td>{j.job}</td><td>{j.ok ? "✓" : "✗ FAILED"}</td><td>{j.note}</td></tr>)}</tbody></table></div>
}
