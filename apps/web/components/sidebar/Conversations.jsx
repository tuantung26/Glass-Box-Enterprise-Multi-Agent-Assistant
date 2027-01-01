export function Conversations({threads, selected, busy, onSelect, onNew}) {
  return <section className="studio-side-block" aria-label="Hội thoại">
    <div className="studio-side-head">
      <span>HỘI THOẠI</span>
      <button type="button" className="primary small" disabled={busy} onClick={onNew}>+ Mới</button>
    </div>
    <div className="studio-thread-list">
      {threads.length === 0 && <p className="gb-muted">Chưa có hội thoại nào.</p>}
      {threads.map(thread => (
        <button
          key={thread.id}
          type="button"
          className="studio-thread"
          disabled={busy}
          aria-current={selected === thread.id ? "true" : undefined}
          onClick={() => onSelect(thread.id)}
        >
          {thread.title}
        </button>
      ))}
    </div>
  </section>;
}
