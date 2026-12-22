"""LLM access. Default: Google Gemini (free tier). Also Claude, OpenAI, Groq,
DeepSeek, Mistral, OpenRouter, Ollama or any OpenAI-compatible server.

Every call asks for JSON that matches a schema, so the rest of the app
always gets structured data back.
"""

from __future__ import annotations

import json
import logging
import re
import time

import requests

log = logging.getLogger("shortsbot")
GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta"
# Waits between retries when a service is busy (HTTP 429/5xx). Busy spells are usually short.
RETRY_DELAYS = (5, 15, 40)
BUSY = (429, 500, 502, 503, 504)


def post_with_retry(send) -> requests.Response:
    """Call send() again after a pause while the server answers 'busy'."""
    r = send()
    for wait in RETRY_DELAYS:
        if r.status_code not in BUSY:
            break
        retry_after = r.headers.get("Retry-After", "")
        wait = min(int(retry_after), 60) if retry_after.isdigit() else wait
        log.info("AI service busy (%s), retrying in %ss", r.status_code, wait)
        time.sleep(wait)
        r = send()
    return r


class LLMError(RuntimeError):
    pass


class LLMBusy(LLMError):
    """Temporary: the AI service is overloaded, rate limited or unreachable. Try again later."""


# Every provider the app can use. "openai"-kind providers speak the OpenAI
# chat-completions protocol, so any compatible server also works ("custom").
PROVIDERS: dict[str, dict] = {
    "gemini": {"name": "Google Gemini", "kind": "gemini", "free": True,
               "model": "gemini-2.5-flash", "key_url": "https://aistudio.google.com/apikey"},
    "groq": {"name": "Groq", "kind": "openai", "free": True,
             "base_url": "https://api.groq.com/openai/v1", "model": "llama-3.3-70b-versatile",
             "key_url": "https://console.groq.com/keys"},
    "openrouter": {"name": "OpenRouter", "kind": "openai", "free": False,
                   "base_url": "https://openrouter.ai/api/v1", "model": "openrouter/auto",
                   "key_url": "https://openrouter.ai/keys"},
    "claude": {"name": "Anthropic Claude", "kind": "claude", "free": False,
               "model": "claude-opus-5-5", "key_url": "https://platform.claude.com/settings/keys"},
    "openai": {"name": "OpenAI", "kind": "openai", "free": False,
               "base_url": "https://api.openai.com/v1", "model": "gpt-4o-mini",
               "key_url": "https://platform.openai.com/api-keys"},
    "deepseek": {"name": "DeepSeek", "kind": "openai", "free": False,
                 "base_url": "https://api.deepseek.com/v1", "model": "deepseek-chat",
                 "key_url": "https://platform.deepseek.com/api_keys"},
    "mistral": {"name": "Mistral AI", "kind": "openai", "free": False,
                "base_url": "https://api.mistral.ai/v1", "model": "mistral-small-latest",
                "key_url": "https://console.mistral.ai/api-keys"},
    "ollama": {"name": "Ollama (local)", "kind": "openai", "free": True, "no_key": True,
               "base_url": "http://localhost:11434/v1", "model": "llama3.1",
               "key_url": "https://ollama.com/download"},
    "custom": {"name": "Custom (OpenAI-compatible)", "kind": "openai", "free": False,
               "base_url": "", "model": "", "key_url": ""},
}


