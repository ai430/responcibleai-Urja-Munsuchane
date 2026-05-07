# Urja-Munsuchane · Karnataka Grid Forecast

> Created by ResponCibleAI

A forecasting and monitoring dashboard for Karnataka grid intelligence using weather analytics, AI summaries, forecasting engines, and visualization tools.

---

# Installation Guide

## Step 0 — Prerequisites

### 1. Install Python 3.10+

Download Python from:

https://www.python.org/downloads/

Verify installation:

```bash
python3 --version
```

### 2. Verify pip

`pip` usually comes bundled with Python.

Check installation:

```bash
pip --version
```

---

# Step 1 — Project Structure

Your project folder should look like this:

```text
solar_urja/
├── app.py
├── config.py
├── weather.py
├── forecast.py
├── llm.py
├── map.py
├── charts.py
├── chatbot.py
├── requirements.txt
├── install.sh
└── installation.txt
```

---

# Step 2 — Create Virtual Environment

A virtual environment keeps project dependencies isolated.

Create the environment:

```bash
python3 -m venv venv
```

## Activate the Environment

### Mac / Linux

```bash
source venv/bin/activate
```

### Windows

```bash
venv\Scripts\activate
```

When activated, your terminal will show:

```bash
(venv)
```

> Note: You must activate the environment every time you open a new terminal session.

---

# Step 3 — Install Dependencies

Run the following command inside the project directory:

```bash
pip install -r requirements.txt
```

---

# Step 4 — Configure API Keys

## 4a. Get a Free Groq API Key

1. Visit: https://console.groq.com
2. Sign up for a free account
3. Navigate to **API Keys**
4. Click **Create API Key**
5. Copy the generated key

---

## 4b. Create `.env` File

Create a file named:

```text
.env
```

Add the following content:

```env
GROQ_API_KEY=paste_your_key_here
```

Save the file.

---

## 4c. Weather API

The project uses Open-Meteo for weather data.

- No API key required
- Automatically accessed through `weather.py`

---

# Step 5 — Run the Application

Ensure the virtual environment is active, then run:

```bash
streamlit run app.py --server.port 3001
```

You should see output similar to:

```text
Local URL: http://localhost:3001
```

Open the URL in your browser.

---

# Project File Reference

| File | Description |
|---|---|
| `app.py` | Main dashboard — runs the complete application |
| `config.py` | Plant locations, grid configuration, constants |
| `weather.py` | Fetches weather data from Open-Meteo |
| `forecast.py` | Physics-based P10 / P50 / P90 forecast engine |
| `llm.py` | Groq LLM integration for AI summaries and alerts |
| `map.py` | Folium satellite map visualization of Karnataka |
| `charts.py` | Plotly forecast and driver charts |
| `chatbot.py` | Grid assistant chatbot |
| `requirements.txt` | Python dependency list |
| `install.sh` | One-click installer for Mac/Linux |
| `.env` | Stores API keys (never commit or share this file) |

---

# Running in Background (Optional)

To run the Streamlit app in the background on Linux/GCP VM:

```bash
nohup streamlit run app.py --server.port 3001 > app.log 2>&1 &
```

Check running processes:

```bash
ps aux | grep streamlit
```

---

# Security Notes

- Never commit your `.env` file to GitHub
- Add `.env` to `.gitignore`
- Keep API keys private

Example `.gitignore`:

```gitignore
.env
venv/
__pycache__/
```

---

# Tech Stack

- Python
- Streamlit
- Plotly
- Folium
- Open-Meteo API
- Groq LLM

---

# License

This project is developed by ResponCibleAI for forecasting and grid intelligence applications in Karnataka, India.
