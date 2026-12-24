"""Optional live checks with synthetic data. Never output keys or request bodies."""

import sys
import uuid
from functools import partial

from . import config as c
from . import providers as provider


def completion(name):
    r = provider.generate(
        "Reply with JSON containing ok set to true.", {"test": True}, True, only=name
    )
    return r.get("ok") is True


def streaming(name):
    return bool(
        "".join(
            provider.stream_answer("Reply with OK.", {"message": "Hello"}, only=name)
        ).strip()
    )


def redis():
    token = str(uuid.uuid4())
    try:
        messages = [{"role": "user", "content": "connection check"}]
        provider.cache(token, messages)
        return provider.cache(token) == messages
    finally:
        provider.cache(token, delete=True)


def main():
    names = {"groq": "Groq", "gemini": "Gemini", "openrouter": "OpenRouter"}
    print("AI order", " -> ".join(names[n] for n in provider.order()) or "Demo only")
    for row in provider.status():
        print(names[row["name"]], row["state"])
    if "--live" not in sys.argv:
        print(
            "Use --live to send test requests to configured providers. This can consume quota."
        )
        return
    failed = False
    checks = []
    for key in provider.order():
        if key == "openrouter" and c.OPENROUTER and not provider.configured(key):
            print("OpenRouter blocked. Use OPENROUTER_MODEL=openrouter/free")
            failed = True
            continue
        checks.append(
            (names[key] + " JSON", provider.configured(key), partial(completion, key))
        )
        if "--stream" in sys.argv:
            checks.append(
                (
                    names[key] + " streaming",
                    provider.configured(key),
                    partial(streaming, key),
                )
            )
    if "--ai-only" not in sys.argv:
        checks.extend(
            [
                ("Upstash", c.REDIS or c.TOKEN, redis),
                (
                    "Pinecone and embeddings",
                    c.PINE,
                    lambda: bool(
                        provider.retrieve("Data Analyst skills learning roadmap")
                    ),
                ),
            ]
        )
    for name, enabled, test in checks:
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
