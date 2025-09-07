from codecompanion.chat_router import parse_and_execute

def chat_once(text: str) -> str:
    # Route chat through the local command router to avoid external API calls.
    # This prevents 400s from Anthropic during local testing.
    return parse_and_execute(text)