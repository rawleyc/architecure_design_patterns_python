import json
import urllib.parse
import urllib.request
from dataclasses import asdict
from datetime import datetime, timedelta
from typing import Any, Tuple

from flask import Flask, jsonify, request

from decorators.request_log import request_log
from factories.records import (
    burned_calories,
    create_activity_logged,
    create_activity_record,
    create_activity_records,
    create_activity_request,
    create_activity_response,
    create_calories_log,
    create_error,
    create_log_records,
    create_log_request,
    create_log_response,
    create_log_row,
    create_macros_query,
    create_notice_records,
    create_period_request,
    create_request_stats_response,
    create_targets_response,
    create_user_profile_response,
    create_user_records,
    create_user_request,
    create_weekly_goal_reached,
)
from models.const import (
    ACTIVITY_FOR_API,
    CAL_PER_HOUR,
    LIFESTYLE_ACTIVITY,
    MIN_CAL_PER_WEEK,
)
from models.enums import ActivityLevel, Gender, Period
from singletons.requests import Requests

app = Flask(__name__)


def _error(message: str, status: int) -> Tuple[Any, int]:
    return jsonify(asdict(create_error(message))), status


def _read_activity_records():
    with open("data/activities.json", "r") as activities_file:
        return create_activity_records(json.loads(activities_file.read()))


def _read_log_records():
    try:
        with open("data/logs.json", "r") as logs_file:
            return create_log_records(json.loads(logs_file.read()))
    except Exception as err:
        print("could not read logs", err)
        return []


def _write_log_records(logs):
    with open("data/logs.json", "w") as logs_file:
        logs_file.write(json.dumps([asdict(row) for row in logs], indent=2))


def _period_window(period: Period, now: datetime):
    if period == Period.DAY:
        return now - timedelta(days=1)
    if period == Period.WEEK:
        return now - timedelta(days=7)
    return now - timedelta(days=30)


@app.route("/log", methods=["POST"])
@request_log
def log_activity():
    print("got a log request")
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return _error("body must be a json object", 400)

    activity_type = body.get("type")
    minutes = body.get("minutes")
    if activity_type is None or minutes is None:
        return _error("type and minutes are required", 400)

    try:
        minutes = float(minutes)
    except (TypeError, ValueError):
        return _error("minutes must be a number", 400)

    if minutes <= 0:
        return _error("minutes must be greater than 0", 400)

    if minutes == int(minutes):
        minutes = int(minutes)

    incoming = create_log_request(activity_type, minutes)
    activities = _read_activity_records()
    activity = next((row for row in activities if row.name == incoming.type), None)
    if activity is None:
        return _error("unknown activity", 400)

    calories = burned_calories(activity.calories_per_60_min, incoming.minutes)
    logs = _read_log_records()
    now = datetime.now()
    entry = create_log_row(
        incoming.type,
        incoming.minutes,
        now.strftime("%Y-%m-%dT%H:%M:%S"),
    )
    logs.append(entry)
    _write_log_records(logs)

    week_start = now - timedelta(days=7)
    weekly_calories = 0
    for row in logs:
        logged_at = datetime.strptime(row.logged_at, "%Y-%m-%dT%H:%M:%S")
        if logged_at < week_start or logged_at > now:
            continue
        matching_activity = next(
            (item for item in activities if item.name == row.type), None
        )
        if matching_activity is None:
            continue
        weekly_calories += burned_calories(
            matching_activity.calories_per_60_min, float(row.minutes)
        )

    try:
        with open("data/notices.json", "r") as notices_file:
            notices = create_notice_records(json.loads(notices_file.read()))
    except Exception as err:
        print("could not read notices", err)
        notices = []

    notices.append(create_activity_logged(entry, calories))
    if weekly_calories >= 500:
        notices.append(create_weekly_goal_reached(weekly_calories, entry.logged_at))
        print("weekly goal reached", weekly_calories)

    with open("data/notices.json", "w") as notices_file:
        notices_file.write(json.dumps([asdict(row) for row in notices], indent=2))

    print("saved", asdict(entry), "burned", calories)
    response = create_log_response(entry, calories, weekly_calories)
    return jsonify(asdict(response)), 201


