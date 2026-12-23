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
export function load(): Space {
  try {
    const raw = localStorage.getItem(key);
    if (raw) return JSON.parse(raw);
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
