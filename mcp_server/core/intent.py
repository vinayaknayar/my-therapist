from enum import Enum

class Intent(str, Enum):
    STRESS = "stress"
    SADNESS = "sadness"
    CRISIS = "crisis"
    GENERAL = "general"

def detect_intent(message: str) -> Intent:
    """
    Lightweight intent detection (rule-based v1)
    """
    msg = message.lower()
    crisis_keywords = [
        "kill myself", "end my life", "suicide",
        "i want to die", "hurt myself"
    ]
    sadness_keywords = [
        "sad", "lonely", "hopeless", "depressed", "empty"
    ]
    stress_keywords = [
        "anxious", "anxiety", "panic", "overwhelmed",
        "stressed", "pressure"
    ]
    if any(k in msg for k in crisis_keywords):
        return Intent.CRISIS
    if any(k in msg for k in sadness_keywords):
        return Intent.SADNESS
    if any(k in msg for k in stress_keywords):
        return Intent.STRESS
    return Intent.GENERAL