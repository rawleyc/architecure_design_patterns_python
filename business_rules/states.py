from abc import ABC, abstractmethod

WEEKLY_GOAL = 500


class WeeklyGoalState(ABC):
    @abstractmethod
    def handle(self, entry, calories, weekly_total_calories):
        raise NotImplementedError


def _activity_notice(entry, calories):
    return {
        "event": "activity_logged",
        "type": entry["type"],
        "minutes": entry["minutes"],
        "calories": calories,
        "at": entry["logged_at"],
    }


class GoalReachedState(WeeklyGoalState):
    def handle(self, entry, calories, weekly_total_calories):
        return [
            _activity_notice(entry, calories),
            {
                "event": "weekly_goal_reached",
                "calories": weekly_total_calories,
                "goal": WEEKLY_GOAL,
                "at": entry["logged_at"],
            },
        ]


class GoalNotReachedState(WeeklyGoalState):
    def handle(self, entry, calories, weekly_total_calories):
        return [_activity_notice(entry, calories)]
