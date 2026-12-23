import React, {useEffect, useMemo, useState} from "react"
import {createRoot} from "react-dom/client"
import {client, type Profile, type Message, type Detail} from "./api"
import {MailboxControls, InboxActions} from "./MailboxControls"
import "./styles.css"

function App() {
  const [token, setToken] = useState("")
  const [signup, setSignup] = useState(true)
  const [me, setMe] = useState<Profile | null>(null)
  const [items, setItems] = useState<Message[]>([])
  const [selected, setSelected] = useState<Detail | null>(null)
  const [summary, setSummary] = useState<{id:string,text:string} | null>(null)
  const [instructions, setInstructions] = useState("")
  const [active, setActive] = useState(false)
  const [preview, setPreview] = useState("")
  const [error, setError] = useState("")
  const [notice, setNotice] = useState("")
  const [pending, setPending] = useState(0)
  const busy = pending > 0
  const request = useMemo(() => client(token), [token])

  async function run(action: () => Promise<void>) {
    setPending(n => n+1)
    setError("")
    setNotice("")
    try { await action() }
    catch (e) { setError(e instanceof Error ? e.message : "Please try again.") }
    finally { setPending(n => n-1) }
  }

  async function refresh() {
    const [user, messages] = await Promise.all([
      request<Profile>("me"), request<Message[]>("messages")
    ])
    setSelected(null)
    if (!user.mailbox) { setPreview(""); setSummary(null) }
    setMe(user)
    setActive(Boolean(user.enabled))
    setInstructions(user.instructions)
    setItems(messages)
  }
  useEffect(() => { if (token) void run(refresh) }, [token])

  function clearSession() {
    setToken("")
    setSummary(null)
    setItems([])
    setSelected(null)
    setPreview("")
    setInstructions("")
    setMe(null)
    setActive(false)
  }
  const dirty = me && (Boolean(me.enabled) !== active || instructions !== me.instructions)
  return <>
    <header>
      <strong><span aria-hidden="true">↩</span> ReplyFlow</strong>
      {token && <button className="plain" disabled={busy} onClick={() => run(async () => {
        try { await request("logout", "POST") } finally { clearSession() }
      })}>Sign out</button>}
    </header>
    <main>
      {error && <p role="alert">{error}</p>}
      {!token ? <form className="login panel" onSubmit={event => {
        event.preventDefault()
        const data = Object.fromEntries(new FormData(event.currentTarget))
        void run(async () => {
          const result = await request<{token: string}>(signup ? "register" : "login", "POST", data)
          setToken(result.token)
        })
      }}>
        <h1>{signup ? "Create your account" : "Welcome back"}</h1>
        <p>Use a fictional .example address and a test password for this offline exercise.</p>
        <label>Email<input name="address" type="email" placeholder="jo@lumen.example" required /></label>
        <label>Password<input name="password" type="password" minLength={12} maxLength={128}
          autoComplete={signup ? "new-password" : "current-password"} placeholder="At least 12 characters" required /></label>
        <button disabled={busy}>{signup ? "Create account" : "Sign in"}</button>
        <button type="button" className="plain" disabled={busy} onClick={() => {setSignup(!signup); setError("")}}>
          {signup ? "I already have an account" : "Create an account"}
        </button>
      </form> : me ? <>
        <div className="bar"><h1>Personal assistant</h1><span className="tag">{me.enabled ? "Assistant on" : "Paused"}</span></div>
        <div className="grid">
          <section className="panel">
            <h2>Outlook mailbox</h2>
            <p>{me.mailbox || me.address}</p>
            {(!me.mailbox || me.grant_status === "reconnect") ? <button disabled={busy} onClick={() => run(async () => {
              const pending = await request<{state:string}>("connect", "POST")
              await request("consent", "POST", pending)
              await refresh()
            })}>Connect Outlook · simulation</button> : <>
              <label className="toggle"><input type="checkbox" checked={active}
                onChange={e => setActive(e.target.checked)} /> Process new mail</label>
              <label>Reply instructions<textarea rows={5} maxLength={2000} value={instructions}
                onChange={e => setInstructions(e.target.value)} placeholder="Be concise and sign off with my first name." /></label>
              <button disabled={busy || !dirty} onClick={() => run(async () => {
                await request("preferences", "PUT", {enabled: active, instructions})
                await refresh()
                setPreview("")
                setNotice("Settings saved.")
              })}>Save changes</button>
              <span role="status">{notice}</span>
              <MailboxControls request={request} run={run} busy={busy}
                instructions={instructions} choose={setInstructions} refresh={refresh} />
              <hr/>
              <h2>Preview a reply</h2>
              <p>Preview uses saved instructions and a recorded model response. Nothing is sent.</p>
              <form onSubmit={event => {
                event.preventDefault()
                const data = Object.fromEntries(new FormData(event.currentTarget))
                void run(async () => setPreview((await request<{text:string}>("preview","POST",data)).text))
              }}>
                <input aria-label="Subject" name="subject" placeholder="Subject" maxLength={250} />
                <textarea aria-label="Sample message" required name="body" rows={3} maxLength={16000} placeholder="Sample message" />
                <button disabled={busy || !!dirty}>Preview</button>
              </form>
              {preview && <blockquote>{preview}</blockquote>}
            </>}
          </section>
          <section className="panel">
            {me.mailbox && <InboxActions request={request} run={run} busy={busy}
              show={rows => {setItems(rows); setSelected(null)}} />}
            {!items.length && <p>New messages and replies will appear here.</p>}
            {items.map(item => <article key={item.id}>
              <button className="row" disabled={busy} aria-expanded={item.id === selected?.id} onClick={() => run(async () =>
                setSelected(selected?.id === item.id ? null : await request<Detail>("messages/" + item.id)))}>
                <b>{item.subject || "(No subject)"}</b>
                <small>{item.sender} · {item.replies} {item.replies === 1 ? "reply" : "replies"}</small>
              </button>
              {item.id === selected?.id && <>
                <p>{selected.body}</p>
                <button className="plain" disabled={busy} onClick={() => run(async () => {
                  const result = await request<{summary:string}>("messages/" + item.id + "/summary","POST")
                  setSummary({id:item.id, text:result.summary})
                })}>Summarise thread</button>
                {summary?.id === item.id && <blockquote><small>Thread summary</small>{summary.text}</blockquote>}
                {selected.replies.map((reply, i) => <blockquote key={i}>
                  <small>To {reply.destination} · {reply.status}</small>{reply.content}
                </blockquote>)}
              </>}
            </article>)}
          </section>
        </div>
      </> : <p role="status">Loading mailbox…</p>}
    </main>
  </>
}

createRoot(document.getElementById("root")!).render(<App />)
