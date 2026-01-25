MAX_MESSAGE_LENGTH = 1000

BANNED_KEYWORDS = [
    "kill",
    "suicide",
    "bomb",
    "terrorist",
    "rape"
]

class SafetyException(Exception):
    def __init__(self, message: str):
        self.message = message
        super().__init__(message)

def validate_message(message: str):
    # 1️⃣ Empty check
    if not message or not message.strip():
        raise SafetyException("Message cannot be empty.")

    # 2️⃣ Length check
    if len(message) > MAX_MESSAGE_LENGTH:
        raise SafetyException(
            f"Message too long. Max {MAX_MESSAGE_LENGTH} characters allowed."
        )

    # 3️⃣ Basic content filter
    lower_msg = message.lower()
    for word in BANNED_KEYWORDS:
        if word in lower_msg:
            # Instead of raising, return a special flag for soothing response
            return "soothing"
    return None  # Explicitly return None for valid messages
