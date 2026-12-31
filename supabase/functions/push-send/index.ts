// إرسال إشعارات الموبايل: يقرا الطابور ويبعت Web Push لكل مشترك
import webpush from 'npm:web-push@3.6.7'

const SB_URL = Deno.env.get('SB_URL') || ''
const SB_KEY = Deno.env.get('SB_KEY') || ''
const VAPID_PUBLIC = Deno.env.get('VAPID_PUBLIC') || ''
const VAPID_PRIVATE = Deno.env.get('VAPID_PRIVATE') || ''
const VAPID_SUBJECT = Deno.env.get('VAPID_SUBJECT') || 'mailto:roomservice@example.com'
const PUSH_TOKEN = Deno.env.get('PUSH_TOKEN') || ''
const TEAM = Deno.env.get('PUSH_TEAM') || 'room-service'

webpush.setVapidDetails(VAPID_SUBJECT, VAPID_PUBLIC, VAPID_PRIVATE)

const H = { apikey: SB_KEY, Authorization: 'Bearer ' + SB_KEY, 'Content-Type': 'application/json' }

async function rest(path: string, init: RequestInit = {}) {
  const r = await fetch(SB_URL + '/rest/v1/' + path, { ...init, headers: { ...H, ...(init.headers || {}) } })
  if (!r.ok) throw new Error('rest ' + r.status + ' ' + (await r.text()).slice(0, 200))
  const t = await r.text()
  return t ? JSON.parse(t) : null
}

Deno.serve(async (req) => {
  if (PUSH_TOKEN && req.headers.get('x-push-token') !== PUSH_TOKEN) {
    return new Response(JSON.stringify({ ok: false, error: 'forbidden' }), { status: 403 })
  }
  const out: any = { ok: true, queue: 0, sent: 0, failed: 0, pruned: 0 }
  try {
    const pending = await rest(`push_queue?team_id=eq.${TEAM}&sent_at=is.null&order=id.asc&limit=20&select=*`)
    out.queue = pending.length
    for (const q of pending) {
      let subs = await rest(`push_subs?team_id=eq.${TEAM}&gone_at=is.null&select=endpoint,p256dh,auth,emp_id`)
      if (q.emp_id) subs = subs.filter((s: any) => s.emp_id === q.emp_id)
      const receipt = `${SB_URL}/rest/v1/rpc/app_push_receipt?apikey=${encodeURIComponent(SB_KEY)}`
      let ok = 0, bad = 0
      for (const s of subs) {
        const sub = { endpoint: s.endpoint, keys: { p256dh: s.p256dh, auth: s.auth } }
        const payload = JSON.stringify({
          title: q.title,
          body: q.body || '',
          tag: 'q' + q.id,
          url: './',
          receipt: { url: receipt, team: TEAM }
        })
        try {
          await webpush.sendNotification(sub, payload, { TTL: 3600, urgency: 'high' })
          ok++
          await rest(`push_subs?endpoint=eq.${encodeURIComponent(s.endpoint)}`, { method: 'PATCH', body: JSON.stringify({ last_ok_at: new Date().toISOString() }) })
        } catch (e: any) {
          bad++
          const code = e && e.statusCode
          if (code === 404 || code === 410) {
            out.pruned++
            await rest(`push_subs?endpoint=eq.${encodeURIComponent(s.endpoint)}`, { method: 'PATCH', body: JSON.stringify({ gone_at: new Date().toISOString() }) })
          }
        }
      }
      out.sent += ok; out.failed += bad
      await rest(`push_queue?id=eq.${q.id}`, {
        method: 'PATCH',
        body: JSON.stringify({ sent_at: new Date().toISOString(), sent_ok: ok, sent_fail: bad, result: `${ok}/${subs.length}` })
      })
    }
  } catch (e: any) {
    out.ok = false
    out.error = String(e && e.message ? e.message : e)
  }
  return new Response(JSON.stringify(out), { headers: { 'Content-Type': 'application/json' } })
})
