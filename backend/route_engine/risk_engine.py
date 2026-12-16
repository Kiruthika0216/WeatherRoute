def classify_wind(wind_speed):
    if wind_speed is None:
        return "Unknown"

    if wind_speed < 25:
        return "Low"
    elif wind_speed < 35:
        return "Moderate"
    elif wind_speed < 45:
        return "High"
    elif wind_speed < 55:
        return "Severe"

    return "No Travel"


def classify_rain(rain_rate):
    if rain_rate is None:
        return "Unknown"

    if rain_rate < 0.10:
        return "Low"
    elif rain_rate < 0.25:
        return "Moderate"
    elif rain_rate < 0.50:
        return "High"
    elif rain_rate <= 1.00:
        return "Severe"

    return "No Travel"


def classify_snow(snow_rate):
    if snow_rate is None:
        return "Unknown"

    if snow_rate < 0.5:
        return "Low"
    elif snow_rate < 1.0:
        return "Moderate"
    elif snow_rate < 2.0:
        return "High"
    elif snow_rate <= 3.0:
        return "Severe"

    return "No Travel"


def calculate_weather_risk(
    wind_speed,
    rain_rate,
    snow_rate,
    load_weight
):
    wind_risk = classify_wind(wind_speed)

    # Apply assessment truck-load rules
    if wind_speed is not None:
        if wind_speed >= 55:
            wind_risk = "No Travel"
        elif wind_speed >= 45 and load_weight > 30000:
            wind_risk = "No Travel"
        elif wind_speed >= 35 and load_weight > 40000:
            wind_risk = "Severe"

    rain_risk = classify_rain(rain_rate)
    snow_risk = classify_snow(snow_rate)

    levels = {
        "Low": 1,
        "Moderate": 2,
        "High": 3,
        "Severe": 4,
        "No Travel": 5
    }

    known_risks = [
        risk
        for risk in [wind_risk, rain_risk, snow_risk]
        if risk != "Unknown"
    ]

    overall_risk = (
        max(known_risks, key=lambda risk: levels[risk])
        if known_risks
        else "Unknown"
    )

    data_complete = (
        wind_risk != "Unknown"
        and rain_risk != "Unknown"
        and snow_risk != "Unknown"
    )

    return {
        "overall_risk": overall_risk,
        "wind_risk": wind_risk,
        "rain_risk": rain_risk,
        "snow_risk": snow_risk,
        "load_weight": load_weight,
        "data_complete": data_complete
    }