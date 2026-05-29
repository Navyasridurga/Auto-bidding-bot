"""Central config: keywords, limits, schedule."""
from datetime import datetime
from zoneinfo import ZoneInfo

# Keywords used to search posts on each platform.
KEYWORDS = [
    "looking for a developer",
    "need a freelancer",
    "hiring web developer",
    "looking for full stack",
    "need help building",
    "any devs available",
]

# Daily caps (per platform).
DAILY_LIMITS = {
    "linkedin": 12,
    "x": 8,
}

# Random delay range between actions (seconds).
DELAY_RANGE = {
    "linkedin": (45, 120),
    "x": (60, 180),
}

# Business hours (local timezone). Bot exits outside this window.
BUSINESS_HOURS = (9, 18)         # 09:00–18:00
BUSINESS_DAYS = {0, 1, 2, 3, 4}  # Mon–Fri
TIMEZONE = "Asia/Kolkata"        # change to your TZ


def is_business_hours() -> bool:
    now = datetime.now(ZoneInfo(TIMEZONE))
    if now.weekday() not in BUSINESS_DAYS:
        return False
    return BUSINESS_HOURS[0] <= now.hour < BUSINESS_HOURS[1]
