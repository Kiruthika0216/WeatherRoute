import os
import time
import requests

from datetime import datetime, timezone


WEATHER_URL = "https://api.weatherapi.com/v1/forecast.json"

weather_cache = {}
raw_weather_cache = {}

CACHE_DURATION = 21600  # 6 hours


def get_api_key():
    return os.environ.get("WEATHERAPI_KEY", "").strip()


def normalize_weather_data(data):

    forecast = []

    forecast_days = data.get("forecast", {}).get(
        "forecastday", []
    )

    for day in forecast_days:

        for hour in day.get("hour", []):

            timestamp = hour.get("time_epoch")

            if timestamp is None:
                continue

            forecast_time = datetime.fromtimestamp(
                timestamp,
                tz=timezone.utc
            ).isoformat()

            wind = hour.get("wind_mph")
            rain = hour.get("precip_in")
            snow = hour.get("snow_cm")
            temperature = hour.get("temp_c")

            forecast.append({
                "time": forecast_time,

                "wind_mph": (
                    round(float(wind), 2)
                    if wind is not None else None
                ),

                "rain_in_per_hour": (
                    round(float(rain), 4)
                    if rain is not None else None
                ),

                "temperature_c": temperature,

                "snow_rate_in_per_hour": (
                    round(float(snow) / 2.54, 4)
                    if snow is not None else None
                )
            })

    return forecast


def fetch_weather(latitude, longitude):

    api_key = get_api_key()

    if not api_key:
        return {
            "error": "WEATHERAPI_KEY environment variable is missing."
        }

    params = {
        "key": api_key,
        "q": f"{latitude},{longitude}",
        "days": 3,
        "aqi": "no",
        "alerts": "no"
    }

    try:

        response = requests.get(
            WEATHER_URL,
            params=params,
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

        if "error" in data:
            return {
                "error": data["error"].get(
                    "message",
                    "WeatherAPI returned an error."
                )
            }

        return data

    except requests.RequestException as error:

        print("WeatherAPI request error:", error)

        return {"error": str(error)}

    except ValueError as error:

        print("WeatherAPI response error:", error)

        return {"error": str(error)}


def get_normalized_forecasts(locations):

    results = {}

    for latitude, longitude in locations:

        key = (
            round(latitude, 4),
            round(longitude, 4)
        )

        # Use cached forecast if available
        if key in weather_cache:

            saved_time, saved_data = weather_cache[key]

            if time.time() - saved_time < CACHE_DURATION:
                results[key] = saved_data
                continue

        # Fetch fresh weather
        data = fetch_weather(latitude, longitude)

        if "error" in data:

            results[key] = data
            continue

        normalized = normalize_weather_data(data)

        if not normalized:

            results[key] = {
                "error": "No hourly forecast data returned."
            }

            continue

        weather_cache[key] = (
            time.time(),
            normalized
        )

        raw_weather_cache[key] = (
            time.time(),
            data
        )

        results[key] = normalized

    return results


def get_weather(latitude, longitude):

    key = (
        round(latitude, 4),
        round(longitude, 4)
    )

    if key in raw_weather_cache:

        saved_time, saved_data = raw_weather_cache[key]

        if time.time() - saved_time < CACHE_DURATION:
            return saved_data

    data = fetch_weather(latitude, longitude)

    if "error" not in data:

        raw_weather_cache[key] = (
            time.time(),
            data
        )

    return data


def get_normalized_forecast(latitude, longitude):

    key = (
        round(latitude, 4),
        round(longitude, 4)
    )

    results = get_normalized_forecasts([
        (latitude, longitude)
    ])

    return results.get(
        key,
        {"error": "Weather forecast unavailable"}
    )