@app.route("/log/undo", methods=["POST"])
@request_log
def undo_log():
    print("undo last log")
    logs = _read_log_records()
    if not logs:
        return _error("nothing to undo", 400)

    removed = logs.pop()
    _write_log_records(logs)
    print("undid", asdict(removed))
    return jsonify(asdict(removed)), 200


@app.route("/notices", methods=["GET"])
@request_log
def list_notices():
    print("got a notices request")
    try:
        with open("data/notices.json", "r") as notices_file:
            notices = create_notice_records(json.loads(notices_file.read()))
    except Exception as err:
        print("could not read notices", err)
        notices = []
    return jsonify([asdict(row) for row in notices])


@app.route("/stats", methods=["GET"])
@request_log
def stats():
    stats_record = create_request_stats_response(Requests.get_instance())
    print("got a stats request")
    return jsonify(asdict(stats_record))


@app.route("/activities", methods=["GET"])
@request_log
def list_activities():
    print("got an activities list request")
    activities = _read_activity_records()
    responses = [create_activity_response(row) for row in activities]
    return jsonify([asdict(row) for row in responses])


@app.route("/activities", methods=["POST"])
@request_log
def add_activity():
    print("got an add activity request")
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return _error("body must be a json object", 400)

    name = body.get("name")
    calories_per_60_min = body.get(CAL_PER_HOUR)
    if name is None or calories_per_60_min is None:
        return _error("name and calories_per_60_min are required", 400)

    if not isinstance(name, str) or name.strip() == "":
        return _error("name must be a non-empty string", 400)
    name = name.strip()

    try:
        calories_per_60_min = float(calories_per_60_min)
    except (TypeError, ValueError):
        return _error("calories_per_60_min must be a number", 400)

    if calories_per_60_min <= 0:
        return _error("calories_per_60_min must be greater than 0", 400)
    if calories_per_60_min == int(calories_per_60_min):
        calories_per_60_min = int(calories_per_60_min)

    incoming = create_activity_request(name, calories_per_60_min)
    activities = _read_activity_records()
    if any(row.name == incoming.name for row in activities):
        return _error("activity already exists", 400)

    entry = create_activity_record(incoming.name, incoming.calories_per_60_min)
    activities.append(entry)
    with open("data/activities.json", "w") as activities_file:
        activities_file.write(json.dumps([asdict(row) for row in activities], indent=2))

    print("saved activity", asdict(entry))
    return jsonify(asdict(create_activity_response(entry))), 201


@app.route("/calories", methods=["GET"])
@request_log
def calories():
    print("got a calories request", request.args)
    try:
        incoming = create_period_request(request.args.get("period"))
    except ValueError:
        return _error("period must be day, week or month", 400)

    now = datetime.now()
    start = _period_window(incoming.period, now)
    logs = _read_log_records()
    activities = _read_activity_records()
    total = 0
    matched = []
    for row in logs:
        logged_at = datetime.strptime(row.logged_at, "%Y-%m-%dT%H:%M:%S")
        if logged_at < start or logged_at > now:
            continue

        activity = next((item for item in activities if item.name == row.type), None)
        if activity is None:
            print("skipping unknown activity", row.type)
            continue

        burned = burned_calories(activity.calories_per_60_min, float(row.minutes))
        total += burned
        matched.append(create_calories_log(row, burned))

    return jsonify(
        {
            "period": incoming.period,
            "from": start.strftime("%Y-%m-%dT%H:%M:%S"),
            "to": now.strftime("%Y-%m-%dT%H:%M:%S"),
            "total_calories": total,
            "count": len(matched),
            "logs": [asdict(row) for row in matched],
        }
    )


