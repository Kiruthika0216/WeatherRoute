import requests
import time

WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

# Cache successful normalized weather responses
weather_cache = {}

# Separate cache for raw weather responses
raw_weather_cache = {}

# API cooldown protection
api_blocked_until = 0
api_block_reason = None

CACHE_DURATION = 21600  # 6 hours
RATE_LIMIT_COOLDOWN = 86400  # 24 hours
CONNECTION_COOLDOWN = 300  # 5 minutes


def normalize_weather_data(data):

    hourly = data.get("hourly", {})

    times = hourly.get("time", [])
    winds = hourly.get("wind_speed_10m", [])
    rains = hourly.get("rain", [])
    snows = hourly.get("snowfall", [])
    temperatures = hourly.get("temperature_2m", [])

    forecast = []

    for index, forecast_time in enumerate(times):

        wind = winds[index] if index < len(winds) else None
        rain = rains[index] if index < len(rains) else None
        snow = snows[index] if index < len(snows) else None

        temperature = (
            temperatures[index]
            if index < len(temperatures)
            else None
        )

        forecast.append({
            "time": forecast_time,
            "wind_mph": round(wind, 2) if wind is not None else None,
            "rain_in_per_hour": round(rain, 4) if rain is not None else None,
            "temperature_c": temperature,
            "snow_rate_in_per_hour": round(snow, 4) if snow is not None else None
        })

    return forecast


def get_api_cooldown_error():

    global api_blocked_until

    if time.time() < api_blocked_until:

        remaining = int(api_blocked_until - time.time())

        return {
            "error": api_block_reason or "Weather API temporarily unavailable",
            "retry_after_seconds": remaining
        }

    return None


def set_api_cooldown(reason, duration):

    global api_blocked_until
    global api_block_reason

    api_blocked_until = time.time() + duration
    api_block_reason = reason


def get_normalized_forecasts(locations):

    results = {}
    missing_locations = []

    # Check existing cached weather first
    for latitude, longitude in locations:

        key = (round(latitude, 4), round(longitude, 4))

        if key in weather_cache:

            saved_time, saved_data = weather_cache[key]

            if time.time() - saved_time < CACHE_DURATION:
                results[key] = saved_data
                continue

        if not any(item[0] == key for item in missing_locations):

            missing_locations.append(
                (key, latitude, longitude)
            )

    if not missing_locations:
        return results

    # Stop requests during API cooldown
    cooldown_error = get_api_cooldown_error()

    if cooldown_error:

        for location in missing_locations:
            results[location[0]] = cooldown_error

        print("Weather API cooldown active.")

        return results

    latitudes = ",".join(
        str(item[1]) for item in missing_locations
    )

    longitudes = ",".join(
        str(item[2]) for item in missing_locations
    )

    params = {
        "latitude": latitudes,
        "longitude": longitudes,
        "hourly": (
            "temperature_2m,"
            "wind_speed_10m,"
            "rain,"
            "snowfall"
        ),
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "forecast_days": 3,
        "timezone": "UTC"
    }

    try:

        response = requests.get(
            WEATHER_URL,
            params=params,
            timeout=60
        )

        # Handle API rate limiting
        if response.status_code == 429:

            set_api_cooldown(
                "Daily API request limit exceeded",
                RATE_LIMIT_COOLDOWN
            )

            raise requests.HTTPError(
                "Weather API daily request limit exceeded.",
                response=response
            )

        response.raise_for_status()

        data = response.json()

        if len(missing_locations) == 1:
            data_list = [data]
        else:
            data_list = data

        if not isinstance(data_list, list):

            raise ValueError(
                "Unexpected batch weather response."
            )

        if len(data_list) != len(missing_locations):

            raise ValueError(
                "Weather response count does not match locations."
            )

        for location, weather_data in zip(
            missing_locations,
            data_list
        ):

            key = location[0]

            normalized = normalize_weather_data(
                weather_data
            )

            weather_cache[key] = (
                time.time(),
                normalized
            )

            results[key] = normalized

    except requests.RequestException as error:

        if not (
            getattr(error.response, "status_code", None) == 429
        ):

            set_api_cooldown(
                "Temporary weather connection problem",
                CONNECTION_COOLDOWN
            )

        print("Weather API error:", error)

        for location in missing_locations:

            results[location[0]] = {
                "error": str(error)
            }

    except ValueError as error:

        print("Weather response error:", error)

        for location in missing_locations:

            results[location[0]] = {
                "error": str(error)
            }

    return results


def get_weather(latitude, longitude):

    cache_key = (
        round(latitude, 4),
        round(longitude, 4)
    )

    # Check raw cache
    if cache_key in raw_weather_cache:

        saved_time, saved_data = raw_weather_cache[cache_key]

        if time.time() - saved_time < CACHE_DURATION:
            return saved_data

    # Check API cooldown
    cooldown_error = get_api_cooldown_error()

    if cooldown_error:
        return cooldown_error

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": (
            "temperature_2m,"
            "wind_speed_10m,"
            "rain,"
            "snowfall"
        ),
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "forecast_days": 3,
        "timezone": "UTC"
    }

    try:

        response = requests.get(
            WEATHER_URL,
            params=params,
            timeout=30
        )

        if response.status_code == 429:

            set_api_cooldown(
                "Daily API request limit exceeded",
                RATE_LIMIT_COOLDOWN
            )

            raise requests.HTTPError(
                "Weather API daily request limit exceeded.",
                response=response
            )

        response.raise_for_status()

        data = response.json()

        raw_weather_cache[cache_key] = (
            time.time(),
            data
        )

        return data

    except requests.RequestException as error:

        if not (
            getattr(error.response, "status_code", None) == 429
        ):

            set_api_cooldown(
                "Temporary weather connection problem",
                CONNECTION_COOLDOWN
            )

        print("Weather API error:", error)

        return {
            "error": str(error)
        }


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