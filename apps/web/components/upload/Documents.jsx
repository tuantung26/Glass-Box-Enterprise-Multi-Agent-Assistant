"use client";

import {useState} from "react";
import {api} from "../../lib/api";

const VIS_TONE = {
  private: "rose",
  department: "amber",
  tenant: "cyan",
};

export function Documents({token, documents, onUpload}) {
  const [status, setStatus] = useState("");

  async function upload(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const fields = new FormData(form);
    const file = fields.get("file");
    setStatus("Đang lập chỉ mục…");
    try {
      if (!/\.(txt|md)$/i.test(file.name) || file.size > 120000) {
        throw new Error("Chọn tệp .txt hoặc .md, tối đa 120 KB.");
      }
      await api("/documents", {token, body: {
        title: file.name, text: await file.text(), visibility: fields.get("visibility"),
      }});
      form.reset();
      await onUpload();
      setStatus("Đã lập chỉ mục vào Qdrant ✓");
    } catch (error) {
      setStatus(error.message);
    }
  }

  return <details className="studio-side-block" open>
    <summary className="studio-side-summary">
      <span>KNOWLEDGE BASE ({documents.length})</span>
    </summary>
    {documents.length > 0 && <ul className="studio-doc-list">
      {documents.map(document => (
        <li key={document.id}>
          <span className="doc-title">{document.title}</span>
          <span className={`lab-pill ${VIS_TONE[document.visibility] || "neutral"}`}>{document.visibility}</span>
        </li>
      ))}
    </ul>}
    <form onSubmit={upload} className="stack upload">
      <label className="studio-field">
        <span>Tệp .txt hoặc .md</span>
        <input name="file" type="file" accept=".txt,.md" required />
      </label>
      <label className="studio-field">
        <span>Phạm vi ACL</span>
        <select name="visibility">
          <option value="private">Chỉ mình tôi (private)</option>
          <option value="department">Trong phòng ban (department)</option>
          <option value="tenant">Toàn tổ chức (tenant)</option>
        </select>
      </label>
      <button className="secondary small">Tải lên &amp; Index</button>
    </form>
    {status && <p className="studio-doc-status" role="status">{status}</p>}
  </details>;
}
