import json

from flask import Flask, jsonify, request

from business_rules.service import BusinessRulesService
from decorators.request_log import request_log
from facades.data_targets import DataTargetsFacade
from singletons.requests import Requests

app = Flask(__name__)
data_targets_facade = DataTargetsFacade()


business_rules = BusinessRulesService.get_instance()

@app.route("/log", methods=["POST"])
@request_log
def log_activity():
    return _log_activity()


def _log_activity():
    print("got a log request")
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({"error": "body must be a json object"}), 400

    activity_type = body.get("type")
    minutes = body.get("minutes")
    if activity_type is None or minutes is None:
        return jsonify({"error": "type and minutes are required"}), 400

    try:
        minutes = float(minutes)
    except (TypeError, ValueError):
        return jsonify({"error": "minutes must be a number"}), 400

    if minutes <= 0:
        return jsonify({"error": "minutes must be greater than 0"}), 400

    if minutes == int(minutes):
        minutes = int(minutes)

    activities_file = open("data/activities.json", "r")
    activities = json.loads(activities_file.read())
    activities_file.close()

    found = None
    for row in activities:
        if row["name"] == activity_type:
            found = row
            break

    if found is None:
        return jsonify({"error": "unknown activity"}), 400

    try:
        logs_file = open("data/logs.json", "r")
        logs = json.loads(logs_file.read())
        logs_file.close()
    except Exception as err:
        print("could not read logs", err)
        logs = []

    entry, calories, week_total = business_rules.log_session(
        found, minutes, activities, logs
    )
    logs.append(entry)

    out = open("data/logs.json", "w")
    out.write(json.dumps(logs, indent=2))
    out.close()

    print("saved", entry, "burned", calories)

    try:
        notices_file = open("data/notices.json", "r")
        notices = json.loads(notices_file.read())
        notices_file.close()
    except Exception as err:
        print("could not read notices", err)
        notices = []

    notices.extend(business_rules.build_notices(entry, calories, week_total))
    goal_reached = week_total >= business_rules.WEEKLY_GOAL
    if goal_reached:
        print("weekly goal reached", week_total)

    notices_out = open("data/notices.json", "w")
    notices_out.write(json.dumps(notices, indent=2))
    notices_out.close()

    return jsonify(
        {
            "type": entry["type"],
            "minutes": entry["minutes"],
            "calories": calories,
            "logged_at": entry["logged_at"],
            "weekly_calories": week_total,
            "weekly_goal": business_rules.WEEKLY_GOAL,
            "goal_reached": goal_reached,
        }
    ), 201


@app.route("/log/undo", methods=["POST"])
@request_log
def undo_log():
    print("undo last log")
    try:
        logs_file = open("data/logs.json", "r")
        logs = json.loads(logs_file.read())
        logs_file.close()
    except Exception as err:
        print("could not read logs", err)
        logs = []

    removed = business_rules.undo_last(logs)
    if removed is None:
        return jsonify({"error": "nothing to undo"}), 400

    out = open("data/logs.json", "w")
    out.write(json.dumps(logs, indent=2))
    out.close()
    print("undid", removed)
    return jsonify(removed), 200


@app.route("/notices", methods=["GET"])
@request_log
def list_notices():
    print("got a notices request")
    try:
        notices_file = open("data/notices.json", "r")
        notices = json.loads(notices_file.read())
        notices_file.close()
    except Exception as err:
        print("could not read notices", err)
        notices = []
    return jsonify(notices)


@app.route("/stats", methods=["GET"])
@request_log
def stats():
    stats = Requests.get_instance()
    print("got a stats request")
    return jsonify(
        {
            "count": stats.count,
            "last_path": stats.last_path,
            "last_seconds": stats.last_seconds,
        }
    )


@app.route("/activities", methods=["GET"])
@request_log
def list_activities():
    print("got an activities list request")
    activities_file = open("data/activities.json", "r")
    activities = json.loads(activities_file.read())
    activities_file.close()
    return jsonify(activities)


@app.route("/activities", methods=["POST"])
@request_log
def add_activity():
    return _add_activity()


