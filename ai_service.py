"""AI integration: generates fresh quiz questions, grades open-ended answers,
and gives hints, using the Anthropic API. All calls run on a background
QThread so the UI never freezes while waiting on the network.

Requires:
    pip install anthropic
    export ANTHROPIC_API_KEY=sk-ant-...
"""

import json
import os

from PySide6.QtCore import QThread, Signal

try:
    from anthropic import Anthropic
except ImportError:
    Anthropic = None

# Use a small, fast model by default; swap for "claude-sonnet-5" for higher
# quality questions if you don't mind the extra latency/cost.
MODEL = "claude-haiku-4-5-20251001"


def ai_available():
    """True if the anthropic package is installed and an API key is set."""
    return Anthropic is not None and bool(os.environ.get("ANTHROPIC_API_KEY"))


def get_client():
    if Anthropic is None:
        return None
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return None
    return Anthropic(api_key=api_key)


def _extract_json(text):
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    return json.loads(text.strip())


class AIWorker(QThread):
    """Runs one AI task in the background and reports back via signals."""

    finished_ok = Signal(dict)
    finished_err = Signal(str)

    def __init__(self, task, **kwargs):
        super().__init__()
        self.task = task
        self.kwargs = kwargs

    def run(self):
        try:
            client = get_client()
            if client is None:
                raise RuntimeError(
                    "No ANTHROPIC_API_KEY found. Set it in your environment to "
                    "enable AI-generated questions and grading."
                )
            if self.task == "generate_question":
                result = self._generate_question(client, **self.kwargs)
            elif self.task == "grade_reflection":
                result = self._grade_reflection(client, **self.kwargs)
            elif self.task == "hint":
                result = self._hint(client, **self.kwargs)
            else:
                raise ValueError(f"Unknown AI task: {self.task}")
            self.finished_ok.emit(result)
        except Exception as exc:  # noqa: BLE001 - surface any failure to the UI
            self.finished_err.emit(str(exc))

    # ---- individual tasks -------------------------------------------------

    def _generate_question(self, client, goal_id, goal_name):
        system = (
            "You are a quiz generator for a UN Sustainable Development Goals "
            "education game. Respond ONLY with raw JSON, no markdown fences, "
            "no preamble, no trailing text. The JSON object must have exactly "
            "these keys: \"question\" (string), \"options\" (array of exactly "
            "4 strings), \"correct_index\" (integer 0-3), \"explanation\" "
            "(string, one short sentence)."
        )
        user = (
            f"Write one new, original multiple-choice quiz question about UN "
            f"Sustainable Development Goal {goal_id}: {goal_name}. Keep it "
            f"factual, appropriate for a general audience, and vary the angle "
            f"so it doesn't repeat the most common trivia."
        )
        resp = client.messages.create(
            model=MODEL,
            max_tokens=400,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        text = "".join(b.text for b in resp.content if b.type == "text")
        data = _extract_json(text)
        required = {"question", "options", "correct_index", "explanation"}
        if not required.issubset(data) or len(data["options"]) != 4:
            raise ValueError("AI returned an unexpected question format.")
        return data

    def _grade_reflection(self, client, goal_id, goal_name, prompt_text, user_answer):
        system = (
            "You are grading a short reflective answer in a Sustainable "
            "Development Goals education game. Respond ONLY with raw JSON, "
            "no markdown fences, no preamble. The JSON object must have "
            "exactly these keys: \"score\" (integer 0-100), \"verdict\" (one "
            "of \"strong\", \"partial\", \"weak\"), \"feedback\" (string, at "
            "most two sentences, encouraging and specific)."
        )
        user = (
            f"Goal {goal_id}: {goal_name}\n"
            f"Prompt given to the player: {prompt_text}\n"
            f"Player's answer: {user_answer}\n\n"
            "Evaluate relevance, thoughtfulness, and basic factual soundness."
        )
        resp = client.messages.create(
            model=MODEL,
            max_tokens=300,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        text = "".join(b.text for b in resp.content if b.type == "text")
        data = _extract_json(text)
        required = {"score", "verdict", "feedback"}
        if not required.issubset(data):
            raise ValueError("AI returned an unexpected grading format.")
        return data

    def _hint(self, client, goal_name, question_text):
        system = (
            "You are a hint-giver in a Sustainable Development Goals quiz "
            'game. Respond ONLY with raw JSON: {"hint": string}. Give a short '
            "hint, at most 20 words, that nudges the player without revealing "
            "the answer directly."
        )
        user = f"Goal: {goal_name}\nQuestion: {question_text}\nGive a subtle hint."
        resp = client.messages.create(
            model=MODEL,
            max_tokens=150,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        text = "".join(b.text for b in resp.content if b.type == "text")
        data = _extract_json(text)
        if "hint" not in data:
            raise ValueError("AI returned an unexpected hint format.")
        return data
