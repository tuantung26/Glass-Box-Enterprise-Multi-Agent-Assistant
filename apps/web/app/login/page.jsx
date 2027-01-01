"use client";

import Link from "next/link";
import {useState} from "react";
import {useRouter} from "next/navigation";
import {api} from "../../lib/api";
import {saveSession} from "../../hooks/useSession";

const PERSONAS = [
  {
    id: "mai",
    name: "Mai",
    subtitle: "ACME · Phòng HR · Quản trị",
    tone: "mint",
    permissions: ["hr", "it", "documents", "reports", "email", "calendar", "audit"],
    note: "Đủ quyền xem báo cáo, gửi email (qua duyệt) và truy cập Audit Console.",
  },
  {
    id: "an",
    name: "An",
    subtitle: "ACME · Phòng IT · Nhân viên",
    tone: "violet",
    permissions: ["hr", "it", "documents", "calendar"],
    note: "Cùng tenant ACME với Mai nhưng không có quyền reports, email hay audit.",
  },
  {
    id: "linh",
    name: "Linh",
    subtitle: "ORBIT · Phòng OPS · Nhân viên",
    tone: "cyan",
    permissions: ["hr", "it", "documents", "calendar"],
    note: "Tenant độc lập ORBIT — dữ liệu tài liệu, hội thoại và chính sách tách biệt hoàn toàn.",
  },
];

export default function LoginPage() {
  const router = useRouter();
  const [username, setUsername] = useState("mai");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      const fields = Object.fromEntries(new FormData(event.currentTarget));
      saveSession(await api("/users/login", {body: fields}));
      router.replace("/chat");
    } catch (error) {
      setError(error.message);
    } finally {
      setBusy(false);
    }
  }

  return <main className="studio-auth-shell">
    <div className="studio-auth-card">
      <div className="studio-auth-head">
        <Link className="lab-brand" href="/learn">
          <span className="brand-mark">✳</span>
          <span>Enterprise<br /><b>Glass-Box Studio</b></span>
        </Link>
        <Link href="/learn" className="lab-chat-link">← Field Guide</Link>
      </div>

      <span className="lab-pill violet">JWT ACCESS + ROTATING REFRESH</span>
      <h1>Chọn danh tính doanh nghiệp</h1>
      <p className="studio-auth-sub">
        Đăng nhập bằng một trong ba tài khoản mẫu để quan sát sự khác biệt về RBAC, Tenant Isolation và Document ACL.
      </p>

      <form className="stack" onSubmit={submit}>
        <input type="hidden" name="username" value={username} />
        <div className="persona-grid" role="radiogroup" aria-label="Tài khoản mẫu">
          {PERSONAS.map(persona => (
            <button
              key={persona.id}
              type="button"
              role="radio"
              aria-checked={username === persona.id}
              className={`persona-card ${persona.tone} ${username === persona.id ? "selected" : ""}`}
              onClick={() => setUsername(persona.id)}
            >
              <div className="persona-card-top">
                <strong>{persona.name}</strong>
                <span className={`lab-pill ${persona.tone}`}>{persona.id}</span>
              </div>
              <small>{persona.subtitle}</small>
              <p>{persona.note}</p>
              <div className="gb-chips">
                {persona.permissions.map(perm => <span key={perm}>{perm}</span>)}
              </div>
            </button>
          ))}
        </div>

        <label className="studio-field">
          <span>Mật khẩu demo</span>
          <input name="password" type="password" defaultValue="demo123" required />
        </label>

        <button className="primary" disabled={busy}>
          {busy ? "Đang xác thực…" : `Đăng nhập với vai trò ${PERSONAS.find(p => p.id === username)?.name} →`}
        </button>
        {error && <p className="studio-error" role="alert">{error}</p>}
      </form>
    </div>
  </main>;
}
