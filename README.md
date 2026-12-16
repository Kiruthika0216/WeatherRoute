# 🌦️ WeatherRoute – Weather-Aware Truck Routing System

WeatherRoute is a web-based application that helps users analyze truck routes using weather conditions, checkpoint-based risk assessment, and route recommendations.

The application combines route information, weather forecasts, and truck load details to help identify potentially risky travel conditions.

## 🚀 Features

- Enter origin and destination locations.
- Select departure date and time.
- Enter truck load weight.
- Generate alternative routes.
- Display routes on an interactive map.
- Generate checkpoints along each route.
- Calculate estimated arrival times at checkpoints.
- Analyze weather-related travel risks.
- Apply truck load-based risk rules.
- Display weather risk information through map visualizations.
- Provide a safest-route recommendation when sufficient weather data is available.
- Explore forecast information using a 0–48-hour slider.

## 🛠️ Technologies Used

### Frontend
- React.js
- Vite
- JavaScript
- HTML5
- CSS3
- Leaflet
- React Leaflet
- Leaflet Heat

### Backend
- Python
- Django
- Django REST Framework
- Requests

### External Services
- OpenStreetMap
- OSRM Routing API
- Open-Meteo Weather API
- Nominatim Geocoding API

## 📁 Project Structure

```text
WeatherRoute/
│
├── backend/
│   ├── config/
│   ├── route_engine/
│   ├── routing/
│   ├── manage.py
│   └── requirements.txt
│
├── frontend/
│   ├── public/
│   ├── src/
│   ├── package.json
│   └── vite.config.js
│
└── .gitignore
```

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Kiruthika0216/WeatherRoute.git
cd WeatherRoute
```

### 2. Start the Backend

```bash
cd backend
python -m venv venv
```

Activate the virtual environment on Windows:

```powershell
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run database migrations:

```bash
python manage.py migrate
```

Start the Django server:

```bash
python manage.py runserver
```

Backend URL: `http://127.0.0.1:8000/`

### 3. Start the Frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend URL: `http://localhost:5173/`

## ⚠️ Weather Data Availability

Weather analysis depends on the availability and request limits of the external weather API. If weather data is unavailable, the application identifies incomplete weather information and avoids making an unsupported safest-route recommendation.

## 🎯 Project Objective

The main objective of WeatherRoute is to improve truck route planning by considering weather conditions, estimated travel time, checkpoint-level risk, and vehicle load.

## 👩‍💻 Developer

**Kiruthika A**

B.E. Computer Science and Engineering

GitHub: [Kiruthika0216](https://github.com/Kiruthika0216)

---

*WeatherRoute – Making truck route planning more weather-aware and safer.*
