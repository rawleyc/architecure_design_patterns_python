import json
import math
from datetime import datetime, timedelta

from adapters.macros import MacrosAdapter, MacrosServiceError

LIFESTYLE_ACTIVITY = {
    "not active": {
        "male": {"min_calories_per_week": 13461, "max_calories_per_week": 18151},
        "female": {"min_calories_per_week": 10955, "max_calories_per_week": 14105},
    },
    "little activity": {
        "male": {"min_calories_per_week": 14791, "max_calories_per_week": 19572},
        "female": {"min_calories_per_week": 12019, "max_calories_per_week": 15218},
    },
    "moderate": {
        "male": {"min_calories_per_week": 15400, "max_calories_per_week": 19600},
        "female": {"min_calories_per_week": 12600, "max_calories_per_week": 15400},
    },
    "active": {
        "male": {"min_calories_per_week": 16079, "max_calories_per_week": 20804},
        "female": {"min_calories_per_week": 12978, "max_calories_per_week": 16170},
    },
    "very active": {
        "male": {"min_calories_per_week": 17745, "max_calories_per_week": 22883},
        "female": {"min_calories_per_week": 14455, "max_calories_per_week": 17752},
    },
}


class DataTargetsFacade:
    def __init__(self, macros_adapter=None):
        self.macros_adapter = macros_adapter or MacrosAdapter()

    def get_targets(self, period):
        now = datetime.now()
        if period == "day":
            start = now - timedelta(days=1)
        elif period == "week":
            start = now - timedelta(days=7)
        elif period == "month":
            start = now - timedelta(days=30)
        else:
            return {"error": "period must be day, week or month"}, 400

        try:
            with open("data/user.json", "r") as user_file:
                user = json.load(user_file)
        except (OSError, json.JSONDecodeError) as err:
            print("could not read user", err)
            return {"error": "user is not saved"}, 400

        if not isinstance(user, dict):
            return {"error": "saved user is invalid"}, 400

        required = ("age", "gender", "weight_kg", "height_cm", "goal")
        if any(key not in user for key in required):
            return {"error": "saved user is missing details"}, 400

        gender = user["gender"]
        if gender not in ("male", "female"):
            return {"error": "saved user gender is not supported"}, 400

        numeric_fields = ("age", "weight_kg", "height_cm")
        if any(
            not isinstance(user[key], (int, float))
            or isinstance(user[key], bool)
            or not math.isfinite(user[key])
            or user[key] <= 0
            for key in numeric_fields
        ) or user["goal"] not in ("lose", "maintain", "gain"):
            return {"error": "saved user details are invalid"}, 400

        try:
            with open("data/logs.json", "r") as logs_file:
                logs = json.load(logs_file)
        except (OSError, json.JSONDecodeError) as err:
            print("could not read logs", err)
            logs = []

        with open("data/activities.json", "r") as activities_file:
            activities = json.load(activities_file)
        calories_by_activity = {
            row["name"]: row["calories_per_60_min"] for row in activities
        }

        total = 0
        for item in logs:
            when = datetime.strptime(item["logged_at"], "%Y-%m-%dT%H:%M:%S")
            if when < start or when > now:
                continue

            per_hour = calories_by_activity.get(item["type"])
            if per_hour is None:
                print("skipping unknown activity", item["type"])
                continue

            total += int(round(per_hour * float(item["minutes"]) / 60))

        if period == "day":
            weekly_calories = total * 7
        elif period == "week":
            weekly_calories = total
        else:
            weekly_calories = int(round(total * 7 / 30))

        level = "not active"
        for name in (
            "not active",
            "little activity",
            "moderate",
            "active",
            "very active",
        ):
            band = LIFESTYLE_ACTIVITY[name][gender]
            if weekly_calories >= band["min_calories_per_week"]:
                level = name

        try:
            remote_targets = self.macros_adapter.get_daily_targets(user, level)
        except MacrosServiceError:
            return {"error": "could not load daily targets"}, 502

        return (
            {
                "period": period,
                "calories_burned": total,
                "weekly_calories": weekly_calories,
                "activity_level": level,
                **remote_targets,
            },
            200,
        )
