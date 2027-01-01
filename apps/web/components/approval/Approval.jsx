export function Approval({approval, onDecide, busy}) {
  const expiryText = approval.expires_at
    ? new Date(approval.expires_at * 1000).toLocaleTimeString("vi-VN")
    : null;

  return <section className="studio-approval" aria-label="Yêu cầu phê duyệt">
    <div className="studio-approval-head">
      <span className="lab-pill amber">⛨ HUMAN-IN-THE-LOOP · INTERRUPT()</span>
      {expiryText && <span className="gb-ms">Hết hạn lúc {expiryText}</span>}
    </div>
    <h2>{approval.description}</h2>
    <div className="studio-approval-args">
      {Object.entries(approval.arguments).map(([key, value]) => (
        <div key={key} className="studio-arg-row">
          <code>{key}</code>
          <p className="preview">{value}</p>
        </div>
      ))}
    </div>
    <div className="actions">
      <button className="primary small" disabled={busy} onClick={() => onDecide(true)}>Phê duyệt &amp; Thực thi</button>
      <button className="secondary small" disabled={busy} onClick={() => onDecide(false)}>Từ chối</button>
    </div>
  </section>;
}
