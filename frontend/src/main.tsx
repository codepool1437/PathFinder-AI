import { createRoot } from "react-dom/client";
import { useEffect, useState } from "react";
import {
  LayoutGrid,
  Route,
  ChartNoAxesColumn,
  BookOpen,
  Sparkles,
  Settings2,
  Plus,
  ArrowRight,
  ChevronRight,
  Clock3,
  Flag,
  CalendarDays,
  Check,
  Menu,
  X,
  ChevronDown,
  ArrowUpRight,
  Trash2,
  Download,
  Printer,
  Compass,
  Mountain,
  NotebookPen,
  Layers,
  PanelLeft,
  FolderOpen,
} from "lucide-react";
import "@fontsource-variable/manrope/index.css";
import "@fontsource-variable/dm-sans/index.css";
import {
  api,
  blank,
  initial,
  key,
  load,
  roles,
  showWeek,
  calendar,
  type Journey,
  type Space,
  type Profile,
} from "./model";
import ProfileForm from "./ProfileForm";
import { Library, Chat } from "./Tools";
import "./style.css";

const tabs = [
  ["Overview", LayoutGrid, "/"],
  ["Roadmap", Route, "/roadmap"],
  ["Skill analysis", ChartNoAxesColumn, "/skills"],
  ["AI advisor", Sparkles, "/chat"],
  ["Resources", BookOpen, "/knowledge-base"],
  ["My plans", FolderOpen, "/plans"],
  ["Settings", Settings2, "/settings"],
  ["New roadmap", Plus, "/profile"],
] as const;
const page = () =>
  Math.max(
    0,
    tabs.findIndex(
      (x) => x[2] === (location.hash.slice(1) || location.pathname),
    ),
  );
