import { useState } from "react";
import "./App.css";
import RouteMap from "./RouteMap";
const API_BASE_URL =
   import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

function calculateRouteScore(route) {
  const checkpoints = route.analysis?.checkpoints || [];

  let severeMiles = 0;
  let highMiles = 0;
  let totalRisk = 0;
  let knownMiles = 0;
  let previousDistance = 0;

  const riskLevels = {
    Low: 1,
    Moderate: 2,
    High: 3,
    Severe: 4,
    "No Travel": 5,
  };

  let incomplete = checkpoints.length === 0;

  checkpoints.forEach((checkpoint) => {
    const distance = Number(checkpoint.distance_miles) || 0;
    const segmentMiles = Math.max(0, distance - previousDistance);

    previousDistance = distance;

    const risk = checkpoint.overall_risk;

    if (!checkpoint.risk?.data_complete || riskLevels[risk] === undefined) {
      incomplete = true;
      return;
    }

    if (risk === "Severe" || risk === "No Travel") {
      severeMiles += segmentMiles;
    } else if (risk === "High") {
      highMiles += segmentMiles;
    }

    totalRisk += riskLevels[risk] * segmentMiles;
    knownMiles += segmentMiles;
  });

  return {
    severeMiles,
    highMiles,
    averageRisk:
      !incomplete && knownMiles > 0
        ? totalRisk / knownMiles
        : Infinity,
    duration: Number(route.analysis?.duration_hours || Infinity),
    incomplete,
  };
}

function routeOverlapRatio(candidate, existing) {
  const candidatePoints = candidate.geometry.coordinates;
  const existingPoints = existing.geometry.coordinates;

  if (!candidatePoints?.length || !existingPoints?.length) {
    return 1;
  }

  const sample = (points, count) =>
    Array.from({ length: count }, (_, index) => {
      const position = Math.round(
        index * (points.length - 1) / (count - 1)
      );

      return points[position];
    });

  const candidateSample = sample(candidatePoints, 35);
  const existingSample = sample(existingPoints, 80);

  let sharedPoints = 0;

  candidateSample.forEach((point) => {
    const hasNearbyPoint = existingSample.some(
      (other) => calculateDistanceKm(point, other) < 1.5
    );

    if (hasNearbyPoint) {
      sharedPoints++;
    }
  });

  return sharedPoints / candidateSample.length;
}

async function generateThirdRoute(start, end, existingRoutes) {
  const middleLatitude = (Number(start.lat) + Number(end.lat)) / 2;

  const latitudeScale = Math.cos(
    middleLatitude * Math.PI / 180
  );

  const dx = (Number(end.lon) - Number(start.lon)) * latitudeScale;
  const dy = Number(end.lat) - Number(start.lat);

  const length = Math.hypot(dx, dy);

  if (!length) return null;

  const perpendicularX = -dy / length;
  const perpendicularY = dx / length;

  const candidates = [
  { fraction: 0.30, side: 1, offset: 0.20 },
  { fraction: 0.40, side: -1, offset: 0.25 },
  { fraction: 0.50, side: 1, offset: 0.30 },
  { fraction: 0.60, side: -1, offset: 0.25 },
  { fraction: 0.70, side: 1, offset: 0.20 },
  { fraction: 0.50, side: -1, offset: 0.30 },
];

  const shortestDistance = Math.min(
    ...existingRoutes.map((route) => route.distance)
  );

  let bestRoute = null;
  let bestOverlap = Infinity;

  for (const candidate of candidates) {
    try {
      const offset = candidate.offset * candidate.side;

      const waypointLatitude =
        Number(start.lat) +
        (Number(end.lat) - Number(start.lat)) * candidate.fraction +
        perpendicularY * offset;

      const waypointLongitude =
        Number(start.lon) +
        (Number(end.lon) - Number(start.lon)) * candidate.fraction +
        (perpendicularX * offset) / latitudeScale;

      const nearestResponse = await fetch(
        `https://router.project-osrm.org/nearest/v1/driving/${waypointLongitude},${waypointLatitude}?number=1`
      );

      if (!nearestResponse.ok) continue;

      const nearestData = await nearestResponse.json();

      if (
        nearestData.code !== "Ok" ||
        !nearestData.waypoints?.length
      ) {
        continue;
      }

      const snappedPoint = nearestData.waypoints[0].location;

      if (nearestData.waypoints[0].distance > 20000) {
        continue;
      }

      const routeResponse = await fetch(
        `https://router.project-osrm.org/route/v1/driving/${start.lon},${start.lat};${snappedPoint[0]},${snappedPoint[1]};${end.lon},${end.lat}?overview=full&geometries=geojson&alternatives=false`
      );

      if (!routeResponse.ok) continue;

      const routeData = await routeResponse.json();

      if (
        routeData.code !== "Ok" ||
        !routeData.routes?.length
      ) {
        continue;
      }

      const route = routeData.routes[0];

      if (route.distance > shortestDistance * 1.6) {
        continue;
      }

      const maximumOverlap = Math.max(
        ...existingRoutes.map((existing) =>
          routeOverlapRatio(route, existing)
        )
      );

      if (maximumOverlap < bestOverlap) {
        bestOverlap = maximumOverlap;
        bestRoute = route;
      }

      if (bestOverlap < 0.60) {
  break;
}
    } catch (error) {
      console.warn("Alternative waypoint failed:", error);
    }
  }

  if (bestOverlap >= 0.60) {
    return null;
  }

  return bestRoute;
}

