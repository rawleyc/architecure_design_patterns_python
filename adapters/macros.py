import http.client
import json
import math
import urllib.error
import urllib.parse
import urllib.request


class MacrosServiceError(Exception):
    pass


class MacrosAdapter:
    ACTIVITY_FOR_API = {
        "not active": "sedentary",
        "little activity": "lightly_active",
        "moderate": "moderately_active",
        "active": "very_active",
        "very active": "extra_active",
    }

    URL = "https://calorieapiadmin.com/api/v1/public/calc/macros"

    def get_daily_targets(self, profile, lifestyle):
        try:
            activity = self.ACTIVITY_FOR_API[lifestyle]
            query = urllib.parse.urlencode(
                {
                    "age": profile["age"],
                    "gender": profile["gender"],
                    "weight_kg": profile["weight_kg"],
                    "height_cm": profile["height_cm"],
                    "activity": activity,
                    "goal": profile["goal"],
                }
            )
            outgoing = urllib.request.Request(
                self.URL + "?" + query,
                headers={"User-Agent": "calorie-lab/1.0"},
            )
            with urllib.request.urlopen(outgoing, timeout=10) as remote:
                payload = json.loads(remote.read().decode())

            if not isinstance(payload, dict):
                raise ValueError("unexpected macros API response")
            target_values = payload.get("daily_targets")
            required_targets = (
                "calories",
                "protein_g",
                "carbohydrates_g",
                "fat_g",
            )
            if not isinstance(target_values, dict) or any(
                key not in target_values for key in required_targets
            ):
                raise ValueError("unexpected macros API response")

            numeric_values = [payload.get("bmr"), payload.get("tdee")]
            numeric_values.extend(target_values[key] for key in required_targets)
            if any(
                not isinstance(value, (int, float))
                or isinstance(value, bool)
                or not math.isfinite(value)
                for value in numeric_values
            ):
                raise ValueError("unexpected macros API response")
        except (
            KeyError,
            OSError,
            TimeoutError,
            UnicodeDecodeError,
            ValueError,
            http.client.HTTPException,
            urllib.error.URLError,
        ) as err:
            print("macros api failed", err)
            raise MacrosServiceError("could not load daily targets") from err

        return {
            "activity": activity,
            "daily_targets": payload["daily_targets"],
            "bmr": payload["bmr"],
            "tdee": payload["tdee"],
        }
