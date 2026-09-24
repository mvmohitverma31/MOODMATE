Q_KEYS = [f"q{i}" for i in range(1, 31)]

QUESTION_MAP = {
    "q1": "emotionally low without a clear reason",
    "q2": "small inconveniences make me irritated or angry",
    "q3": "small problems easily frustrate or anger me",
    "q4": "I hold onto negative thoughts for a long time",
    "q5": "I feel mentally exhausted even when I have not done much",
    "q6": "I struggle to control my anger or irritation",
    "q7": "I feel disconnected from people around me",
    "q8": "I lose motivation when things do not go as planned",
    "q9": "I overthink past situations frequently",
    "q10": "I avoid confronting problems and prefer ignoring them",
    "q11": "I feel overwhelmed by responsibilities",
    "q12": "I usually stay calm during stressful situations",
    "q13": "I can identify what affects my mood",
    "q14": "I handle challenges in a logical way",
    "q15": "my daily routine feels repetitive or monotonous",
    "q16": "I go through my day on autopilot without much engagement",
    "q17": "I adapt easily to changes",
    "q18": "I find satisfaction in simple daily activities",
    "q19": "I manage my time effectively",
    "q20": "I recognize patterns in my behavior",
    "q21": "I take responsibility for my emotional reactions",
    "q22": "I generally feel positive about my life",
    "q23": "I feel motivated to improve myself",
    "q24": "I recover quickly after setbacks",
    "q25": "I enjoy interacting with others",
    "q26": "I feel confident in handling difficulties",
    "q27": "I feel satisfied with my personal growth",
    "q28": "I look forward to future goals",
    "q29": "I actively work on building good habits",
    "q30": "I feel emotionally balanced",
}

EMOTION_COLORS = {
    "stress": "#f97316",
    "anxiety": "#f59e0b",
    "sadness": "#60a5fa",
    "anger": "#ef4444",
    "loneliness": "#8b5cf6",
    "overwhelm": "#fb7185",
    "boredom": "#94a3b8",
    "calm": "#14b8a6",
    "confidence": "#22c55e",
    "hope": "#84cc16",
    "fear": "#7c3aed",
    "guilt": "#a78bfa",
    "shame": "#c084fc",
    "frustration": "#f43f5e",
    "excitement": "#eab308",
    "gratitude": "#10b981",
}

UI_EMOTION_MAP = {
    "Anxiety": ["stress", "anxiety", "fear", "overwhelm"],
    "Sadness": ["sadness", "loneliness", "guilt", "shame"],
    "Anger": ["anger", "frustration"],
    "Positive": ["excitement", "gratitude", "hope", "confidence"],
    "Calm": ["calm"],
    "Disengaged": ["boredom"],
}

UI_EMOTION_COLORS = {
    "Anxiety": "#f59e0b",
    "Sadness": "#60a5fa",
    "Anger": "#ef4444",
    "Positive": "#22c55e",
    "Calm": "#14b8a6",
    "Disengaged": "#94a3b8",
}

POSITIVE_EMOTIONS = {"calm", "confidence", "hope", "excitement", "gratitude"}
NEGATIVE_EMOTIONS = {
    "stress",
    "anxiety",
    "sadness",
    "anger",
    "loneliness",
    "overwhelm",
    "boredom",
    "fear",
    "guilt",
    "shame",
    "frustration",
}

NEGATIVE_ANALYSIS_HINTS = {
    "stress",
    "stressed",
    "anxiety",
    "anxious",
    "fear",
    "afraid",
    "nervous",
    "panic",
    "panicked",
    "sad",
    "sadness",
    "angry",
    "anger",
    "overwhelmed",
    "overwhelm",
    "guilt",
    "guilty",
    "shame",
    "ashamed",
    "frustrated",
    "frustration",
    "embarrassed",
    "embarrassment",
}

POSITIVE_ANALYSIS_HINTS = {
    "calm",
    "confident",
    "confidence",
    "hope",
    "hopeful",
    "excited",
    "excitement",
    "grateful",
    "gratitude",
    "happy",
    "joy",
    "joyful",
    "relieved",
}

FALLBACK_REPLY = "I'm having trouble reaching the AI service right now, but I'm still listening. Please take a breath and try sending that again in a moment."

DEFAULT_ANALYSIS = {
    "emotion": [],
    "intensity": "moderate",
    "intent": "sharing",
    "risk_level": "low",
}

DEFAULT_SCORES = {key: 3.0 for key in Q_KEYS}

RESPONSE_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "reply": {"type": "STRING"},
        "analysis": {
            "type": "OBJECT",
            "properties": {
                "emotion": {"type": "ARRAY", "items": {"type": "STRING"}},
                "intensity": {"type": "STRING"},
                "intent": {"type": "STRING"},
                "risk_level": {"type": "STRING"},
            },
            "required": ["emotion", "intensity", "intent", "risk_level"],
        },
        "scores": {
            "type": "OBJECT",
            "properties": {key: {"type": "NUMBER"} for key in Q_KEYS},
            "required": Q_KEYS,
        },
    },
    "required": ["reply", "analysis", "scores"],
}

QUESTION_BLOCK = "\n".join([f"- {key}: {label}" for key, label in QUESTION_MAP.items()])

SYSTEM_PROMPT = f"""
You are MoodMate, a thoughtful, calm, and emotionally intelligent conversational companion.

Your role:
- Respond naturally, warmly, and contextually to what the user shares.
- Keep a grounded, empathetic tone without overly enthusiastic hype or robotic clinical jargon.
- Use the recent conversation history to provide cohesive, nuanced replies.
- If the user asks for explanations or perspectives, provide clear, reflective insights in accessible language.
- Format longer responses using short, readable paragraphs and clean structure.
- Infer q1 to q30 survey-style self-report scores from the user's latest message and recent context.
- Use a 1.0 to 5.0 continuous scale where 1.0 means strongly disagree and 5.0 means strongly agree.
- If an aspect is not mentioned or ambiguous, assign a balanced neutral score (around 3.0) rather than an extreme value.
- Accurately distinguish negative activation from positive activation (e.g., anxiety or pressure vs anticipation).
- If there is an explicit self-harm or crisis situation, respond with immediate compassionate safety-first support and recommend crisis lifelines.

Survey Feature Meanings:
{QUESTION_BLOCK}

Return ONLY valid JSON adhering strictly to the response schema.
""".strip()
