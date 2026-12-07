"""
One small interface over several LLM backends, configured with env vars.

    LLM_PROVIDER     ollama | openai | anthropic | mock      (default: ollama)
    REPLY_MODEL      model that voices the character (Korean quality matters most)
    FEEDBACK_MODEL   model that grades the student and returns JSON
    LLM_BASE_URL     for 'openai': any OpenAI-compatible endpoint
                     (OpenAI, OpenRouter, DeepSeek, Gemini, Upstage Solar, Groq…)
    LLM_API_KEY      API key for openai/anthropic (or OPENAI_API_KEY / ANTHROPIC_API_KEY)
    OLLAMA_HOST      for 'ollama' (default http://localhost:11434)
    LLM_TIMEOUT      seconds per request (default 60)

The system prompt is passed in two parts:
    static   identical for every turn of a scene (register, persona, rules)
    dynamic  changes per turn (goal progress, running summary)
Keeping the static part first and byte-identical lets paid APIs cache it,
which cuts both latency and input cost on every turn after the first.
"""
from __future__ import annotations
import json
import logging
import os
import re
import time

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format="%(asctime)s %(message)s")
log = logging.getLogger("llm")

PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower()

_DEFAULT_MODELS = {
    "ollama": ("ingu627/exaone4.0:32b", "qwen3:8b"),
    "openai": ("gpt-6-luna", "gpt-6-luna"),
    "anthropic": ("claude-haiku-5-5", "claude-haiku-5-5"),
    "mock": ("mock", "mock"),
}
_reply_default, _feedback_default = _DEFAULT_MODELS.get(PROVIDER, ("", ""))
REPLY_MODEL = os.getenv("REPLY_MODEL", _reply_default)
FEEDBACK_MODEL = os.getenv("FEEDBACK_MODEL", _feedback_default)
TIMEOUT = float(os.getenv("LLM_TIMEOUT", "60"))

_THINK = re.compile(r"<think>.*?</think>|<thought>.*?</thought>", re.DOTALL)
_client = None


def _get_client():
    global _client
    if _client is not None:
        return _client
    if PROVIDER == "ollama":
        import ollama
        _client = ollama.Client(host=os.getenv("OLLAMA_HOST", "http://localhost:11434"), timeout=TIMEOUT)
    elif PROVIDER == "openai":
        from openai import OpenAI
        _client = OpenAI(
            base_url=os.getenv("LLM_BASE_URL") or None,
            api_key=os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY"),
            timeout=TIMEOUT, max_retries=2,
        )
    elif PROVIDER == "anthropic":
        import anthropic
        _client = anthropic.Anthropic(
            api_key=os.getenv("LLM_API_KEY") or os.getenv("ANTHROPIC_API_KEY"),
            timeout=TIMEOUT, max_retries=2,
        )
    elif PROVIDER == "mock":
        _client = "mock"
    else:
        raise RuntimeError(f"Unknown LLM_PROVIDER: {PROVIDER}")
    return _client


def chat(model: str, static: str, dynamic: str, messages: list[dict], *,
         json_mode: bool = False, temperature: float = 0.7, max_tokens: int = 400) -> str:
    """Send one chat request; returns the text (reasoning tags stripped)."""
    t0 = time.perf_counter()
    text = _chat(model, static, dynamic, messages, json_mode, temperature, max_tokens)
    log.info("%s %s %s %.2fs", PROVIDER, model, "json" if json_mode else "text", time.perf_counter() - t0)
    return text


def _chat(model, static, dynamic, messages, json_mode, temperature, max_tokens) -> str:
    client = _get_client()
    system = static + ("\n\n" + dynamic if dynamic else "")

    if PROVIDER == "mock":
        return _mock(json_mode, messages)

    if PROVIDER == "ollama":
        resp = client.chat(
            model=model,
            messages=[{"role": "system", "content": system}, *messages],
            format="json" if json_mode else None,
            think=False,
            keep_alive="30m",  # keep both models in memory between turns
            options={"temperature": temperature, "num_predict": max_tokens, "num_ctx": 8192},
        )
        msg = resp["message"] if isinstance(resp, dict) else resp.message
        text = msg["content"] if isinstance(msg, dict) else msg.content

    elif PROVIDER == "openai":
        kwargs = dict(
            model=model,
            messages=[{"role": "system", "content": system}, *messages],
            max_completion_tokens=max_tokens,
        )
        # OpenAI reasoning models (gpt-5+, gpt-6, o-series) reject custom temperature.
        # Short chat turns don't need thinking: "none" is fastest and cheapest.
        if re.match(r"^(openai/)?(gpt-[56]|o\d)", model):
            effort = os.getenv("REASONING_EFFORT", "none")
            if effort:
                kwargs["reasoning_effort"] = effort
        else:
            kwargs["temperature"] = temperature
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        resp = client.chat.completions.create(**kwargs)
        text = resp.choices[0].message.content or ""

    else:  # anthropic
        resp = client.messages.create(
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            system=[
                {"type": "text", "text": static, "cache_control": {"type": "ephemeral"}},
                *([{"type": "text", "text": dynamic}] if dynamic else []),
            ],
            messages=messages,
        )
        text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")

    return _THINK.sub("", text).strip()


def chat_json(model: str, static: str, dynamic: str, messages: list[dict], **kw) -> dict:
    """chat() in JSON mode, with one retry if the model returns broken JSON."""
    last_err = None
    for attempt in range(2):
        raw = chat(model, static, dynamic, messages, json_mode=True,
                   temperature=kw.get("temperature", 0.3) if attempt == 0 else 0.0,
                   max_tokens=kw.get("max_tokens", 900))
        try:
            return parse_json(raw)
        except (ValueError, json.JSONDecodeError) as e:
            last_err = e
    raise ValueError(f"Model did not return valid JSON: {last_err}")


def parse_json(raw: str) -> dict:
    raw = (raw or "").strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw)
    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end == -1:
        raise ValueError(f"No JSON in model output: {raw[:200]!r}")
    return json.loads(raw[start:end + 1])


# --------------------------------------------------------------------------- mock
def _mock(json_mode: bool, messages: list[dict]) -> str:
    """Canned responses so the UI and server can be tested with no model at all."""
    import time
    time.sleep(0.4)
    if not json_mode:
        return "아, 그렇군요! 조금 더 자세히 말해 주실 수 있어요?"
    last = messages[-1]["content"] if messages else ""
    if "Expand this into a scene" in last:
        return json.dumps({
            "title_en": "Mock custom scene", "title_ko": "테스트 장면",
            "setting": "A test setting.", "student_role": "a customer",
            "character_role": "a shop clerk", "character_register": "haeyo",
            "persona": "Friendly.", "character_notes": "",
            "goals": ["Greet", "Ask a price", "Pay"],
            "key_expressions": [{"ko": "이거 얼마예요?", "en": "How much is this?"}],
            "register_pitfalls": "", "opening_line": "어서 오세요! 찾으시는 거 있으세요?",
        }, ensure_ascii=False)
    return json.dumps({
        "did_well": "Natural word order and a clear question.",
        "corrections": [{
            "category": "register", "original": "주문하겠습니다",
            "better": "주문할게요", "gloss": "I'll order",
            "why": "-겠습니다 is too stiff in a café.",
        }],
        "register_check": {"on_target": False, "used_instead": "하십시오체",
                           "note": "Use -아/어요 endings here."},
        "pattern_note": None,
        "tip": "Drop 저는 when the subject is obvious.",
        "goals_completed": ["g1"],
    }, ensure_ascii=False)
