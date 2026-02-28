# AeroVue — Python Weather Dashboard

A lightweight, real-time weather dashboard built with **Python**, **Tkinter**, and **Matplotlib**. It fetches live data from the free [Open-Meteo API](https://open-meteo.com/) — no API key needed.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue) ![License: MIT](https://img.shields.io/badge/License-MIT-green)

---

## 🚀 Quick Setup

### 1. Prerequisites
Ensure you have **Python 3.10+** installed. `tkinter` ships with standard Python on Windows — you don't need to install it.

### 2. Clone / Download
```bash
git clone <your-repo-url>
cd my_weather_app
```

### 3. Create a Virtual Environment (recommended)
```bash
python -m venv venv
venv\Scripts\activate       # Windows
# source venv/bin/activate  # macOS/Linux
```

### 4. Install Dependencies
```bash
pip install -r requirements.txt
```

### 5. Run the App
```bash
python weather_app.py
```

---

## 🗂 Project Structure

```
my_weather_app/
├── weather_app.py      # Main application (single-file)
├── requirements.txt    # Python dependencies
└── README.md           # This file
```

---

## 🌤 Features

| Feature | Details |
|---|---|
| 🌡 Current Temperature | Live reading at 2 m above ground |
| 💧 Current Humidity | Relative humidity (%) |
| 🤔 Feels Like | Apparent temperature after wind-chill/heat-index |
| 🌬 Wind Speed | Surface wind at 10 m (km/h) |
| ☀ UV Index | Real-time UV index |
| ↕ Min / Max Today | Daily temperature range (°C) |
| 🌅 Sunrise / Sunset | Local times auto-detected by timezone |
| 📈 24-Hour Forecast Graph | Dual-axis line chart (Temp + Humidity) |
| 🏙 40 Indian Cities | Pre-loaded dropdown, auto-fetches on selection |
| ⚡ Non-blocking UI | API calls run in a background thread |

---

## 🔌 APIs Used

### Open-Meteo Geocoding API
- **Endpoint**: `https://geocoding-api.open-meteo.com/v1/search`
- **Purpose**: Convert a city name → latitude/longitude
- **Parameters**: `name`, `count=1`, `language=en`
- **Cost**: Free, no API key

### Open-Meteo Forecast API
- **Endpoint**: `https://api.open-meteo.com/v1/forecast`
- **Purpose**: Fetch current + hourly + daily weather
- **Current fields**: `temperature_2m`, `relative_humidity_2m`, `apparent_temperature`, `wind_speed_10m`, `uv_index`
- **Hourly fields**: `temperature_2m`, `relative_humidity_2m` (next 48 h)
- **Daily fields**: `temperature_2m_max`, `temperature_2m_min`, `sunrise`, `sunset`
- **Cost**: Free, no API key

---

## 📦 Packages Used

| Package | Version | Purpose |
|---|---|---|
| `tkinter` | stdlib | Main GUI window, widgets, layout |
| `ttk` (tkinter) | stdlib | Styled widgets (Combobox, Button, Label) |
| `threading` | stdlib | Background API calls — keeps UI responsive |
| `requests` | ≥ 2.28 | HTTP GET calls to Open-Meteo APIs |
| `matplotlib` | ≥ 3.6 | 24-hour dual-axis forecast chart |
| `matplotlib.backends.backend_tkagg` | — | Embeds Matplotlib figure inside Tkinter |
| `matplotlib.dates` | — | DateTime formatting on X-axis |
| `datetime` | stdlib | Parsing ISO 8601 timestamps from API |

---

## 🎨 UI Design

- **Color palette**: Catppuccin Mocha dark theme (`#1E1E2E` base, `#313244` surface)
- **Typography**: Segoe UI (system sans-serif)
- **Layout**:
  - **Top bar** — app title + city search Combobox + Search button + last-updated timestamp
  - **Row 1 cards** — Temperature · Humidity · Feels Like (large font)
  - **Row 2 cards** — Wind Speed · UV Index · Min/Max · Sunrise · Sunset
  - **Graph panel** — Matplotlib dual-axis chart embedded with `FigureCanvasTkAgg`
- **Temperature Y-axis**: fixed 0–50 °C range for consistent readability across Indian cities
- **Humidity Y-axis**: auto-scaled 0–100%

---

## 📝 Notes

- The app automatically detects the city's local timezone via the `timezone=auto` parameter.
- Switching cities in the dropdown triggers an instant fetch (no need to click Search).
- The UI never freezes: all network I/O happens in a `daemon` thread and results are posted back via `self.after()`.
