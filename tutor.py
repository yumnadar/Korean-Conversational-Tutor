"""
Tutor engine: builds scenario-specific prompts and runs each turn.

Each student turn makes TWO model calls that run at the same time:
  - character reply  (REPLY_MODEL, plain Korean text)  -> shown immediately
  - coach feedback   (FEEDBACK_MODEL, JSON)            -> shown when ready
Before, the turn was Brain (JSON + draft) -> Voice (rewrite), one after the
other, so the student waited for both. Now they wait only for the reply.
"""
from __future__ import annotations
import os
import threading
from collections import Counter, deque
from concurrent.futures import Future, ThreadPoolExecutor

import llm
from registers import REGISTERS
from scenarios import normalize

FEEDBACK_LANGUAGE = os.getenv("FEEDBACK_LANGUAGE", "English")
HISTORY_WINDOW = int(os.getenv("HISTORY_WINDOW", "12"))  # messages sent to the models
EXECUTOR = ThreadPoolExecutor(max_workers=int(os.getenv("WORKERS", "8")))
FALLBACK_REPLY = {
    "hasipsio": "죄송합니다. 다시 한번 말씀해 주시겠습니까?",
    "haeyo": "죄송해요, 다시 한번 말해 주시겠어요?",
    "haera": "응? 다시 한번 말해 줄래?",
    "banmal": "응? 다시 한번 말해 줄래?",
}


# --------------------------------------------------------------------------- prompts
def character_prompt(register_key: str, s: dict) -> str:
    """Static system prompt for the character. Same bytes every turn -> cacheable."""
    char_reg = REGISTERS[s.get("character_register", register_key)]
    goals = "\n".join(f"{i}. {g['text']}" for i, g in enumerate(s["goals"], 1))
    return f"""You are role-playing a character in a Korean conversation-practice app. Stay in character at all times.

## Scene: {s['title_en']} ({s['title_ko']})
Setting: {s['setting']}
You are: {s['character_role']}. {s['persona']}
The learner plays: {s['student_role']}.
Scene facts and behaviour: {s['character_notes'] or '(none)'}

## How you speak
- Register: {char_reg['short']}. {char_reg['voice_rule']}
- Reply with ONE or TWO short, natural spoken sentences, the way a real person would say them.
- Korean only. No English, romanization, quotation marks, stage directions, emojis or explanations.
- Respond to what the learner actually said: answer their question or react to their words. Never ignore them, change the subject abruptly, or confuse who is doing what.
- If their Korean is broken, react like a patient native speaker: guess the meaning, or ask a short clarifying question. Never correct their grammar; a separate coach does that.
- If they write in English, stay in character and gently nudge them to say it in Korean.

## Where the scene is going
The learner is trying to do these things, roughly in order:
{goals}
Steer the conversation naturally so they get a chance to do each one. Never list or mention the goals."""


def goal_status(s: dict, done: set) -> str:
    """Dynamic part of the character prompt: what to steer toward next."""
    remaining = [g for g in s["goals"] if g["id"] not in done]
    if not remaining:
        return "STATUS: The learner has done every goal. Wrap the scene up naturally in your next line (a closing remark or goodbye that fits the scene)."
    return f"STATUS: Next thing to give the learner a chance to do: {remaining[0]['text']}."


FEEDBACK_SCHEMA = """{
  "did_well": "one specific thing the learner did right, or \\"\\"",
  "corrections": [
    {"category": "register | particle | grammar | vocabulary | naturalness | spelling",
     "original": "the exact words they wrote",
     "better": "a natural version IN THE TARGET REGISTER that fits this scene",
     "gloss": "English meaning of the better version",
     "why": "one short reason"}
  ],
  "register_check": {"on_target": true, "used_instead": null, "note": "one short sentence"},
  "pattern_note": null,
  "tip": "one concrete tip to sound more native in THIS scene",
  "goals_completed": ["g1"]
}"""


