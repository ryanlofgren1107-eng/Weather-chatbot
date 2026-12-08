import json
import os
from datetime import datetime, timezone, timedelta
from collections import defaultdict

import requests
from langchain_core.tools import tool

BASE_URL = "https://api.openweathermap.org/data/2.5"
TIMEOUT_SECONDS = 10

def _api_key() -> str:
    key = os.getenv("OPENWEATHER_API_KEY")
    if not key:
        raise RuntimeError("OpenWeather API key is not configured.")
    return key

def _validate_city(city: str) -> str:
    city = (city or "").strip()
    if not city or len(city) > 100:
        raise ValueError("Please provide a valid city name.")
    # Permit letters, spaces, commas, apostrophes, periods, and hyphens.
    import re
    if not re.fullmatch(r"[A-Za-zÀ-ÿ0-9 ,.'-]+", city):
        raise ValueError("The city name contains unsupported characters.")
    return city

def _get_json(endpoint: str, city: str) -> dict:
    response = requests.get(
        f"{BASE_URL}/{endpoint}",
        params={"q": city, "appid": _api_key(), "units": "imperial"},
        timeout=TIMEOUT_SECONDS,
    )
    if response.status_code == 404:
        raise ValueError(f"City not found: {city}")
    response.raise_for_status()
    return response.json()

@tool
def get_current_weather(city: str) -> str:
    """Get current weather for a city. Returns temperature, feels-like, humidity, wind speed, and conditions."""
    city = _validate_city(city)
    data = _get_json("weather", city)
    weather = data.get("weather", [{}])[0]
    result = {
        "tool": "current_weather",
        "city": data.get("name", city),
        "country": data.get("sys", {}).get("country"),
        "temperature_f": data.get("main", {}).get("temp"),
        "feels_like_f": data.get("main", {}).get("feels_like"),
        "humidity_percent": data.get("main", {}).get("humidity"),
        "wind_speed_mph": data.get("wind", {}).get("speed"),
        "conditions": weather.get("description", "Unavailable").capitalize(),
    }
    return json.dumps(result)

@tool
def get_weather_forecast(city: str) -> str:
    """Get a summarized five-day weather forecast for a city, with daily high/low and conditions."""
    city = _validate_city(city)
    data = _get_json("forecast", city)
    timezone_offset = int(data.get("city", {}).get("timezone", 0))
    daily = defaultdict(list)

    for item in data.get("list", []):
        local_dt = datetime.fromtimestamp(int(item["dt"]) + timezone_offset, tz=timezone.utc)
        daily[local_dt.date().isoformat()].append(item)

    days = []
    for date_key in sorted(daily.keys())[:5]:
        entries = daily[date_key]
        temps = [entry["main"]["temp"] for entry in entries if "temp" in entry.get("main", {})]
        descriptions = [entry.get("weather", [{}])[0].get("description", "") for entry in entries]
        # Most frequent condition description for the day.
        condition = max(set(descriptions), key=descriptions.count) if descriptions else "Unavailable"
        if temps:
            days.append({
                "date": date_key,
                "high_f": round(max(temps), 1),
                "low_f": round(min(temps), 1),
                "conditions": condition.capitalize(),
            })

    result = {
        "tool": "five_day_forecast",
        "city": data.get("city", {}).get("name", city),
        "country": data.get("city", {}).get("country"),
        "units": "Fahrenheit",
        "days": days,
    }
    return json.dumps(result)
