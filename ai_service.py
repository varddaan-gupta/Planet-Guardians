"""AI integration framework.

The game's AI features (generating quiz questions, grading open-ended
answers, giving hints) are written against a small provider interface,
`AIProvider`, instead of being hard-wired to one vendor. The UI code never
talks to a specific model API directly -- it calls `run_ai_task(page, ...)`,
and whatever provider is currently registered handles it in the background.

The bundled implementation, `OllamaProvider`, talks to a locally running
Ollama server (https://ollama.com) over its REST API using only the
standard library. To use a different local or hosted model later, subclass
`AIProvider` and call `set_provider(YourProvider())` once at startup --
nothing else in the app needs to change.

Setup for the default Ollama provider:
    1. Install Ollama: https://ollama.com/download
    2. Pull a model:     ollama pull llama3.2
    3. Make sure it's running (the desktop app, or `ollama serve`)
"""

import json
import re
import urllib.error
import urllib.request

OLLAMA_HOST = "http://localhost:11434"
OLLAMA_MODEL = "llama3.2"  # change to any model you've pulled, e.g. "mistral", "phi3", "qwen2.5"


# ---------------------------------------------------------------------------
# Provider interface
# ---------------------------------------------------------------------------

class AIProvider:
    """Abstract interface every AI backend must implement.

    Implementations run on a background thread (see `run_ai_task` below), so
    they're free to block on network I/O -- just raise on failure and return
    a plain dict on success.
    """

    def is_available(self):
        """Cheap check used to enable/disable AI buttons in the UI."""
        raise NotImplementedError

    def generate_question(self, goal_id, goal_name):
        """-> {"question": str, "options": [4 strings], "correct_index": int, "explanation": str}"""
        raise NotImplementedError

    def grade_reflection(self, goal_id, goal_name, prompt_text, user_answer):
        """-> {"score": int 0-100, "verdict": "strong"|"partial"|"weak", "feedback": str}"""
        raise NotImplementedError

    def hint(self, goal_name, question_text):
        """-> {"hint": str}"""
        raise NotImplementedError


def _extract_json(text):
    """Local models often wrap JSON in prose or code fences -- pull out the
    first {...} block and parse that."""
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        text = match.group(0)
    return json.loads(text.strip())


# ---------------------------------------------------------------------------
# Ollama implementation
# ---------------------------------------------------------------------------

class OllamaProvider(AIProvider):
    """Talks to a local Ollama server's /api/chat endpoint using only the
    standard library, so no extra HTTP dependency is required."""

    def __init__(self, host=OLLAMA_HOST, model=OLLAMA_MODEL):
        self.host = host.rstrip("/")
        self.model = model

    def is_available(self):
        try:
            req = urllib.request.Request(f"{self.host}/api/tags")
            with urllib.request.urlopen(req, timeout=2) as resp:
                return resp.status == 200
        except Exception:
            return False

    def _chat(self, system, user, max_tokens=400):
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "stream": False,
            "options": {"num_predict": max_tokens},
        }
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            f"{self.host}/api/chat",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            raise RuntimeError(
                f"Could not reach Ollama at {self.host}. Make sure `ollama serve` "
                f"is running and you've pulled the model with "
                f"`ollama pull {self.model}`. ({exc})"
            ) from exc
        return body.get("message", {}).get("content", "")

    def generate_question(self, goal_id, goal_name):
        system = (
            "You are a quiz generator for a UN Sustainable Development Goals "
            "education game. Respond ONLY with raw JSON, no markdown fences, "
            "no preamble, no trailing text. The JSON object must have exactly "
            'these keys: "question" (string), "options" (array of exactly 4 '
            'strings), "correct_index" (integer 0-3), "explanation" (string, '
            "one short sentence)."
        )
        user = (
            f"Write one new, original multiple-choice quiz question about UN "
            f"Sustainable Development Goal {goal_id}: {goal_name}. Keep it "
            f"factual, appropriate for a general audience, and vary the angle "
            f"so it doesn't repeat the most common trivia."
        )
        text = self._chat(system, user, max_tokens=400)
        data = _extract_json(text)
        required = {"question", "options", "correct_index", "explanation"}
        if not required.issubset(data) or len(data["options"]) != 4:
            raise ValueError("The model returned an unexpected question format.")
        return data

    def grade_reflection(self, goal_id, goal_name, prompt_text, user_answer):
        system = (
            "You are grading a short reflective answer in a Sustainable "
            "Development Goals education game. Respond ONLY with raw JSON, "
            "no markdown fences, no preamble. The JSON object must have "
            'exactly these keys: "score" (integer 0-100), "verdict" (one of '
            '"strong", "partial", "weak"), "feedback" (string, at most two '
            "sentences, encouraging and specific)."
        )
        user = (
            f"Goal {goal_id}: {goal_name}\n"
            f"Prompt given to the player: {prompt_text}\n"
            f"Player's answer: {user_answer}\n\n"
            "Evaluate relevance, thoughtfulness, and basic factual soundness."
        )
        text = self._chat(system, user, max_tokens=300)
        data = _extract_json(text)
        required = {"score", "verdict", "feedback"}
        if not required.issubset(data):
            raise ValueError("The model returned an unexpected grading format.")
        return data

    def hint(self, goal_name, question_text):
        system = (
            "You are a hint-giver in a Sustainable Development Goals quiz "
            'game. Respond ONLY with raw JSON: {"hint": string}. Give a short '
            "hint, at most 20 words, that nudges the player without revealing "
            "the answer directly."
        )
        user = f"Goal: {goal_name}\nQuestion: {question_text}\nGive a subtle hint."
        text = self._chat(system, user, max_tokens=150)
        data = _extract_json(text)
        if "hint" not in data:
            raise ValueError("The model returned an unexpected hint format.")
        return data


# ---------------------------------------------------------------------------
# Provider registry -- swap this out to plug in a different backend.
# ---------------------------------------------------------------------------

_provider = OllamaProvider()


def get_provider():
    return _provider


def set_provider(provider):
    """Register a different AIProvider implementation (e.g. a hosted API,
    another local runtime, or a mock for tests)."""
    global _provider
    _provider = provider


def ai_available():
    return _provider.is_available()


def run_ai_task(page, task_name, on_success, on_error, **kwargs):
    """Runs an AIProvider method on a background thread using Flet's own
    thread-safe runner (`page.run_thread`), then hands the result to a
    callback that's free to update controls and call page.update().
    """

    def worker():
        try:
            provider = get_provider()
            method = getattr(provider, task_name)
            result = method(**kwargs)
            on_success(result)
        except Exception as exc:  # noqa: BLE001 - surface any failure to the UI
            on_error(str(exc))

    page.run_thread(worker)