function App() {
  const [space, save] = useState<Space>(load);
  const [tab, setTab] = useState(page),
    [menu, toggle] = useState(false),
    [collapsed, fold] = useState(false);
  const [online, status] = useState<{
    ai: boolean;
    providers?: { name: string; state: string }[];
    history: boolean;
    vectors: boolean;
  } | null>();
  const [err, fail] = useState(""),
    [compare, pick] = useState("Backend Developer");
  const [start, edit] = useState<Profile>({ ...blank, role: "" });
  const j = space.saved[space.index],
    p = j.plan,
    who = j.profile.name || "Explorer",
    sample = j.id === "sample";
  const all = p.steps.flatMap((s) => s.tasks),
    at = all.findIndex((_, i) => !j.done.includes(i));
  const current = at < 0 ? 3 : Math.floor(at / 3),
    next = all[at] || "Review your completed work and prepare a walkthrough.";
  const [opened, open] = useState(current);
  const completed = j.done.length,
    percent = Math.round((completed / all.length) * 100);
  const count = p.required.length - p.missing.length,
    match = Math.round((count / p.required.length) * 100);
  const gaps = roles[compare].filter(
    (x) => !p.skills.some((v) => v.toLowerCase() === x.toLowerCase()),
  );
  function check() {
    status(undefined);
    api("health")
      .then(status)
      .catch(() => status(null));
  }
  useEffect(() => {
    check();
    const back = () => {
      setTab(page());
      toggle(false);
      window.scrollTo(0, 0);
    };
    const close = (e: KeyboardEvent) => {
      if (e.key === "Escape") toggle(false);
    };
    window.addEventListener("popstate", back);
    window.addEventListener("keydown", close);
    return () => {
      window.removeEventListener("popstate", back);
      window.removeEventListener("keydown", close);
    };
  }, []);
  useEffect(() => {
    try {
      localStorage.setItem(key, JSON.stringify(space));
    } catch {
      fail(
        "Storage full or unavailable. Changes will last only until refresh.",
      );
    }
  }, [space]);
  useEffect(() => {
    open(current);
  }, [j.id]);
  function go(i: number, phase?: number) {
    if (i === 1) open(phase ?? current);
    if (i === 7) edit({ ...blank, role: "" });
    if (tab !== i) history.pushState(null, "", "/#" + tabs[i][2]);
    setTab(i);
    toggle(false);
    window.scrollTo(0, 0);
  }
  function patch(change: Partial<Journey>) {
    save((prev) => ({
      ...prev,
      saved: prev.saved.map((a) => (a.id === j.id ? { ...a, ...change } : a)),
    }));
  }
  function select(index: number) {
    save({ ...space, index });
    go(0);
  }
  function create(newPlan: Journey) {
    save((prev) => ({
      ...prev,
      saved: [...prev.saved, newPlan],
      index: prev.saved.length,
    }));
    go(0);
  }
  function revise(role = p.role) {
    go(7);
    edit({
      ...j.profile,
      name: sample ? "" : j.profile.name,
      role,
      jd: role === p.role ? j.profile.jd : "",
    });
  }
  async function remove(index: number) {
    if (!confirm("Delete this plan, its progress and conversation?")) return;
    try {
      const id = space.saved[index].id;
      if (id !== "sample" && online?.history)
        await api("chat/history", undefined, id, "DELETE");
      save({
        ...space,
        saved: space.saved.filter((_, i) => i !== index),
        index: 0,
      });
    } catch (e) {
      fail(String(e));
    }
  }
  function mark(i: number) {
    patch({
      done: j.done.includes(i) ? j.done.filter((v) => v !== i) : [...j.done, i],
    });
  }
  const timeline = (full = false) => (
    <section className={"card timeline " + (full ? "full" : "")}>
      <div className="row">
        <h2>{full ? "Learning milestones" : "Your roadmap"}</h2>
        {full ? (
          <strong>{completed} of 12 tasks</strong>
        ) : (
          <button className="text" onClick={() => go(1)}>
            View all <ArrowRight />
          </button>
        )}
      </div>
      {full && (
        <>
          <p>{p.summary}</p>
          <div className="metrics">
            <span>
              {p.steps.reduce((sum, x) => sum + x.hours, 0)} hours total
            </span>
            <span>{j.profile.hours} hours/week available</span>
            <span>{p.steps[3].end} weeks</span>
          </div>
          <div className="meter">
            <i style={{ width: percent + "%" }} />
          </div>
        </>
      )}
      {p.steps.map((s, i) => {
        const n = s.tasks.filter((_, k) => j.done.includes(i * 3 + k)).length;
        const done = n === 3,
          active = i === current && !done;
        return (
          <div
            className={"phase " + (active ? "active" : done ? "done" : "")}
            key={i}
          >
            <button
              className="phasebtn"
              aria-expanded={full ? opened === i : undefined}
              onClick={() => (full ? open(opened === i ? -1 : i) : go(1, i))}
            >
              <span className="node">{done ? <Check /> : i + 1}</span>
              <span className="grow">
                <b>{s.title}</b>
                <small>
                  {showWeek(s)}
                  <i /> {n}/3 tasks
                </small>
              </span>
              <span className="state">
                {done
                  ? "Completed"
                  : active
                    ? "In progress"
                    : n
                      ? "Started"
                      : "Upcoming"}
              </span>
              {full && opened === i ? <ChevronDown /> : <ChevronRight />}
            </button>
            {full && (
              <div className={"detail " + (opened === i ? "" : "hide")}>
                <small>{s.hours} hours estimated</small>
                {s.tasks.map((task, k) => (
                  <label className="check task" key={k}>
                    <input
                      type="checkbox"
                      checked={j.done.includes(i * 3 + k)}
                      onChange={() => mark(i * 3 + k)}
                    />
                    <span>{task}</span>
                  </label>
                ))}
                <p className="printnote">{j.notes[i]}</p>
                <label>
                  <small>
                    <NotebookPen size={14} /> Notes & evidence
                  </small>
                  <textarea
                    maxLength={1000}
                    value={j.notes[i] || ""}
                    placeholder="Save a reflection or project link…"
                    onChange={(e) =>
                      patch({ notes: { ...j.notes, [i]: e.target.value } })
                    }
                  />
                </label>
                {i < 3 && (
                  <button className="text" onClick={() => open(i + 1)}>
                    Next milestone <ArrowRight />
                  </button>
                )}
              </div>
            )}
          </div>
        );
      })}
    </section>
  );
  const coverage = (
    <section className="card coverage">
      <div className="row">
        <h2>Skill coverage</h2>
        {tab === 0 && (
          <button
            aria-label="Open skill analysis"
            className="round"
            onClick={() => go(2)}
          >
            <ArrowUpRight />
          </button>
        )}
      </div>
      <div className="ringbox">
        <div
          className="ring"
          style={{
            background: "conic-gradient(#16765e " + match + "%,#f5b48a 0)",
          }}
        >
          <b>{match}%</b>
        </div>
        <div className="legend">
          <span>
            <i />
            Matched <b>{count}</b>
          </span>
          <span>
            <i />
            To learn <b>{p.missing.length}</b>
          </span>
        </div>
      </div>
      <div className="pills">
        {p.missing.slice(0, 3).map((x) => (
          <span className="pill" key={x}>
            {x}
          </span>
        ))}
        {p.missing.length > 3 && tab === 0 && (
          <button className="pill" onClick={() => go(2)}>
            +{p.missing.length - 3}
          </button>
        )}
      </div>
    </section>
  );
  return (
    <div
      className={"app " + (menu ? "menu " : "") + (collapsed ? "collapse" : "")}
    >
      {menu && (
        <button
          aria-label="Dismiss navigation"
          className="scrim"
          onClick={() => toggle(false)}
        />
      )}
      <aside className="rail">
        <button className="brand" onClick={() => go(0)}>
          <img src="/mark.svg" alt="" />
          PathFinder<span>AI</span>
        </button>
        <small className="cap">Workspace</small>
        <nav>
          {tabs.slice(0, 6).map(([label, Icon], i) => (
            <button
              key={label}
              className={tab === i ? "chosen" : ""}
              onClick={() => go(i)}
            >
              <Icon />
              {label}
            </button>
          ))}
        </nav>
        <div className="spacer" />
        <div className="railnote">
          <Compass />
          <strong>{p.mode} mode</strong>
          <p>
            {sample
              ? "Exploring a sample plan"
              : p.mode === "AI"
                ? "Personalized with AI"
                : "Based on skill matching"}
          </p>
        </div>
        <button className="settings" onClick={() => go(6)}>
          <Settings2 />
          Settings
        </button>
        <button className="identity" onClick={() => go(5)}>
          <span className="avatar">
            {who
              .split(/\s+/)
              .slice(0, 2)
              .map((w) => w[0])
              .join("")
              .toUpperCase()}
          </span>
          <span className="grow">
            <b>{who}</b>
            <small>{sample ? "Sample profile" : "My workspace"}</small>
          </span>
          <ChevronRight />
        </button>
      </aside>
      <div className="body">
        <header>
          <button
            className="mobile"
            aria-label="Menu"
            onClick={() => toggle(!menu)}
          >
            {menu ? <X /> : <Menu />}
          </button>
          <button
            className="desktop"
            aria-label="Toggle sidebar"
            onClick={() => fold(!collapsed)}
          >
            <PanelLeft />
          </button>
          <span className="crumb">
            Workspace <ChevronRight />
          </span>
          <b>{tabs[tab][0]}</b>
          <button className="btn new" onClick={() => go(7)}>
            <Plus />
            New roadmap
          </button>
        </header>
        <main key={tab + "-" + j.id} className={tab === 3 ? "advisorPage" : ""}>
          {err && (
            <p role="alert">
              {err}
              <button onClick={() => fail("")}>
                <X />
              </button>
            </p>
          )}
          {online === null && (
            <div role="alert">
              Server unavailable. Saved plans still work.{" "}
              <button onClick={check}>Reconnect</button>
            </div>
          )}
          {tab === 0 && (
            <>
              <div className="row intro">
                <div>
                  <h1>
                    Welcome{sample ? " back" : ""}, {who.split(" ")[0]}!
                  </h1>
                  <p>
                    {sample ? "You’re exploring a sample plan. " : ""}
                    {sample ? (
                      <button className="text" onClick={() => go(7)}>
                        Create your own <ArrowRight />
                      </button>
                    ) : (
                      "Here’s your learning progress."
                    )}
                  </p>
                </div>
                <span className="date">
                  <CalendarDays />
                  {new Date().toLocaleDateString("en-US", {
                    weekday: "short",
                    month: "short",
                    day: "numeric",
                    year: "numeric",
                  })}
                </span>
              </div>
              {p.warnings.map((x) => (
                <p className="notice" key={x}>
                  {x}
                </p>
              ))}
              <section className="hero">
                <strong>
                  <Flag />
                  CURRENT PATH
                </strong>
                <h1>{p.role}</h1>
                <div className="meta">
                  <span>
                    <CalendarDays />
                    {p.steps[3].end} weeks
                  </span>
                  <span>
                    <Clock3 />
                    {j.profile.hours} hrs/week
                  </span>
                  <span>
                    <Layers />4 milestones
                  </span>
                </div>
                <div className="row herofoot">
                  <button className="btn light" onClick={() => go(1)}>
                    {completed === 12
                      ? "Review roadmap"
                      : completed
                        ? "Continue learning"
                        : "Start learning"}
                    <ArrowRight />
                  </button>
                  <div className="progress">
                    <div className="row">
                      <span>Overall progress</span>
                      <b>{percent}%</b>
                    </div>
                    <div className="meter">
                      <i style={{ width: percent + "%" }} />
                    </div>
                  </div>
                </div>
              </section>
              <div className="grid">
                {timeline()}
                <div className="stack">
                  {coverage}
                  <button className="coach" onClick={() => go(3)}>
                    <span className="tile">
                      <Sparkles />
                    </span>
                    <span className="grow">
                      <b>Ask your advisor</b>
                      <small>Get help with your next step</small>
                    </span>
                    <ArrowRight />
                  </button>
                </div>
              </div>
            </>
          )}
          {tab === 1 && (
            <>
              <div className="row wrap">
                <h1>{p.role}</h1>
                <div className="actions wrap">
                  <button className="btn soft" onClick={() => revise()}>
                    {sample ? "Personalize" : "Edit as new plan"}
                  </button>
                  <button className="btn soft" onClick={() => calendar(j)}>
                    <Download />
                    Calendar
                  </button>
                  <button className="btn" onClick={() => window.print()}>
                    <Printer />
                    Print / PDF
                  </button>
                </div>
              </div>
              {timeline(true)}
              <p>
                Calendar milestones count from today. Estimates round each phase
                up to a full week at {j.profile.hours} hours per week.
              </p>
              {!!p.sources.length && (
                <p>Study references · {p.sources.join(", ")}</p>
              )}
              <button className="text" onClick={() => go(4)}>
                Open study resources <ArrowRight />
              </button>
            </>
          )}
          {tab === 2 && (
            <>
              <h1>Skill analysis</h1>
              <div className="grid">
                <section className="card">
                  <h2>{p.role}</h2>
                  <p>
                    Coverage compares your listed skills with the plan
                    checklist. It does not estimate hiring odds.
                  </p>
                  <h3>Matched skills</h3>
                  <div className="pills">
                    {p.required
                      .filter((x) => !p.missing.includes(x))
                      .map((x) => (
                        <span className="pill yes" key={x}>
                          {x}
                        </span>
                      ))}
                    {!count && "No matches yet."}
                  </div>
                  <h3>Skills to learn</h3>
                  <div className="pills">
                    {p.missing.map((x) => (
                      <span className="pill" key={x}>
                        {x}
                      </span>
                    ))}
                    {!p.missing.length && "All items matched."}
                  </div>
                  {!!j.profile.jd && (
                    <p>
                      Detected in the job posting ·{" "}
                      {p.keywords.join(", ") || "No recognized keywords"}
                    </p>
                  )}
                  <button className="text" onClick={() => revise()}>
                    Update skills in a new plan <ArrowRight />
                  </button>
                </section>
                {coverage}
              </div>
              <section className="card">
                <h2>Compare another path</h2>
                <p>
                  See how the same skills match a different built-in checklist.
                </p>
                <select
                  aria-label="Compare another role"
                  value={compare}
                  onChange={(e) => pick(e.target.value)}
                >
                  {Object.keys(roles).map((x) => (
                    <option key={x}>{x}</option>
                  ))}
                </select>
                <h3>
                  {roles[compare].length - gaps.length} of{" "}
                  {roles[compare].length} skills matched
                </h3>
                <p>To learn · {gaps.join(", ") || "All skills matched"}</p>
                <button className="text" onClick={() => revise(compare)}>
                  Plan this path <ArrowRight />
                </button>
              </section>
            </>
          )}
          {tab === 3 && (
            <Chat
              key={j.id}
              j={j}
              docs={space.docs}
              next={next}
              available={!!online?.ai}
              sync={space.sync && !!online?.history}
              update={(messages) => patch({ messages })}
            />
          )}
          {tab === 4 && (
            <Library
              docs={space.docs}
              j={j}
              update={(docs) => save((prev) => ({ ...prev, docs }))}
            />
          )}
          {tab === 5 && (
            <>
              <h1>My plans</h1>
              {space.saved.map((a, i) => (
                <section className="card row wrap" key={a.id}>
                  <span className="tile">
                    <Mountain />
                  </span>
                  <div className="grow">
                    <h2>{a.plan.role}</h2>
                    <small>
                      {i === 0 ? "Sample · " : ""}
                      {a.plan.mode} · {a.done.length}/12 tasks
                    </small>
                  </div>
                  <button className="btn soft" onClick={() => select(i)}>
                    Open
                    <ArrowRight />
                  </button>
                  {i !== 0 && (
                    <button
                      aria-label={"Delete " + a.plan.role}
                      onClick={() => remove(i)}
                    >
                      <Trash2 />
                    </button>
                  )}
                </section>
              ))}
            </>
          )}
          {tab === 6 && (
            <>
              <h1>Settings</h1>
              <section className="card">
                <h2>Connections</h2>
                <p>
                  Configuration only. Credentials are checked when a service
                  runs.
                </p>
                {["AI advisor", "Pinecone retrieval", "Upstash history"].map(
                  (label, i) => (
                    <article className="row" key={label}>
                      {label}
                      <b>
                        {!online
                          ? "Unavailable"
                          : [online.ai, online.vectors, online.history][i]
                            ? "Configured"
                            : "Off"}
                      </b>
                    </article>
                  ),
                )}
                {!!online?.providers?.length && (
                  <>
                    <h3>AI fallback order</h3>
                    <p>
                      When a service is unavailable, your request may go to the
                      next enabled provider. OpenRouter selects a free model
                      hosted by a third party.
                    </p>
                    {online.providers.map(({ name, state }, index) => (
                      <article key={name} className="row">
                        <span>
                          {index + 1}.{" "}
                          {name === "openrouter"
                            ? "OpenRouter Free"
                            : name === "gemini"
                              ? "Gemini"
                              : "Groq"}
                        </span>
                        <b>{state}</b>
                      </article>
                    ))}
                  </>
                )}
                {online?.history && (
                  <label className="check">
                    <input
                      type="checkbox"
                      checked={space.sync}
                      onChange={() => save({ ...space, sync: !space.sync })}
                    />
                    Cache recent chat with Upstash for 24 hours, including demo
                    conversations
                  </label>
                )}
                <button className="text" onClick={check}>
                  Refresh status
                </button>
              </section>
              <section className="card">
                <h2>Browser storage</h2>
                <p>
                  Plans, notes, extracted text and conversations stay in this
                  browser profile. Anyone using it can read them. Clearing local
                  data leaves any optional server cache to expire within 24
                  hours.
                </p>
                <button
                  className="text"
                  onClick={() => {
                    if (
                      confirm(
                        "Erase all plans, documents, notes and messages on this browser?",
                      )
                    ) {
                      localStorage.removeItem(key);
                      localStorage.removeItem(key + ":demo-chat");
                      save(initial);
                      go(0);
                    }
                  }}
                >
                  Clear browser data <Trash2 />
                </button>
              </section>
            </>
          )}
          {tab === 7 && (
            <ProfileForm
              key={JSON.stringify(start)}
              start={start}
              docs={space.docs}
              available={!!online?.ai}
              create={create}
            />
          )}
        </main>
      </div>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
