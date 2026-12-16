
import math
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from .weather_service import get_normalized_forecasts
from .risk_engine import calculate_weather_risk


MILES_TO_KM = 1.609344
EARTH_RADIUS_KM = 6371


def parse_forecast_time(time_string):
    forecast_time = datetime.fromisoformat(
        time_string.replace("Z", "+00:00")
    )

    if forecast_time.tzinfo is None:
        forecast_time = forecast_time.replace(
            tzinfo=timezone.utc
        )

    return forecast_time


def haversine_distance(point1, point2):
    lon1, lat1 = point1
    lon2, lat2 = point2

    lat1 = math.radians(lat1)
    lat2 = math.radians(lat2)

    delta_lat = lat2 - lat1
    delta_lon = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2)
        * math.sin(delta_lon / 2) ** 2
    )

    return 2 * EARTH_RADIUS_KM * math.asin(
        math.sqrt(a)
    )


def interpolate_point(start, end, fraction):
    return [
        start[0] + (end[0] - start[0]) * fraction,
        start[1] + (end[1] - start[1]) * fraction
    ]


def generate_checkpoints(coordinates, interval_miles=25):
    if len(coordinates) < 2:
        return []

    checkpoints = []
    accumulated_km = 0
    next_checkpoint_km = interval_miles * MILES_TO_KM

    previous = coordinates[0]

    for current in coordinates[1:]:
        segment_km = haversine_distance(
            previous,
            current
        )

        if segment_km == 0:
            previous = current
            continue

        while (
            accumulated_km + segment_km
            >= next_checkpoint_km
        ):
            distance_into_segment = (
                next_checkpoint_km - accumulated_km
            )

            fraction = (
                distance_into_segment / segment_km
            )

            point = interpolate_point(
                previous,
                current,
                fraction
            )

            checkpoints.append({
                "distance_miles": round(
                    next_checkpoint_km / MILES_TO_KM,
                    2
                ),
                "longitude": point[0],
                "latitude": point[1]
            })

            next_checkpoint_km += (
                interval_miles * MILES_TO_KM
            )

        accumulated_km += segment_km
        previous = current

    return checkpoints


def find_closest_forecast(forecast, arrival_time):
    if not forecast:
        return None

    closest = None
    smallest_difference = None

    for item in forecast:
        if not item.get("time"):
            continue

        forecast_time = parse_forecast_time(
            item["time"]
        )

        difference = abs(
            (forecast_time - arrival_time).total_seconds()
        )

        if (
            smallest_difference is None
            or difference < smallest_difference
        ):
            smallest_difference = difference
            closest = item

    if (
        smallest_difference is None
        or smallest_difference > 3 * 3600
    ):
        return None

    return closest


def analyze_route(
    route,
    departure_time,
    load_weight,
    interval_miles=25
):
    coordinates = route.get(
        "geometry", {}
    ).get("coordinates", [])

    if len(coordinates) < 2:
        return {"error": "Invalid route geometry."}

    departure_time = datetime.fromisoformat(
        departure_time.replace("Z", "+00:00")
    )

    if departure_time.tzinfo is None:
        departure_time = departure_time.replace(
            tzinfo=ZoneInfo("Asia/Kolkata")
        )

    duration_seconds = route.get("duration", 0)

    if duration_seconds <= 0:
        return {"error": "Invalid route duration."}

    checkpoints = generate_checkpoints(
        coordinates,
        interval_miles
    )

    route_distance_km = (
        route.get("distance", 0) / 1000
    )

    route_distance_miles = (
        route_distance_km / MILES_TO_KM
    )

    checkpoints.append({
        "distance_miles": round(
            route_distance_miles, 2
        ),
        "longitude": coordinates[-1][0],
        "latitude": coordinates[-1][1]
    })

    # Fetch weather for all checkpoints together
    locations = [
        (
            checkpoint["latitude"],
            checkpoint["longitude"]
        )
        for checkpoint in checkpoints
    ]

    weather_results = get_normalized_forecasts(
        locations
    )

    results = []

    for checkpoint in checkpoints:

        distance_fraction = (
            checkpoint["distance_miles"]
            / route_distance_miles
            if route_distance_miles > 0
            else 0
        )

        arrival_time = departure_time + timedelta(
            seconds=duration_seconds * distance_fraction
        )

        weather_key = (
            round(checkpoint["latitude"], 4),
            round(checkpoint["longitude"], 4)
        )

        forecast = weather_results.get(
            weather_key,
            {"error": "Weather forecast unavailable"}
        )

        if (
            isinstance(forecast, dict)
            and "error" in forecast
        ):
            results.append({
                **checkpoint,
                "arrival_time": arrival_time.isoformat(),
                "overall_risk": "Unknown",
                "forecast_48h": [],
                "error": forecast["error"]
            })
            continue

        # Keep forecast records within 48 hours
        # of the departure time
        forecast_48h = []

        for weather in forecast:
            if not weather.get("time"):
                continue

            forecast_time = parse_forecast_time(
                weather["time"]
            )

            hours_from_departure = (
                forecast_time - departure_time
            ).total_seconds() / 3600

            if 0 <= hours_from_departure <= 48:

                risk = calculate_weather_risk(
                    wind_speed=weather.get("wind_mph"),
                    rain_rate=weather.get(
                        "rain_in_per_hour"
                    ),
                    snow_rate=weather.get(
                        "snow_rate_in_per_hour"
                    ),
                    load_weight=load_weight
                )

                forecast_48h.append({
                    "time": weather["time"],
                    "hours_from_departure": round(
                        hours_from_departure, 2
                    ),
                    "weather": weather,
                    "risk": risk,
                    "overall_risk": risk["overall_risk"]
                })

        print(
            "CHECKPOINT:",
            checkpoint["distance_miles"]
        )

        print(
            "48-HOUR FORECAST RECORDS:",
            len(forecast_48h)
        )

        if forecast_48h:
            print(
                "FIRST FORECAST:",
                forecast_48h[0]["time"]
            )

            print(
                "LAST FORECAST:",
                forecast_48h[-1]["time"]
            )

        weather = find_closest_forecast(
            forecast,
            arrival_time
        )

        if weather is None:
            results.append({
                **checkpoint,
                "arrival_time": arrival_time.isoformat(),
                "overall_risk": "Unknown",
                "forecast_48h": forecast_48h,
                "message": (
                    "Forecast unavailable for estimated arrival."
                )
            })
            continue

        risk = calculate_weather_risk(
            wind_speed=weather.get("wind_mph"),
            rain_rate=weather.get("rain_in_per_hour"),
            snow_rate=weather.get(
                "snow_rate_in_per_hour"
            ),
            load_weight=load_weight
        )

        results.append({
            **checkpoint,
            "arrival_time": arrival_time.isoformat(),
            "weather": weather,
            "risk": risk,
            "overall_risk": risk["overall_risk"],
            "forecast_48h": forecast_48h
        })

    return {
        "distance_miles": round(
            route_distance_miles, 2
        ),
        "duration_hours": round(
            duration_seconds / 3600, 2
        ),
        "checkpoints": results
    }