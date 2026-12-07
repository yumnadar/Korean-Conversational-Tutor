"""
Korean speech levels (화계) the tutor can practice.

Each entry has:
  label      shown in menus
  short      compact name used in prompts and the UI pill
  menu_hint  when the register is used, shown under the label
  english    longer explanation given to the coach model
  rule_en    the concrete grammar rule the coach checks against
  voice_rule Korean instruction for whoever SPEAKS in this register
"""
from __future__ import annotations

REGISTERS = {
    "hasipsio": {
        "label": "하십시오체 — formal, deferential",
        "short": "하십시오체",
        "menu_hint": "Interviews, business meetings, presentations, announcements",
        "english": (
            "The formal deferential style with –(스)ㅂ니다 / –(스)ㅂ니까 endings. Used in "
            "broadcasting, the military, public announcements, presentations, job "
            "interviews, formal business meetings and hierarchical workplaces."
        ),
        "rule_en": (
            "Statements end in -(스)ㅂ니다, questions in -(스)ㅂ니까?, requests in -(으)십시오, "
            "suggestions in -(으)ㅂ시다 (only to equals/juniors). Use honorific -(으)시- for the "
            "listener's actions and humble forms (저, 드리다, 여쭙다) for yourself. Occasional "
            "해요체 softeners are normal in real speech, but core statements should be -습니다."
        ),
        "voice_rule": "반드시 격식 있는 하십시오체(-습니다/-ㅂ니다, -습니까)를 사용해.",
    },
    "haeyo": {
        "label": "해요체 — polite, everyday",
        "short": "해요체",
        "menu_hint": "Strangers, shop staff, coworkers, older people you aren't close to",
        "english": (
            "The polite informal style: verb stem + -아/어요 (-이에요/예요 for nouns). The most "
            "common polite register in everyday conversation with strangers, elders, "
            "coworkers and shopkeepers."
        ),
        "rule_en": (
            "All sentence types end in -아/어요 (statements, questions, suggestions, requests "
            "distinguished by intonation), plus -(으)세요 for polite requests and -(으)ㄹ게요 / "
            "-(으)ㄹ까요? for promises and offers. No -습니다 stiffness and no dropped -요."
        ),
        "voice_rule": "반드시 정중하고 부드러운 해요체(-아요/어요/예요, -세요)를 사용해.",
    },
    "haera": {
        "label": "해라체 — plain style",
        "short": "해라체",
        "menu_hint": "Writing (diaries, news, essays), adults to children, seniors to juniors",
        "english": (
            "The plain style used in writing (newspapers, academic writing, diaries) and in "
            "speech from parents/teachers to children or seniors to juniors, and for "
            "exclamations."
        ),
        "rule_en": (
            "Statements: verb -ㄴ/는다, adjective -다, past -었다, noun -(이)다. Questions: "
            "-니? / -(으)냐?. Commands: -아라/어라. Suggestions: -자. Exclamations: -구나, -는구나. "
            "Plain 해체 (-아/어) mixed in is common in speech; point it out gently, not as an error."
        ),
        "voice_rule": "반드시 해라체(-ㄴ/는다, -니?, -자, -아라/어라, -구나)를 사용해.",
    },
    "banmal": {
        "label": "반말 / 해체 — casual, intimate",
        "short": "반말",
        "menu_hint": "Close friends, siblings, people your age or younger",
        "english": (
            "Casual speech made by dropping -요 from 해요체. Used among close friends, "
            "siblings and peers of similar age; never with older people or strangers."
        ),
        "rule_en": (
            "Endings -아/어, -지, -야/이야 (nouns), -(으)ㄹ게, -(으)ㄹ래?, -자 for suggestions. "
            "Use 나/내 instead of 저/제 and 너/네 for 'you'. No -요, no -습니다, no -(으)세요."
        ),
        "voice_rule": "반드시 친근한 반말(해체: -아/어, -지, -야, -자, -ㄹ래?)을 사용해.",
    },
}
