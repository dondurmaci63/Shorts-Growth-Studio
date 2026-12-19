"""LLM access. Default: Google Gemini (free tier). Optional: Claude, or any
OpenAI-compatible server.

Every call asks for JSON that matches a schema, so the rest of the app
always gets structured data back.
"""

from __future__ import annotations

import json
import logging
import re

import requests

log = logging.getLogger("shortsbot")
GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta"


class LLMError(RuntimeError):
    pass


class LLM:
    def __init__(self, cfg: dict):
        self.cfg = cfg.get("llm", {})
        self.provider = self.cfg.get("provider", "gemini")

    # ------------------------------------------------------------------
    def ready(self) -> bool:
        if self.provider == "gemini":
            return bool(self.cfg.get("gemini_api_key"))
        if self.provider == "claude":
            return bool(self.cfg.get("anthropic_api_key"))
        return bool(self.cfg.get("base_url") and self.cfg.get("model"))

    def json(self, system: str, prompt: str, schema: dict, max_tokens: int = 16000) -> dict:
        if not self.ready():
            raise LLMError("AI is not set up. Add your API key in Settings.")
        if self.provider == "gemini":
            return self._gemini(system, prompt, schema, max_tokens)
        if self.provider == "claude":
            return self._claude(system, prompt, schema, max_tokens)
        return self._openai_compatible(system, prompt, schema, max_tokens)

    # ------------------------------------------------------------------
    def _gemini(self, system: str, prompt: str, schema: dict, max_tokens: int) -> dict:
        key = self.cfg["gemini_api_key"].strip()
        model = (self.cfg.get("gemini_model") or "gemini-2.5-flash").strip()
        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "maxOutputTokens": max_tokens,
                "responseMimeType": "application/json",
                "responseJsonSchema": schema,
            },
        }
        r = self._gemini_post(model, key, body)
        if r.status_code == 400 and "responseJsonSchema" in r.text:
            # Older API versions: no JSON-schema field, describe it in the prompt instead.
            body["generationConfig"].pop("responseJsonSchema")
            body["contents"][0]["parts"][0]["text"] += (
                "\n\nReply with ONLY a JSON object matching this JSON schema:\n" + json.dumps(schema))
            r = self._gemini_post(model, key, body)
        if r.status_code == 404:
            # The model name was retired: switch to the best available Flash model.
            new_model = best_gemini_model(key)
            if new_model and new_model != model:
                log.warning("Gemini model %s not found, using %s", model, new_model)
                self.cfg["gemini_model"] = new_model
                r = self._gemini_post(new_model, key, body)
        if r.status_code in (401, 403) or (r.status_code == 400 and "API key" in r.text):
            raise LLMError("Gemini API key is invalid. Check it in Settings.")
        if r.status_code == 429:
            raise LLMError("Gemini free limit reached for now, will try again later.")
        if r.status_code >= 400:
            raise LLMError(f"Gemini error {r.status_code}: {r.text[:300]}")
        data = r.json()
        cands = data.get("candidates") or []
        if not cands:
            raise LLMError(f"Gemini returned no answer: {data.get('promptFeedback', '')}")
        parts = cands[0].get("content", {}).get("parts") or []
        text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        if cands[0].get("finishReason") == "MAX_TOKENS" and not text.strip().endswith("}"):
            raise LLMError("Gemini's answer was cut off (max tokens).")
        return parse_json_loose(text)

    @staticmethod
    def _gemini_post(model: str, key: str, body: dict) -> requests.Response:
        try:
            return requests.post(f"{GEMINI_BASE}/models/{model}:generateContent",
                                 headers={"x-goog-api-key": key}, json=body, timeout=300)
        except requests.RequestException as e:
            raise LLMError(f"Cannot reach the Gemini API: {e}") from e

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


def best_gemini_model(key: str) -> str | None:
    """Pick the newest stable 'flash' model this key can use."""
    try:
        r = requests.get(f"{GEMINI_BASE}/models", headers={"x-goog-api-key": key},
                         params={"pageSize": 200}, timeout=30)
        r.raise_for_status()
    except requests.RequestException:
        return None
    names = []
    for m in r.json().get("models", []):
        name = m.get("name", "").removeprefix("models/")
        if ("generateContent" in m.get("supportedGenerationMethods", [])
                and "flash" in name and not any(x in name for x in ("lite", "image", "tts", "live",
                                                                    "audio", "exp", "preview", "thinking"))):
            names.append(name)
    if not names:
        return None

    def version(n: str):
        m = re.search(r"gemini-(\d+(?:\.\d+)?)", n)
        return (float(m.group(1)) if m else 0.0, -len(n))
    return max(names, key=version)
