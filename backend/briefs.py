"""First-party study briefs, independent of the optional shared document index."""

from .catalog import LABS, ROLES, detect

# Each brief contains a sequencing rule and a way to demonstrate understanding.
GUIDES = {
    "Frontend Developer": "Start with responsive semantic HTML, focus management and component state. Test keyboard navigation, empty results and network errors before optimizing rendering. Compare a measured load trace before and after one change.",
    "Backend Developer": "Model data constraints before adding caching. Design idempotent writes and explicit errors, test two competing clients, then measure database queries. Define TTL, invalidation and a fallback for a Redis outage. Document authentication versus authorization.",
    "Full Stack Developer": "Trace one transaction from form to database. Validate on both sides, enforce ownership on the server, and revert optimistic UI on failure. Test a stale update in two tabs and record the API contract.",
    "Software Engineer": "Choose data structures from operation costs. Establish a correct baseline and test boundary cases before optimizing. Compare time and space costs and document behavior under concurrent access.",
    "Data Analyst": "Define grain and business metrics. Reconcile SQL joins against source totals before visualizing. Segment by cohort, label missing data, and explain a decision supported by the dashboard.",
    "Data Scientist": "Choose a baseline and a metric tied to a decision. Split before fitting transformations and check for leakage. Analyze false predictions by segment and document uncertainty.",
    "ML Engineer": "Build a reproducible training pipeline and a versioned inference contract. Test training-serving consistency. Track throughput, tail latency and drift, then document rollback criteria.",
    "AI Engineer": "Create an evaluation set with unanswerable questions. Compare retrieval against a keyword baseline and measure evidence quality separately from generation. Add abstention and monitor token cost.",
    "Data Engineer": "Document schema evolution, event timestamps and ownership. Make ingestion restartable with stable keys. Test late data, backfills, uniqueness and source reconciliation.",
    "DevOps Engineer": "Version infrastructure, separate build and run credentials and automate smoke tests. Track error rates and latency during rollout. Practice restoring a known working version.",
    "SOC Analyst": "Use synthetic authentication and endpoint logs. Normalize timestamps, distinguish alerts from confirmed incidents, and document evidence, escalation criteria and false positives.",
    "Product Designer": "Map the user journey before drawing screens. Test a prototype with task completion and error rate as criteria. Verify contrast and keyboard accessibility and record design revisions.",
    "Product Manager": "Start from interviews and observed pain points. Write a measurable outcome, a guardrail and a small experiment. Compare alternatives using evidence, cost and uncertainty.",
    "Android Developer": "Start with lifecycle and unidirectional state. Cache data behind a repository, handle network loss and test process restoration. Check accessibility and battery usage on device.",
}


def brief(role):
    if role not in GUIDES:
        return []
    return [
        {
            "source": role + " · PathFinder study guide",
            "text": GUIDES[role] + " Practice: " + LABS[role],
        }
    ]


def relevant(role, rows):
    if role not in ROLES:
        return []
    targets = set(ROLES[role][0].split("|"))
    data = {
        "Data Scientist",
        "Data Analyst",
        "ML Engineer",
        "AI Engineer",
        "Data Engineer",
    }
    ranked = []
    for r in rows:
        name = r["source"].casefold()
        if (
            any(k in name for k in ("data-scien", "data-analyst", "data-scientist"))
            and role not in data
        ):
            continue
        if name.startswith("pathfinder:") and name != "pathfinder:" + role.casefold():
            continue
        n = len(set(detect(r["text"])) & targets)
        explicit = (
            role.casefold() in (name + " " + r["text"]).replace("-", " ").casefold()
        )
        if n >= 2 or explicit:
            ranked.append((n + 3 * explicit, r))
    return [r for _, r in sorted(ranked, key=lambda x: -x[0])[:3]]
