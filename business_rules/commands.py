from datetime import datetime, timedelta


class LogSessionCommand:
    def __init__(self, service):
        self.service = service

    def execute(self, activity, minutes, activities, logs):
        logged_at = datetime.now().replace(microsecond=0)
        entry = {
            "type": activity["name"],
            "minutes": minutes,
            "logged_at": logged_at.strftime("%Y-%m-%dT%H:%M:%S"),
        }
        calories = self.service.calculate_calories(
            activity["calories_per_60_min"],
            minutes,
        )
        logs_with_entry = [*logs, entry]
        weekly_calories, _ = self.service.sum_burned_calories(
            activities=activities,
            logs=logs_with_entry,
            start=logged_at - timedelta(days=7),
            end=logged_at,
        )
        return entry, calories, weekly_calories


class UndoLastSessionCommand:
    def __init__(self, service):
        self.service = service

    def execute(self, logs):
        if not logs:
            return None
        return logs.pop()