class LLM:
    def __init__(self, cfg: dict):
        llm = cfg.setdefault("llm", {})
        self.provider = llm.get("provider", "gemini")
        if self.provider not in PROVIDERS:
            self.provider = "gemini"
        self.spec = PROVIDERS[self.provider]
        self.settings = llm.setdefault("providers", {}).setdefault(self.provider, {})
        self.key = (self.settings.get("api_key") or "").strip()
        self.model = (self.settings.get("model") or self.spec.get("model") or "").strip()
        self.base_url = (self.settings.get("base_url") or self.spec.get("base_url") or "").strip()

    # ------------------------------------------------------------------
    def ready(self) -> bool:
        if self.spec["kind"] == "openai":
            return bool(self.base_url and self.model and (self.key or self.spec.get("no_key")
                                                          or self.provider == "custom"))
        return bool(self.key)

    def json(self, system: str, prompt: str, schema: dict, max_tokens: int = 16000) -> dict:
        if not self.ready():
            raise LLMError(f"AI ({self.spec['name']}) is not set up. Add the API key in Settings.")
        kind = self.spec["kind"]
        if kind == "gemini":
            return self._gemini(system, prompt, schema, max_tokens)
        if kind == "claude":
            return self._claude(system, prompt, schema, max_tokens)
        return self._openai_compatible(system, prompt, schema, max_tokens)

    def list_models(self) -> list[str]:
        """Model names the provider offers (for the Settings picker)."""
        try:
            if self.spec["kind"] == "gemini":
                r = requests.get(f"{GEMINI_BASE}/models", headers={"x-goog-api-key": self.key},
                                 params={"pageSize": 200}, timeout=20)
                r.raise_for_status()
                return sorted(m["name"].removeprefix("models/") for m in r.json().get("models", [])
                              if "generateContent" in m.get("supportedGenerationMethods", []))
            if self.spec["kind"] == "claude":
                import anthropic
                return [m.id for m in anthropic.Anthropic(api_key=self.key).models.list()]
            headers = {"Authorization": f"Bearer {self.key}"} if self.key else {}
            r = requests.get(self.base_url.rstrip("/") + "/models", headers=headers, timeout=20)
            r.raise_for_status()
            return sorted(m["id"] for m in r.json().get("data", []))
        except Exception as e:
            raise LLMError(f"Could not list models: {e}") from e

    # ------------------------------------------------------------------
    def _gemini(self, system: str, prompt: str, schema: dict, max_tokens: int) -> dict:
        key, model = self.key, self.model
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
        if r.status_code == 400 and re.search(r"schema|too many states|constraint", r.text, re.I):
            # Older API versions, or a schema Gemini finds too big: describe it in the prompt instead.
            body["generationConfig"].pop("responseJsonSchema")
            body["contents"][0]["parts"][0]["text"] += (
                "\n\nReply with ONLY a JSON object matching this JSON schema:\n" + json.dumps(schema))
            r = self._gemini_post(model, key, body)
        if r.status_code == 404:
            # The model name was retired: switch to the best available Flash model.
            new_model = best_gemini_model(key)
            if new_model and new_model != model:
                log.warning("Gemini model %s not found, using %s", model, new_model)
                self.model = new_model
                self.settings["model"] = new_model
                r = self._gemini_post(new_model, key, body)
        if r.status_code in BUSY:
            # Still overloaded: try another free Flash model just for this request.
            for alt in gemini_fallback_models(key, exclude=self.model):
                log.warning("Gemini %s is busy (%s), trying %s", self.model, r.status_code, alt)
                r = self._gemini_post(alt, key, body)
                if r.status_code not in BUSY:
                    break
        if r.status_code in (401, 403) or (r.status_code == 400 and "API key" in r.text):
            raise LLMError("Gemini API key is invalid. Check it in Settings.")
        if r.status_code == 429:
            raise LLMBusy("Gemini free limit reached for now, will try again later.")
        if r.status_code in BUSY:
            raise LLMBusy(f"Gemini is overloaded right now ({r.status_code}); the job will run again later.")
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
            return post_with_retry(lambda: requests.post(f"{GEMINI_BASE}/models/{model}:generateContent",
                                                         headers={"x-goog-api-key": key}, json=body,
                                                         timeout=300))
        except requests.RequestException as e:
            raise LLMBusy(f"Cannot reach the Gemini API: {e}") from e

    def _claude(self, system: str, prompt: str, schema: dict, max_tokens: int) -> dict:
        import anthropic

        client = anthropic.Anthropic(api_key=self.key)
        try:
            response = client.beta.messages.create(
                model=self.model,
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
            raise LLMBusy("Claude rate limit reached, will try again later.") from e
        except anthropic.APIStatusError as e:
            if e.status_code in BUSY or e.status_code == 529:
                raise LLMBusy(f"Claude is overloaded right now ({e.status_code}).") from e
            raise LLMError(f"Claude API error {e.status_code}: {e.message}") from e
        except anthropic.APIConnectionError as e:
            raise LLMBusy("Cannot reach the Claude API. Check your internet.") from e

        if response.stop_reason == "refusal":
            raise LLMError("Claude declined this request.")
        if response.stop_reason == "max_tokens":
            raise LLMError("Claude's answer was cut off (max_tokens).")
        text = next((b.text for b in response.content if b.type == "text"), "")
        return json.loads(text)

    def _openai_compatible(self, system: str, prompt: str, schema: dict, max_tokens: int) -> dict:
        url = self.base_url.rstrip("/") + "/chat/completions"
        headers = {"Content-Type": "application/json"}
        if self.key:
            headers["Authorization"] = f"Bearer {self.key}"
        body = {
            "model": self.model,
            "max_tokens": min(max_tokens, 8000),
            "messages": [
                {"role": "system", "content": system + "\n\nReply with ONLY a JSON object "
                 "that matches this JSON schema:\n" + json.dumps(schema)},
                {"role": "user", "content": prompt},
            ],
            "response_format": {"type": "json_object"},
        }
        try:
            r = post_with_retry(lambda: requests.post(url, headers=headers, json=body, timeout=300))
            if r.status_code == 400 and "response_format" in r.text:
                body.pop("response_format")
                r = post_with_retry(lambda: requests.post(url, headers=headers, json=body, timeout=300))
        except requests.RequestException as e:
            raise LLMBusy(f"Cannot reach {self.spec['name']}: {e}") from e
        if r.status_code in (401, 403):
            raise LLMError(f"{self.spec['name']} API key is invalid. Check it in Settings.")
        if r.status_code == 429:
            raise LLMBusy(f"{self.spec['name']} rate limit reached, will try again later.")
        if r.status_code in BUSY:
            raise LLMBusy(f"{self.spec['name']} is overloaded right now ({r.status_code}).")
        if r.status_code >= 400:
            raise LLMError(f"{self.spec['name']} error {r.status_code}: {r.text[:300]}")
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


def gemini_fallback_models(key: str, exclude: str = "", limit: int = 2) -> list[str]:
    """Other usable Flash models (lite ones included), newest first."""
    try:
        r = requests.get(f"{GEMINI_BASE}/models", headers={"x-goog-api-key": key},
                         params={"pageSize": 200}, timeout=30)
        r.raise_for_status()
    except requests.RequestException:
        return []
    names = []
    for m in r.json().get("models", []):
        name = m.get("name", "").removeprefix("models/")
        if (name != exclude and "generateContent" in m.get("supportedGenerationMethods", [])
                and "flash" in name and not any(x in name for x in ("image", "tts", "live", "audio", "exp",
                                                                    "preview", "thinking"))):
            names.append(name)

    def version(n: str):
        m = re.search(r"gemini-(\d+(?:\.\d+)?)", n)
        return (float(m.group(1)) if m else 0.0, "lite" not in n)
    return sorted(names, key=version, reverse=True)[:limit]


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
