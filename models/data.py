from dataclasses import asdict, dataclass
from typing import Any, List, Optional, Union

from models.enums import Gender, Period


@dataclass
class LogRequest:
    type: str
    minutes: Union[int, float]


@dataclass
class ActivityRequest:
    name: str
    calories_per_60_min: Union[int, float]


@dataclass
class PeriodRequest:
    period: Period


@dataclass
class UserRequest:
    age: Optional[str]
    gender: Optional[str]
    weight_kg: Optional[str]
    height_cm: Optional[str]
    goal: Optional[str]


@dataclass
class LogResponse:
    type: str
    minutes: Union[int, float]
    calories: int
    logged_at: str
    weekly_calories: int
    weekly_goal: int
    goal_reached: bool


@dataclass
class ActivityResponse:
    name: str
    calories_per_60_min: Union[int, float]


@dataclass
class CaloriesLog:
    type: str
    minutes: Union[int, float]
    logged_at: str
    calories: int


@dataclass
class CaloriesResponse:
    period: Period
    window_from: str
    to: str
    total_calories: int
    count: int
    logs: List[CaloriesLog]

    def to_dict(self) -> dict:
        result = asdict(self)
        result["period"] = self.period.value
        result["from"] = result.pop("window_from")
        return result


@dataclass
class UserProfileResponse:
    age: Union[int, float]
    gender: Gender
    weight_kg: Union[int, float]
    height_cm: Union[int, float]
    goal: str


@dataclass
class TargetsResponse:
    period: Period
    calories_burned: int
    weekly_calories: int
    activity_level: str
    activity: str
    daily_targets: Any
    bmr: Any
    tdee: Any


@dataclass
class RequestStatsResponse:
    count: int
    last_path: Optional[str]
    last_seconds: Optional[float]


@dataclass
class ErrorResponse:
    error: str


@dataclass
class ActivityRecord:
    name: str
    calories_per_60_min: Union[int, float]


@dataclass
class LogRow:
    type: str
    minutes: Union[int, float]
    logged_at: str


@dataclass
class ActivityLogged:
    event: str
    type: str
    minutes: Union[int, float]
    calories: int
    at: str


@dataclass
class WeeklyGoalReached:
    event: str
    calories: int
    goal: int
    at: str


@dataclass
class UserRecord:
    age: Union[int, float]
    gender: Gender
    weight_kg: Union[int, float]
    height_cm: Union[int, float]
    goal: str


@dataclass
class MacrosQuery:
    age: Union[int, float]
    gender: str
    weight_kg: Union[int, float]
    height_cm: Union[int, float]
    activity: str
    goal: str
