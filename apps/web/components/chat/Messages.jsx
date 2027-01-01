function renderWithCitations(text) {
  const parts = String(text).split(/(\[[^\]]+,\s*đoạn\s+\d+\])/g);
  return parts.map((part, idx) =>
    /^\[[^\]]+,\s*đoạn\s+\d+\]$/.test(part)
      ? <span className="citation-chip" key={idx}>{part}</span>
      : <span key={idx}>{part}</span>,
  );
}

export function Messages({messages}) {
  return <div className="studio-messages" aria-live="polite">
    {messages.map((message, index) => (
      <article className={"studio-msg " + message.role} key={index}>
        <header>
          <strong>{message.role === "user" ? "Bạn" : "Enterprise Assistant"}</strong>
          <span className={`lab-pill ${message.role === "user" ? "neutral" : "mint"}`}>
            {message.role === "user" ? "prompt" : "verified"}
          </span>
        </header>
        <p>{renderWithCitations(message.text)}</p>
      </article>
    ))}
  </div>;
}
