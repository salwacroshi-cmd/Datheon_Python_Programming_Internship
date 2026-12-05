import json
import os
import re

FAQ_FILE = "faq.json"      # the downloaded sample FAQ dataset (optional)
BOT_NAME = "Inaya"
COMPANY = "Datheon Solutions"  # change this to your own business name

# Conversation states: greeting -> chatting -> resolution -> exit
GREETING, CHATTING, RESOLUTION = "greeting", "chatting", "resolution"

# ---------- 1. Built-in intents: keywords (regex) + response ----------
INTENTS = {
    "business hours": {
        "pattern": r"\b(open|opening|close|closing|hours?|timings?|schedule|weekends?|saturday|sunday)\b",
        "response": "We are open Monday to Friday, 9:00 AM to 6:00 PM, "
                    "and Saturday, 10:00 AM to 2:00 PM. We are closed on Sunday.",
    },
    "pricing": {
        "pattern": r"\b(price|prices|pricing|cost|costs|how much|fees?|plans?)\b",
        "response": "Our plans start at $9.99 per month. The Standard plan is $19.99 "
                    "and the Premium plan is $39.99. All plans have a 14-day free trial.",
    },
    "refunds": {
        "pattern": r"\b(refunds?|returns?|money back|cancel|cancellation)\b",
        "response": "You can return any product within 30 days for a full refund. "
                    "Refunds are processed within 5 to 7 business days.",
    },
    "shipping": {
        "pattern": r"\b(ship|shipping|delivery|deliver|track|tracking|arrive)\b",
        "response": "Standard delivery takes 3 to 5 business days. Express delivery "
                    "takes 1 to 2 days. You will get a tracking link by email.",
    },
    "payment": {
        "pattern": r"\b(pay|payments?|card|upi|paypal|invoice)\b",
        "response": "We accept credit and debit cards, UPI, and PayPal.",
    },
    "contact": {
        "pattern": r"\b(contact|email|phone|call|support|reach)\b",
        "response": "You can reach our support team at support@example.com "
                    "or call +1-800-000-0000 during business hours.",
    },
    "location": {
        "pattern": r"\b(location|address|located|directions?|visit)\b",
        "response": "Our store is at 123 Main Street, Springfield. "
                    "You can also shop online at any time.",
    },
    "account": {
        "pattern": r"\b(account|login|log in|password|sign up|signup|register)\b",
        "response": "To create an account, click Sign Up on our website. If you forgot "
                    "your password, use the Forgot Password link on the login page.",
    },
}
for _intent in INTENTS.values():
    _intent["pattern"] = re.compile(_intent["pattern"], re.IGNORECASE)

# ---------- 2. Other regex rules ----------
GREETING_RE = re.compile(r"\b(hi|hello|hey|hola|good (morning|afternoon|evening))\b")
THANKS_RE = re.compile(r"\b(thanks?|thank you|thx)\b")
EXIT_RE = re.compile(r"\b(bye|goodbye|exit|quit)\b")
NO_RE = re.compile(r"^(no|nope|nah|nothing|that is all|thats all|that's all|no thanks)\b")
YES_RE = re.compile(r"^(yes|yeah|yep|sure|ok|okay)\b")
HELP_RE = re.compile(r"\b(help|topics|menu|what can you do)\b")
REPEAT_RE = re.compile(r"\b(repeat|say that again)\b")
NAME_RE = re.compile(r"(?:my name is|i am|i'm|im|call me)\s+([a-z]+)")

STOPWORDS = {"the", "a", "an", "is", "are", "do", "does", "you", "your", "i", "me",
             "my", "to", "of", "in", "on", "for", "and", "or", "can", "how", "what",
             "it", "we", "be", "with", "at", "this", "that", "have", "has"}


# ---------- 3. Helpers ----------
def normalize(text):
    """Lowercase, remove extra spaces and punctuation."""
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9'\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def keywords_of(text):
    return {w for w in normalize(text).split() if w not in STOPWORDS and len(w) > 1}


def say(message):
    lines = message.split("\n")
    print(f"\n{BOT_NAME}: {lines[0]}")
    for line in lines[1:]:
        print(f"       {line}")


# ---------- 4. Load the optional JSON FAQ dataset ----------
def _first_value(item, names):
    for name in names:
        if name in item:
            value = item[name]
            if isinstance(value, list):
                value = " ".join(str(v) for v in value) if name in QUESTION_KEYS else (value[0] if value else None)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return None


QUESTION_KEYS = ("question", "q", "query", "pattern", "patterns", "keywords", "prompt", "title")
ANSWER_KEYS = ("answer", "a", "response", "responses", "reply", "text")


