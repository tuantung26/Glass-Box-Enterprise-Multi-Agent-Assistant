"use client";

import Link from "next/link";
import {useCallback, useEffect, useMemo, useState} from "react";
import {useSession} from "../../hooks/useSession";
import {api} from "../../lib/api";

const STATUS_TONE = {
  ok: "mint",
  denied: "rose",
  rejected: "amber",
  expired: "amber",
  error: "rose",
};

export default function AdminPage() {
  const {session, logout} = useSession();
  const [rows, setRows] = useState(null);
  const [filter, setFilter] = useState("all");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    if (!session?.token) return;
    setBusy(true);
    setError("");
    try {
      setRows(await api("/admin/audit", {token: session.token}));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }, [session?.token]);

  useEffect(() => {
    load();
  }, [load]);

  const stats = useMemo(() => {
    const list = rows || [];
    return {
      total: list.length,
      ok: list.filter(r => r.status === "ok").length,
      denied: list.filter(r => r.status === "denied").length,
      blocked: list.filter(r => r.status === "rejected" || r.status === "expired").length,
    };
  }, [rows]);

  const filtered = useMemo(() => {
    if (!rows) return [];
    if (filter === "all") return rows;
    return rows.filter(r => r.status === filter);
  }, [rows, filter]);

  return <div className="studio-shell">
    <header className="studio-topbar">
      <div className="studio-topbar-left">
        <Link className="lab-brand" href="/learn">
          <span className="brand-mark">✳</span>
          <span>Enterprise<br /><b>Audit Console</b></span>
        </Link>
        <nav className="studio-nav">
          <Link href="/learn">Field Guide</Link>
          <Link href="/chat">Live Studio</Link>
          <Link href="/admin" className="active">Audit Console</Link>
        </nav>
      </div>
      <div className="studio-topbar-right">
        <button type="button" className="studio-ghost" onClick={load} disabled={busy}>
          {busy ? "Đang tải…" : "Làm mới"}
        </button>
        <button type="button" className="studio-ghost danger" onClick={logout}>Đăng xuất</button>
      </div>
    </header>

    <main className="studio-admin">
      <div className="studio-admin-head">
        <div>
          <span className="lab-pill cyan">TENANT-SCOPED GOVERNANCE</span>
          <h1>Nhật ký thực thi công cụ MCP</h1>
        </div>
        <div className="studio-filter-bar">
          {["all", "ok", "denied", "rejected", "expired", "error"].map(status => (
            <button
              key={status}
              type="button"
              className={`studio-filter-btn ${filter === status ? "active" : ""}`}
              onClick={() => setFilter(status)}
            >
              {status === "all" ? "Tất cả" : status}
            </button>
          ))}
        </div>
      </div>

      <section className="studio-kpis">
        <article><span>Tổng lượt gọi</span><strong>{stats.total}</strong></article>
        <article className="mint"><span>Thành công (ok)</span><strong>{stats.ok}</strong></article>
        <article className="rose"><span>Bị chặn RBAC (denied)</span><strong>{stats.denied}</strong></article>
        <article className="amber"><span>Từ chối / Hết hạn duyệt</span><strong>{stats.blocked}</strong></article>
      </section>

      {error && <p className="studio-error" role="alert">{error}</p>}
      {rows?.length === 0 && <p className="gb-empty">Chưa có lượt gọi công cụ nào trong tenant này.</p>}
      {filtered.length > 0 && <div className="studio-table-wrap">
        <table className="studio-table">
          <thead>
            <tr>
              <th>Tài khoản</th>
              <th>Công cụ MCP</th>
              <th>Trạng thái</th>
              <th>Thời gian (UTC)</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((row, index) => (
              <tr key={index}>
                <td><b>{row.actor}</b></td>
                <td><code>{row.tool}</code></td>
                <td><span className={`lab-pill ${STATUS_TONE[row.status] || "neutral"}`}>{row.status}</span></td>
                <td><code className="muted-code">{row.created_at}</code></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>}
    </main>
  </div>;
}
