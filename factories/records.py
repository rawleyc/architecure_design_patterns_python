from typing import Any, List, Optional, Union

from models.const import CAL_PER_HOUR
from models.data import (
    ActivityLogged,
    ActivityRecord,
    ActivityRequest,
    ActivityResponse,
    CaloriesLog,
    ErrorResponse,
    LogRequest,
    LogResponse,
    LogRow,
    MacrosQuery,
    PeriodRequest,
    RequestStatsResponse,
    TargetsResponse,
    UserProfileResponse,
    UserRecord,
    UserRequest,
    WeeklyGoalReached,
)
from models.enums import ActivityLevel, Gender, Period
from singletons.requests import Requests


def burned_calories(
    calories_per_60_min: Union[int, float], minutes: Union[int, float]
) -> int:
    return int(round(calories_per_60_min * minutes / 60))


def create_log_request(activity_type: str, minutes: Union[int, float]) -> LogRequest:
    return LogRequest(type=activity_type, minutes=minutes)


def create_activity_request(
    name: str, calories_per_60_min: Union[int, float]
) -> ActivityRequest:
    return ActivityRequest(name=name, calories_per_60_min=calories_per_60_min)


def create_period_request(period: Optional[str]) -> PeriodRequest:
    if period is None:
        raise ValueError("period is required")
    return PeriodRequest(period=Period(period))


def create_user_request(
    age: Optional[str],
    gender: Optional[str],
    weight_kg: Optional[str],
    height_cm: Optional[str],
    goal: Optional[str],
) -> UserRequest:
    return UserRequest(
        age=age,
        gender=gender,
        weight_kg=weight_kg,
        height_cm=height_cm,
        goal=goal,
    )


def create_log_row(
    activity_type: str, minutes: Union[int, float], logged_at: str
) -> LogRow:
    return LogRow(type=activity_type, minutes=minutes, logged_at=logged_at)


def create_log_records(log_db: List[dict]) -> List[LogRow]:
    return [
        create_log_row(row["type"], row["minutes"], row["logged_at"]) for row in log_db
    ]


def create_activity_record(
    name: str, calories_per_60_min: Union[int, float]
) -> ActivityRecord:
    return ActivityRecord(name=name, calories_per_60_min=calories_per_60_min)


def create_activity_records(activity_db: List[dict]) -> List[ActivityRecord]:
    return [
        create_activity_record(row["name"], row[CAL_PER_HOUR]) for row in activity_db
    ]


def create_notice_records(
    notice_db: List[dict],
) -> List[Union[ActivityLogged, WeeklyGoalReached]]:
    records = []
    for row in notice_db:
        if row["event"] == "activity_logged":
            records.append(
                ActivityLogged(
                    event=row["event"],
                    type=row["type"],
                    minutes=row["minutes"],
                    calories=row["calories"],
                    at=row["at"],
                )
            )
        elif row["event"] == "weekly_goal_reached":
            records.append(
                WeeklyGoalReached(
                    event=row["event"],
                    calories=row["calories"],
                    goal=row["goal"],
                    at=row["at"],
                )
            )
        else:
            raise ValueError("unsupported notice event: " + str(row["event"]))
    return records


def create_user_records(user_db: dict) -> List[UserRecord]:
    return [
        UserRecord(
            age=user_db["age"],
            gender=Gender(user_db["gender"]),
            weight_kg=user_db["weight_kg"],
            height_cm=user_db["height_cm"],
            goal=user_db["goal"],
        )
    ]


def create_activity_logged(log_row: LogRow, calories: int) -> ActivityLogged:
    return ActivityLogged(
        event="activity_logged",
        type=log_row.type,
        minutes=log_row.minutes,
        calories=calories,
        at=log_row.logged_at,
    )


def create_weekly_goal_reached(calories: int, logged_at: str) -> WeeklyGoalReached:
    return WeeklyGoalReached(
        event="weekly_goal_reached",
        calories=calories,
        goal=500,
        at=logged_at,
    )


def create_log_response(
    log_row: LogRow, calories: int, weekly_calories: int
) -> LogResponse:
    return LogResponse(
        type=log_row.type,
        minutes=log_row.minutes,
        calories=calories,
        logged_at=log_row.logged_at,
        weekly_calories=weekly_calories,
        weekly_goal=500,
        goal_reached=weekly_calories >= 500,
    )


def create_activity_response(activity: ActivityRecord) -> ActivityResponse:
    return ActivityResponse(
        name=activity.name,
        calories_per_60_min=activity.calories_per_60_min,
    )


def create_calories_log(log_row: LogRow, calories: int) -> CaloriesLog:
    return CaloriesLog(
        type=log_row.type,
        minutes=log_row.minutes,
        logged_at=log_row.logged_at,
        calories=calories,
    )


def create_user_profile_response(user: UserRecord) -> UserProfileResponse:
    return UserProfileResponse(
        age=user.age,
        gender=user.gender,
        weight_kg=user.weight_kg,
        height_cm=user.height_cm,
        goal=user.goal,
    )


def create_targets_response(
    period: Period,
    calories_burned: int,
    weekly_calories: int,
    activity_level: ActivityLevel,
    activity: str,
    daily_targets: Any,
    bmr: Any,
    tdee: Any,
) -> TargetsResponse:
    return TargetsResponse(
        period=period,
        calories_burned=calories_burned,
        weekly_calories=weekly_calories,
        activity_level=activity_level.value.replace("_", " "),
        activity=activity,
        daily_targets=daily_targets,
        bmr=bmr,
        tdee=tdee,
    )


def create_request_stats_response(stats: Requests) -> RequestStatsResponse:
    return RequestStatsResponse(
        count=stats.count,
        last_path=stats.last_path,
        last_seconds=stats.last_seconds,
    )


def create_error(message: str) -> ErrorResponse:
    return ErrorResponse(error=message)


def create_macros_query(user: UserRecord, activity: str) -> MacrosQuery:
    return MacrosQuery(
        age=user.age,
        gender=user.gender.value,
        weight_kg=user.weight_kg,
        height_cm=user.height_cm,
        activity=activity,
        goal=user.goal,
    )