@app.route("/user", methods=["POST"])
@request_log
def save_user():
    print("got a save user request", request.args)
    incoming = create_user_request(
        request.args.get("age"),
        request.args.get("gender"),
        request.args.get("weight_kg"),
        request.args.get("height_cm"),
        request.args.get("goal"),
    )

    if (
        incoming.age is None
        or incoming.gender is None
        or incoming.weight_kg is None
        or incoming.height_cm is None
        or incoming.goal is None
    ):
        return _error("age, gender, weight_kg, height_cm and goal are required", 400)

    try:
        age = float(incoming.age)
        weight_kg = float(incoming.weight_kg)
        height_cm = float(incoming.height_cm)
    except (TypeError, ValueError):
        return _error("age, weight_kg and height_cm must be numbers", 400)

    if age <= 0 or weight_kg <= 0 or height_cm <= 0:
        return _error("age, weight_kg and height_cm must be greater than 0", 400)

    if age == int(age):
        age = int(age)
    if weight_kg == int(weight_kg):
        weight_kg = int(weight_kg)
    if height_cm == int(height_cm):
        height_cm = int(height_cm)

    try:
        gender = Gender(incoming.gender.strip().lower())
    except ValueError:
        return _error("gender must be male or female", 400)

    goal = incoming.goal.strip().lower()
    if goal not in ("lose", "maintain", "gain"):
        return _error("goal must be lose, maintain or gain", 400)

    saved = create_user_records(
        {
            "age": age,
            "gender": gender.value,
            "weight_kg": weight_kg,
            "height_cm": height_cm,
            "goal": goal,
        }
    )[0]
    with open("data/user.json", "w") as user_file:
        user_file.write(json.dumps(asdict(saved), indent=2))

    print("saved user", asdict(saved))
    response = create_user_profile_response(saved)
    return jsonify(asdict(response)), 200


@app.route("/targets", methods=["GET"])
@request_log
def daily_targets():
    print("got a targets request", request.args)
    try:
        incoming = create_period_request(request.args.get("period"))
    except ValueError:
        return _error("period must be day, week or month", 400)

    now = datetime.now()
    start = _period_window(incoming.period, now)
    try:
        with open("data/user.json", "r") as user_file:
            user_data = json.loads(user_file.read())
    except (OSError, json.JSONDecodeError) as err:
        print("could not read user", err)
        return _error("user is not saved", 400)

    try:
        user_records = create_user_records(user_data)
    except KeyError:
        return _error("saved user is missing details", 400)
    except ValueError:
        return _error("saved user gender is not supported", 400)
    user = user_records[0]

    if user.gender not in (Gender.MALE, Gender.FEMALE):
        return _error("saved user gender is not supported", 400)

    logs = _read_log_records()
    activities = _read_activity_records()
    total = 0
    for row in logs:
        logged_at = datetime.strptime(row.logged_at, "%Y-%m-%dT%H:%M:%S")
        if logged_at < start or logged_at > now:
            continue

        activity = next((item for item in activities if item.name == row.type), None)
        if activity is None:
            print("skipping unknown activity", row.type)
            continue
        total += burned_calories(activity.calories_per_60_min, float(row.minutes))

    if incoming.period == Period.DAY:
        weekly_calories = total * 7
    elif incoming.period == Period.WEEK:
        weekly_calories = total
    else:
        weekly_calories = int(round(total * 7 / 30))

    activity_level = ActivityLevel.NOT_ACTIVE
    for level in ActivityLevel:
        band = LIFESTYLE_ACTIVITY[level][user.gender]
        if weekly_calories >= band[MIN_CAL_PER_WEEK]:
            activity_level = level

    api_activity = ACTIVITY_FOR_API[activity_level]
    macros_query = create_macros_query(user, api_activity)
    query = urllib.parse.urlencode(asdict(macros_query))
    url = "https://calorieapiadmin.com/api/v1/public/calc/macros?" + query
    print("calling", url)

    try:
        outgoing = urllib.request.Request(
            url, headers={"User-Agent": "calorie-lab/1.0"}
        )
        remote = urllib.request.urlopen(outgoing, timeout=10)
        payload = json.loads(remote.read().decode())
        remote.close()
    except Exception as err:
        print("macros api failed", err)
        return _error("could not load daily targets", 502)

    response = create_targets_response(
        incoming.period,
        total,
        weekly_calories,
        activity_level,
        api_activity,
        payload.get("daily_targets"),
        payload.get("bmr"),
        payload.get("tdee"),
    )
    return jsonify(asdict(response))


if __name__ == "__main__":
    app.run(debug=True, port=5000)
