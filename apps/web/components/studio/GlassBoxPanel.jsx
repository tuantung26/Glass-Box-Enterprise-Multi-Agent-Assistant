"use client";

import {useEffect, useMemo, useState} from "react";
import {api} from "../../lib/api";

const NODE_META = {
  context: {label: "Context", tone: "cyan", icon: "◎"},
  supervisor: {label: "Supervisor", tone: "violet", icon: "✦"},
  hr: {label: "HR Agent", tone: "mint", icon: "◈"},
  it: {label: "IT Agent", tone: "amber", icon: "⌘"},
  rag: {label: "RAG Agent", tone: "violet", icon: "⌁"},
  data: {label: "Data Agent", tone: "cyan", icon: "▤"},
  email: {label: "Email / Cal", tone: "rose", icon: "✉"},
  general: {label: "General", tone: "neutral", icon: "✳"},
  approval: {label: "Approval", tone: "amber", icon: "⛨"},
  final: {label: "Final", tone: "mint", icon: "✓"},
};

const OUTCOME_BADGE = {
  allowed: {label: "ALLOWED", tone: "mint"},
  local: {label: "LOCAL TOOL", tone: "cyan"},
  direct: {label: "DIRECT", tone: "neutral"},
  approval_required: {label: "NEEDS APPROVAL", tone: "amber"},
  denied: {label: "RBAC DENIED", tone: "rose"},
};

function eventTitle(item) {
  if (item.kind === "context") return `Identity verified · ${item.name} (${item.tenant.toUpperCase()})`;
  if (item.kind === "routing") {
    return item.selected_agent === "final"
      ? "Supervisor → Final response"
      : `Supervisor routed → ${item.selected_agent.toUpperCase()} (${item.strategy})`;
  }
  if (item.kind === "gate") {
    if (!item.allowed) return `Gate BLOCKED · ${item.tool}`;
    return item.requires_approval ? `Gate PAUSE · ${item.tool}` : `Gate PASS · ${item.tool}`;
  }
  if (item.kind === "approval_gate") return `LangGraph interrupt() · ${item.tool}`;
  if (item.kind === "approval_decision") {
    const label = item.status === "ok" ? "Approved & executed" : item.status === "rejected" ? "Rejected by user" : item.status;
    return `Approval resume · ${label}`;
  }
  if (item.kind === "tool") return `${item.server.toUpperCase()} MCP · ${item.tool}`;
  if (item.kind === "final") return `Synthesized ${item.sections} section(s)`;
  return item.kind;
}

function eventTone(item) {
  if (item.kind === "context") return "cyan";
  if (item.kind === "routing") return "violet";
  if (item.kind === "gate") return !item.allowed ? "rose" : item.requires_approval ? "amber" : "mint";
  if (item.kind === "approval_gate") return "amber";
  if (item.kind === "approval_decision") return item.status === "ok" ? "mint" : "rose";
  if (item.kind === "tool") return item.status === "ok" ? "mint" : "rose";
  return "neutral";
}

