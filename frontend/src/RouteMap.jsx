import {
  MapContainer,
  TileLayer,
  Popup,
  Polyline,
  CircleMarker,
  Circle,
  useMap,
} from "react-leaflet";

import L from "leaflet";
import "leaflet/dist/leaflet.css";
import "leaflet.heat";

import { useEffect, Fragment } from "react";

const routeColors = ["blue", "green", "orange"];

const riskColors = {
  Low: "green",
  Moderate: "yellow",
  High: "orange",
  Severe: "red",
  "No Travel": "darkred",
  Unknown: "gray",
};

const riskIntensity = {
  Low: 0.2,
  Moderate: 0.4,
  High: 0.6,
  Severe: 0.8,
  "No Travel": 1.0,
};

function MapUpdater({ routes }) {
  const map = useMap();

  useEffect(() => {
    if (routes.length > 0) {
      const coordinates = routes.flatMap((route) =>
        route.geometry.coordinates.map(([lng, lat]) => [lat, lng])
      );

      if (coordinates.length > 0) {
        map.fitBounds(coordinates, { padding: [30, 30] });
      }
    }
  }, [routes, map]);

  return null;
}

function getForecastAtHour(checkpoint, selectedHour) {
  const forecasts = checkpoint.forecast_48h || [];

  if (forecasts.length === 0) return null;

  const closest = forecasts.reduce((best, current) =>
    Math.abs(current.hours_from_departure - selectedHour) <
    Math.abs(best.hours_from_departure - selectedHour)
      ? current
      : best
  );

  if (Math.abs(closest.hours_from_departure - selectedHour) > 3) {
    return null;
  }

  return closest;
}

function WeatherHeatmap({ weatherResults, forecastHour }) {
  const map = useMap();

  useEffect(() => {
    // Create a separate pane below route lines and markers.
    if (!map.getPane("heatmapPane")) {
      map.createPane("heatmapPane");
      map.getPane("heatmapPane").style.zIndex = 350;
    }

    const heatPoints = [];

    weatherResults.forEach((routeResult) => {
      const checkpoints = routeResult.analysis?.checkpoints || [];

      checkpoints.forEach((checkpoint) => {
        const latitude = Number(checkpoint.latitude);
        const longitude = Number(checkpoint.longitude);

        if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) {
          return;
        }

        const forecast = getForecastAtHour(checkpoint, forecastHour);

        const risk =
          forecast?.overall_risk ||
          checkpoint.overall_risk ||
          "Unknown";

        const intensity = riskIntensity[risk];

        // Do not show invented heatmap values for missing weather.
        if (intensity === undefined) return;

        heatPoints.push([latitude, longitude, intensity]);
      });
    });

    if (heatPoints.length > 0) {
      const heatLayer = L.heatLayer(heatPoints, {
        pane: "heatmapPane",
        radius: 35,
        blur: 25,
        maxZoom: 10,
        max: 1,
        minOpacity: 0.25,
        gradient: {
          0.2: "green",
          0.4: "yellow",
          0.6: "orange",
          0.8: "red",
          1.0: "darkred",
        },
      });

      heatLayer.addTo(map);

      return () => {
        map.removeLayer(heatLayer);
      };
    }
  }, [map, weatherResults, forecastHour]);

  return null;
}

function RouteMap({
  routes = [],
  weatherResults = [],
  forecastHour = 0,
}) {
  const position = [11.0168, 76.9558];

  return (
    <div>
      <MapContainer
        center={position}
        zoom={7}
        scrollWheelZoom={true}
        style={{
          height: "450px",
          width: "100%",
          borderRadius: "10px",
        }}
      >
        <TileLayer
          attribution="&copy; OpenStreetMap contributors"
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        {/* Weather heatmap */}
        <WeatherHeatmap
          weatherResults={weatherResults}
          forecastHour={forecastHour}
        />

        {/* Route lines */}
        {routes.map((route, index) => (
          <Polyline
            key={route.id || index}
            positions={route.geometry.coordinates.map(([lng, lat]) => [
              lat,
              lng,
            ])}
            pathOptions={{
              color: routeColors[index % routeColors.length],
              weight: 5,
            }}
          >
            <Popup>
              Route {index + 1} - {route.distance} km
            </Popup>
          </Polyline>
        ))}

        {/* Weather checkpoints */}
        {weatherResults.map((routeResult) =>
          (routeResult.analysis?.checkpoints || []).map(
            (checkpoint, index) => {
              const selectedForecast = getForecastAtHour(
                checkpoint,
                forecastHour
              );

              const risk =
                selectedForecast?.overall_risk ||
                checkpoint.overall_risk ||
                "Unknown";

              const weather = selectedForecast?.weather;

              const markerColor = riskColors[risk] || "gray";

              return (
                <Fragment key={`${routeResult.route_id}-${index}`}>
                  <Circle
                    center={[
                      checkpoint.latitude,
                      checkpoint.longitude,
                    ]}
                    radius={12000}
                    pathOptions={{
                      color: markerColor,
                      fillColor: markerColor,
                      fillOpacity: 0.18,
                      opacity: 0.3,
                      weight: 1,
                    }}
                  />

                  <CircleMarker
                    center={[
                      checkpoint.latitude,
                      checkpoint.longitude,
                    ]}
                    radius={8}
                    pathOptions={{
                      color: markerColor,
                      fillColor: markerColor,
                      fillOpacity: 1,
                      weight: 2,
                    }}
                  >
                    <Popup>
                      <strong>Route {routeResult.route_id}</strong>
                      <br />
                      Checkpoint {index + 1}
                      <br />
                      Distance: {checkpoint.distance_miles} miles
                      <br />
                      Forecast: {forecastHour} hours after departure
                      <br />
                      Risk: {risk}
                      <br />
                      Wind: {weather?.wind_mph ?? checkpoint.weather?.wind_mph ?? "Unavailable"} mph
                      <br />
                      Rain: {weather?.rain_in_per_hour ?? checkpoint.weather?.rain_in_per_hour ?? "Unavailable"} in/hr
                      <br />
                      Forecast time: {selectedForecast?.time || "Unavailable"}
                    </Popup>
                  </CircleMarker>
                </Fragment>
              );
            }
          )
        )}

        <MapUpdater routes={routes} />
      </MapContainer>

      {/* Risk legend */}
      <div
        style={{
          marginTop: "12px",
          display: "flex",
          gap: "15px",
          flexWrap: "wrap",
        }}
      >
        {Object.entries(riskColors).map(([risk, color]) => (
          <span key={risk}>
            <span
              style={{
                display: "inline-block",
                width: "12px",
                height: "12px",
                borderRadius: "50%",
                backgroundColor: color,
                marginRight: "5px",
              }}
            />
            {risk}
          </span>
        ))}
      </div>
    </div>
  );
}

export default RouteMap;