"""Editable role benchmarks. These are curriculum suggestions, not hiring scores."""

import re

# Required skills, capstone, reference
ROLES = {
    "Frontend Developer": (
        "HTML|CSS|JavaScript|Git|React|TypeScript|Accessibility|Testing|REST APIs|Performance",
        "a responsive travel planner with saved trips, accessible search and offline feedback",
        "React Learn",
        "react.dev/learn",
    ),
    "Backend Developer": (
        "Python|SQL|Git|REST APIs|Testing|Docker|Redis|Authentication|System design|CI/CD",
        "a booking API that prevents overlapping reservations under concurrent requests",
        "FastAPI tutorial",
        "fastapi.tiangolo.com/tutorial/",
    ),
    "Full Stack Developer": (
        "JavaScript|TypeScript|React|Node.js|SQL|Git|REST APIs|Authentication|Testing|Docker",
        "a shared inventory app with permissions, search and an audit trail",
        "Full Stack Open",
        "fullstackopen.com/en/",
    ),
    "Software Engineer": (
        "Java|DSA|OOP|Git|SQL|REST APIs|Testing|Operating systems|System design|Networking",
        "a task scheduler with retry limits and an execution log",
        "Java learning hub",
        "dev.java/learn/",
    ),
    "Data Analyst": (
        "Excel|SQL|Statistics|Python|Pandas|Power BI|Data visualization|Communication",
        "a sales dashboard explaining a drop in repeat customers",
        "Power BI learning hub",
        "learn.microsoft.com/en-us/training/powerplatform/power-bi/",
    ),
    "Data Scientist": (
        "Python|SQL|Statistics|Pandas|NumPy|Machine learning|Scikit-learn|Data visualization|Experiment design",
        "a churn forecasting study with a baseline and an error analysis",
        "Scikit-learn guide",
        "scikit-learn.org/stable/user_guide.html",
    ),
    "ML Engineer": (
        "Python|Statistics|Machine learning|PyTorch|Scikit-learn|Docker|MLOps|REST APIs|Testing",
        "a prediction service with drift monitoring and a reproducible evaluation",
        "PyTorch tutorials",
        "pytorch.org/tutorials/",
    ),
    "AI Engineer": (
        "Python|SQL|Machine learning|LLMs|RAG|Embeddings|Evaluation|REST APIs|Docker",
        "a document assistant with citations, abstention and an evaluation set",
        "Hugging Face course",
        "huggingface.co/learn/llm-course/",
    ),
    "Data Engineer": (
        "Python|SQL|Data modeling|ETL|Spark|Airflow|Docker|AWS|Testing",
        "a restartable daily data pipeline with quality checks",
        "Apache Airflow",
        "airflow.apache.org/docs/apache-airflow/stable/",
    ),
    "DevOps Engineer": (
        "Linux|Networking|Git|Docker|Kubernetes|Terraform|CI/CD|AWS|Monitoring",
        "a reproducible deployment with health checks and rollback",
        "Kubernetes basics",
        "kubernetes.io/docs/tutorials/kubernetes-basics/",
    ),
    "SOC Analyst": (
        "Networking|Linux|SIEM|Incident response|Log analysis|Python|Windows|Communication",
        "a triage workbook for synthetic authentication alerts",
        "Microsoft Sentinel",
        "learn.microsoft.com/en-us/azure/sentinel/",
    ),
    "Product Designer": (
        "Figma|User research|Wireframing|Prototyping|Accessibility|Design systems|Usability testing",
        "a tested mobile checkout redesign with a case study",
        "Accessibility fundamentals",
        "www.w3.org/WAI/fundamentals/",
    ),
    "Product Manager": (
        "User research|Analytics|SQL|Prioritization|Communication|Experiment design|Agile",
        "a product brief with an experiment to improve activation",
        "Scrum guide",
        "scrumguides.org/scrum-guide.html",
    ),
    "Android Developer": (
        "Kotlin|Git|Android|Jetpack Compose|REST APIs|Testing|SQL|Accessibility",
        "an offline-first transit companion",
        "Android courses",
        "developer.android.com/courses",
    ),
}
EXTRA = "Angular|Vue|Next.js|MongoDB|C++|C#|Go|Rust|Java|Spring Boot|PostgreSQL|GraphQL|Tableau|TensorFlow|Azure|GCP|Tailwind CSS|Express|Figma|Scala|Django|Flask|FastAPI|React Native|Flutter|Swift|Jira|Leadership|Writing|Research|Project management|Marketing|Sales|Finance|Accounting|Customer service|Strategy|Presentation"
ALIASES = {
    "react.js": "React",
    "reactjs": "React",
    "nodejs": "Node.js",
    "js": "JavaScript",
    "ts": "TypeScript",
    "html5": "HTML",
    "css3": "CSS",
    "rest": "REST APIs",
    "rest api": "REST APIs",
    "apis": "REST APIs",
    "ml": "Machine learning",
    "sklearn": "Scikit-learn",
    "a11y": "Accessibility",
    "tailwind": "Tailwind CSS",
    "gitHub": "Git",
    "postgres": "PostgreSQL",
    "data structures": "DSA",
    "unit testing": "Testing",
    "jest": "Testing",
    "llm": "LLMs",
    "excel": "Excel",
    "powerbi": "Power BI",
}
KNOWN = {v.casefold(): v for row in ROLES.values() for v in row[0].split("|")}
KNOWN.update({v.casefold(): v for v in EXTRA.split("|")})
KNOWN.update({k.casefold(): v for k, v in ALIASES.items()})


