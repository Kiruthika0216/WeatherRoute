# 🚛 WeatherRoute
### Weather-Aware Truck Routing and Safety Analysis

WeatherRoute is a full-stack web application that helps truck drivers identify safer routes by analyzing weather conditions along their journey.

Users can enter their origin, destination, departure date and time, and truck load weight. The application generates three alternative routes, evaluates weather conditions at checkpoints, calculates risk levels, and recommends the safest route.

## ✨ Features

- **Route Generation:** Generates three alternative routes between selected locations.
- **Weather Analysis:** Retrieves weather forecasts along each route.
- **Checkpoint Monitoring:** Evaluates weather conditions at regular distance intervals.
- **Risk Classification:** Classifies weather conditions into Low, Moderate, High, Severe, and No Travel.
- **Load-Based Risk Assessment:** Considers truck load weight when evaluating wind-related risks.
- **Interactive Map:** Displays routes, checkpoints, and weather-risk information.
- **Weather Heatmap:** Visualizes weather risks along the journey.
- **48-Hour Forecast Slider:** Allows users to explore changing weather conditions.
- **Safest Route Recommendation:** Compares routes using severe-risk distance, high-risk distance, average risk, and travel time.

## 🛠️ Technology Stack

### Frontend
- React
- Vite
- JavaScript
- Leaflet
- OpenStreetMap

### Backend
- Python
- Django
- Django REST Framework

### External Services
- **Valhalla:** Route generation.
- **WeatherAPI.com:** Weather forecasts.
- **Nominatim:** Location search and geocoding.
- **OpenStreetMap:** Map data and visualization.

## ⚙️ Risk Assessment

WeatherRoute evaluates weather conditions using the following thresholds:

| Weather Condition | Low | Moderate | High | Severe | No Travel |
|---|---|---|---|---|---|
| Wind (mph) | <25 | 25–34 | 35–44 | 45–54 | ≥55 |
| Rain (in/hr) | <0.10 | 0.10–0.25 | 0.25–0.50 | 0.50–1.00 | >1.00 |
| Snow (in/hr) | <0.5 | 0.5–1.0 | 1.0–2.0 | 2.0–3.0 | >3.0 |

Additional truck-load rules are applied when evaluating wind-related risks.

## 🏆 Route Recommendation

Routes are ranked using the following priorities:

1. Fewest Severe and No Travel miles.
2. Fewest High-risk miles.
3. Lowest average weather risk.
4. Shortest estimated travel time.

The application recommends the best-ranked route with complete weather data.

## 🚀 Running the Project Locally

### Prerequisites

- Python
- Node.js and npm
- WeatherAPI.com API key

### 1. Clone the Repository

```bash
git clone https://github.com/Kiruthika0216/WeatherRoute.git
cd WeatherRoute
```

### 2. Start the Backend

```bash
cd backend
```

Create a Python virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Set your WeatherAPI key:

```powershell
$env:WEATHERAPI_KEY="YOUR_WEATHERAPI_KEY"
```

Run database migrations:

```bash
python manage.py migrate
```

Start the Django server:

```bash
python manage.py runserver
```

Backend runs at:

`http://127.0.0.1:8000`

### 3. Start the Frontend

Open another terminal:

```bash
cd frontend
npm install
```

Create a `.env` file inside the frontend folder:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Start the frontend:

```bash
npm run dev
```

Open the local URL displayed by Vite, usually:

`http://localhost:5173`

## 🌐 Live Application

**Frontend Application:**  
https://weather-route-ecru.vercel.app

**Backend API:**  
https://weatherroute-om9w.onrender.com

**Backend Health Check:**  
https://weatherroute-om9w.onrender.com/api/health/

The backend provides API endpoints consumed by the frontend. Its root URL is not intended to display a webpage. Use the health-check endpoint to verify backend availability.

## 📂 Project Structure

```text
WeatherRoute/
│
├── backend/
│   ├── manage.py
│   └── route_engine/
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   └── RouteMap.jsx
│   ├── public/
│   └── package.json
│
└── README.md
```

## 🎯 Project Objective

The objective of WeatherRoute is to improve truck journey planning by combining route alternatives, weather forecasts, and load-based risk assessment into one interactive application.

The application helps users make more informed route decisions by presenting weather conditions and potential travel risks along their journeys.

## ⚠️ Disclaimer

Weather forecasts and route information depend on external service availability and data accuracy. WeatherRoute is a decision-support tool and does not guarantee road safety.