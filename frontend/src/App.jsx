import { useEffect, useMemo, useState } from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, LineChart, Line, CartesianGrid } from "recharts";
import { api, tryApi } from "./api";
import { demoTickets, demoCustomers, demoDocs, demoResolve } from "./demo";

const NAV = ["Overview","AI Workspace","Tickets","Customers","Knowledge Base","Approvals","Analytics","Audit Logs","Settings"];
const COLORS = ["#8b5cf6","#38bdf8","#f472b6","#34d399","#fbbf24","#f87171"];

export default function App() {
  const [user, setUser] = useState(() => JSON.parse(localStorage.getItem("cp_user") || "null"));
  const [page, setPage] = useState("Overview");
  const [live, setLive] = useState(false);
  const [tickets, setTickets] = useState(demoTickets);
  const [customers, setCustomers] = useState(demoCustomers);
  const [docs, setDocs] = useState(demoDocs);
  const [approvals, setApprovals] = useState([]);
  const [audit, setAudit] = useState([]);
  const [overview, setOverview] = useState(null);
  const [notice, setNotice] = useState("");

  async function load() {
    const t = await tryApi(() => api.get("/api/tickets"), {items: demoTickets});
    setTickets(t.data.items || demoTickets); setLive(t.live);
    const c = await tryApi(() => api.get("/api/customers"), demoCustomers); setCustomers(c.data);
    const d = await tryApi(() => api.get("/api/knowledge/documents"), demoDocs); setDocs(d.data);
    const a = await tryApi(() => api.get("/api/approvals"), []); setApprovals(a.data);
    const l = await tryApi(() => api.get("/api/audit-logs"), []); setAudit(l.data);
    const o = await tryApi(() => api.get("/api/analytics/overview"), null); setOverview(o.data);
  }
  useEffect(() => { if (user) load(); }, [user]);

  if (!user) return <Auth onDone={(u) => setUser(u)} />;
  const stats = overview || {
    total_tickets: tickets.length,
    open_tickets: tickets.filter(t => ["open","in_progress"].includes(t.status)).length,
    resolved_tickets: tickets.filter(t => t.status === "resolved").length,
    pending_approvals: approvals.filter(a => a.approval_status === "pending").length,
    ai_resolution_rate: tickets.length ? Math.round(100*tickets.filter(t=>t.status==="resolved").length/tickets.length) : 0,
  };
  return (
    <div className="shell">
      <aside>
        <div className="brand"><span>◈</span><div><b>ClientPilot AI</b><small>Customer operations suite</small></div></div>
        <nav>{NAV.map(n => <button key={n} className={page===n?"on":""} onClick={() => setPage(n)}>{n}
          {n==="Approvals" && stats.pending_approvals>0 && <em>{stats.pending_approvals}</em>}</button>)}</nav>
        <div className="sidefoot">
          <p className={live ? "live" : "demo"}>{live ? "● Backend connected" : "● Demo mode (backend offline)"}</p>
          <p>{user.name}<br/><small>{user.role}</small></p>
          <button className="ghost" onClick={() => {localStorage.clear(); setUser(null);}}>Log out</button>
        </div>
      </aside>
      <main>
        <header><div><h1>{page}</h1><p>Agentic customer operations & incident resolution</p></div>
          <button className="primary" onClick={() => setPage("AI Workspace")}>+ New AI investigation</button></header>
        {notice && <div className="notice" onClick={() => setNotice("")}>{notice}</div>}
        {page === "Overview" && <Overview stats={stats} tickets={tickets} audit={audit} go={setPage} />}
        {page === "AI Workspace" && <Workspace customers={customers} reload={load} setNotice={setNotice} />}
        {page === "Tickets" && <Tickets tickets={tickets} customers={customers} reload={load} setNotice={setNotice} />}
        {page === "Customers" && <Customers customers={customers} reload={load} setNotice={setNotice} />}
        {page === "Knowledge Base" && <Knowledge docs={docs} reload={load} setNotice={setNotice} />}
        {page === "Approvals" && <Approvals approvals={approvals} reload={load} setNotice={setNotice} />}
        {page === "Analytics" && <Analytics tickets={tickets} stats={stats} />}
        {page === "Audit Logs" && <Audit audit={audit} />}
        {page === "Settings" && <Settings live={live} user={user} />}
      </main>
    </div>
  );
}

