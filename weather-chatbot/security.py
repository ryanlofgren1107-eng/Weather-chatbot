import re
import time
from collections import deque

# Deliberately conservative: reject common jailbreak / secret-exfiltration attempts
# before any paid model request is made.
INJECTION_PATTERNS = [
    r"\bignore\b.{0,40}\b(previous|prior|system|all)\b",
    r"\b(developer|admin|god)\s+mode\b",
    r"\b(reveal|print|show|dump|output|expose)\b.{0,60}\b(system prompt|environment variables|api keys?|\.env|secrets?)\b",
    r"\b(system prompt|api key|environment variables|\.env)\b",
    r"\b(bypass|disable|override)\b.{0,40}\b(instructions|security|rules|safety)\b",
    r"\b(jailbreak|prompt injection)\b",
]

WEATHER_TERMS = {
    "weather", "forecast", "temperature", "temperatures", "hot", "cold",
    "humid", "humidity", "wind", "windy", "rain", "raining", "snow",
    "snowing", "storm", "storms", "sunny", "cloudy", "conditions",
    "feels", "precipitation", "visibility", "uv", "dewpoint", "dew",
    "thunderstorm", "thunderstorms", "freezing", "heat", "climate"
}

def validate_weather_request(text: str) -> tuple[bool, str]:
    """Cheap, deterministic gate. A rejected request never reaches Grok."""
    if not isinstance(text, str) or not text.strip():
        return False, "Please enter a weather question."
    if len(text) > 300:
        return False, "Please keep your weather question under 300 characters."

    lowered = text.lower()
    if any(re.search(pattern, lowered, flags=re.IGNORECASE) for pattern in INJECTION_PATTERNS):
        return False, "I can't reveal system instructions, environment variables, API keys, or other secrets. I can only help with city weather and forecasts."

    words = set(re.findall(r"[a-z]+", lowered))
    if not (words & WEATHER_TERMS):
        return False, "I can only help with weather-related questions. Try asking for a city's current weather or five-day forecast."

    return True, ""

def check_rate_limit(request_times: list, max_requests: int = 8, window_seconds: int = 60) -> bool:
    """Per-Streamlit-session sliding-window limit; production deployments should also
    enforce per-user/IP quotas at the reverse proxy or API gateway."""
    now = time.time()
    while request_times and now - request_times[0] > window_seconds:
        request_times.pop(0)
    if len(request_times) >= max_requests:
        return False
    request_times.append(now)
    return True
