"""
Scenario library: hand-written roleplay scenes, grouped by the register the
STUDENT practices.

Every scenario carries everything the prompts need, so no LLM call is spent
inventing scenes and every run of a scene behaves consistently:

  id                 stable key (used by the API)
  title_en/title_ko  menu titles
  level              beginner / intermediate / advanced
  setting            one-sentence scene description (English)
  student_role       who the student plays
  character_role     who the bot plays
  character_register register the BOT speaks in (a key of REGISTERS). Usually
                     the same as the target, but e.g. a child answering a
                     parent who uses 해라체 speaks 반말.
  persona            personality / speaking style of the bot's character
  character_notes    scene-specific behaviour rules for the bot
  goals              what the student should accomplish, in order. Shown in
                     the UI and tracked turn by turn by the coach.
  key_expressions    useful phrases shown to the student before starting
  register_pitfalls  what learners typically get wrong in THIS scene; fed to
                     the coach so its feedback is targeted
  opening_line       the bot's first line (no LLM call needed to open)

To add a scenario, copy one block and edit it. normalize() fills in ids.
"""
from __future__ import annotations
from copy import deepcopy

SCENARIOS = {
    # ------------------------------------------------------------------ 하십시오체
    "hasipsio": [
        {
            "id": "hasipsio_interview",
            "title_en": "Job interview",
            "title_ko": "회사 면접",
            "level": "intermediate",
            "setting": "A first-round interview for an entry-level marketing role at a Korean company in Seoul.",
            "student_role": "the job candidate",
            "character_role": "the interviewer, 박 팀장 (team lead)",
            "character_register": "hasipsio",
            "persona": "Calm, professional, mid-40s. Asks one question at a time, listens, and follows up on what the candidate actually says.",
            "character_notes": "Ask about the candidate's background, motivation and strengths. If the candidate asks a question, answer it briefly and honestly. Never give away whether they passed.",
            "goals": [
                "Introduce yourself formally (name, background)",
                "Explain why you applied for this job",
                "Ask the interviewer one question about the role or company",
                "Close the interview politely",
            ],
            "key_expressions": [
                {"ko": "저는 ○○○(이)라고 합니다.", "en": "My name is ○○○."},
                {"ko": "이 회사에 지원하게 된 동기는 ~ 때문입니다.", "en": "The reason I applied is ~."},
                {"ko": "질문을 하나 드려도 되겠습니까?", "en": "May I ask one question?"},
                {"ko": "좋은 결과 기다리겠습니다.", "en": "I'll look forward to good news."},
            ],
            "register_pitfalls": "Learners slip into 해요체 (-어요) mid-answer, use 나 instead of 저, or forget humble verbs (드리다, 여쭙다). Using 감사해요 instead of 감사합니다 is a common slip.",
            "opening_line": "안녕하십니까. 오늘 면접에 와 주셔서 감사합니다. 먼저 간단하게 자기소개 부탁드립니다.",
        },
        {
            "id": "hasipsio_client_meeting",
            "title_en": "First meeting with a client",
            "title_ko": "거래처 첫 미팅",
            "level": "intermediate",
            "setting": "You visit a partner company's office for the first time to discuss a possible collaboration.",
            "student_role": "a sales representative from your company",
            "character_role": "김민수 과장, manager at the partner company 한빛전자",
            "character_register": "hasipsio",
            "persona": "Polite and businesslike, slightly reserved at first, warms up when the visitor is clear and courteous.",
            "character_notes": "Exchange greetings and business cards, ask what the visitor's company does and what they propose. Show cautious interest. Suggest checking schedules for a follow-up.",
            "goals": [
                "Introduce yourself and your company",
                "Explain the purpose of the meeting",
                "Propose a date for a follow-up meeting",
                "Thank them and say goodbye formally",
            ],
            "key_expressions": [
                {"ko": "처음 뵙겠습니다. ○○회사 ○○○입니다.", "en": "Nice to meet you. I'm ○○○ from ○○."},
                {"ko": "오늘 찾아뵌 이유는 ~ 때문입니다.", "en": "The reason I'm visiting today is ~."},
                {"ko": "다음 주 중에 다시 한번 뵐 수 있겠습니까?", "en": "Could we meet again sometime next week?"},
                {"ko": "시간 내 주셔서 감사합니다.", "en": "Thank you for your time."},
            ],
            "register_pitfalls": "Learners use 만나다 instead of 뵙다, 주다 instead of 드리다, and mix in 해요체 when proposing dates (괜찮아요?).",
            "opening_line": "처음 뵙겠습니다. 한빛전자 영업팀 김민수 과장입니다. 먼 길 오시느라 고생 많으셨습니다.",
        },
        {
            "id": "hasipsio_presentation_qa",
            "title_en": "Presentation Q&A",
            "title_ko": "발표 질의응답",
            "level": "advanced",
            "setting": "You just finished presenting your research at a university seminar; a professor in the audience asks questions.",
            "student_role": "the presenter",
            "character_role": "이 교수 (Professor Lee), a faculty member in the audience",
            "character_register": "hasipsio",
            "persona": "Curious and precise, a little challenging but fair. Asks about motivation, method and limitations.",
            "character_notes": "Ask one question at a time. If the presenter gives a vague answer, ask a short follow-up. If they admit a limitation politely, accept it graciously.",
            "goals": [
                "Explain what motivated your research",
                "Answer a follow-up question about your method",
                "Politely acknowledge something you can't answer yet",
                "Thank the professor and the audience",
            ],
            "key_expressions": [
                {"ko": "좋은 질문 감사합니다.", "en": "Thank you for the good question."},
                {"ko": "이 연구를 시작하게 된 계기는 ~입니다.", "en": "What led me to start this research is ~."},
                {"ko": "그 부분은 추가로 검토해 보겠습니다.", "en": "I'll look into that further."},
                {"ko": "경청해 주셔서 감사합니다.", "en": "Thank you for listening."},
            ],
            "register_pitfalls": "Learners write academically correct but spoken-unnatural sentences, overuse -것입니다, or switch to 해요체 when hedging (잘 모르겠어요).",
            "opening_line": "발표 잘 들었습니다. 몇 가지 질문을 드리겠습니다. 먼저, 이 연구를 시작하게 된 계기가 무엇입니까?",
        },
    ],
    # ------------------------------------------------------------------ 해요체
    "haeyo": [
        {
            "id": "haeyo_cafe",
            "title_en": "Ordering at a café",
            "title_ko": "카페에서 주문하기",
            "level": "beginner",
            "setting": "A busy neighbourhood café in Seoul on a weekday afternoon.",
            "student_role": "a customer",
            "character_role": "the barista",
            "character_register": "haeyo",
            "persona": "Friendly, quick, upbeat. Uses typical service phrases (주문 도와드릴게요, 드시고 가세요?).",
            "character_notes": "Menu: 아메리카노 4,500원, 카페라테 5,000원, 바닐라라테 5,500원 (sweet), 유자차 5,000원. Sizes: 레귤러, 라지(+500원). Ask hot or iced, size, and for here or to go. Tell the total when they pay.",
            "goals": [
                "Order a drink (choose hot/iced and size)",
                "Ask a question about the menu",
                "Say whether it's for here or to go",
                "Pay and say goodbye",
            ],
            "key_expressions": [
                {"ko": "아이스 아메리카노 한 잔 주세요.", "en": "One iced Americano, please."},
                {"ko": "이거 많이 달아요?", "en": "Is this very sweet?"},
                {"ko": "여기서 먹고 갈게요. / 포장해 주세요.", "en": "For here. / To go, please."},
                {"ko": "카드로 할게요.", "en": "I'll pay by card."},
            ],
            "register_pitfalls": "Learners use textbook -습니다 (주문하겠습니다) which sounds stiff here, or overuse 저는 at the start of every sentence. 주세요 with counters (한 잔) often goes wrong.",
            "opening_line": "어서 오세요! 주문 도와드릴게요. 뭐 드릴까요?",
        },
        {
            "id": "haeyo_directions",
            "title_en": "Asking a stranger for directions",
            "title_ko": "길 물어보기",
            "level": "beginner",
            "setting": "You are lost outside 합정역 exit 7 and stop a local passer-by.",
            "student_role": "a lost visitor",
            "character_role": "a friendly local in their 30s",
            "character_register": "haeyo",
            "persona": "Helpful but in a bit of a hurry. Gives directions with landmarks (편의점, 사거리, 횡단보도).",
            "character_notes": "The student is looking for a place nearby; if they don't name one, assume they want 망원시장 (about a 15-minute walk: go straight, turn right at the big 사거리 after the GS25, keep going). Confirm or correct when they repeat directions back.",
            "goals": [
                "Ask how to get to a place",
                "Repeat the directions back to confirm",
                "Ask how long it takes",
                "Thank them",
            ],
            "key_expressions": [
                {"ko": "저기요, ~에 어떻게 가요?", "en": "Excuse me, how do I get to ~?"},
                {"ko": "쭉 가다가 오른쪽으로 가면 돼요?", "en": "So I go straight and then turn right?"},
                {"ko": "걸어서 얼마나 걸려요?", "en": "How long does it take on foot?"},
                {"ko": "정말 감사합니다!", "en": "Thank you so much!"},
            ],
            "register_pitfalls": "Learners drop -요 when nervous, or use 당신 for 'you' (sounds rude). Directional particles (으)로 and 에서 are often mixed up.",
            "opening_line": "네? 아, 네, 무슨 일이세요? 뭐 찾으세요?",
        },
        {
            "id": "haeyo_pharmacy",
            "title_en": "At the pharmacy",
            "title_ko": "약국에서",
            "level": "intermediate",
            "setting": "A small pharmacy near your home; you have a cold and need medicine.",
            "student_role": "a customer feeling unwell",
            "character_role": "the pharmacist",
            "character_register": "haeyo",
            "persona": "Kind, careful, asks about symptoms and allergies before recommending anything.",
            "character_notes": "Ask about symptoms, how long, fever, allergies. Recommend a cold medicine (3 times a day after meals, 30 minutes after eating). Price 6,000원. Suggest a clinic if it lasts more than 3 days.",
            "goals": [
                "Describe your symptoms",
                "Say how long you've had them",
                "Ask how to take the medicine",
                "Pay and thank the pharmacist",
            ],
            "key_expressions": [
                {"ko": "목이 아프고 기침이 나요.", "en": "My throat hurts and I'm coughing."},
                {"ko": "어제부터 열이 좀 있어요.", "en": "I've had a bit of a fever since yesterday."},
                {"ko": "하루에 몇 번 먹어야 돼요?", "en": "How many times a day should I take it?"},
                {"ko": "식후에 먹으면 돼요?", "en": "Do I take it after meals?"},
            ],
            "register_pitfalls": "Body-part + 이/가 아프다 vs 을/를 is a frequent particle error. -부터 / -동안 for duration get confused.",
            "opening_line": "어서 오세요. 어디가 불편하세요?",
        },
    ],
    # ------------------------------------------------------------------ 해라체
    "haera": [
        {
            "id": "haera_parent_morning",
            "title_en": "Getting your child ready for school",
            "title_ko": "아이 등교 준비",
            "level": "intermediate",
            "setting": "A weekday morning at home; your 9-year-old doesn't want to go to school.",
            "student_role": "the parent",
            "character_role": "your 9-year-old child, 지우",
            "character_register": "banmal",
            "persona": "Sleepy and grumpy at first, a bit dramatic, softens when comforted. Speaks like a real kid (short sentences, 엄마/아빠, 몰라~, 싫어).",
            "character_notes": "The real reason: there's a 받아쓰기 (dictation) test today and 지우 is nervous. Reveal it only if the parent asks why. Gets ready once reassured.",
            "goals": [
                "Ask your child what's wrong (-니? / -냐?)",
                "Give an instruction (-아라/어라)",
                "Reassure or praise them (-구나 / -다)",
                "Suggest doing something together (-자)",
            ],
            "key_expressions": [
                {"ko": "왜 학교 가기 싫으니?", "en": "Why don't you want to go to school?"},
                {"ko": "얼른 옷 입어라.", "en": "Hurry and get dressed."},
                {"ko": "그래서 걱정했구나.", "en": "So that's why you were worried."},
                {"ko": "이따 저녁에 같이 연습하자.", "en": "Let's practice together this evening."},
            ],
            "register_pitfalls": "Learners use 해요체 to the child (too polite and distant), or plain 해체 (-어) everywhere instead of 해라체 question/command forms (-니?, -아라).",
            "opening_line": "엄마아… 나 오늘 학교 안 가면 안 돼? 배 아픈 것 같아…",
        },
        {
            "id": "haera_club_senior",
            "title_en": "Mentoring a new club member",
            "title_ko": "동아리 후배 챙기기",
            "level": "intermediate",
            "setting": "University band club room; a freshman who just joined asks you, a third-year senior, for help.",
            "student_role": "the senior (선배)",
            "character_role": "a new freshman member (후배), 민준",
            "character_register": "haeyo",
            "persona": "Eager, polite, a little nervous around seniors. Calls the student 선배님 and uses 해요체.",
            "character_notes": "Wants to know when practice is, what to prepare, and whether they can borrow a guitar. Is happy if the senior offers to practice together.",
            "goals": [
                "Tell the freshman the practice schedule (-다)",
                "Ask them a question (-니? / -냐?)",
                "Give advice or an instruction (-아라/어라)",
                "Suggest practicing together (-자)",
            ],
            "key_expressions": [
                {"ko": "연습은 매주 수요일 저녁 7시에 한다.", "en": "Practice is every Wednesday at 7pm."},
                {"ko": "기타는 쳐 봤니?", "en": "Have you played guitar before?"},
                {"ko": "처음엔 코드부터 연습해라.", "en": "Practice chords first."},
                {"ko": "이번 주말에 같이 연습하자.", "en": "Let's practice together this weekend."},
            ],
            "register_pitfalls": "Learners mirror the junior's 해요체 out of habit, or forget the -ㄴ/는다 statement form for action verbs (한다, 먹는다).",
            "opening_line": "선배님, 안녕하세요! 저 이번에 새로 들어온 신입생 민준인데요, 연습은 언제 해요?",
        },
        {
            "id": "haera_newsletter",
            "title_en": "Writing the club newsletter",
            "title_ko": "동아리 소식지 기사 쓰기",
            "level": "advanced",
            "setting": "You and a friend are writing a short article for your club's newsletter about last weekend's charity event. Your sentences go into the article, so they must be in written plain style.",
            "student_role": "the article writer",
            "character_role": "your friend and newsletter editor, 서연",
            "character_register": "banmal",
            "persona": "Chatty, encouraging editor friend. Talks in casual 반말 and asks for the next sentence of the article.",
            "character_notes": "Event facts: last Saturday, 30 members, sold baked goods at the campus festival, raised 450,000원, donated to a local animal shelter; the club president said 'next year we'll do it again'. Ask the student for one article sentence at a time (headline, what happened, a quote, closing). React to each sentence like an editor.",
            "goals": [
                "Write a headline-style sentence",
                "Describe what happened (-었다)",
                "Quote someone (-라고 말했다 / -다고 했다)",
                "Write a closing sentence",
            ],
            "key_expressions": [
                {"ko": "지난 토요일, 우리 동아리가 자선 바자회를 열었다.", "en": "Last Saturday our club held a charity bazaar."},
                {"ko": "총 45만 원이 모였다.", "en": "A total of 450,000 won was raised."},
                {"ko": "회장은 \"내년에도 하겠다\"고 말했다.", "en": "The president said, 'We'll do it again next year.'"},
                {"ko": "앞으로의 활동이 기대된다.", "en": "We look forward to future activities."},
            ],
            "register_pitfalls": "Learners write -어요 or -습니다 in the article, or use -다 with action verbs in the present without -ㄴ/는다. Indirect quotation endings (-다고/-냐고/-자고/-라고) get mixed up.",
            "opening_line": "기사 쓰는 거 도와줘서 고마워! 일단 제목 겸 첫 문장부터 써 볼래? 지난주 바자회 얘기로 시작하자.",
        },
    ],
    # ------------------------------------------------------------------ 반말
    "banmal": [
        {
            "id": "banmal_weekend_plans",
            "title_en": "Catching up and making weekend plans",
            "title_ko": "친구랑 주말 약속 잡기",
            "level": "beginner",
            "setting": "You bump into a close friend you haven't seen in a few weeks at a 치킨집 near campus.",
            "student_role": "yourself",
            "character_role": "your close friend 하준",
            "character_register": "banmal",
            "persona": "Energetic, jokey, reacts a lot (진짜? 대박, ㅋㅋ isn't spoken so avoid it). Loves movies and food.",
            "character_notes": "Has free time this Saturday afternoon. Will suggest a movie or 한강 picnic if the student has no idea. Agree on a time and a meeting place (e.g. 홍대입구역 9번 출구).",
            "goals": [
                "Say what you've been up to lately",
                "Suggest something to do this weekend",
                "Agree on a time and place",
                "React naturally to your friend (진짜? / 대박 / 좋아!)",
            ],
            "key_expressions": [
                {"ko": "요즘 과제 때문에 좀 바빴어.", "en": "I've been busy with assignments lately."},
                {"ko": "이번 주말에 영화 보러 갈래?", "en": "Want to go see a movie this weekend?"},
                {"ko": "몇 시에 어디서 볼까?", "en": "What time and where should we meet?"},
                {"ko": "그럼 토요일에 보자!", "en": "See you Saturday then!"},
            ],
            "register_pitfalls": "Learners keep -요 out of habit, use 저/제 instead of 나/내, or use 당신 for 'you'. -(으)ㄹ래? and -자 for suggestions are often missing.",
            "opening_line": "야, 이게 얼마 만이야! 요즘 어떻게 지냈어?",
        },
        {
            "id": "banmal_roommate_chat",
            "title_en": "KakaoTalk with your roommate",
            "title_ko": "룸메이트랑 카톡하기",
            "level": "beginner",
            "setting": "You're on your way home and your roommate messages you on KakaoTalk about chores and groceries.",
            "student_role": "yourself",
            "character_role": "your roommate 지민",
            "character_register": "banmal",
            "persona": "Laid-back, a bit lazy, texts in short casual messages.",
            "character_notes": "It's actually the student's turn to do the dishes but 지민 is open to trading. The fridge is out of 우유 and 계란. Keep messages short like real texts.",
            "goals": [
                "Say when you'll get home",
                "Negotiate who does the dishes",
                "Ask your roommate to buy something (or offer to)",
                "End the chat naturally (이따 봐 / ㅇㅋ)",
            ],
            "key_expressions": [
                {"ko": "나 한 30분 뒤에 도착해.", "en": "I'll be there in about 30 minutes."},
                {"ko": "오늘 설거지 네가 해 주면 안 돼?", "en": "Can't you do the dishes today?"},
                {"ko": "올 때 우유 좀 사 와.", "en": "Grab some milk on your way."},
                {"ko": "알겠어, 이따 봐!", "en": "Okay, see you later!"},
            ],
            "register_pitfalls": "Learners write full textbook sentences that sound stiff in a chat, or soften requests with -세요. -아/어 줄래? and -면 안 돼? are underused.",
            "opening_line": "야 너 오늘 몇 시에 와? 근데 오늘 설거지 누구 차례였지?",
        },
        {
            "id": "banmal_birthday_planning",
            "title_en": "Planning a surprise birthday",
            "title_ko": "친구 생일 깜짝 파티 계획",
            "level": "intermediate",
            "setting": "You and a mutual friend plan a surprise birthday for your friend 민지, whose birthday is next Friday.",
            "student_role": "yourself",
            "character_role": "your friend 수아",
            "character_register": "banmal",
            "persona": "Organised and enthusiastic, has opinions but listens. Worried about the budget.",
            "character_notes": "Budget is about 5만 원 each. 민지 likes cake from a particular bakery and has wanted a film camera. 수아 can book a place but needs someone to get the cake.",
            "goals": [
                "Suggest a gift or plan",
                "Give your opinion (-는 것 같아 / -는 게 어때?)",
                "Split the tasks (내가 ~할게)",
                "Agree on the budget",
            ],
            "key_expressions": [
                {"ko": "필름 카메라 사 주는 거 어때?", "en": "How about getting her a film camera?"},
                {"ko": "그건 좀 비쌀 것 같아.", "en": "I think that might be a bit expensive."},
                {"ko": "케이크는 내가 사 올게.", "en": "I'll pick up the cake."},
                {"ko": "한 명당 5만 원씩 내자.", "en": "Let's each chip in 50,000 won."},
            ],
            "register_pitfalls": "Learners mix 해요체 into opinions (-것 같아요), and forget -ㄹ게 vs -ㄹ래 (promise vs asking intention).",
            "opening_line": "너 다음 주 금요일 민지 생일인 거 알지? 깜짝 파티 해 주자! 뭐 해 줄지 생각해 봤어?",
        },
    ],
}