def unique(values):
    return list({v.strip().casefold(): v.strip() for v in values if v.strip()}.values())


def detect(text):
    return unique(
        [
            v
            for k, v in KNOWN.items()
            if re.search(r"(?<![\w])" + re.escape(k) + r"(?![\w])", text, re.IGNORECASE)
        ]
    )


def match(role):
    q = (
        role.lower()
        .replace("-", " ")
        .replace("front end", "frontend")
        .replace("back end", "backend")
    )
    for word, title in [
        ("fullstack", "Full Stack"),
        ("full stack", "Full Stack"),
        ("front", "Frontend"),
        ("back", "Backend"),
        ("machine learning", "ML "),
        ("ai/ml", "AI "),
        ("ux", "Product Designer"),
        ("ui designer", "Product Designer"),
        ("cyber", "SOC"),
        ("sde", "Software"),
        ("software developer", "Software"),
    ]:
        if re.search(
            r"\b"
            + re.escape(word)
            + {"front": "(?:end)?", "back": "(?:end)?", "cyber": "(?:security)?"}.get(
                word, ""
            )
            + r"\b",
            q,
        ):
            return next(v for v in ROLES if v.startswith(title))
    return next(
        (v for v in ROLES if re.search(r"\b" + re.escape(v.lower()) + r"\b", q)), None
    )


# Practice briefs pair a realistic failure case with an observable outcome.
LABS = {
    "Frontend Developer": "Build a keyboard-only search box with a loading state, a retry action and a useful empty result. Check the tab order by hand.",
    "Backend Developer": "Send two requests for the last seat at the same time. Write a test proving that only one reservation succeeds.",
    "Full Stack Developer": "Build an editable inventory table. Simulate a rejected edit and show that the UI returns to the last saved state.",
    "Software Engineer": "Implement a job queue and test duplicate jobs, retries and empty inputs. Explain the time cost of each operation.",
    "Data Analyst": "Clean duplicate transaction rows and reconcile monthly totals with the raw data. Chart one trend and explain a possible bias.",
    "Data Scientist": "Compare a simple baseline with one model on a held-out time period. Inspect five large errors and check for leakage.",
    "ML Engineer": "Serve a small model behind an endpoint. Measure median and tail latency, then validate malformed requests.",
    "AI Engineer": "Collect ten answerable and five unanswerable questions. Score citation accuracy and count unsupported answers.",
    "Data Engineer": "Ingest two days of mock events, then replay the first day. Verify row counts and totals stay unchanged.",
    "DevOps Engineer": "Deploy a toy service locally, introduce a failed health check and time a rollback to a known working version.",
    "SOC Analyst": "Build a timeline from synthetic sign-in logs. Record the evidence that distinguishes a routine login from an incident.",
    "Product Designer": "Prototype two checkout flows. Observe where three volunteers hesitate and revise the least clear screen.",
    "Product Manager": "Interview three potential users. Rank their pain points and define one success metric and one guardrail for a proposed change.",
    "Android Developer": "Test an offline edit across device rotation and a restart. Reconnect and verify that it syncs exactly once.",
}

for skill in [
    "XGBoost",
    "Transformers",
    "Wav2Vec2",
    "YOLO",
    "OpenCV",
    "Computer vision",
    "Roboflow",
    "Librosa",
    "MySQL",
    "Hugging Face BGE",
    "Pinecone",
    "LangChain",
    "LangGraph",
    "Streamlit",
    "GitHub",
    "GitHub Actions",
    "GitHub Copilot",
    "BoT-SORT",
    "ReID",
    "Llama 3.3 70B",
    "CCNA",
    "Vite",
    "DBMS",
    "Data cleaning",
    "Feature extraction",
    "Model training",
    "Data curation",
    "CLI",
    "Jupyter",
    "Keras",
    "PowerPoint",
    "Matplotlib",
    "Seaborn",
    "Flask",
    "Jenkins",
    "Microservices",
    "Bash",
    "HTML",
    "CSS",
    "React",
    "Vue.js",
    "Ruby",
    "PHP",
    "Django REST Framework",
    "Cassandra",
    "Kafka",
    "Elasticsearch",
    "Selenium",
    "Jest",
    "GraphQL",
    "Cypress",
    "Google Analytics",
    "WordPress",
    "Spring",
    "JDBC",
    "Scala",
    "Snowflake",
    "Databricks",
    "Looker",
    "Postman",
    "Kubernetes",
    "Figma",
    "Google Sheets",
    "Golang",
]:
    KNOWN[skill.casefold()] = skill
KNOWN.update(
    {
        "object-oriented programming": "OOP",
        "yolov12": "YOLO",
        "yolov12n": "YOLO",
        "data structures & algorithms": "DSA",
        "data structures and algorithms": "DSA",
        "linux/cli": "Linux",
        "golang": "Go",
        "fast api": "FastAPI",
        "restful apis": "REST APIs",
        "continuous integration": "CI/CD",
        "amazon web services": "AWS",
    }
)
