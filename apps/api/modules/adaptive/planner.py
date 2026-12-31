from collections import deque
from datetime import date, timedelta


def plan(today: date, target: date, minutes: int, rest: list[int], topics: list[dict]) -> dict:
    """Planeja até a véspera da meta. Segunda é 0 e domingo é 6."""
    queue = deque(dict(t) for t in topics if t["minutes"] > 0)
    days = []
    for offset in range((target - today).days):
        current = today + timedelta(days=offset)
        capacity = 0 if current.weekday() in rest else minutes
        budget = capacity * 4 // 5
        activities = []
        days.append(
            {
                "date": current.isoformat(),
                "activities": activities,
                "reserve_minutes": capacity - budget,
            }
        )
        while budget and queue:
            topic = queue[0]
            block = min(budget, topic["minutes"])
            activities.append(
                {
                    "title": topic["title"],
                    "minutes": block,
                    "reason": topic["reason"],
                }
            )
            budget -= block
            topic["minutes"] -= block
            if not topic["minutes"]:
                queue.popleft()
    return {"days": days, "overflow_minutes": sum(t["minutes"] for t in queue)}