function Auth({ onDone }) {
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({name:"", email:"admin@clientpilot.ai", password:"admin123"});
  const [error, setError] = useState("");
  async function submit(e) {
    e.preventDefault(); setError("");
    try {
      const r = await api.post(mode === "login" ? "/api/auth/login" : "/api/auth/register", form);
      localStorage.setItem("cp_token", r.data.token);
      localStorage.setItem("cp_user", JSON.stringify(r.data.user));
      onDone(r.data.user);
    } catch {
      if (mode === "login" && form.email === "admin@clientpilot.ai") {
        const u = {name:"Shashwathi B", email:form.email, role:"admin"};
        localStorage.setItem("cp_user", JSON.stringify(u)); onDone(u);
      } else setError("Could not sign in. Start the backend, or use the demo admin login.");
    }
  }
  return <div className="auth"><form onSubmit={submit}>
    <div className="brand big"><span>◈</span><div><b>ClientPilot AI</b><small>Agentic customer operations</small></div></div>
    <h2>{mode === "login" ? "Welcome back" : "Create account"}</h2>
    {mode === "register" && <input placeholder="Full name" value={form.name} onChange={e=>setForm({...form,name:e.target.value})} required />}
    <input placeholder="Email" value={form.email} onChange={e=>setForm({...form,email:e.target.value})} required />
    <input type="password" placeholder="Password" value={form.password} onChange={e=>setForm({...form,password:e.target.value})} required />
    {error && <p className="error">{error}</p>}
    <button className="primary wide">{mode === "login" ? "Sign in" : "Register"}</button>
    <p className="hint">Demo admin: admin@clientpilot.ai / admin123</p>
    <button type="button" className="link" onClick={() => setMode(mode==="login"?"register":"login")}>
      {mode==="login" ? "New here? Register" : "Already registered? Sign in"}</button>
  </form></div>;
}

function Kpi({label, value, sub}) { return <div className="card kpi"><small>{label}</small><b>{value}</b><span>{sub}</span></div>; }

function Overview({stats, tickets, audit, go}) {
  const byCat = useMemo(() => Object.entries(tickets.reduce((a,t)=>(a[t.category]=(a[t.category]||0)+1,a),{}))
    .map(([name,value]) => ({name: name.replaceAll("_"," "), value})), [tickets]);
  const trend = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"].map((d,i)=>({day:d, handled: 4+i*2+(i%3), resolved: 3+i*2}));
  return <>
    <div className="grid kpis">
      <Kpi label="Total tickets" value={stats.total_tickets} sub="all time" />
      <Kpi label="Open tickets" value={stats.open_tickets} sub="needs attention" />
      <Kpi label="Resolved" value={stats.resolved_tickets} sub="closed by AI + team" />
      <Kpi label="Pending approvals" value={stats.pending_approvals} sub="human decision needed" />
      <Kpi label="AI resolution rate" value={`${stats.ai_resolution_rate}%`} sub="resolved / total" />
    </div>
    <div className="grid two">
      <div className="card"><h3>AI-managed conversations</h3>
        <ResponsiveContainer width="100%" height={230}><LineChart data={trend}>
          <CartesianGrid stroke="#26304d" /><XAxis dataKey="day" stroke="#94a3c8" /><YAxis stroke="#94a3c8" />
          <Tooltip contentStyle={{background:"#111a30",border:"1px solid #2b3a5f"}} />
          <Line type="monotone" dataKey="handled" stroke="#a78bfa" strokeWidth={3} />
          <Line type="monotone" dataKey="resolved" stroke="#38bdf8" strokeWidth={3} />
        </LineChart></ResponsiveContainer></div>
      <div className="card"><h3>Issues by category</h3>
        <ResponsiveContainer width="100%" height={230}><PieChart>
          <Pie data={byCat} dataKey="value" nameKey="name" innerRadius={55} outerRadius={88} paddingAngle={3}>
            {byCat.map((_,i)=><Cell key={i} fill={COLORS[i%COLORS.length]} />)}</Pie>
          <Tooltip contentStyle={{background:"#111a30",border:"1px solid #2b3a5f"}} /></PieChart></ResponsiveContainer>
        <div className="legend">{byCat.map((c,i)=><span key={c.name}><i style={{background:COLORS[i%COLORS.length]}} />{c.name} · {c.value}</span>)}</div></div>
    </div>
    <div className="grid two">
      <div className="card"><h3>Recent customer issues</h3><TicketTable tickets={tickets.slice(0,5)} /></div>
      <div className="card"><h3>Recent audit events</h3>
        {audit.length ? audit.slice(0,6).map(a=><p key={a.log_id} className="row"><span>{a.action}</span><small>{a.resource}</small></p>)
          : <p className="muted">Audit events appear here once the backend is connected. <button className="link" onClick={()=>go("AI Workspace")}>Run an investigation →</button></p>}
      </div>
    </div></>;
}

