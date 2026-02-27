# Proactive Detection of Optical Fiber Threats (GIS + AI)

## What this project generates

Running the script generates:
- `data.csv` — simulated conditions for Chennai corridor regions
- `output_map.html` — interactive GIS map with routes, risk zones, search, manual controls, and refresh randomization

## Setup (one-time)

```bash
cd C:\optical-fiber
pip install -r requirements.txt
```

## Run

```bash
python model_and_map.py
```

Then open `output_map.html` in your browser.

## Demo tips

- Use the **top-right Search** (separate from manual controls) to filter to a region.
- Use **Manual Input Controls** to override conditions for **All regions** or a **single region**.
- Click **Refresh (randomize)** to re-randomize simulated conditions and change risk zones instantly.

