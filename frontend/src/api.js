export async function api(path, method = "GET", body) {
  const r = await fetch("/api" + path, {method, headers: {"Content-Type": "application/json"}, body: body ? JSON.stringify(body) : undefined})
  if (!r.ok) { const t = await r.text(); let m = t; try { m = JSON.parse(t).detail || t } catch {} ; throw new Error(m.slice(0, 400)) }
  return r.json()
}
// Start a long background job (crawl / analyze / brief) and wait for it, polling progress
export async function job(cid, step, q = "") {
  await api(`/company/${cid}/${step}${q}`, "POST")
  for (;;) {
    await new Promise(s => setTimeout(s, 1500))
    const p = await api(`/company/${cid}/progress`)
    if (!p.running) { if (p.error) throw new Error(p.error); return p.result }
  }
}
