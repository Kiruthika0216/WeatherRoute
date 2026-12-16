from django.urls import path
from . import views

urlpatterns = [
    path("search-location/", views.search_location, name="search_location"),
    path("health/", views.health_check, name="health_check"),
    path("route-test/", views.route_test, name="route_test"),
    path("calculate-risk/", views.calculate_risk, name="calculate_risk"),
    path("weather-test/", views.weather_test, name="weather_test"),
    path("weather-normalized/", views.normalized_weather, name="normalized_weather"),
    path("analyze-routes/", views.analyze_routes, name="analyze_routes"),
]