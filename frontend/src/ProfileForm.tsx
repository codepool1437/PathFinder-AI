import JourneyMotion from "./JourneyMotion";
import { useEffect, useRef, useState } from "react";
import { ArrowRight, FileUp, LoaderCircle, X } from "lucide-react";
import {
  roles,
  events,
  pause,
  reduced,
  type Plan,
  extract,
  context,
  type Doc,
  type Journey,
  type Profile,
} from "./model";
export default function ProfileForm({
  start,
  docs,
  available,
  create,
}: {
  start: Profile;
  docs: Doc[];
  available: boolean;
  create: (j: Journey) => void;
}) {
  const [form, set] = useState({ ...start, ai: available && start.ai });
  const [skills, change] = useState(start.skills.join(", "));
  const [busy, wait] = useState(""),
    [error, fail] = useState(""),
    [message, tell] = useState("");
  const [useDocs, include] = useState(false);
  const [review, setReview] = useState<Record<string, string>>({});
  const [stage, setStage] = useState(-1);
  const request = useRef<AbortController | null>(null);
  useEffect(() => () => request.current?.abort(), []);
  function cancel() {
    request.current?.abort();
    setStage(-1);
    wait("");
  }
  const fields: Record<string, string> = {
    current_role: "Current role",
    education: "Education & grades",
    experience: "Experience",
    projects: "Projects",
    certifications: "Certifications",
    goals: "Career objectives",
    industries: "Industries",
  };
  const sections = Object.entries(review)
    .filter(([, v]) => v.trim())
    .map(([k, v]) => fields[k] + " — " + v.trim());
  const background = [...sections, form.background.trim()]
    .filter(Boolean)
    .join("\n");
  const list = Array.from(
    new Set(
      skills
        .split(/[,;\n]/)
        .map((s) => s.trim())
        .filter(Boolean),
    ),
  );
  const toggle = (item: string) =>
    change(
      (list.includes(item)
        ? list.filter((x) => x !== item)
        : [...list, item]
      ).join(", "),
    );
  async function read(file: File) {
    wait("Reading PDF…");
    fail("");
    tell("");
    try {
      const result = await extract(file, form.ai),
        cv = result.extracted_data;
      set({
        ...form,
        name: (cv.name || form.name).slice(0, 50),
        background:
          form.background === start.background && start.background
            ? ""
            : form.background,
      });
      setReview(
        Object.fromEntries(Object.keys(fields).map((k) => [k, cv[k] || ""])),
      );
      if (cv.skills) change(cv.skills);
      tell(
        result.mode +
          " extraction · " +
          (cv.skills
            ? "Review the imported skills before continuing."
            : "No recognized skills. Add them below."),
      );
    } catch (e) {
      fail(String(e));
    } finally {
      wait("");
    }
  }
  async function submit() {
    fail("");
    const profile = {
      ...form,
      name: form.name.trim(),
      role: form.role.trim(),
      skills: list,
      background,
      context: "",
    };
    if (list.length > 100 || list.some((x) => x.length > 75))
      return fail(
        "Use up to 100 comma-separated skills, each 75 characters or fewer.",
      );
    if (background.length > 7000)
      return fail("Shorten your résumé details to 7,000 characters.");
    if (!profile.role) return fail("Enter a target role.");
    const controller = new AbortController();
    request.current = controller;
    const { signal } = controller;
    setStage(0);
    wait("Building your roadmap…");
    fail("");
    try {
      const { name, ...payload } = profile;
      const plan = await events<Plan>(
        "analyze-profile",
        {
          ...payload,
          context: useDocs ? context(docs, form.role + " " + skills) : "",
        },
        signal,
        async ({ stage }) => {
          const index = [
            "profile_parser",
            "reference_search",
            "career_coach",
            "curriculum",
          ].indexOf(stage || "");
          if (index < 0 || signal.aborted) return;
          if (!reduced()) await pause(540);
          if (index < 3 && !signal.aborted) setStage(index + 1);
        },
      );
      if (signal.aborted) return;
      setStage(4);
      await pause(reduced() ? 420 : 900);
      if (signal.aborted) return;
      create({
        id: crypto.randomUUID(),
        profile,
        plan,
        done: [],
        messages: [],
        notes: {},
      });
    } catch (e) {
      if (!signal.aborted) fail(String(e));
    } finally {
      if (!signal.aborted) {
        setStage(-1);
        wait("");
      }
    }
  }
  return (
    <form
      className="card editor"
      onSubmit={(e) => {
        e.preventDefault();
        submit();
      }}
    >
      {stage >= 0 && (
        <JourneyMotion count={stage} role={form.role} cancel={cancel} />
      )}
      <fieldset disabled={!!busy}>
        <div className="row wrap">
          <div>
            <h2>Build a career roadmap</h2>
            <p>Start with a résumé or enter your details below.</p>
          </div>
          <label className="btn soft">
            <FileUp />
            Import PDF
            <input
              className="file"
              type="file"
              accept=".pdf"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) read(f);
                e.target.value = "";
              }}
            />
          </label>
        </div>
        <small>
          Import replaces the listed skills. PDFs are processed by the server
          without saving the file. Maximum 5 MB, 35 pages.
        </small>
        <div className="modebox">
          <label className="check">
            <input
              type="checkbox"
              disabled={!available}
              checked={form.ai}
              onChange={(e) => set({ ...form, ai: e.target.checked })}
            />
            Use AI for résumé import and planning
          </label>
          <small>
            {!available
              ? "Demo mode · AI provider unavailable. All planning tools still work."
              : form.ai
                ? "Your résumé, profile and selected excerpts may be sent to Groq, Google Gemini or a free model provider via OpenRouter on retry. Remove private details first."
                : "Demo mode · All tools are available. Use the advisor separately for AI tutoring."}
          </small>
        </div>
        {message && <p role="status">{message}</p>}
        {!!Object.keys(review).length && (
          <details open className="review">
            <summary>Review résumé details</summary>
            <p>
              Check the original sections and correct any mistakes. Leave fields
              blank to omit them.
            </p>
            {Object.entries(fields).map(([k, label]) => (
              <label key={k}>
                {label}
                <textarea
                  aria-label={label}
                  rows={Math.max(
                    1,
                    Math.min(7, Math.ceil(review[k].length / 95)),
                  )}
                  placeholder="Not provided"
                  value={review[k]}
                  onChange={(e) =>
                    setReview({ ...review, [k]: e.target.value })
                  }
                />
              </label>
            ))}
          </details>
        )}
        <div className="pair">
          <label>
            Display name
            <input
              maxLength={50}
              placeholder="Your first name"
              value={form.name}
              onChange={(e) => set({ ...form, name: e.target.value })}
            />
          </label>
          <label>
            Target role
            <input
              placeholder="Choose a path or type your own"
              required
              list="roles"
              maxLength={75}
              value={form.role}
              onChange={(e) => set({ ...form, role: e.target.value })}
            />
            <datalist id="roles">
              {Object.keys(roles).map((r) => (
                <option key={r}>{r}</option>
              ))}
            </datalist>
          </label>
        </div>
        <div className="pills">
          {Object.keys(roles).map((r) => (
            <button
              type="button"
              aria-pressed={form.role === r}
              key={r}
              className={form.role === r ? "pill yes" : "pill"}
              onClick={() => set({ ...form, role: r })}
            >
              {r}
            </button>
          ))}
        </div>
        <label>
          Current skills
          <textarea
            rows={2}
            value={skills}
            onChange={(e) => change(e.target.value)}
            placeholder="Separate skills with commas"
          />
        </label>
        <div className="pills">
          {(Object.prototype.hasOwnProperty.call(roles, form.role)
            ? roles[form.role]
            : list
          ).map((x) => (
            <button
              type="button"
              key={x}
              className={list.includes(x) ? "pill yes" : "pill"}
              onClick={() => toggle(x)}
            >
              {x}
              {list.includes(x) ? <X /> : " +"}
            </button>
          ))}
        </div>
        <label>
          Time per week · {form.hours} hours
          <input
            type="range"
            min="1"
            max="40"
            value={form.hours}
            onChange={(e) => set({ ...form, hours: +e.target.value })}
          />
        </label>
        <label>
          Job description{" "}
          <small>Optional · Recognized skills get priority</small>
          <textarea
            maxLength={6000}
            value={form.jd}
            rows={3}
            placeholder="Paste a job posting here…"
            onChange={(e) => set({ ...form, jd: e.target.value })}
          />
        </label>
        <label>
          Background, coursework or goals
          <textarea
            rows={3}
            maxLength={7000}
            value={form.background}
            onChange={(e) => set({ ...form, background: e.target.value })}
          />
        </label>
        <small>
          {background.length.toLocaleString()} / 7,000 characters including
          imported sections
        </small>
        {!!docs.length && (
          <label className="check">
            <input
              type="checkbox"
              checked={useDocs}
              onChange={(e) => include(e.target.checked)}
            />
            Include relevant library passages in planning
          </label>
        )}
        <small>
          Each new plan is saved separately in this browser. Your existing
          progress stays intact.
        </small>
      </fieldset>
      {error && <p role="alert">{error}</p>}
      <button className="btn" disabled={!!busy}>
        {busy || "Create roadmap"}
        {busy ? <LoaderCircle className="spin" /> : <ArrowRight />}
      </button>
    </form>
  );
}
