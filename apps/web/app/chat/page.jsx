"use client";

import Link from "next/link";
import {useEffect, useState} from "react";
import {useSession} from "../../hooks/useSession";
import {api, stream} from "../../lib/api";
import {Messages} from "../../components/chat/Messages";
import {Approval} from "../../components/approval/Approval";
import {Conversations} from "../../components/sidebar/Conversations";
import {Documents} from "../../components/upload/Documents";
import {GlassBoxPanel} from "../../components/studio/GlassBoxPanel";

const examples = [
  {tag: "HR · 2 MCP tools", text: "Tôi còn bao nhiêu ngày phép và chính sách nghỉ phép ra sao?"},
  {tag: "HR · Directory", text: "Danh bạ đồng nghiệp cùng phòng ban của tôi"},
  {tag: "IT · KB Search", text: "Không nhận được mã MFA thì xử lý sao?"},
  {tag: "RAG · Semantic", text: "WFH mấy ngày một tuần?"},
  {tag: "Approval · Email", text: "Gửi email: Tôi đã đọc cẩm nang"},
  {tag: "Multi-Agent", text: "Xem ngày phép và báo cáo hoạt động"},
];

export default function ChatPage() {
  const {session, logout, rotate} = useSession();
  const [threads, setThreads] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [overview, setOverview] = useState(null);
  const [selected, setSelected] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [approval, setApproval] = useState(null);
  const [stages, setStages] = useState([]);
  const [trace, setTrace] = useState([]);
  const [lastPrompt, setLastPrompt] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [jwtStatus, setJwtStatus] = useState("");
  const [showInspector, setShowInspector] = useState(true);

  const token = session?.token;
  useEffect(() => {
    if (!token) return;
    Promise.all([
      api("/conversations", {token}),
      api("/documents", {token}),
      api("/studio/overview", {token}),
    ])
      .then(([threads, documents, overview]) => {
        setThreads(threads);
        setDocuments(documents);
        setOverview(overview);
      })
      .catch(error => setError(error.message));
  }, [token]);

  async function selectThread(id) {
    setBusy(true);
    setError("");
    try {
      const history = await api("/conversations/" + id, {token});
      setSelected(id);
      setMessages(history.messages);
      setApproval(history.approval);
      setStages([]);
      setTrace(history.trace || []);
      const lastUser = [...history.messages].reverse().find(m => m.role === "user");
      if (lastUser) setLastPrompt(lastUser.text);
      setInput("");
    } catch (error) {
      setError(error.message);
    } finally {
      setBusy(false);
    }
  }

  function newChat() {
    setSelected(null);
    setMessages([]);
    setApproval(null);
    setInput("");
    setStages([]);
    setTrace([]);
    setError("");
  }

  async function handleRotateJwt() {
    setJwtStatus("Đang xoay…");
    const ok = await rotate();
    if (ok) {
      setJwtStatus("JWT đã xoay vòng ✓");
      setTimeout(() => setJwtStatus(""), 3000);
    }
  }

  async function run(path, body, {preserveTrace = false} = {}) {
    setBusy(true);
    setError("");
    setStages([]);
    if (!preserveTrace) setTrace([]);
    let threadId = selected;
    try {
      if (!threadId) {
        const thread = await api("/conversations", {token, method: "POST"});
        threadId = thread.id;
        setSelected(threadId);
      }
      await stream(path, {token, body: {...body, thread_id: threadId}}, (event, data) => {
        if (event === "stage") {
          setStages(prev => [...prev, data]);
          setTrace(prev => [...prev, {kind: "stage", ...data}]);
        }
        if (event === "trace") setTrace(prev => [...prev, data]);
        if (event === "approval") setApproval(data);
        if (event === "error") setError(data.message);
      });
      const [history, threads] = await Promise.all([
        api("/conversations/" + threadId, {token}),
        api("/conversations", {token}),
      ]);
      setMessages(history.messages);
      setApproval(history.approval);
      setThreads(threads);
      if (history.trace?.length) setTrace(history.trace);
    } catch (error) {
      setError(error.message);
    } finally {
      setBusy(false);
    }
  }

  function send(event) {
    event.preventDefault();
    const message = input.trim();
    if (!message || busy || approval) return;
    setInput("");
    setLastPrompt(message);
    run("/chat", {message});
  }

  if (!session) return <main className="plain">Đang tải phiên…</main>;

  return <div className="studio-shell">
    <header className="studio-topbar">
      <div className="studio-topbar-left">
        <Link className="lab-brand" href="/learn">
          <span className="brand-mark">✳</span>
          <span>Enterprise<br /><b>Glass-Box Studio</b></span>
        </Link>
        <nav className="studio-nav" aria-label="Studio navigation">
          <Link href="/learn">Field Guide</Link>
          <Link href="/chat" className="active">Live Studio</Link>
          {session.user.role === "admin" && <Link href="/admin">Audit Console</Link>}
        </nav>
      </div>
      <div className="studio-topbar-right">
        <span className="lab-pill live"><span className="pulse" /> {session.user.tenant.toUpperCase()} · {session.user.department}</span>
        {session.refresh_token && (
          <button type="button" className="studio-ghost" onClick={handleRotateJwt} title="Xoay vòng Access & Refresh JWT">
            {jwtStatus || "Xoay JWT"}
          </button>
        )}
        <button
          type="button"
          className="studio-ghost inspector-toggle"
          onClick={() => setShowInspector(value => !value)}
        >
          {showInspector ? "Ẩn Glass-Box" : "Mở Glass-Box"}
        </button>
        <Link href="/login" className="studio-ghost">Đổi vai trò</Link>
        <button type="button" className="studio-ghost danger" onClick={logout}>Đăng xuất</button>
      </div>
    </header>

    <div className={`studio-grid ${showInspector ? "with-inspector" : ""}`}>
      <aside className="studio-sidebar">
        <div className="studio-account">
          <div className="studio-account-head">
            <strong>{session.user.name}</strong>
            <span className={`lab-pill ${session.user.role === "admin" ? "mint" : "violet"}`}>
              {session.user.role === "admin" ? "Admin" : "Staff"}
            </span>
          </div>
          <small>{session.user.tenant.toUpperCase()} · Phòng {session.user.department}</small>
          {overview?.user?.permissions && (
            <div className="gb-chips">
              {overview.user.permissions.map(perm => <span key={perm}>{perm}</span>)}
            </div>
          )}
        </div>

        <Conversations threads={threads} selected={selected} busy={busy} onSelect={selectThread} onNew={newChat} />
        <Documents token={token} documents={documents} onUpload={async () => setDocuments(await api("/documents", {token}))} />
      </aside>

      <main className="studio-chat">
        <div className="studio-chat-scroll">
          {messages.length === 0 ? (
            <section className="studio-welcome">
              <span className="lab-pill violet">LIVE LANGGRAPH · MCP · RBAC · RAG</span>
              <h1>Hỏi trợ lý, quan sát từng lớp bảo mật chạy thật.</h1>
              <p>
                Mỗi câu hỏi đi qua Context → Supervisor → Specialist Agent → MCP Server.
                Mở tab <b>Role Perspective</b> bên phải để so sánh cùng câu hỏi dưới 3 vai trò khác nhau.
              </p>
              <div className="studio-examples" aria-label="Câu hỏi mẫu">
                {examples.map(example => (
                  <button
                    key={example.text}
                    type="button"
                    className="studio-example-card"
                    disabled={busy || !!approval}
                    onClick={() => setInput(example.text)}
                  >
                    <span>{example.tag}</span>
                    <b>{example.text}</b>
                  </button>
                ))}
              </div>
            </section>
          ) : (
            <Messages messages={messages} />
          )}

          {stages.length > 0 && (
            <div className="studio-live-bar" aria-live="polite">
              <span className="pulse" />
              <span>Luồng xử lý · {stages.map(s => s.node).join(" → ")}</span>
            </div>
          )}

          {approval && (
            <Approval
              approval={approval}
              busy={busy}
              onDecide={approved => run("/approvals", {approval_id: approval.id, approved}, {preserveTrace: true})}
            />
          )}

          {error && <p className="studio-error" role="alert">{error}</p>}
        </div>

        <form className="studio-composer" onSubmit={send}>
          <label htmlFor="message" className="sr-only">Câu hỏi</label>
          <textarea
            id="message"
            rows={2}
            maxLength={3000}
            placeholder="Nhập câu hỏi cho HR, IT, RAG, Data, Email hoặc Lịch… (Ctrl+Enter để gửi)"
            value={input}
            onChange={event => setInput(event.target.value)}
            onKeyDown={event => {
              if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
                send(event);
              }
            }}
          />
          <div className="studio-composer-actions">
            <span className="studio-hint">
              {approval ? "Graph đang tạm dừng chờ bạn phê duyệt thao tác." : "Streaming SSE trực tiếp tới Glass-Box Inspector."}
            </span>
            <button className="primary small" disabled={busy || !!approval || !input.trim()}>
              {busy ? "Đang xử lý…" : "Gửi →"}
            </button>
          </div>
        </form>
      </main>

      {showInspector && (
        <GlassBoxPanel
          token={token}
          stages={stages}
          trace={trace}
          busy={busy}
          lastPrompt={lastPrompt || input}
          overview={overview}
          onPickPrompt={text => setInput(text)}
        />
      )}
    </div>
  </div>;
}