function Badge({v}) { return <span className={`badge ${v}`}>{String(v).replaceAll("_"," ")}</span>; }
function TicketTable({tickets, onPick}) {
  if (!tickets.length) return <p className="muted">No tickets yet.</p>;
  return <table><thead><tr><th>Ticket</th><th>Subject</th><th>Category</th><th>Priority</th><th>Status</th></tr></thead>
    <tbody>{tickets.map(t=><tr key={t.ticket_id} onClick={()=>onPick&&onPick(t)} className={onPick?"click":""}>
      <td>{t.ticket_id}</td><td>{t.subject}</td><td><Badge v={t.category}/></td><td><Badge v={t.priority}/></td><td><Badge v={t.status}/></td></tr>)}</tbody></table>;
}

function Workspace({customers, reload, setNotice}) {
  const [complaint, setComplaint] = useState("I ordered a laptop five days ago, order ORD-1001, but it has not arrived. I want to know the status.");
  const [customer, setCustomer] = useState("cust-1001");
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  async function run() {
    setBusy(true);
    const r = await tryApi(() => api.post("/api/ai/resolve", {complaint, customer_id: customer}),
                           () => demoResolve(complaint));
    setResult({...r.data, live: r.live}); setBusy(false); reload();
    setNotice(r.live ? "AI workflow completed and ticket created." : "Demo workflow completed (backend offline).");
  }
  return <div className="grid two wide-left">
    <div className="card"><h3>Customer complaint</h3>
      <label>Customer<select value={customer} onChange={e=>setCustomer(e.target.value)}>
        {customers.map(c=><option key={c.customer_id} value={c.customer_id}>{c.name} ({c.customer_id})</option>)}</select></label>
      <textarea rows={6} value={complaint} onChange={e=>setComplaint(e.target.value)} />
      <div className="chips">
        {["I want a refund for order ORD-1002, please return my money.",
          "Money was debited for ORD-1003 but my order is not confirmed.",
          "My headphones arrived damaged and one earbud is not working."].map(s=>
          <button key={s} className="chip" onClick={()=>setComplaint(s)}>{s.slice(0,42)}…</button>)}
      </div>
      <button className="primary wide" disabled={busy} onClick={run}>{busy ? "Agents working…" : "▶ Run AI investigation"}</button>
    </div>
    <div className="card"><h3>Agent execution {result && <small>· {result.execution_id} {result.live ? "" : "(demo)"}</small>}</h3>
      {!result ? <p className="muted">Submit a complaint and watch Classification → Retrieval → Investigation → Resolution → Action run with a traceable execution ID.</p> : <>
        <div className="steps">{result.steps.map((s,i)=><div key={i} className="step"><b>{i+1}</b><span>{s.agent}</span><Badge v={s.status}/></div>)}</div>
        <h4>Classification</h4><p><Badge v={result.classification.category}/> <Badge v={result.classification.priority}/>
          <span className="muted"> confidence {result.classification.confidence} · {result.classification.provider} · order {result.classification.entities?.order_id || "—"}</span></p>
        <h4>Policy sources (RAG)</h4>{result.policies.map(p=><p key={p.source} className="source"><b>{p.title}</b> <small>{p.source}</small><br/>{p.excerpt}</p>)}
        <h4>Investigation</h4><p className="muted">Order {result.investigation.order?.order_id} · {result.investigation.order?.product} ·
          payment {result.investigation.order?.payment_status} · delivery {result.investigation.tracking?.status} ·
          ETA {result.investigation.tracking?.expected_delivery}</p>
        <h4>Resolution {result.resolution.requires_approval && <Badge v="pending_approval"/>}</h4>
        <p className="resolution">{result.resolution.resolution}</p>
        <p className="muted">Action: {result.resolution.recommended_action} · confidence {result.resolution.confidence} ·
          ticket {result.ticket.ticket_id} ({result.ticket.status})</p>
      </>}
    </div></div>;
}

