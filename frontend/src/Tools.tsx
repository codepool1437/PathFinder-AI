import { useEffect, useRef, useState } from "react";
import {
  ArrowUp,
  ArrowUpRight,
  Bookmark,
  BookOpen,
  Trash2,
  Search,
  FileText,
  FileUp,
  Sparkles,
} from "lucide-react";
import Markdown from "react-markdown";
import {
  api,
  extract,
  passages,
  context,
  type Doc,
  type Journey,
  type Message,
} from "./model";

export function Library({
  docs,
  j,
  update,
}: {
  docs: Doc[];
  j: Journey;
  update: (docs: Doc[]) => void;
}) {
  const [query, search] = useState(""),
    [error, fail] = useState(""),
    [busy, wait] = useState(false);
  const [open, view] = useState("");
  async function upload(f: File) {
    fail("");
    wait(true);
    try {
      if (docs.length >= 6)
        throw Error("Remove a guide first. This library holds six PDFs.");
      const { text } = await extract(f);
      update([
        ...docs.filter((d) => d.title !== f.name),
        { title: f.name, text },
      ]);
      search("");
      view(f.name);
    } catch (e) {
      fail(String(e));
    } finally {
      wait(false);
    }
  }
  return (
    <>
      <div className="row wrap">
        <h1>Resource library</h1>
        <label className="btn">
          <FileUp />
          {busy ? "Reading…" : "Add PDF"}
          <input
            className="file"
            type="file"
            disabled={busy}
            accept=".pdf"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) upload(f);
              e.target.value = "";
            }}
          />
        </label>
      </div>
      <div className="pair">
        {j.plan.resources.map((r) => (
          <a
            className="card row resource"
            key={r.url}
            href={r.url}
            target="_blank"
            rel="noreferrer"
          >
            <span className="tile">
              <BookOpen />
            </span>
            <strong>{r.title}</strong>
            <ArrowUpRight />
          </a>
        ))}
      </div>
      <section className="card">
        <h2>My documents</h2>
        <p>
          Search career guides and job descriptions. The server extracts text,
          then this browser keeps up to 75,000 characters per PDF. Use text PDFs
          under 5 MB, up to 35 pages.
        </p>
        <label className="search">
          <Search />
          <input
            placeholder="Search document text…"
            aria-label="Search documents"
            value={query}
            onChange={(e) => search(e.target.value)}
          />
        </label>
        {error && <p role="alert">{error}</p>}
        {!docs.length ? (
          <div className="empty">
            <Bookmark />
            Add your first guide to search its contents.
          </div>
        ) : query.trim() ? (
          <>
            {passages(docs, query)
              .slice(0, 8)
              .map((x, i) => (
                <article key={i}>
                  <b>{x.title}</b>
                  <p>{x.text}</p>
                </article>
              ))}
            {!passages(docs, query).length && <p>No matching passages.</p>}
          </>
        ) : (
          docs.map((d) => (
            <article key={d.title}>
              <div className="row">
                <button
                  className="text"
                  onClick={() => view(open === d.title ? "" : d.title)}
                >
                  <FileText />
                  {d.title}
                </button>
                <button
                  aria-label={"Remove " + d.title}
                  onClick={() => {
                    if (confirm("Remove this document from this browser?"))
                      update(docs.filter((x) => x !== d));
                  }}
                >
                  <Trash2 />
                </button>
              </div>
              {open === d.title && <p className="preview">{d.text}</p>}
            </article>
          ))
        )}
      </section>
    </>
  );
}

