from django.test import SimpleTestCase
from .risk_engine import calculate_weather_risk


class WeatherRiskTests(SimpleTestCase):

    def test_low_risk(self):
        result = calculate_weather_risk(10, 0.05, 0.1, 20000)
        self.assertEqual(result["overall_risk"], "Low")

    def test_moderate_risk(self):
        result = calculate_weather_risk(30, 0.15, 0.6, 20000)
        self.assertEqual(result["overall_risk"], "Moderate")

    def test_high_risk(self):
        result = calculate_weather_risk(40, 0.30, 1.5, 20000)
        self.assertEqual(result["overall_risk"], "High")

    def test_severe_risk(self):
        result = calculate_weather_risk(50, 0.70, 2.5, 20000)
        self.assertEqual(result["overall_risk"], "Severe")

    def test_no_travel_risk(self):
        result = calculate_weather_risk(60, 0.0, 0.0, 20000)
        self.assertEqual(result["overall_risk"], "No Travel")

    def test_heavy_load_restriction(self):
        result = calculate_weather_risk(46, 0.0, 0.0, 35000)
        self.assertEqual(result["overall_risk"], "No Travel")

    def test_very_heavy_load_restriction(self):
        result = calculate_weather_risk(40, 0.0, 0.0, 45000)
        self.assertEqual(result["overall_risk"], "Severe")