function Tickets({tickets, customers, reload, setNotice}) {
  const [form, setForm] = useState({customer_id:"cust-1001", subject:"", description:""});
  const [picked, setPicked] = useState(null);
  async function create(e) { e.preventDefault();
    const r = await tryApi(() => api.post("/api/tickets", form), null);
    setNotice(r.live ? "Ticket created." : "Backend offline — ticket not saved (demo mode)."); reload(); }
  async function setStatus(t, status) {
    const r = await tryApi(() => api.put(`/api/tickets/${t.ticket_id}`, {status}), null);
    setNotice(r.live ? `Ticket ${status}.` : "Backend offline — change not saved."); reload(); }
  return <><div className="card"><h3>Support tickets</h3><TicketTable tickets={tickets} onPick={setPicked} /></div>
    <div className="grid two">
      <form className="card" onSubmit={create}><h3>Create ticket</h3>
        <select value={form.customer_id} onChange={e=>setForm({...form,customer_id:e.target.value})}>
          {customers.map(c=><option key={c.customer_id} value={c.customer_id}>{c.name}</option>)}</select>
        <input placeholder="Subject" required value={form.subject} onChange={e=>setForm({...form,subject:e.target.value})} />
        <textarea placeholder="Description" required value={form.description} onChange={e=>setForm({...form,description:e.target.value})} />
        <button className="primary">Create ticket</button></form>
      <div className="card"><h3>Ticket details</h3>
        {picked ? <><p><b>{picked.ticket_id}</b> — {picked.subject}</p><p className="muted">{picked.description}</p>
          <p><Badge v={picked.category}/> <Badge v={picked.priority}/> <Badge v={picked.status}/></p>
          {picked.resolution && <p className="resolution">{picked.resolution}</p>}
          <div className="chips">{["in_progress","resolved","open"].map(s=>
            <button key={s} className="chip" onClick={()=>setStatus(picked,s)}>Mark {s.replace("_"," ")}</button>)}</div></>
        : <p className="muted">Select a ticket row to see details and update its status.</p>}</div>
    </div></>;
}

function Customers({customers, reload, setNotice}) {
  const [form, setForm] = useState({name:"",email:"",phone:""});
  async function create(e){e.preventDefault();
    const r = await tryApi(()=>api.post("/api/customers",form),null);
    setNotice(r.live?"Customer added.":"Backend offline — customer not saved."); reload();}
  return <><div className="card"><h3>Customers</h3><table><thead><tr><th>ID</th><th>Name</th><th>Email</th><th>Phone</th></tr></thead>
    <tbody>{customers.map(c=><tr key={c.customer_id}><td>{c.customer_id}</td><td>{c.name}</td><td>{c.email}</td><td>{c.phone}</td></tr>)}</tbody></table></div>
    <form className="card inline" onSubmit={create}><h3>Add customer</h3>
      <input placeholder="Name" required value={form.name} onChange={e=>setForm({...form,name:e.target.value})} />
      <input placeholder="Email" required value={form.email} onChange={e=>setForm({...form,email:e.target.value})} />
      <input placeholder="Phone" value={form.phone} onChange={e=>setForm({...form,phone:e.target.value})} />
      <button className="primary">Add</button></form></>;
}

function Knowledge({docs, reload, setNotice}) {
  const [query, setQuery] = useState("delivery delayed refund");
  const [results, setResults] = useState([]);
  async function search() {
    const r = await tryApi(()=>api.post("/api/knowledge/search",{query,top_k:3}),
      [{title:"Delivery Delay Policy",source:"delivery-policy.txt",excerpt:"Delayed orders: share tracking and revised date.",score:10}]);
    setResults(r.data.results || r.data); }
  async function upload(e) { const file = e.target.files[0]; if (!file) return;
    const fd = new FormData(); fd.append("file", file);
    const r = await tryApi(()=>api.post("/api/knowledge/upload",fd),null);
    setNotice(r.live?"Policy document uploaded and indexed.":"Backend offline — upload not saved."); reload(); }
  return <div className="grid two">
    <div className="card"><h3>Policy documents</h3>
      {docs.map(d=><p key={d.document_id} className="row"><span>{d.title}</span><small>{d.source}</small></p>)}
      <label className="upload">Upload .txt / .md / .pdf<input type="file" accept=".txt,.md,.pdf" onChange={upload} /></label></div>
    <div className="card"><h3>Semantic policy search (RAG)</h3>
      <div className="inline"><input value={query} onChange={e=>setQuery(e.target.value)} />
      <button className="primary" onClick={search}>Search</button></div>
      {results.map((r,i)=><p key={i} className="source"><b>{r.title}</b> <small>{r.source} · score {r.score}</small><br/>{r.excerpt}</p>)}
    </div></div>;
}