function App() {
  const [origin, setOrigin] = useState("");
  const [destination, setDestination] = useState("");
  const [departure, setDeparture] = useState("");
  const [loadWeight, setLoadWeight] = useState("");

  const [routes, setRoutes] = useState([]);
  const [weatherResults, setWeatherResults] = useState([]);
  const [forecastHour, setForecastHour] = useState(0);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const rankedRoutes = weatherResults
    .filter((route) => !route.analysis?.error)
    .map((route) => ({
      ...route,
      score: calculateRouteScore(route),
    }))
    .sort((a, b) => {
      return (
        a.score.severeMiles - b.score.severeMiles ||
        a.score.highMiles - b.score.highMiles ||
        a.score.averageRisk - b.score.averageRisk ||
        a.score.duration - b.score.duration
      );
    });

  // Recommend only routes with complete weather data
const recommendedRoute =
  rankedRoutes.find((route) => !route.score.incomplete) || null;

  async function findRoutes() {
    if (!origin || !destination || !departure || !loadWeight) {
      setError("Please fill in all journey details.");
      return;
    }

    if (Number(loadWeight) <= 0) {
      setError("Please enter a valid truck load weight.");
      return;
    }

    setLoading(true);
    setError("");
    setRoutes([]);
    setWeatherResults([]);
    setForecastHour(0);

    try {
      const originResponse = await fetch(
  `${API_BASE_URL}/api/search-location/?q=${encodeURIComponent(origin)}`
);

const originData = await originResponse.json();

if (!originResponse.ok || originData.status !== "success") {
  throw new Error(originData.message || "Origin search failed.");
}
      if (!originData.results?.length) {
        throw new Error("Origin location not found.");
      }

      await new Promise((resolve) => setTimeout(resolve, 1100));

      const destinationResponse = await fetch(
  `${API_BASE_URL}/api/search-location/?q=${encodeURIComponent(destination)}`
);

const destinationData = await destinationResponse.json();

if (!destinationResponse.ok || destinationData.status !== "success") {
  throw new Error(destinationData.message || "Destination search failed.");
}

      if (!destinationData.results?.length) {
        throw new Error("Destination location not found.");
      }

      const start = originData.results[0];
      const end = destinationData.results[0];

      const routeResponse = await fetch(
  "https://valhalla1.openstreetmap.de/route",
  {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      locations: [
        {
          lat: Number(start.lat),
          lon: Number(start.lon),
        },
        {
          lat: Number(end.lat),
          lon: Number(end.lon),
        },
      ],
      costing: "auto",
      alternates: 2,
      format: "osrm",
      shape_format: "geojson",
    }),
  }
);
const routeData = await routeResponse.json();

console.log("Valhalla response:", routeData);

if (!routeResponse.ok) {
  throw new Error(
    routeData.message ||
    routeData.error ||
    "Routing service is temporarily unavailable. Please try another journey."
  );
}

if (!routeResponse.ok || !routeData.routes?.length) {
  throw new Error("No alternative driving routes found.");
}

const generatedRoutes = routeData.routes.map((route, index) => ({
  id: index + 1,
  geometry: route.geometry,
  distance: (route.distance / 1000).toFixed(1),
  duration: (route.duration / 3600).toFixed(1),
  distanceMeters: route.distance,
  durationSeconds: route.duration,
}));

console.log("Final route count:", generatedRoutes.length);
generatedRoutes.forEach((route, index) => {
  const coordinates = route.geometry.coordinates;

  console.log(`ROUTE ${index + 1} DETAILS:`, {
    totalPoints: coordinates.length,
    start: JSON.stringify(coordinates[0]),
    end: JSON.stringify(coordinates[coordinates.length - 1]),
    distance: route.distance,
  });
});
      // Try to generate one more geographically distinct route.
if (generatedRoutes.length < 3 && generatedRoutes.length > 0) {
  console.log("Trying to generate a third distinct route...");

  const thirdRoute = await generateThirdRoute(
    start,
    end,
    generatedRoutes.map((route) => ({
      geometry: route.geometry,
      distance: route.distanceMeters,
    }))
  );

  if (thirdRoute) {
    generatedRoutes.push({
      id: generatedRoutes.length + 1,
      geometry: thirdRoute.geometry,
      distance: (thirdRoute.distance / 1000).toFixed(1),
      duration: (thirdRoute.duration / 3600).toFixed(1),
      distanceMeters: thirdRoute.distance,
      durationSeconds: thirdRoute.duration,
    });

    console.log("Third route generated successfully.");
  } else {
    console.warn("Could not find a sufficiently distinct third route.");
  }
}

console.log("Final route count:", generatedRoutes.length);

      setRoutes(generatedRoutes);

      const analysisResponse = await fetch(
        `${API_BASE_URL}/api/analyze-routes/`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            routes: generatedRoutes.map((route) => ({
              geometry: route.geometry,
              distance: route.distanceMeters,
              duration: route.durationSeconds,
            })),
            departure: new Date(departure).toISOString(),
            load_weight: Number(loadWeight),
          }),
        }
      );

      const analysisData = await analysisResponse.json();

      if (!analysisResponse.ok || analysisData.status !== "success") {
        throw new Error(
          analysisData.message || "Weather analysis failed."
        );
      }

      console.log("API RESULTS COUNT:", analysisData.results?.length);
      console.log(
         "API FIRST CHECKPOINT:",
         analysisData.results?.[0]?.analysis?.checkpoints?.[0]
);
      console.log(
  "CHECKPOINT DETAILS:",
  JSON.stringify(
    analysisData.results?.[0]?.analysis?.checkpoints?.[0],
    null,
    2
  )
);

      setWeatherResults(analysisData.results);
    } catch (err) {
      setError(err.message || "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app">
      <header className="header">
        <h1>🚛 WeatherRoute</h1>
        <p>Weather-aware truck routing and safety analysis</p>
      </header>

      <main className="container">
        <section className="form-card">
          <h2>Plan Your Journey</h2>
          <p>Find the safest route for your truck.</p>

          <label>Origin</label>
          <input
            type="text"
            placeholder="Example: Coimbatore"
            value={origin}
            onChange={(e) => setOrigin(e.target.value)}
          />

          <label>Destination</label>
          <input
            type="text"
            placeholder="Example: Chennai"
            value={destination}
            onChange={(e) => setDestination(e.target.value)}
          />

          <label>Departure Date & Time</label>
          <input
            type="datetime-local"
            value={departure}
            onChange={(e) => setDeparture(e.target.value)}
          />

          <label>Truck Load Weight (lbs)</label>
<input
  type="text"
  inputMode="numeric"
  placeholder="Enter load weight"
  value={loadWeight}
  onChange={(e) => setLoadWeight(e.target.value.replace(/\D/g, ""))}
/>
          <button onClick={findRoutes} disabled={loading}>
            {loading ? "Analysing Routes and Weather..." : "Find Safest Routes"}
          </button>

          {error && <p className="error-message">{error}</p>}

          {routes.length > 0 && (
            <div className="route-results">
              <h3>Available Routes</h3>

              {routes.map((route) => (
                <div className="route-item" key={route.id}>
                  <h4>Route {route.id}</h4>
                  <p>Distance: {route.distance} km</p>
                  <p>Estimated time: {route.duration} hours</p>
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="map-card">
          <h2>Route Map</h2>
          <div style={{ margin: "20px 0", padding: "15px", background: "#f1f5f9", borderRadius: "10px" }}>
  <h3>Weather Forecast Timeline</h3>

  <h3>
  Selected Forecast Hour: {forecastHour}
  </h3>
  <div style={{ display: "flex", gap: "10px", margin: "10px 0" }}>
  <button
    type="button"
    onClick={() => setForecastHour(0)}
    style={{ margin: 0 }}
  >
    0 Hours
  </button>

  <button
    type="button"
    onClick={() => setForecastHour(24)}
    style={{ margin: 0 }}
  >
    24 Hours
  </button>
</div>

  <input
  type="range"
  min={0}
  max={48}
  step={1}
  value={forecastHour}
  onInput={(event) => setForecastHour(Number(event.currentTarget.value))}
  onChange={(event) => setForecastHour(Number(event.currentTarget.value))}
  style={{
    width: "100%",
    marginTop: "12px",
    cursor: "pointer",
    pointerEvents: "auto",
    accentColor: "#2563eb",
  }}
/>
  <div style={{ display: "flex", justifyContent: "space-between" }}>
    <span>Departure (0h)</span>
    <span>48 hours</span>
  </div>
</div>

<RouteMap
  routes={routes}
  weatherResults={weatherResults}
  forecastHour={forecastHour}
/>
        </section>
      </main>

      {recommendedRoute && (
        <section className="weather-section">
          <h2>🏆 Safest Route Recommendation</h2>

          <div className="route-item">
            <h3>Recommended: Route {recommendedRoute.route_id}</h3>
            <p>
              Severe-risk distance:{" "}
              {recommendedRoute.score.severeMiles.toFixed(2)} miles
            </p>
            <p>
              High-risk distance:{" "}
              {recommendedRoute.score.highMiles.toFixed(2)} miles
            </p>
            <p>
              Average risk score:{" "}
              {Number.isFinite(recommendedRoute.score.averageRisk)
                ? recommendedRoute.score.averageRisk.toFixed(2)
                : "Unavailable"}
            </p>
            <p>Travel time: {recommendedRoute.score.duration} hours</p>

            {recommendedRoute.score.incomplete && (
              <p>
                ⚠️ Some weather data is unavailable. Verify conditions before
                travel.
              </p>
            )}
          </div>
        </section>
      )}
      {weatherResults.length > 0 && !recommendedRoute && (
  <section className="weather-section">
    <h2>⚠️ Weather Analysis Incomplete</h2>
    <p>
      Weather data is unavailable or incomplete for the available routes.
      A safest route recommendation cannot be made.
    </p>
    <p>
      Please try again when weather data becomes available.
    </p>
  </section>
)}
      

      {weatherResults.length > 0 && (
        <section className="weather-section">
          <h2>Weather Risk Analysis</h2>
          <p>
            Weather checkpoints are sampled approximately every 25 miles.
          </p>

          {weatherResults.map((item) => (
            <div className="route-item" key={item.route_id}>
              <h3>Route {item.route_id}</h3>

              {item.analysis.error ? (
                <p>{item.analysis.error}</p>
              ) : (
                <>
                  <p>Distance: {item.analysis.distance_miles} miles</p>
                  <p>Travel time: {item.analysis.duration_hours} hours</p>

                  <h4>Weather Checkpoints</h4>

                  {item.analysis.checkpoints.map((checkpoint, index) => (
                    <div className="route-item" key={index}>
                      <p><strong>Checkpoint {index + 1}</strong></p>
                      <p>Distance: {checkpoint.distance_miles} miles</p>
                      <p>
                        Arrival:{" "}
                        {new Date(checkpoint.arrival_time).toLocaleString()}
                      </p>
                      <p>Overall Risk: {checkpoint.overall_risk}</p>

                      {checkpoint.weather && (
                        <>
                          <p>
                            Wind: {checkpoint.weather.wind_mph ?? "Unavailable"} mph
                          </p>
                          <p>
                            Rain: {checkpoint.weather.rain_in_per_hour ?? "Unavailable"} in/hr
                          </p>
                          <p>
                            Snowfall: {checkpoint.weather.snow_rate_in_per_hour ?? "Unavailable"} in/hr
                          </p>
                        </>
                      )}

                      {checkpoint.risk && (
                        <p>
                          Data complete:{" "}
                          {checkpoint.risk.data_complete ? "Yes" : "No"}
                        </p>
                      )}

                      {checkpoint.message && <p>{checkpoint.message}</p>}
                      {checkpoint.error && <p>{checkpoint.error}</p>}
                    </div>
                  ))}
                </>
              )}
            </div>
          ))}
        </section>
      )}
    </div>
  );
}

export default App;