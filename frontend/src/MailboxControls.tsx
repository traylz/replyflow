import React, {useEffect, useState} from "react"
import {client, type Message} from "./api"

type Rules = {delivery: "auto" | "review", keep_days: number, muted: string[], signoff: string}
type Draft = {id: string, sender: string, subject: string, proposed: string, valid_until: number}
type Template = {id: string, label: string, instructions: string}
type Page = {items: Message[], next: string | null}
type Props = {
  request: ReturnType<typeof client>
  busy: boolean
  run: (job: () => Promise<void>) => Promise<void>
  instructions: string
  choose: (instructions: string) => void
  refresh: () => Promise<void>
}

export function MailboxControls({request, busy, run, instructions, choose, refresh}: Props) {
  const [rules, setRules] = useState<Rules | null>(null)
  const [templates, setTemplates] = useState<Template[]>([])
  const [muted, setMuted] = useState("")
  const [label, setLabel] = useState("")
  const [confirm, setConfirm] = useState(false)
  const [saved, setSaved] = useState("")

  function display(next: Rules) {
    setRules(next)
    setMuted(next.muted.join("\n"))
  }

  useEffect(() => {
    void run(async () => {
      const [options, library] = await Promise.all([
        request<Rules>("rules"), request<Template[]>("templates")
      ])
      display(options)
      setTemplates(library)
    })
  }, [request])

  if (!rules) return <p>Loading delivery settings…</p>
  return <>
    <details>
      <summary>Delivery and retention</summary>
      <form onChange={() => setSaved("")} onSubmit={event => {
        event.preventDefault()
        const next = {...rules, muted: muted.split("\n").map(s => s.trim()).filter(Boolean)}
        void run(async () => {
          display(await request<Rules>("rules", "PUT", next))
          setSaved("Delivery settings saved.")
        })
      }}>
        <label>When replies are enabled
          <select value={rules.delivery} onChange={event => setRules({...rules,
            delivery: event.target.value === "auto" ? "auto" : "review"})}>
            <option value="auto">Reply automatically</option>
            <option value="review">Ask me to review each reply</option>
          </select>
        </label>
        <label>Sign-off<input value={rules.signoff} maxLength={120}
          onChange={e => setRules({...rules, signoff: e.target.value})} /></label>
        <label>Muted senders, one address per line
          <textarea rows={3} value={muted} onChange={e => setMuted(e.target.value)} />
        </label>
        <label>Keep mail for this many days
          <input required type="number" min={7} max={90} value={rules.keep_days || ""}
            onChange={e => setRules({...rules, keep_days: Number(e.target.value)})} />
        </label>
        <button disabled={busy}>Save delivery settings</button>
        <small role="status">{saved}</small>
      </form>
    </details>
    <details>
      <summary>Instruction templates</summary>
      <p>Choose a template to copy it into your instructions. Save changes to apply it.</p>
      {templates.map(t => <button type="button" key={t.id} className="plain"
        disabled={busy} onClick={() => choose(t.instructions)}>{t.label}</button>)}
      <form onSubmit={e => {
        e.preventDefault()
        void run(async () => {
          setTemplates(await request<Template[]>("templates", "POST", {label, instructions}))
          setLabel("")
        })
      }}>
        <input required aria-label="Save template as" placeholder="Template name"
          value={label} maxLength={60} onChange={e => setLabel(e.target.value)} />
        <button disabled={busy || !instructions.trim()}>Save current instructions</button>
      </form>
      <p>Import a sample pack</p>
      {["starter","studio"].map(catalogue => <button className="plain" disabled={busy}
        key={catalogue} onClick={() => run(async () => {
          setTemplates(await request<Template[]>("templates/import","POST",{catalogue}))
        })}>{catalogue === "starter" ? "Essentials" : "Studio"}</button>)}
    </details>
    <details>
      <summary>Mailbox connection</summary>
      <p>Disconnecting removes local messages, draft replies and reply history. Your templates stay here.</p>
      <label className="toggle"><input type="checkbox" checked={confirm}
        onChange={e => setConfirm(e.target.checked)} /> Remove my local mail</label>
      <button disabled={busy || !confirm} onClick={() => run(async () => {
        await request("connection","DELETE")
        await refresh()
      })}>Disconnect</button>
    </details>
  </>
}

export function InboxActions({request, run, busy, show}: Pick<Props,"request"|"run"|"busy"> &
  {show: (items: Message[]) => void}) {
  const [drafts, setDrafts] = useState<Draft[]>([])
  const [query, setQuery] = useState("")
  const [after, setAfter] = useState<string | null>(null)
  const [loaded, setLoaded] = useState<Message[]>([])
  async function read(more: boolean) {
    const params = new URLSearchParams({q: query})
    if (more && after) params.set("after",after)
    const [pending,page] = await Promise.all([
      request<Draft[]>("drafts"), request<Page>("find?" + params.toString())
    ])
    const list = more ? loaded.concat(page.items) : page.items
    setDrafts(pending)
    setLoaded(list)
    show(list)
    setAfter(page.next)
  }
  useEffect(() => { void run(() => read(false)) }, [request])
  return <>
    {drafts.length > 0 && <h2>Needs review</h2>}
    {drafts.map(draft => <article key={draft.id}>
      <h3>{draft.subject}</h3>
      <small>To {draft.sender} · expires {new Date(draft.valid_until*1000).toLocaleDateString()}</small>
      <blockquote>{draft.proposed}</blockquote>
      {["approve","dismiss"].map(action => <button disabled={busy} key={action}
        className={action === "approve" ? "" : "plain"} onClick={() => run(async () => {
          await request("drafts/" + draft.id,"POST",{action})
          await read(false)
        })}>{action === "approve" ? "Approve simulated reply" : "Dismiss"}</button>)}
    </article>)}
    <div className="bar"><h2>Recent mail</h2>
      <button className="plain" disabled={busy} onClick={() => run(async () => {
        await request("sync","POST")
        await read(false)
      })}>Sync sample mail</button>
    </div>
    <form className="bar" onSubmit={e => { e.preventDefault(); void run(() => read(false)) }}>
      <input aria-label="Search mail" type="search" placeholder="Sender or subject" value={query}
        maxLength={120} onChange={e => {setQuery(e.target.value);setAfter(null)}} />
      <button disabled={busy}>{query ? "Search" : "Refresh"}</button>
    </form>
    {after && <button className="plain" disabled={busy} onClick={() => run(() => read(true))}>Load more</button>}
  </>
}
