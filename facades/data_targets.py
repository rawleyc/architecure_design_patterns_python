import json
import math

from adapters.macros import MacrosAdapter, MacrosServiceError
from business_rules.service import BusinessRulesService


class DataTargetsFacade:
    def __init__(self, macros_adapter=None, business_rules=None):
        self.macros_adapter = macros_adapter or MacrosAdapter()
        self.business_rules = business_rules or BusinessRulesService.get_instance()

    def get_targets(self, period):
        time_window = self.business_rules.resolve_period_window(period)
        if time_window is None:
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
        total, _ = self.business_rules.sum_burned_calories(
            activities=activities,
            logs=logs,
            start=time_window.start,
            end=time_window.end,
        )
        weekly_calories = self.business_rules.scale_calories(total, period)
        level = self.business_rules.choose_lifestyle(weekly_calories, gender)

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
