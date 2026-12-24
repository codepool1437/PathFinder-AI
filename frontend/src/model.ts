import sample from "./sample.json";
export const roles: Record<string, string[]> = sample.roles;
export type Profile = typeof sample.profile & { name: string };
export type Plan = Omit<
  typeof sample.plan,
  "sources" | "keywords" | "warnings"
> & { sources: string[]; keywords: string[]; warnings: string[] };
export type Doc = { title: string; text: string };
export type Message = {
  role: "assistant" | "user";
  content: string;
  mode?: string;
};
export type Journey = {
  profile: Profile;
  plan: Plan;
  done: number[];
  notes: Record<number, string>;
  messages: Message[];
  id: string;
};
export type Space = {
  saved: Journey[];
  index: number;
  docs: Doc[];
  sync: boolean;
};
export const initial: Space = {
  saved: [
    {
      profile: { ...sample.profile, name: "Alex Morgan" },
      plan: sample.plan,
      done: [0, 1, 2, 3],
      notes: {},
      messages: [],
      id: "sample",
    },
  ],
  index: 0,
  docs: [],
  sync: false,
};
export const blank: Profile = { ...sample.profile, name: "", skills: [] };
export const key = "pathfinder:studio:2";
export function chatKey(j: Journey) {
  if (j.id !== "sample") return j.id;
  const k = key + ":demo-chat";
  try {
    let token = localStorage.getItem(k);
    if (!token) {
      token = crypto.randomUUID();
      localStorage.setItem(k, token);
    }
    return token;
  } catch {
    return undefined;
  }
}
export function load(): Space {
  try {
    const raw = localStorage.getItem(key);
    if (raw) {
      const space: Space = JSON.parse(raw);
      if (!space.saved?.[space.index]) return initial;
      for (const j of space.saved) {
        if (j.id === "sample") j.plan = initial.saved[0].plan;
        if (j.plan.mode === "Guided") j.plan.mode = "Demo";
        if (!j.plan.totalHours) {
          j.plan.totalHours = j.plan.steps.reduce((a, b) => a + b.hours, 0);
          j.plan.summary =
            j.plan.totalHours +
            " hours of work over " +
            j.plan.steps[3].end +
            " weeks at up to " +
            j.profile.hours +
            " hours per week.";
        }
        for (const m of j.messages) if (m.mode === "Guided") m.mode = "Demo";
      }
      return space;
    }
  } catch {}
  return initial;
}
const base = (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000")
  .trim()
  .replace(/\/+$/, "")
  .replace(/\/api$/, "");
export async function api(
  path: string,
  data?: object,
  workspace?: string,
  method?: string,
) {
  const headers: Record<string, string> = {};
  if (workspace) headers["X-Workspace"] = workspace;
  if (data && !(data instanceof FormData))
    headers["Content-Type"] = "application/json";
  let r: Response;
  try {
    r = await fetch(base + "/api/" + path, {
      method: method || (data ? "POST" : "GET"),
      headers,
      body: data instanceof FormData ? data : JSON.stringify(data),
      signal: AbortSignal.timeout(95000),
    });
  } catch {
    throw Error(
      "Cannot reach the planner. Check the FastAPI server and VITE_API_URL, then try again.",
    );
  }
  const body = await r.json().catch(() => ({}));
  if (!r.ok)
    throw Error(
      typeof body.detail === "string"
        ? body.detail
        : body.detail?.[0]?.msg || "Request failed. Please try again.",
    );
  return body;
}
export async function extract(file: File, ai = false) {
  if (file.size > 5242880) throw Error("Choose a PDF under 5 MB.");
  const form = new FormData();
  form.append("file", file);
  return api("profile/extract?ai=" + ai, form);
}
export function passages(docs: Doc[], query: string) {
  const words = [
    ...new Set(query.toLowerCase().match(/[a-z0-9+#]{3,}/g) || []),
  ].filter(
    (w) =>
      ![
        "what",
        "should",
        "with",
        "about",
        "this",
        "the",
        "from",
        "does",
        "how",
        "can",
        "and",
        "pdf",
        "document",
        "for",
      ].includes(w),
  );
  return docs
    .flatMap((doc) =>
      Array.from({ length: Math.ceil(doc.text.length / 550) }, (_, i) => {
        const text = doc.text.slice(i * 550, i * 550 + 650);
        const score = words.filter((w) =>
          text.toLowerCase().includes(w),
        ).length;
        return { score, text, title: doc.title };
      }),
    )
    .filter((x) => x.score)
    .sort((a, b) => b.score - a.score);
}
export const context = (docs: Doc[], query: string) =>
  passages(docs, query)
    .slice(0, 3)
    .map((x) => x.title + " — " + x.text)
    .join("\n")
    .slice(0, 3400);
export function showWeek(s: Plan["steps"][number]) {
  return s.start === s.end
    ? "Week " + s.start
    : "Weeks " + s.start + "–" + s.end;
}
export function download(text: string, type: string, name: string) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
export function calendar(j: Journey) {
  const stamp = (d: Date) => d.toISOString().replace(/[-:]/g, "").slice(0, 8);
  const clean = (x: string) =>
    x.replace(/[\r\n]/g, " ").replace(/[\\,;]/g, "\\$&");
  const events = j.plan.steps.map((s, i) => {
    const date = new Date();
    date.setUTCDate(date.getUTCDate() + 7 * s.end - 1);
    return [
      "BEGIN:VEVENT",
      "UID:" + j.id + "-" + i + "@pathfinder",
      "DTSTAMP:" +
        new Date().toISOString().replace(/[-:]/g, "").slice(0, 15) +
        "Z",
      "DTSTART;VALUE=DATE:" + stamp(date),
      "SUMMARY:" + clean(s.title + " - " + j.plan.role),
      "DESCRIPTION:" + s.tasks.map(clean).join(" "),
      "END:VEVENT",
    ].join("\r\n");
  });
  download(
    [
      "BEGIN:VCALENDAR",
      "VERSION:2.0",
      "PRODID:-//PathFinder//Plan//EN",
      ...events,
      "END:VCALENDAR",
      "",
    ].join("\r\n"),
    "text/calendar",
    "PathFinder.ics",
  );
}

export const reduced = () =>
  window.matchMedia("(prefers-reduced-motion: reduce)").matches;
export const pause = (ms: number) =>
  new Promise<void>((resolve) => setTimeout(resolve, ms));
export async function events<T>(
  path: string,
  data: object,
  signal: AbortSignal,
  onUpdate: (row: { stage?: string; delta?: string }) => void | Promise<void>,
  id?: string,
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };
  if (id) headers["X-Workspace"] = id;
  const res = await fetch(base + "/api/" + path + "/stream", {
    method: "POST",
    body: JSON.stringify(data),
    headers,
    signal: AbortSignal.any([signal, AbortSignal.timeout(110000)]),
  });
  if (res.status === 404 || res.status === 405) {
    const value = await api(path, data, id);
    if (path === "analyze-profile")
      for (const stage of [
        "profile_parser",
        "reference_search",
        "career_coach",
        "curriculum",
      ])
        await onUpdate({ stage });
    else await onUpdate({ delta: value.response });
    return value;
  }
  if (!res.ok || !res.body) {
    const info = await res.json().catch(() => ({}));
    throw Error(
      typeof info.detail === "string"
        ? info.detail
        : info.detail?.[0]?.msg || "Request failed. Please try again.",
    );
  }
  const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  try {
    while (true) {
      const { done, value } = await reader.read();
      buffer += value || "";
      const lines = buffer.split("\n");
      buffer = done ? "" : lines.pop()!;
      for (const line of lines) {
        if (!line.trim()) continue;
        const row = JSON.parse(line);
        if (row.error) throw Error(row.error);
        if (row.done) return row.done;
        await onUpdate(row);
      }
      if (done) throw Error("Connection interrupted. Please retry.");
    }
  } finally {
    await reader.cancel().catch(() => {});
  }
}