def _add_activity():
    print("got an add activity request")
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({"error": "body must be a json object"}), 400

    name = body.get("name")
    calories_per_60_min = body.get("calories_per_60_min")
    if name is None or calories_per_60_min is None:
        return jsonify({"error": "name and calories_per_60_min are required"}), 400

    if not isinstance(name, str) or name.strip() == "":
        return jsonify({"error": "name must be a non-empty string"}), 400

    name = name.strip()

    try:
        calories_per_60_min = float(calories_per_60_min)
    except (TypeError, ValueError):
        return jsonify({"error": "calories_per_60_min must be a number"}), 400

    if calories_per_60_min <= 0:
        return jsonify({"error": "calories_per_60_min must be greater than 0"}), 400

    if calories_per_60_min == int(calories_per_60_min):
        calories_per_60_min = int(calories_per_60_min)

    activities_file = open("data/activities.json", "r")
    activities = json.loads(activities_file.read())
    activities_file.close()

    for row in activities:
        if row["name"] == name:
            return jsonify({"error": "activity already exists"}), 400

    entry = {"name": name, "calories_per_60_min": calories_per_60_min}
    activities.append(entry)

    out = open("data/activities.json", "w")
    out.write(json.dumps(activities, indent=2))
    out.close()

    print("saved activity", entry)
    return jsonify(entry), 201


@app.route("/calories", methods=["GET"])
@request_log
def calories():
    return _calories()


def _calories():
    print("got a calories request", request.args)
    period = request.args.get("period")
    time_window = business_rules.resolve_period_window(period)
    if time_window is None:
        return jsonify({"error": "period must be day, week or month"}), 400

    try:
        with open("data/logs.json", "r") as logs_file:
            logs = json.load(logs_file)
    except (OSError, json.JSONDecodeError) as err:
        print("could not read logs", err)
        logs = []

    with open("data/activities.json", "r") as activities_file:
        activities = json.load(activities_file)
    total, matched = business_rules.sum_burned_calories(
        activities=activities,
        logs=logs,
        start=time_window.start,
        end=time_window.end,
    )

    return jsonify(
        {
            "period": period,
            "from": time_window.start.strftime("%Y-%m-%dT%H:%M:%S"),
            "to": time_window.end.strftime("%Y-%m-%dT%H:%M:%S"),
            "total_calories": total,
            "count": len(matched),
            "logs": matched,
        }
    )


@app.route("/user", methods=["POST"])
@request_log
def save_user():
    return _save_user()


def _save_user():
    print("got a save user request", request.args)
    age = request.args.get("age")
    gender = request.args.get("gender")
    weight_kg = request.args.get("weight_kg")
    height_cm = request.args.get("height_cm")
    goal = request.args.get("goal")

    if (
        age is None
        or gender is None
        or weight_kg is None
        or height_cm is None
        or goal is None
    ):
        return jsonify(
            {"error": "age, gender, weight_kg, height_cm and goal are required"}
        ), 400

    try:
        age = float(age)
        weight_kg = float(weight_kg)
        height_cm = float(height_cm)
    except (TypeError, ValueError):
        return jsonify({"error": "age, weight_kg and height_cm must be numbers"}), 400

    if age <= 0 or weight_kg <= 0 or height_cm <= 0:
        return jsonify(
            {"error": "age, weight_kg and height_cm must be greater than 0"}
        ), 400

    if age == int(age):
        age = int(age)
    if weight_kg == int(weight_kg):
        weight_kg = int(weight_kg)
    if height_cm == int(height_cm):
        height_cm = int(height_cm)

    gender = gender.strip().lower()
    if gender not in ("male", "female"):
        return jsonify({"error": "gender must be male or female"}), 400

    goal = goal.strip().lower()
    if goal not in ("lose", "maintain", "gain"):
        return jsonify({"error": "goal must be lose, maintain or gain"}), 400

    saved = {
        "age": age,
        "gender": gender,
        "weight_kg": weight_kg,
        "height_cm": height_cm,
        "goal": goal,
    }

    out = open("data/user.json", "w")
    out.write(json.dumps(saved, indent=2))
    out.close()

    print("saved user", saved)
    return jsonify(saved), 200


@app.route("/targets", methods=["GET"])
@request_log
def daily_targets():
    payload, status = data_targets_facade.get_targets(request.args.get("period"))
    return jsonify(payload), status


if __name__ == "__main__":
    app.run(debug=True, port=5000)
