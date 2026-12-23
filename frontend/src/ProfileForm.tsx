import { useState } from "react";
import { ArrowRight, FileUp, LoaderCircle, X } from "lucide-react";
import {
  roles,
  api,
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
          [cv.education, cv.experience]
            .filter(Boolean)
            .join(" ")
            .slice(0, 1500) || form.background,
      });
      if (cv.skills) change([...list, cv.skills].join(", "));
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
      context: "",
    };
    if (!profile.role) return fail("Enter a target role.");
    wait("Building your roadmap…");
    fail("");
    try {
      const { name, ...payload } = profile;
      const plan = await api("analyze-profile", {
        ...payload,
        context:
          useDocs && form.ai ? context(docs, form.role + " " + skills) : "",
      });
      create({
        id: crypto.randomUUID(),
        profile,
        plan,
        done: [],
        messages: [],
        notes: {},
      });
    } catch (e) {
      fail(String(e));
    } finally {
      wait("");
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
          PDFs are processed by the server without saving the file. Maximum 5
          MB, 35 pages.
        </small>
        {message && <p role="status">{message}</p>}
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
          {(roles[form.role] || list).map((x) => (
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
        {available ? (
          <>
            <label className="check">
              <input
                type="checkbox"
                checked={form.ai}
                onChange={(e) => set({ ...form, ai: e.target.checked })}
              />
              Use Groq AI for this plan and advisor
            </label>
            <small>
              When enabled, profile details, uploaded résumé text, messages and
              selected excerpts may be sent to Groq. Remove sensitive
              information first.
            </small>
            {form.ai && (
              <>
                <label>
                  Education, experience and goals
                  <textarea
                    maxLength={1500}
                    rows={3}
                    value={form.background}
                    onChange={(e) =>
                      set({ ...form, background: e.target.value })
                    }
                  />
                </label>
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
              </>
            )}
          </>
        ) : (
          <p className="notice">
            Guided mode · Choose a listed role for the most specific plan. AI is
            currently unavailable.
          </p>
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