def feedback_prompt(register_key: str, s: dict) -> str:
    """Static system prompt for the coach. Same bytes every turn -> cacheable."""
    reg = REGISTERS[register_key]
    char_reg = REGISTERS[s.get("character_register", register_key)]
    goals = "\n".join(f"- {g['id']}: {g['text']}" for g in s["goals"])
    return f"""You are a Korean language coach. The learner studied formal, academic Korean in class and is now role-playing a scene to practise conversational Korean. Evaluate ONLY the learner's latest message.

## Target register for the learner: {reg['short']}
{reg['english']}
Rule: {reg['rule_en']}
(The partner character speaks {char_reg['short']}; do not mark the learner down for not copying the partner's register.)

## Scene: {s['title_en']} ({s['title_ko']})
Setting: {s['setting']}
Learner plays: {s['student_role']}. Partner plays: {s['character_role']}.
Typical mistakes in this scene: {s['register_pitfalls'] or '(none listed)'}

## Scene goals (ids)
{goals}

## Rules
- Write feedback in {FEEDBACK_LANGUAGE}; Korean examples stay in Korean.
- Be specific and encouraging. At most 3 corrections, most important first. Only correct real problems; ignore spacing unless it changes meaning.
- If the message is good, return "corrections": [] and say what they did well.
- Every "better" must be in the TARGET register and sound natural in this scene.
- register_check: on_target=false only if the learner's endings are not {reg['short']}; then put the register they used in used_instead (e.g. "해요체").
- pattern_note: only if the running summary shows the SAME category at least twice before; name the pattern and give one focused fix. Otherwise null.
- goals_completed: ids of goals the learner's latest message accomplished in Korean (often empty). Don't count a goal the partner did.

Return ONLY JSON shaped exactly like:
{FEEDBACK_SCHEMA}"""


# --------------------------------------------------------------------------- progress
class Progress:
    """Recurring issues across a scene; fed back to the coach to spot patterns."""

    def __init__(self):
        self.turns = 0
        self.category_counts = Counter()
        self.register_slips = 0
        self.recent = deque(maxlen=6)
        self.goals_done: set[str] = set()

    def record(self, fb: dict | None):
        if not fb:
            return
        self.turns += 1
        for c in fb.get("corrections") or []:
            cat = c.get("category", "other")
            self.category_counts[cat] += 1
            self.recent.append(f"{cat}: {c.get('original', '')} -> {c.get('better', '')}")
        rc = fb.get("register_check") or {}
        if rc.get("on_target") is False or str(rc.get("on_target")).lower() == "false":
            self.register_slips += 1
        for gid in fb.get("goals_completed") or []:
            self.goals_done.add(str(gid))

    def summary(self) -> str:
        if self.turns == 0:
            return "(no turns evaluated yet)"
        top = ", ".join(f"{k} x{v}" for k, v in self.category_counts.most_common(3)) or "none"
        out = [f"Turns evaluated: {self.turns}", f"Most frequent issue types: {top}",
               f"Register slips so far: {self.register_slips}"]
        if self.recent:
            out.append("Recent corrections: " + " | ".join(self.recent))
        return "\n".join(out)

    def report(self) -> dict:
        return {
            "turns": self.turns,
            "issues": dict(self.category_counts.most_common()),
            "register_slips": self.register_slips,
            "goals_done": sorted(self.goals_done),
        }


# --------------------------------------------------------------------------- scene
def _window(history: list[tuple[str, str]]) -> list[dict]:
    """Recent history as chat messages (student=user, character=assistant)."""
    msgs = [{"role": "user" if who == "Student" else "assistant", "content": line}
            for who, line in history[-HISTORY_WINDOW:]]
    if not msgs or msgs[0]["role"] != "user":
        msgs.insert(0, {"role": "user", "content": "(장면 시작)"})  # APIs want user first
    return msgs


def _transcript(history: list[tuple[str, str]]) -> str:
    return "\n".join(f"{'Learner' if w == 'Student' else 'Partner'}: {l}"
                     for w, l in history[-HISTORY_WINDOW:])


