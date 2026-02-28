import tkinter as tk
from tkinter import ttk, messagebox
import requests
from datetime import datetime, timezone
import threading
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.dates as mdates

# ---------------------------------------------------------------------------
# Open-Meteo (free, no API key)
# ---------------------------------------------------------------------------
GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

INDIAN_CITIES = sorted([
    "Mumbai", "Delhi", "Bengaluru", "Kolkata", "Chennai",
    "Hyderabad", "Pune", "Ahmedabad", "Surat", "Jaipur",
    "Lucknow", "Kanpur", "Nagpur", "Indore", "Thane",
    "Bhopal", "Visakhapatnam", "Patna", "Vadodara", "Ghaziabad",
    "Ludhiana", "Agra", "Nashik", "Faridabad", "Meerut",
    "Rajkot", "Varanasi", "Srinagar", "Aurangabad", "Dhanbad",
    "Amritsar", "Allahabad", "Ranchi", "Coimbatore", "Jabalpur",
    "Gwalior", "Vijayawada", "Jodhpur", "Madurai", "Raipur",
])

# ---------------------------------------------------------------------------
# Colour palette (Catppuccin-inspired dark)
# ---------------------------------------------------------------------------
BG       = "#1E1E2E"
SURFACE  = "#313244"
BORDER   = "#45475A"
TEXT     = "#CDD6F4"
SUBTEXT  = "#A6ADC8"
BLUE     = "#89B4FA"
YELLOW   = "#F9E2AF"
CYAN     = "#89DCEB"
GREEN    = "#A6E3A1"
MAUVE    = "#CBA6F7"
RED      = "#F38BA8"


