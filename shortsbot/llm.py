"""LLM access. Default: Claude through the official Anthropic SDK.

Every call asks for JSON that matches a schema, so the rest of the app
always gets structured data back.
"""

from __future__ import annotations

import json
import re

import requests


class LLMError(RuntimeError):
    pass


class LLM:
    def __init__(self, cfg: dict):
        self.cfg = cfg.get("llm", {})
        self.provider = self.cfg.get("provider", "claude")

    # ------------------------------------------------------------------
    def ready(self) -> bool:
        if self.provider == "claude":
            return bool(self.cfg.get("anthropic_api_key"))
        return bool(self.cfg.get("base_url") and self.cfg.get("model"))

    def json(self, system: str, prompt: str, schema: dict, max_tokens: int = 16000) -> dict:
        if not self.ready():
            raise LLMError("AI is not set up. Add your API key in Settings.")
        if self.provider == "claude":
            return self._claude(system, prompt, schema, max_tokens)
        return self._openai_compatible(system, prompt, schema, max_tokens)

    # ------------------------------------------------------------------
    def _claude(self, system: str, prompt: str, schema: dict, max_tokens: int) -> dict:
        import anthropic

        client = anthropic.Anthropic(api_key=self.cfg["anthropic_api_key"])
        try:
            response = client.beta.messages.create(
                model=self.cfg.get("claude_model") or "claude-opus-5-5",
                max_tokens=max_tokens,
                system=system,
                messages=[{"role": "user", "content": prompt}],
                output_config={
                    "effort": "medium",
                    "format": {"type": "json_schema", "schema": schema},
                },
                # If a request is declined by a safety classifier, let the API
                # retry it on a suitable fallback model inside the same call.
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
        except anthropic.AuthenticationError as e:
            raise LLMError("Claude API key is invalid. Check it in Settings.") from e
        except anthropic.RateLimitError as e:
            raise LLMError("Claude rate limit reached, will try again later.") from e
        except anthropic.APIStatusError as e:
            raise LLMError(f"Claude API error {e.status_code}: {e.message}") from e
        except anthropic.APIConnectionError as e:
            raise LLMError("Cannot reach the Claude API. Check your internet.") from e

        if response.stop_reason == "refusal":
            raise LLMError("Claude declined this request.")
        if response.stop_reason == "max_tokens":
            raise LLMError("Claude's answer was cut off (max_tokens).")
        text = next((b.text for b in response.content if b.type == "text"), "")
        return json.loads(text)

    def _openai_compatible(self, system: str, prompt: str, schema: dict, max_tokens: int) -> dict:
        url = self.cfg["base_url"].rstrip("/") + "/chat/completions"
        headers = {"Content-Type": "application/json"}
        if self.cfg.get("api_key"):
            headers["Authorization"] = f"Bearer {self.cfg['api_key']}"
        body = {
            "model": self.cfg["model"],
            "max_tokens": max_tokens,
            "messages": [
                {"role": "system", "content": system + "\n\nReply with ONLY a JSON object "
                 "that matches this JSON schema:\n" + json.dumps(schema)},
                {"role": "user", "content": prompt},
            ],
        }
        try:
            r = requests.post(url, headers=headers, json=body, timeout=300)
        except requests.RequestException as e:
            raise LLMError(f"Cannot reach the AI server: {e}") from e
        if r.status_code >= 400:
            raise LLMError(f"AI server error {r.status_code}: {r.text[:300]}")
        text = r.json()["choices"][0]["message"]["content"] or ""
        return parse_json_loose(text)


def parse_json_loose(text: str) -> dict:
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, re.S)
        if not m:
            raise LLMError("AI did not return JSON.")
        return json.loads(m.group(0))