export function Chat({
  j,
  docs,
  next,
  sync,
  update,
}: {
  j: Journey;
  docs: Doc[];
  next: string;
  sync: boolean;
  update: (messages: Message[]) => void;
}) {
  const [query, change] = useState(""),
    [error, fail] = useState(""),
    [busy, wait] = useState(false);
  const [include, toggle] = useState(false);
  const log = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (log.current) log.current.scrollTop = log.current.scrollHeight;
  }, [j.messages, busy]);
  const id = sync && j.id !== "sample" ? j.id : undefined;
  async function send(message: string) {
    if (!message.trim() || busy) return;
    fail("");
    wait(true);
    change("");
    try {
      const data = await api(
        "chat",
        {
          message,
          role: j.plan.role,
          gaps: j.plan.missing,
          next_task: next,
          history: j.messages.slice(-12),
          ai: j.profile.ai,
          context: include ? context(docs, message + " " + j.plan.role) : "",
        },
        id,
      );
      const messages: Message[] = [
        ...j.messages,
        { role: "user", content: message },
        { role: "assistant", content: data.response, mode: data.mode },
      ];
      update(messages.slice(-40));
      if (id && !data.saved)
        fail("Chat saved only in this browser. Redis is unavailable.");
    } catch (e) {
      fail(String(e));
      change(message);
    } finally {
      wait(false);
    }
  }
  async function restore() {
    if (
      j.messages.length &&
      !confirm("Replace this conversation with the cached messages?")
    )
      return;
    try {
      const result = await api("chat/history", undefined, id);
      if (!result.messages?.length)
        return fail("No recent messages in the cache.");
      update(result.messages);
      fail("");
    } catch (e) {
      fail(String(e));
    }
  }
  async function clear() {
    if (!confirm("Clear this conversation?")) return;
    try {
      if (id) await api("chat/history", undefined, j.id, "DELETE");
      update([]);
      fail("");
    } catch (e) {
      fail(String(e));
    }
  }
  return (
    <section className="card chat">
      <div className="row">
        <div>
          <h2>Career advisor</h2>
          <small>
            {j.plan.role} ·{" "}
            {j.profile.ai
              ? "AI requested · Replies show actual mode"
              : "Guided · Topic-based replies"}
          </small>
        </div>
        {id && (
          <button className="text" disabled={busy} onClick={restore}>
            Restore cache
          </button>
        )}
        <button disabled={busy} aria-label="Clear conversation" onClick={clear}>
          <Trash2 />
        </button>
      </div>
      <div ref={log} className="messages" aria-live="polite">
        <div className="bubble">
          <Sparkles />
          <h2>Where should we focus?</h2>
          <p>Your next step is ready. {next}</p>
        </div>
        {j.messages.map((m, i) => (
          <div key={i} className={"bubble " + m.role}>
            <b>{m.mode || "You"}</b>
            <Markdown
              skipHtml
              components={{
                img: () => null,
                a: ({ children }) => <>{children}</>,
              }}
            >
              {m.content}
            </Markdown>
          </div>
        ))}
        {busy && <p>Preparing your answer…</p>}
      </div>
      {error && <p role="alert">{error}</p>}
      <div className="pills">
        {[
          "What should I do next?",
          "Which skills am I missing?",
          "Suggest a project",
          "Interview practice",
        ].map((q) => (
          <button
            key={q}
            disabled={busy}
            className="pill"
            onClick={() => send(q)}
          >
            {q}
          </button>
        ))}
      </div>
      {!!docs.length && (
        <label className="check">
          <input
            type="checkbox"
            checked={include}
            onChange={(e) => toggle(e.target.checked)}
          />
          Share matching PDF passages with the advisor
        </label>
      )}
      <form
        className="ask"
        onSubmit={(e) => {
          e.preventDefault();
          send(query);
        }}
      >
        <input
          aria-label="Ask the advisor"
          placeholder="Ask about your path…"
          maxLength={1200}
          value={query}
          onChange={(e) => change(e.target.value)}
        />
        <button
          aria-label="Send message"
          className="btn"
          disabled={!query.trim() || busy}
        >
          <ArrowUp />
        </button>
      </form>
      <small>
        {id
          ? "Recent messages also cached for 24 hours. "
          : "Chat stored in this browser. "}
        {j.profile.ai ? "Messages may be sent to Groq." : ""}
      </small>
    </section>
  );
}