export function GlassBoxPanel({
  token,
  stages,
  trace,
  busy,
  lastPrompt,
  overview,
  onPickPrompt,
}) {
  const [tab, setTab] = useState("trace");
  const [selectedIndex, setSelectedIndex] = useState(null);
  const [simPrompt, setSimPrompt] = useState("");
  const [simData, setSimData] = useState(null);
  const [simBusy, setSimBusy] = useState(false);
  const [simError, setSimError] = useState("");

  useEffect(() => {
    if (lastPrompt) setSimPrompt(lastPrompt);
  }, [lastPrompt]);

  const detailEvents = useMemo(
    () => trace.filter(item => item.kind !== "stage"),
    [trace],
  );

  const stageItems = useMemo(() => {
    if (stages.length > 0) return stages;
    return trace
      .filter(item => item.kind === "stage")
      .map(item => ({node: item.node, duration_ms: item.duration_ms}));
  }, [stages, trace]);

  const totalMs = useMemo(
    () => Math.round(stageItems.reduce((sum, item) => sum + (item.duration_ms || 0), 0) * 10) / 10,
    [stageItems],
  );

  const activeItem = selectedIndex !== null ? detailEvents[selectedIndex] : detailEvents[detailEvents.length - 1] || null;

  async function runSimulation(promptText) {
    const query = (promptText ?? simPrompt).trim();
    if (!query || !token) return;
    setSimBusy(true);
    setSimError("");
    try {
      const result = await api("/studio/simulate", {token, body: {message: query}});
      setSimData(result);
    } catch (error) {
      setSimError(error.message);
    } finally {
      setSimBusy(false);
    }
  }

  return <aside className="glassbox" aria-label="Live Glass-Box Execution Studio">
    <div className="glassbox-head">
      <div>
        <span className="glassbox-kicker"><span className="pulse" /> GLASS-BOX STUDIO</span>
        <h2>Live Execution Inspector</h2>
      </div>
      <div className="glassbox-tabs" role="tablist">
        <button
          role="tab"
          aria-selected={tab === "trace"}
          className={tab === "trace" ? "active" : ""}
          onClick={() => setTab("trace")}
        >
          Live Trace {detailEvents.length > 0 && <em>{detailEvents.length}</em>}
        </button>
        <button
          role="tab"
          aria-selected={tab === "perspective"}
          className={tab === "perspective" ? "active" : ""}
          onClick={() => {
            setTab("perspective");
            if (!simData && (simPrompt || lastPrompt)) {
              runSimulation(simPrompt || lastPrompt);
            }
          }}
        >
          Role Perspective
        </button>
      </div>
    </div>

    {tab === "trace" && <div className="glassbox-body">
      <section className="gb-section">
        <div className="gb-section-head">
          <span>GRAPH FLOW</span>
          <span>{busy ? "streaming…" : totalMs > 0 ? `${totalMs} ms` : "idle"}</span>
        </div>
        {stageItems.length === 0 ? (
          <div className="gb-empty">
            Gửi một câu hỏi ở khung chat để quan sát từng node LangGraph, RBAC gate và MCP call chạy trực tiếp.
          </div>
        ) : (
          <div className="gb-flow">
            {stageItems.map((stage, index) => {
              const meta = NODE_META[stage.node] || {label: stage.node, tone: "neutral", icon: "•"};
              const isLast = index === stageItems.length - 1;
              return <div className="gb-flow-item" key={`${stage.node}-${index}`}>
                <span className={`gb-node ${meta.tone} ${busy && isLast ? "active" : "done"}`}>
                  <i>{meta.icon}</i>
                  <b>{meta.label}</b>
                  {stage.duration_ms !== undefined && <small>{stage.duration_ms}ms</small>}
                </span>
                {!isLast && <span className="gb-arrow">→</span>}
              </div>;
            })}
          </div>
        )}
      </section>

      <section className="gb-section">
        <div className="gb-section-head">
          <span>SECURITY GATES &amp; MCP CALLS</span>
          <span>{detailEvents.length} events</span>
        </div>
        {detailEvents.length === 0 ? (
          <p className="gb-muted">Chưa có telemetry nào trong lượt này.</p>
        ) : (
          <div className="gb-feed">
            {detailEvents.map((item, index) => {
              const tone = eventTone(item);
              const isSelected = activeItem === item;
              return <button
                key={`${item.kind}-${index}`}
                className={`gb-event ${tone} ${isSelected ? "selected" : ""}`}
                onClick={() => setSelectedIndex(index)}
              >
                <div className="gb-event-top">
                  <span className={`lab-pill ${tone}`}>{item.kind.replace("_", " ")}</span>
                  {item.duration_ms !== undefined && <span className="gb-ms">{item.duration_ms} ms</span>}
                </div>
                <strong>{eventTitle(item)}</strong>
                {item.kind === "context" && (
                  <div className="gb-chips">
                    {item.permissions?.map(perm => <span key={perm}>{perm}</span>)}
                  </div>
                )}
                {item.kind === "gate" && <small>{item.reason}</small>}
                {item.kind === "tool" && item.preview?.citations && (
                  <div className="gb-citations">
                    {item.preview.citations.map((c, idx) => (
                      <span key={idx}>⌁ {c.title} · đoạn {c.position}</span>
                    ))}
                  </div>
                )}
                {item.kind === "tool" && !item.preview?.citations && item.preview && (
                  <small className="gb-preview-line">{JSON.stringify(item.preview).slice(0, 110)}</small>
                )}
                {item.kind === "approval_gate" && <small>{item.description}</small>}
              </button>;
            })}
          </div>
        )}
      </section>

      {activeItem && <section className="gb-section gb-inspector">
        <div className="gb-section-head">
          <span>PAYLOAD INSPECTOR</span>
          {activeItem.file && <code>{activeItem.file}</code>}
        </div>
        <pre>{JSON.stringify(activeItem, null, 2)}</pre>
      </section>}
    </div>}

    {tab === "perspective" && <div className="glassbox-body">
      <section className="gb-section">
        <div className="gb-section-head">
          <span>ZERO-SIDE-EFFECT POLICY SIMULATOR</span>
          <span>3 personas</span>
        </div>
        <p className="gb-muted">
          Mô phỏng cùng một câu hỏi dưới 3 danh tính doanh nghiệp khác nhau mà không thực thi MCP hay làm rò rỉ dữ liệu chéo tenant.
        </p>
        <form
          className="gb-sim-form"
          onSubmit={event => {
            event.preventDefault();
            runSimulation();
          }}
        >
          <input
            value={simPrompt}
            onChange={event => setSimPrompt(event.target.value)}
            placeholder="VD: Xem báo cáo hoạt động, Gửi email: Chào nhóm, Tra tài liệu WFH…"
          />
          <button className="primary small" disabled={simBusy || !simPrompt.trim()}>
            {simBusy ? "Đang mô phỏng…" : "So sánh"}
          </button>
        </form>
        <div className="gb-quick-sims">
          {[
            "Xem báo cáo hoạt động",
            "Gửi email: Cập nhật tiến độ",
            "Tra tài liệu về làm việc từ xa",
            "Xem ngày phép và báo cáo",
          ].map(sample => (
            <button
              key={sample}
              type="button"
              className="gb-chip-btn"
              onClick={() => {
                setSimPrompt(sample);
                runSimulation(sample);
              }}
            >
              {sample}
            </button>
          ))}
        </div>
        {simError && <p className="error" role="alert">{simError}</p>}
      </section>

      {simData && <section className="gb-section">
        <div className="gb-section-head">
          <span>ROUTED: {simData.routed_agents.join(" → ").toUpperCase()}</span>
          <span>{simData.strategy}</span>
        </div>
        <div className="gb-perspectives">
          {simData.perspectives.map(({user, steps, rag_scope}) => (
            <article key={user.id} className={`gb-persona ${user.is_current ? "current" : ""}`}>
              <div className="gb-persona-head">
                <div>
                  <strong>{user.name}</strong>
                  <small>{user.tenant.toUpperCase()} · {user.department} · {user.role}</small>
                </div>
                {user.is_current && <span className="lab-pill live">đang đăng nhập</span>}
              </div>
              <div className="gb-steps">
                {steps.map((step, index) => {
                  const badge = OUTCOME_BADGE[step.outcome] || {label: step.outcome, tone: "neutral"};
                  return <div className="gb-step-row" key={index}>
                    <div className="gb-step-top">
                      <code>{step.agent}{step.tool ? `.${step.tool}` : ""}</code>
                      <span className={`lab-pill ${badge.tone}`}>{badge.label}</span>
                    </div>
                    <small>{step.reason}</small>
                  </div>;
                })}
              </div>
              <div className="gb-scope">ACL: <code>{rag_scope}</code></div>
            </article>
          ))}
        </div>
        {onPickPrompt && (
          <button
            type="button"
            className="secondary small gb-try-btn"
            onClick={() => onPickPrompt(simData.message)}
          >
            Đưa câu hỏi này vào khung chat →
          </button>
        )}
      </section>}
    </div>}

    {overview && <footer className="glassbox-foot">
      <span>auth:{overview.backends.auth_store}</span>
      <span>limit:{overview.backends.rate_limiter}</span>
      <span>cp:{overview.backends.checkpointer}</span>
      <span>llm:{overview.backends.llm_routing}</span>
    </footer>}
  </aside>;
}