class WeatherDashboard(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("AeroVue — Weather Dashboard")
        self.geometry("1000x760")
        self.minsize(900, 680)
        self.configure(bg=BG)
        plt.style.use("dark_background")
        self._fetching = False
        self._geo_cache: dict = {}          # city_name -> (lat, lon, display)
        self._session = requests.Session()  # reuse TCP connection
        self._build_styles()
        self._build_ui()
        # Fetch after a short delay so the window renders first
        self.after(300, self.fetch_weather)

    # ------------------------------------------------------------------
    # Styles
    # ------------------------------------------------------------------
    def _build_styles(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("TFrame", background=BG)
        s.configure("TLabel", background=BG, foreground=TEXT, font=("Segoe UI", 11))
        s.configure("Sub.TLabel", background=SURFACE, foreground=SUBTEXT, font=("Segoe UI", 10))
        s.configure("Card.TLabel", background=SURFACE, foreground=TEXT, font=("Segoe UI", 11))
        s.configure("BigVal.TLabel", background=SURFACE, font=("Segoe UI", 38, "bold"))
        s.configure("BigTemp.TLabel", background=SURFACE, font=("Segoe UI", 38, "bold"), foreground=YELLOW)
        s.configure("BigHum.TLabel",  background=SURFACE, font=("Segoe UI", 38, "bold"), foreground=CYAN)
        s.configure("Header.TLabel", background=BG, foreground=BLUE, font=("Segoe UI", 22, "bold"))
        s.configure("Status.TLabel", background=BG, foreground=SUBTEXT, font=("Segoe UI", 9))
        s.configure("Search.TButton", font=("Segoe UI", 11, "bold"), background=BLUE, foreground="#11111B")
        s.map("Search.TButton", background=[("active", "#B4BEFE")])
        # Style the Combobox
        s.configure("City.TCombobox", font=("Segoe UI", 12), fieldbackground=SURFACE,
                     background=SURFACE, foreground=TEXT, selectbackground=SURFACE)
        s.map("City.TCombobox",
              fieldbackground=[("readonly", SURFACE)],
              foreground=[("readonly", TEXT)],
              selectbackground=[("readonly", SURFACE)])

    # ------------------------------------------------------------------
    # UI layout
    # ------------------------------------------------------------------
    def _build_ui(self):
        # ---- Top bar ----
        top = ttk.Frame(self)
        top.pack(fill="x", padx=24, pady=(18, 8))

        ttk.Label(top, text="AeroVue", style="Header.TLabel").pack(side="left")

        self.city_var = tk.StringVar(value="Mumbai")
        combo = ttk.Combobox(top, textvariable=self.city_var, values=INDIAN_CITIES,
                             style="City.TCombobox", width=22, state="normal")
        combo.pack(side="left", padx=(28, 8))
        combo.bind("<Return>", lambda _: self.fetch_weather())
        combo.bind("<<ComboboxSelected>>", lambda _: self.fetch_weather())

        ttk.Button(top, text="Search ⟳", style="Search.TButton", command=self.fetch_weather).pack(side="left")

        self.last_updated_var = tk.StringVar(value="")
        ttk.Label(top, textvariable=self.last_updated_var, style="Status.TLabel").pack(side="right")

        # ---- Status / loading bar ----
        self.status_var = tk.StringVar(value="Ready")
        ttk.Label(self, textvariable=self.status_var, style="Status.TLabel").pack(anchor="w", padx=24)

        sep = tk.Frame(self, bg=BORDER, height=1)
        sep.pack(fill="x", padx=24, pady=4)

        # ---- Main stat cards (row 1) ----
        row1 = ttk.Frame(self)
        row1.pack(fill="x", padx=24, pady=(6, 4))

        self.temp_label   = self._stat_card(row1, "🌡 Temperature",   "--°C",  "BigTemp.TLabel")
        self.hum_label    = self._stat_card(row1, "💧 Humidity",       "--%",   "BigHum.TLabel")
        self.feels_label  = self._stat_card(row1, "🤔 Feels Like",    "--°C",  "BigTemp.TLabel")

        # ---- Detail cards (row 2) ----
        row2 = ttk.Frame(self)
        row2.pack(fill="x", padx=24, pady=4)

        self.wind_label    = self._mini_card(row2, "🌬 Wind Speed",   "-- km/h")
        self.uv_label      = self._mini_card(row2, "☀ UV Index",      "--")
        self.minmax_label  = self._mini_card(row2, "↕ Min / Max",     "-- / --°C")
        self.sunrise_label = self._mini_card(row2, "🌅 Sunrise",       "--:--")
        self.sunset_label  = self._mini_card(row2, "🌇 Sunset",        "--:--")

        sep2 = tk.Frame(self, bg=BORDER, height=1)
        sep2.pack(fill="x", padx=24, pady=6)

        # ---- Graph ----
        self.graph_frame = ttk.Frame(self)
        self.graph_frame.pack(fill="both", expand=True, padx=24, pady=(0, 16))

        self.fig, self.ax1 = plt.subplots(figsize=(9, 3.6), facecolor=BG)
        self.ax2 = self.ax1.twinx()
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.graph_frame)
        self.canvas.get_tk_widget().configure(bg=BG)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    # ------------------------------------------------------------------
    # Helper: big card
    # ------------------------------------------------------------------
    def _stat_card(self, parent, title, default_val, val_style):
        frame = tk.Frame(parent, bg=SURFACE, highlightbackground=BORDER, highlightthickness=1)
        frame.pack(side="left", fill="both", expand=True, padx=5, pady=4)
        tk.Label(frame, text=title, bg=SURFACE, fg=SUBTEXT, font=("Segoe UI", 11, "bold")).pack(pady=(10, 0))
        lbl = ttk.Label(frame, text=default_val, style=val_style)
        lbl.pack(pady=(4, 12))
        return lbl

    # ------------------------------------------------------------------
    # Helper: small detail card
    # ------------------------------------------------------------------
    def _mini_card(self, parent, title, default_val):
        frame = tk.Frame(parent, bg=SURFACE, highlightbackground=BORDER, highlightthickness=1)
        frame.pack(side="left", fill="both", expand=True, padx=5, pady=4)
        tk.Label(frame, text=title, bg=SURFACE, fg=SUBTEXT, font=("Segoe UI", 10)).pack(pady=(8, 0))
        lbl = tk.Label(frame, text=default_val, bg=SURFACE, fg=GREEN, font=("Segoe UI", 15, "bold"))
        lbl.pack(pady=(3, 10))
        return lbl

    # ------------------------------------------------------------------
    # Fetch in background thread
    # ------------------------------------------------------------------
    def fetch_weather(self):
        if self._fetching:
            return
        self._fetching = True
        self.status_var.set("⏳ Fetching weather data…")
        threading.Thread(target=self._do_fetch, daemon=True).start()

    def _do_fetch(self):
        city = self.city_var.get().strip()
        if not city:
            self._fetching = False
            return
        try:
            city_key = city.lower()

            # --- Geocode (cached) ---
            if city_key in self._geo_cache:
                lat, lon, disp = self._geo_cache[city_key]
            else:
                geo = self._session.get(
                    GEO_URL,
                    params={"name": city, "count": 1, "language": "en", "format": "json"},
                    timeout=8,
                )
                geo.raise_for_status()
                geo_data = geo.json()

                if "results" not in geo_data or not geo_data["results"]:
                    self.after(0, lambda: messagebox.showerror("Not Found", f"City '{city}' not found."))
                    self.after(0, lambda: self.status_var.set("❌ City not found."))
                    return

                loc  = geo_data["results"][0]
                lat, lon = loc["latitude"], loc["longitude"]
                disp = f"{loc['name']}, {loc.get('admin1','')}, {loc.get('country','')}"
                self._geo_cache[city_key] = (lat, lon, disp)

            # --- Weather (always fresh) ---
            params = {
                "latitude": lat, "longitude": lon,
                "current": [
                    "temperature_2m", "relative_humidity_2m", "apparent_temperature",
                    "wind_speed_10m", "uv_index",
                ],
                "hourly": ["temperature_2m", "relative_humidity_2m"],
                "daily":  ["temperature_2m_max", "temperature_2m_min",
                           "sunrise", "sunset"],
                "timezone": "auto",
                "forecast_days": 1,   # only 24 h needed — smaller payload
            }
            wr = self._session.get(WEATHER_URL, params=params, timeout=8)
            wr.raise_for_status()
            data = wr.json()

            self.after(0, lambda: self._update_ui(data, disp))

        except Exception as err:
            self.after(0, lambda e=err: messagebox.showerror("Error", f"Failed to fetch:\n{e}"))
            self.after(0, lambda: self.status_var.set("❌ Network error."))
        finally:
            self._fetching = False

    # ------------------------------------------------------------------
    # Update UI (main thread)
    # ------------------------------------------------------------------
    def _update_ui(self, data, display_name):
        cur = data["current"]
        daily = data["daily"]
        hourly = data["hourly"]

        # Big cards
        self.temp_label.config(text=f"{cur['temperature_2m']}°C")
        self.hum_label.config(text=f"{cur['relative_humidity_2m']}%")
        self.feels_label.config(text=f"{cur['apparent_temperature']}°C")

        # Mini cards
        wind_kmh = cur.get("wind_speed_10m", "--")
        uv       = cur.get("uv_index", "--")
        tmax     = daily["temperature_2m_max"][0]
        tmin     = daily["temperature_2m_min"][0]
        sunrise  = daily["sunrise"][0].split("T")[-1] if daily.get("sunrise") else "--"
        sunset   = daily["sunset"][0].split("T")[-1]  if daily.get("sunset")  else "--"

        self.wind_label.config(text=f"{wind_kmh} km/h")
        self.uv_label.config(text=str(uv))
        self.minmax_label.config(text=f"{tmin} / {tmax}°C")
        self.sunrise_label.config(text=sunrise)
        self.sunset_label.config(text=sunset)

        # Timestamp & title
        now_str = datetime.now().strftime("%d %b %Y  %I:%M %p")
        self.last_updated_var.set(f"Updated: {now_str}")
        self.title(f"AeroVue — {display_name}")

        # Graph: next 24 h from current hour
        cur_time_str = cur["time"]
        try:
            start = hourly["time"].index(cur_time_str)
        except ValueError:
            start = 0

        times = [datetime.fromisoformat(t) for t in hourly["time"][start:start+24]]
        temps = hourly["temperature_2m"][start:start+24]
        hums  = hourly["relative_humidity_2m"][start:start+24]

        self._draw_graph(times, temps, hums)
        self.status_var.set(f"✅ Showing weather for {display_name}")

    # ------------------------------------------------------------------
    # Graph
    # ------------------------------------------------------------------
    def _draw_graph(self, times, temps, hums):
        self.ax1.clear()
        self.ax2.clear()

        self.ax1.set_facecolor(SURFACE)
        self.fig.patch.set_facecolor(BG)

        # Temperature
        self.ax1.plot(times, temps, color=YELLOW, linewidth=2.5, marker="o",
                      markersize=4, label="Temperature (°C)")
        self.ax1.fill_between(times, temps, alpha=0.12, color=YELLOW)
        self.ax1.set_ylabel("Temperature (°C)", color=YELLOW, fontsize=11, fontweight="bold")
        self.ax1.tick_params(axis="y", labelcolor=YELLOW)
        self.ax1.set_ylim(0, 50)

        # Humidity
        self.ax2.plot(times, hums, color=CYAN, linewidth=2.5, marker="s",
                      markersize=4, linestyle="--", label="Humidity (%)")
        self.ax2.fill_between(times, hums, alpha=0.08, color=CYAN)
        self.ax2.set_ylabel("Humidity (%)", color=CYAN, fontsize=11, fontweight="bold")
        self.ax2.tick_params(axis="y", labelcolor=CYAN)

        self.ax1.set_xlabel("Time (next 24 hrs)", color=SUBTEXT, fontsize=11)
        self.ax1.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
        self.ax1.tick_params(axis="x", colors=SUBTEXT, rotation=40)
        self.ax1.grid(True, color=BORDER, linestyle="--", alpha=0.5)
        self.ax1.set_title("24-Hour Temperature & Humidity Forecast",
                           color=TEXT, fontsize=14, fontweight="bold", pad=12)

        lines1, labels1 = self.ax1.get_legend_handles_labels()
        lines2, labels2 = self.ax2.get_legend_handles_labels()
        self.ax1.legend(lines1 + lines2, labels1 + labels2,
                        loc="upper left", facecolor="#181825",
                        edgecolor=BORDER, labelcolor="white", fontsize=10)

        self.fig.tight_layout()
        self.canvas.draw()


if __name__ == "__main__":
    app = WeatherDashboard()
    app.mainloop()