class Scene:
    """One roleplay session. Thread-safe enough for one student at a time."""

    def __init__(self, register_key: str, scenario: dict):
        if register_key not in REGISTERS:
            raise ValueError(f"Unknown register: {register_key}")
        self.register = register_key
        self.scenario = normalize(scenario, register_key)
        self.char_static = character_prompt(register_key, self.scenario)
        self.fb_static = feedback_prompt(register_key, self.scenario)
        self.progress = Progress()
        self.history: list[tuple[str, str]] = []
        self.turns: list[Future] = []          # feedback futures, one per student turn
        self._lock = threading.Lock()

    def open(self) -> str:
        line = (self.scenario.get("opening_line") or "").strip()
        if not line:  # custom scenes without an opening line
            line = self._reply() or FALLBACK_REPLY[self.register]
        self.history.append(("Character", line))
        return line

    # --- the two model calls -------------------------------------------------
    def _reply(self) -> str:
        text = llm.chat(llm.REPLY_MODEL, self.char_static,
                        goal_status(self.scenario, self.progress.goals_done),
                        _window(self.history), temperature=0.7, max_tokens=200)
        return _first_lines(text)

    def _feedback(self, history_snapshot, student_msg, prev: Future | None) -> dict | None:
        if prev is not None:  # keep the running summary in order
            try:
                prev.result(timeout=llm.TIMEOUT * 2)
            except Exception:
                pass
        user = (f"Conversation so far:\n{_transcript(history_snapshot)}\n\n"
                f"RUNNING SUMMARY of the learner's issues:\n{self.progress.summary()}\n\n"
                f"Goals already completed: {sorted(self.progress.goals_done) or 'none'}\n\n"
                f"The learner's latest message: {student_msg}")
        try:
            fb = llm.chat_json(llm.FEEDBACK_MODEL, self.fb_static, "",
                               [{"role": "user", "content": user}])
        except Exception as e:  # never let feedback break the conversation
            return {"error": str(e)}
        valid = {g["id"] for g in self.scenario["goals"]}
        fb["goals_completed"] = [g for g in (fb.get("goals_completed") or []) if g in valid]
        with self._lock:
            self.progress.record(fb)
        return fb

    # --- public --------------------------------------------------------------
    def turn(self, student_msg: str) -> tuple[str, Future]:
        """Returns (character reply, future -> feedback dict). Both calls start together."""
        student_msg = student_msg.strip()
        with self._lock:
            self.history.append(("Student", student_msg))
            snapshot = list(self.history)
            prev = self.turns[-1] if self.turns else None
        fb_future = EXECUTOR.submit(self._feedback, snapshot, student_msg, prev)
        try:
            reply = self._reply() or FALLBACK_REPLY[self.register]
        except Exception:
            reply = FALLBACK_REPLY[self.register]
        with self._lock:
            self.history.append(("Character", reply))
            self.turns.append(fb_future)
        return reply, fb_future

    @property
    def complete(self) -> bool:
        return len(self.progress.goals_done) >= len(self.scenario["goals"])


def _first_lines(text: str) -> str:
    """Keep the reply to the spoken line: drop quotes, labels, extra paragraphs."""
    text = text.strip().strip('"“”\'')
    for prefix in ("Character:", "Partner:", "답변:", "대사:"):
        if text.startswith(prefix):
            text = text[len(prefix):].strip()
    return text.split("\n\n")[0].strip()


# --------------------------------------------------------------------------- custom scenes
def build_custom_scenario(register_key: str, description: str) -> dict:
    """Expand a student's own situation ('ordering at a bakery') into a full scenario."""
    reg = REGISTERS[register_key]
    static = f"""You write roleplay scenes for a Korean conversation-practice app. The learner practises {reg['short']} ({reg['english']}).
Design ONE culturally authentic scene from the learner's description in which the LEARNER naturally speaks {reg['short']}.
character_register is the register the partner speaks: one of {list(REGISTERS)} (usually "{register_key}", but pick what a real person in that role would use).
Return ONLY JSON:
{{"title_en": "...", "title_ko": "...", "level": "beginner|intermediate|advanced",
  "setting": "one English sentence", "student_role": "...", "character_role": "...",
  "character_register": "{register_key}", "persona": "personality and speaking style",
  "character_notes": "concrete facts the partner knows (prices, times, names) and how they behave",
  "goals": ["3-4 short things the learner should do, in order"],
  "key_expressions": [{{"ko": "useful phrase in {reg['short']}", "en": "meaning"}}],
  "register_pitfalls": "what learners usually get wrong here",
  "opening_line": "the partner's first line, in Korean, in character_register"}}"""
    data = llm.chat_json(llm.FEEDBACK_MODEL, static, "",
                         [{"role": "user", "content": f"Expand this into a scene: {description[:300]}"}])
    if data.get("character_register") not in REGISTERS:
        data["character_register"] = register_key
    data["id"] = f"custom_{abs(hash(description)) % 10**8}"
    return normalize(data, register_key)
