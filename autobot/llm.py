"""Shared Claude client and a helper for structured (schema-checked) answers."""

from typing import Type, TypeVar

import anthropic
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)

# Reads ANTHROPIC_API_KEY (or an `ant auth login` profile) automatically.
client = anthropic.Anthropic(max_retries=4)

# If Claude declines a request on safety grounds, the API retries it on a
# fallback model inside the same call.
FALLBACK_BETA = "server-side-fallback-2026-07-01"


class ClaudeError(RuntimeError):
    pass


def ask_structured(
    model: str,
    system: str,
    prompt: str,
    schema: Type[T],
    effort: str = "medium",
    max_tokens: int = 16000,
) -> T:
    """Ask Claude one question and get back a validated pydantic object."""
    response = client.beta.messages.parse(
        model=model,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": prompt}],
        output_format=schema,
        thinking={"type": "adaptive"},
        output_config={"effort": effort},
        betas=[FALLBACK_BETA],
        fallbacks="default",
    )
    if response.stop_reason == "refusal":
        raise ClaudeError("Claude declined this request.")
    if response.stop_reason == "max_tokens":
        raise ClaudeError("Claude's answer was cut off (max_tokens).")
    if response.parsed_output is None:
        raise ClaudeError("Claude returned no structured answer.")
    return response.parsed_output
