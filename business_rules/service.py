from datetime import datetime

from business_rules.commands import LogSessionCommand, UndoLastSessionCommand
from business_rules.states import (
    WEEKLY_GOAL as WEEKLY_GOAL_CALORIES,
)
from business_rules.states import (
    GoalNotReachedState,
    GoalReachedState,
)
from business_rules.strategies import PERIOD_STRATEGIES, Period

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


class BusinessRulesService:
    _instance = None
    WEEKLY_GOAL = WEEKLY_GOAL_CALORIES

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @classmethod
    def get_instance(cls):
        return cls()

    @classmethod
    def resolve_period_window(cls, period):
        try:
            strategy = PERIOD_STRATEGIES[Period(period)]
        except (TypeError, ValueError):
            return None
        return strategy.get_window(datetime.now())

    def scale_calories(self, total, period):
        try:
            strategy = PERIOD_STRATEGIES[Period(period)]
        except (TypeError, ValueError) as err:
            raise ValueError("period must be day, week or month") from err
        return strategy.scale_calories(total)

    def sum_burned_calories(self, activities, logs, start, end):
        calories_by_activity = {}
        for activity in activities:
            calories_by_activity.setdefault(
                activity["name"], activity["calories_per_60_min"]
            )

        total = 0
        matched = []
        for item in logs:
            when = datetime.strptime(item["logged_at"], "%Y-%m-%dT%H:%M:%S")
            if when < start or when > end:
                continue

            per_hour = calories_by_activity.get(item["type"])
            if per_hour is None:
                print("skipping unknown activity", item["type"])
                continue

            burned = self.calculate_calories(per_hour, item["minutes"])
            total += burned
            matched.append(
                {
                    "type": item["type"],
                    "minutes": item["minutes"],
                    "logged_at": item["logged_at"],
                    "calories": burned,
                }
            )

        return total, matched

    def choose_lifestyle(self, weekly_calories, gender):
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
        return level

    def calculate_calories(self, calories_per_60_min, minutes):
        return int(round(calories_per_60_min * float(minutes) / 60))

    def build_notices(self, entry, calories, weekly_calories):
        state = (
            GoalReachedState()
            if weekly_calories >= self.WEEKLY_GOAL
            else GoalNotReachedState()
        )
        return state.handle(entry, calories, weekly_calories)

    def log_session(self, activity, minutes, activities, logs):
        command = LogSessionCommand(self)
        return command.execute(activity, minutes, activities, logs)

    def undo_last(self, logs):
        command = UndoLastSessionCommand(self)
        return command.execute(logs)
