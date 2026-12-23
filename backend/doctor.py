"""Optional live checks with synthetic data. Never output keys or request bodies."""

import sys
import uuid

from . import config as c
from . import providers as provider


def groq():
    r = provider.generate(
        "Reply with JSON containing ok set to true.", {"test": True}, True
    )
    return r.get("ok") is True


def redis():
    token = str(uuid.uuid4())
    try:
        messages = [{"role": "user", "content": "connection check"}]
        provider.cache(token, messages)
        return provider.cache(token) == messages
    finally:
        provider.cache(token, delete=True)


def main():
    if "--live" not in sys.argv:
        print(
            "Use --live to send test requests to configured providers. This can consume quota."
        )
        return
    failed = False
    for name, enabled, test in [
        ("Groq", c.GROQ, groq),
        ("Upstash", c.REDIS or c.TOKEN, redis),
        (
            "Pinecone and embeddings",
            c.PINE,
            lambda: bool(provider.retrieve("Data Analyst skills learning roadmap")),
        ),
    ]:
        if not enabled:
            print(name, "SKIPPED (not configured)")
            continue
        try:
            if not test():
                raise ValueError()
            print(name, "OK")
        except Exception as exc:  # noqa: BLE001 - suppress provider-specific secrets
            failed = True
            code = getattr(getattr(exc, "response", None), "status_code", "")
            print(
                name,
                "FAILED",
                type(exc).__name__,
                code,
                "Check credentials, dependencies, model and index contents.",
            )
    sys.exit(int(failed))


if __name__ == "__main__":
    main()