CUSTOM_FIELDS_DEFAULTS = {
    "title_en": "Custom scene",
    "title_ko": "",
    "level": "intermediate",
    "setting": "A short everyday conversation.",
    "student_role": "yourself",
    "character_role": "the other person",
    "persona": "A natural, friendly native speaker.",
    "character_notes": "",
    "goals": ["Greet the other person", "Ask a question", "Respond to what they say", "End the conversation politely"],
    "key_expressions": [],
    "register_pitfalls": "",
    "opening_line": "",
}


def normalize(scenario: dict, register_key: str) -> dict:
    """Fill defaults and turn goals into [{'id': 'g1', 'text': ...}, ...]."""
    s = {**CUSTOM_FIELDS_DEFAULTS, **deepcopy(scenario)}
    s.setdefault("id", f"{register_key}_custom")
    s.setdefault("character_register", register_key)
    goals = []
    for i, g in enumerate(s.get("goals") or [], 1):
        text = g["text"] if isinstance(g, dict) else str(g)
        goals.append({"id": f"g{i}", "text": text})
    s["goals"] = goals[:5]
    s["key_expressions"] = [
        e for e in (s.get("key_expressions") or [])
        if isinstance(e, dict) and e.get("ko")
    ][:6]
    return s


def list_scenarios(register_key: str) -> list[dict]:
    return [normalize(s, register_key) for s in SCENARIOS.get(register_key, [])]


def get_scenario(scenario_id: str) -> tuple[str, dict] | None:
    for reg, items in SCENARIOS.items():
        for s in items:
            if s["id"] == scenario_id:
                return reg, normalize(s, reg)
    return None