def load_faqs(filename):
    """Return a list of {'question': ..., 'answer': ...}. Works with several JSON layouts."""
    if not os.path.exists(filename):
        print(f"Note: '{filename}' not found. Using built-in answers only.")
        return []

    try:
        with open(filename, encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError) as problem:
        print(f"Note: could not read '{filename}' ({problem}). Using built-in answers only.")
        return []

    items = data
    if isinstance(data, dict):
        for key in ("faqs", "faq", "questions", "data", "intents"):
            if isinstance(data.get(key), list):
                items = data[key]
                break
        else:
            if all(isinstance(v, str) for v in data.values()):
                items = [{"question": k, "answer": v} for k, v in data.items()]

    faqs = []
    if isinstance(items, list):
        for item in items:
            if not isinstance(item, dict):
                continue
            item = {str(k).lower(): v for k, v in item.items()}
            question = _first_value(item, QUESTION_KEYS)
            answer = _first_value(item, ANSWER_KEYS)
            if question and answer:
                faqs.append({"question": question, "answer": answer,
                             "words": keywords_of(question)})

    print(f"Loaded {len(faqs)} FAQ entries from '{filename}'.")
    return faqs


# ---------- 5. Understanding the user (multi-intent matching) ----------
def find_answers(text, faqs):
    """Return a list of (topic, answer) for EVERY intent found in the message."""
    found = []

    for name, intent in INTENTS.items():
        if intent["pattern"].search(text):
            found.append((name, intent["response"]))

    # Also look in the JSON FAQ dataset
    user_words = keywords_of(text)
    best, best_score = None, 0.0
    for faq in faqs:
        if not faq["words"]:
            continue
        overlap = len(user_words & faq["words"])
        score = overlap / len(faq["words"])
        if overlap >= 1 and score > best_score:
            best, best_score = faq, score

    if best and best_score >= 0.5:
        if best["answer"] not in [answer for _, answer in found]:
            found.append(("faq", best["answer"]))

    return found


def topic_list():
    return ", ".join(INTENTS.keys())


# ---------- 6. The conversation ----------
def chat():
    faqs = load_faqs(FAQ_FILE)
    state = GREETING
    user_name = ""
    last_reply = ""
    fallback_count = 0

    print("\n" + "=" * 50)
    print(f"{COMPANY} Assistant".center(50))
    print("Type 'bye', 'exit' or 'quit' to leave.".center(50))
    print("=" * 50)
    say(f"Hello! I am {BOT_NAME}, the virtual assistant for {COMPANY}.\n"
        "What is your name?")

    while True:
        try:
            raw = input("\nYou: ")
        except (EOFError, KeyboardInterrupt):
            say("Goodbye! Have a great day.")
            break

        text = normalize(raw)
        if not text:
            say("I did not catch that. Could you type something?")
            continue

        # Exit works in every state
        if EXIT_RE.search(text):
            say(f"Goodbye{', ' + user_name if user_name else ''}! Have a great day.")
            break

        # ---- State 1: greeting (get the name) ----
        if state == GREETING:
            match = NAME_RE.search(text)
            if match:
                user_name = match.group(1).capitalize()
            elif len(text.split()) == 1 and not GREETING_RE.search(text):
                user_name = text.capitalize()

            if user_name:
                state = CHATTING
                say(f"Nice to meet you, {user_name}! I can help with: {topic_list()}.\n"
                    "What would you like to know?")
                continue
            if GREETING_RE.search(text) and not find_answers(text, faqs):
                say("Hello! What is your name?")
                continue
            state = CHATTING  # no name given: treat the message as a question below

        # ---- State 3: resolution (asked "anything else?") ----
        if state == RESOLUTION:
            if NO_RE.search(text):
                say(f"Glad I could help{', ' + user_name if user_name else ''}! Goodbye.")
                break
            if YES_RE.search(text) and len(text.split()) <= 2:
                state = CHATTING
                say("Sure, what would you like to know?")
                continue
            state = CHATTING  # they asked a new question, handle it below

        # ---- State 2: chatting (find the intent) ----
        if REPEAT_RE.search(text) and last_reply:
            say(last_reply)
            continue

        if HELP_RE.search(text):
            say(f"I can help with: {topic_list()}.\nJust ask me a question!")
            continue

        answers = find_answers(text, faqs)

        if answers:
            fallback_count = 0
            if len(answers) == 1:
                reply = answers[0][1]
            else:
                reply = "\n".join(f"{i}. [{topic}] {answer}"
                                  for i, (topic, answer) in enumerate(answers, 1))
            last_reply = reply
            say(reply + "\n\nIs there anything else I can help with?")
            state = RESOLUTION
        elif NAME_RE.search(text):
            user_name = NAME_RE.search(text).group(1).capitalize()
            say(f"Nice to meet you, {user_name}! How can I help?")
        elif GREETING_RE.search(text):
            say(f"Hello again{', ' + user_name if user_name else ''}! How can I help?")
        elif THANKS_RE.search(text):
            say("You are welcome! Anything else I can help with?")
            state = RESOLUTION
        else:
            fallback_count += 1
            if fallback_count >= 2:
                say("Sorry, I still do not understand.\n"
                    f"I can help with: {topic_list()}.\n"
                    "Or contact support@example.com for more help.")
            else:
                say("Sorry, I did not understand that. "
                    "Could you rephrase it? Type 'help' to see what I can do.")


if __name__ == "__main__":
    chat()