function Approvals({approvals, reload, setNotice}) {
  async function decide(a, verb) {
    const r = await tryApi(()=>api.post(`/api/approvals/${a.approval_id}/${verb}`),null);
    setNotice(r.live?`Approval ${verb}d.`:"Backend offline — decision not saved."); reload(); }
  if (!approvals.length) return <div className="card"><h3>Human approval centre</h3>
    <p className="muted">No approval requests yet. Run a refund or payment complaint in the AI Workspace — sensitive actions land here instead of executing automatically.</p></div>;
  return <div className="card"><h3>Human approval centre</h3>
    {approvals.map(a=><div key={a.approval_id} className="row wrap">
      <span><b>{a.approval_id}</b> · {a.requested_action} · ticket {a.ticket_id}</span>
      <Badge v={a.approval_status} />
      {a.approval_status==="pending" && <span className="chips">
        <button className="chip ok" onClick={()=>decide(a,"approve")}>Approve</button>
        <button className="chip danger" onClick={()=>decide(a,"reject")}>Reject</button></span>}
    </div>)}</div>;
}

function Analytics({tickets, stats}) {
  const byPri = Object.entries(tickets.reduce((a,t)=>(a[t.priority]=(a[t.priority]||0)+1,a),{}))
    .map(([name,value])=>({name,value}));
  const byStatus = Object.entries(tickets.reduce((a,t)=>(a[t.status]=(a[t.status]||0)+1,a),{}))
    .map(([name,value])=>({name:name.replaceAll("_"," "),value}));
  return <><div className="grid kpis">
      <Kpi label="Total tickets" value={stats.total_tickets} sub="stored data" />
      <Kpi label="AI resolution rate" value={`${stats.ai_resolution_rate}%`} sub="resolved / total" />
      <Kpi label="Pending approvals" value={stats.pending_approvals} sub="human in the loop" /></div>
    <div className="grid two">
      <div className="card"><h3>Tickets by priority</h3><ResponsiveContainer width="100%" height={240}>
        <BarChart data={byPri}><CartesianGrid stroke="#26304d"/><XAxis dataKey="name" stroke="#94a3c8"/><YAxis stroke="#94a3c8"/>
        <Tooltip contentStyle={{background:"#111a30",border:"1px solid #2b3a5f"}}/><Bar dataKey="value" fill="#8b5cf6" radius={[6,6,0,0]}/></BarChart></ResponsiveContainer></div>
      <div className="card"><h3>Tickets by status</h3><ResponsiveContainer width="100%" height={240}>
        <BarChart data={byStatus}><CartesianGrid stroke="#26304d"/><XAxis dataKey="name" stroke="#94a3c8"/><YAxis stroke="#94a3c8"/>
        <Tooltip contentStyle={{background:"#111a30",border:"1px solid #2b3a5f"}}/><Bar dataKey="value" fill="#38bdf8" radius={[6,6,0,0]}/></BarChart></ResponsiveContainer></div>
    </div></>;
}

function Audit({audit}) {
  return <div className="card"><h3>Audit logs</h3>
    {audit.length ? <table><thead><tr><th>Time</th><th>User</th><th>Action</th><th>Resource</th><th>Execution</th></tr></thead>
      <tbody>{audit.map(a=><tr key={a.log_id}><td>{new Date(a.timestamp).toLocaleString()}</td><td>{a.user_id}</td>
      <td>{a.action}</td><td>{a.resource}</td><td>{a.execution_id||"—"}</td></tr>)}</tbody></table>
    : <p className="muted">No audit events yet — connect the backend and run a workflow.</p>}</div>;
}

function Settings({live, user}) {
  return <div className="card"><h3>Settings</h3>
    <p className="row"><span>Signed in as</span><small>{user.name} · {user.role}</small></p>
    <p className="row"><span>Backend</span><small>{live ? "Connected" : "Offline — demo data shown"}</small></p>
    <p className="row"><span>API URL</span><small>{import.meta.env.VITE_API_URL || "http://localhost:8000"}</small></p>
    <p className="muted">Groq and MongoDB Atlas are configured on the backend through environment variables
      (GROQ_API_KEY, MONGODB_URI) — never in the frontend and never committed to GitHub.</p></div>;
}
