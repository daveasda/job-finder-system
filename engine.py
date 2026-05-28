import math
from datetime import date, datetime


def _to_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    raise TypeError("last_activity_date must be a date or datetime")


def calculate_trust_score(base_score, last_activity_date, current_date=None):
    """
    Score = Base * e^(-0.04 * t), where t is elapsed months.
    Adds +15 boost when activity happened in the last 14 days.
    """
    last_date = _to_date(last_activity_date)
    today = _to_date(current_date) if current_date else date.today()

    elapsed_days = max(0, (today - last_date).days)
    t_months = elapsed_days / 30

    decayed_score = base_score * math.exp(-0.04 * t_months)
    boosted_score = decayed_score + (15 if elapsed_days <= 14 else 0)

    return min(100, round(boosted_score, 2))