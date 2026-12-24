import { memo, useEffect, useRef, useState } from "react";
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
  chatKey,
  events,
  pause,
  reduced,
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
      {j.plan.guide && (
        <section className="card study">
          <small>STUDY GUIDE</small>
          <h2>{j.plan.role}</h2>
          <p>{j.plan.guide}</p>
          <p>
            <strong>Practice</strong> · {j.plan.steps[1].tasks[1]}
          </p>
        </section>
      )}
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
  available,
  sync,
  update,
}: {
  j: Journey;
  docs: Doc[];
  next: string;
  available: boolean;
  sync: boolean;
  update: (messages: Message[]) => void;
}) {
  const [query, change] = useState(""),
    [error, fail] = useState(""),
    [busy, wait] = useState(false);
  const [include, toggle] = useState(false);
  const log = useRef<HTMLDivElement>(null);
  const [prompt, setPrompt] = useState(""),
    [draft, write] = useState(""),
    [paused, setPaused] = useState(false);
  const request = useRef<AbortController | null>(null);
  const following = useRef(true),
    frame = useRef(0);
  function follow(on: boolean) {
    following.current = on;
    setPaused(!on);
    if (on) scroll();
  }
  function scroll() {
    if (frame.current || !following.current) return;
    function tick() {
      frame.current = 0;
      const el = log.current;
      if (!el || !following.current) return;
      const distance = el.scrollHeight - el.clientHeight - el.scrollTop;
      if (distance < 1) return;
      el.scrollTop += reduced()
        ? distance
        : Math.max(1, Math.min(12, distance * 0.12));
      if (!reduced()) frame.current = requestAnimationFrame(tick);
    }
    frame.current = requestAnimationFrame(tick);
  }
  useEffect(() => {
    const el = log.current!;
    el.scrollTop = el.scrollHeight;
    let last = el.scrollTop;
    const moved = () => {
      if (el.scrollTop < last - 1) follow(false);
      else if (
        !following.current &&
        el.scrollHeight - el.clientHeight - el.scrollTop < 4
      )
        follow(true);
      last = el.scrollTop;
    };
    el.addEventListener("scroll", moved);
    return () => {
      el.removeEventListener("scroll", moved);
      request.current?.abort();
      cancelAnimationFrame(frame.current);
      frame.current = 0;
    };
  }, []);
  useEffect(scroll, [prompt, draft, j.messages, busy]);
  const id = sync ? chatKey(j) : undefined;
  const [useAI, enable] = useState(true),
    [share, setShare] = useState(false);
  const ai = available && useAI;
  const details = JSON.stringify({
    skills: j.plan.skills,
    weekly_hours: j.profile.hours,
    total_hours: j.plan.totalHours,
    elapsed_tasks: j.done.length,
    roadmap: j.plan.steps.map((s, i) => ({
      title: s.title,
      weeks: [s.start, s.end],
      tasks: s.tasks.map((task, k) => ({
        task,
        done: j.done.includes(3 * i + k),
      })),
    })),
    resume: share ? j.profile.background.slice(0, 3600) : undefined,
    job_description: share ? j.profile.jd.slice(0, 1200) : undefined,
  }).slice(0, 11000);

  async function send(message: string) {
    if (!message.trim() || busy) return;
    fail("");
    wait(true);
    const controller = new AbortController();
    request.current = controller;
    const { signal } = controller;
    follow(true);
    setPrompt(message);
    write("");
    change("");
    try {
      let buffer = "",
        shown = "",
        finished = false;
      const paint = async () => {
        await pause(reduced() ? 0 : 400);
        while (!signal.aborted && (!finished || buffer.length)) {
          if (buffer) {
            const chars = Array.from(buffer);
            const take = reduced()
              ? chars.length
              : Math.max(4, Math.ceil(chars.length / 95));
            shown += chars.splice(0, take).join("");
            buffer = chars.join("");
            write(shown);
          }
          if (!finished || buffer.length) await pause(38);
        }
      };
      const painting = paint();
      const data = await events<{
        response: string;
        mode: string;
        fallback: boolean;
        saved: boolean;
      }>(
        "chat",
        {
          message,
          role: j.plan.role,
          gaps: j.plan.missing,
          next_task: next,
          history: j.messages.slice(-19),
          ai,
          profile_context: details,
          context: include ? context(docs, message + " " + j.plan.role) : "",
        },
        signal,
        ({ delta }) => {
          buffer += delta || "";
        },
        id,
      ).finally(() => {
        finished = true;
      });
      await painting;
      if (signal.aborted) return;
      const messages: Message[] = [
        ...j.messages,
        { role: "user", content: message },
        { role: "assistant", content: data.response, mode: data.mode },
      ];
      update(messages.slice(-40));
      if (data.fallback)
        fail(
          "AI providers are temporarily unavailable. This is a Demo reply. Try again later.",
        );
      if (id && !data.saved)
        fail("Chat saved only in this browser. Redis is unavailable.");
    } catch (e) {
      if (signal.aborted) return;
      fail(String(e));
      controller.abort();
      change((previous) => previous || message);
    } finally {
      setPrompt("");
      write("");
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
      if (id) await api("chat/history", undefined, id, "DELETE");
      update([]);
      fail("");
    } catch (e) {
      fail(String(e));
    }
  }
  return (
    <section className="card chat">
      <div className="row wrap">
        <div>
          <h2>Career advisor</h2>
          <small>
            {j.plan.role} ·{" "}
            {ai
              ? "AI tutor · Academics & careers"
              : "Demo · Built-in study prompts"}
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
      <div className="transcript">
        <div
          ref={log}
          className="messages"
          role="log"
          aria-label="Conversation"
          aria-busy={busy}
          onWheel={(e) => {
            if (e.deltaY < 0) follow(false);
          }}
        >
          <div className="bubble">
            <Sparkles />
            <h2>Where should we focus?</h2>
            <p>
              Ask about any subject, coding problem or career decision.
              {"\n"}Next on your roadmap — {next}
            </p>
          </div>
          {j.messages.map((m, i) => (
            <Turn key={i} message={m} />
          ))}
          {busy && (
            <>
              <div className="bubble user">
                <b>You</b>
                <p>{prompt}</p>
              </div>
              <div className="bubble assistant typing">
                {draft ? (
                  <>
                    <b>Advisor</b>
                    <Answer text={draft} />
                  </>
                ) : (
                  <span className="thinking" role="status">
                    Thinking <i />
                    <i />
                    <i />
                  </span>
                )}
              </div>
            </>
          )}
        </div>
        {paused && (
          <button className="jump" onClick={() => follow(true)}>
            Latest ↓
          </button>
        )}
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
      <div className="choices">
        {available && (
          <label className="check">
            <input
              type="checkbox"
              checked={useAI}
              onChange={(e) => enable(e.target.checked)}
            />
            AI answers
          </label>
        )}
        {ai && (j.profile.background || j.profile.jd) && (
          <label className="check">
            <input
              type="checkbox"
              checked={share}
              onChange={(e) => setShare(e.target.checked)}
            />
            Include résumé & job details
          </label>
        )}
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
      </div>
      <form
        className="ask"
        onSubmit={(e) => {
          e.preventDefault();
          send(query);
        }}
      >
        <textarea
          rows={2}
          onKeyDown={(e) => {
            if (
              e.key === "Enter" &&
              !e.shiftKey &&
              !e.nativeEvent.isComposing
            ) {
              e.preventDefault();
              send(query);
            }
          }}
          aria-label="Ask the advisor"
          placeholder="Ask about a subject, code, job or interview…"
          maxLength={4000}
          value={query}
          onChange={(e) => change(e.target.value)}
        />
        {busy ? (
          <button
            type="button"
            aria-label="Stop response"
            onClick={() => {
              request.current?.abort();
              if (draft.trim()) {
                const partial: Message[] = [
                  ...j.messages,
                  { role: "user", content: prompt },
                  { role: "assistant", content: draft, mode: "Stopped" },
                ];
                update(partial.slice(-40));
              } else change((prev) => prev || prompt);
            }}
            className="btn stop"
          >
            ■
          </button>
        ) : (
          <button
            aria-label="Send message"
            className="btn"
            disabled={!query.trim() || busy}
          >
            <ArrowUp />
          </button>
        )}
      </form>
      <small>
        {id
          ? "Recent messages also cached for 24 hours. "
          : "Chat stored in this browser. "}
        {ai
          ? "Your question, recent chat, skills, roadmap and shared context may go to Groq, Gemini or a free provider via OpenRouter."
          : "Enable AI answers with a connected provider for free-form tutoring."}
      </small>
    </section>
  );
}

function Answer({ text }: { text: string }) {
  return (
    <Markdown
      skipHtml
      components={{ img: () => null, a: ({ children }) => <>{children}</> }}
    >
      {text}
    </Markdown>
  );
}
const Turn = memo(function Turn({ message: m }: { message: Message }) {
  return (
    <div className={"bubble " + m.role}>
      <b>{m.mode || (m.role === "user" ? "You" : "Advisor")}</b>
      {m.role === "user" ? <p>{m.content}</p> : <Answer text={m.content} />}
    </div>
  );
});
