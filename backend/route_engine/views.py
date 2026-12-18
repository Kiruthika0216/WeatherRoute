import requests
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.views.decorators.http import require_POST
import json
from .risk_engine import calculate_weather_risk
from django.views.decorators.csrf import csrf_exempt
from .weather_service import get_weather, get_normalized_forecast
from .route_analyzer import analyze_route


@require_GET
def health_check(request):
    return JsonResponse({
        "status": "success",
        "message": "WeatherRoute API is running!",
        "project": "WeatherRoute"
    })


@require_GET
def search_location(request):
    query = request.GET.get("q", "").strip()

    if not query:
        return JsonResponse({
            "status": "error",
            "message": "Location is required."
        }, status=400)

    try:
        response = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={
                "format": "json",
                "q": query,
                "limit": 1
            },
            headers={
                "User-Agent": "WeatherRoute/1.0 (truck routing project)"
            },
            timeout=15
        )

        response.raise_for_status()

        try:
            locations = response.json()
        except requests.exceptions.JSONDecodeError:
            print("NOMINATIM STATUS:", response.status_code)
            print("NOMINATIM CONTENT TYPE:", response.headers.get("Content-Type"))
            print("NOMINATIM RESPONSE:", repr(response.text[:500]))

            return JsonResponse({
                "status": "error",
                "message": "Nominatim returned invalid JSON.",
                "http_status": response.status_code,
                "content_type": response.headers.get("Content-Type"),
                "response_preview": response.text[:500]
            }, status=502)

        return JsonResponse({
            "status": "success",
            "results": locations
        })

    except requests.RequestException as error:
        return JsonResponse({
            "status": "error",
            "message": f"Location search failed: {error}"
        }, status=502)

@require_GET
def route_test(request):
    return JsonResponse({
        "status": "success",
        "message": "WeatherRoute route API is ready!",
        "available_features": [
            "Route generation",
            "Weather analysis",
            "Risk calculation",
            "Best route recommendation"
        ]
    })
@csrf_exempt
@require_POST
def calculate_risk(request):
    try:
        data = json.loads(request.body)

        result = calculate_weather_risk(
            wind_speed=float(data["wind_speed"]),
            rain_rate=float(data["rain_rate"]),
            snow_rate=float(data["snow_rate"]),
            load_weight=float(data["load_weight"])
        )

        return JsonResponse({
            "status": "success",
            "risk": result
        })

    except (KeyError, ValueError, json.JSONDecodeError) as error:
        return JsonResponse({
            "status": "error",
            "message": str(error)
        }, status=400)

@require_GET
def weather_test(request):
    try:
        latitude = float(request.GET.get("latitude", 11.0168))
        longitude = float(request.GET.get("longitude", 76.9558))

        weather = get_weather(latitude, longitude)

        if "error" in weather:
            return JsonResponse({
                "status": "error",
                "message": weather["error"]
            }, status=502)

        return JsonResponse({
            "status": "success",
            "location": {
                "latitude": latitude,
                "longitude": longitude
            },
            "weather": weather
        })

    except (TypeError, ValueError):
        return JsonResponse({
            "status": "error",
            "message": "Invalid latitude or longitude."
        }, status=400)

@require_GET
def normalized_weather(request):
    try:
        latitude = float(request.GET.get("latitude", 11.0168))
        longitude = float(request.GET.get("longitude", 76.9558))

        forecast = get_normalized_forecast(latitude, longitude)

        if isinstance(forecast, dict) and "error" in forecast:
            return JsonResponse({
                "status": "error",
                "message": forecast["error"]
            }, status=502)

        return JsonResponse({
            "status": "success",
            "forecast": forecast
        })

    except (TypeError, ValueError):
        return JsonResponse({
            "status": "error",
            "message": "Invalid latitude or longitude."
        }, status=400)

@csrf_exempt
@require_POST
def analyze_routes(request):
    try:
        data = json.loads(request.body)

        routes = data.get("routes", [])
        departure_time = data.get("departure")
        load_weight = float(data.get("load_weight", 0))

        if not routes:
            return JsonResponse({
                "status": "error",
                "message": "No routes provided."
            }, status=400)

        if not departure_time:
            return JsonResponse({
                "status": "error",
                "message": "Departure time is required."
            }, status=400)

        if load_weight <= 0:
            return JsonResponse({
                "status": "error",
                "message": "Invalid truck load weight."
            }, status=400)

        results = []

        for index, route in enumerate(routes):
            result = analyze_route(
                route=route,
                departure_time=departure_time,
                load_weight=load_weight,
                interval_miles=25
            )

            results.append({
                "route_id": index + 1,
                "analysis": result
            })

        return JsonResponse({
            "status": "success",
            "results": results
        })

    except (ValueError, TypeError, KeyError) as error:
        return JsonResponse({
            "status": "error",
            "message": str(error)
        }, status=400)