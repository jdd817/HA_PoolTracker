"""Constants for Pool Chemistry."""

DOMAIN = "pool_chemistry"
VERSION = "0.1.0"
CONF_TEMPERATURE_ENTITY = "temperature_entity"

# Values the user measures. "target" drives the dashboard's status and chart band;
# edit these to suit your pool.
MEASURED = {
    "free_chlorine": {"name": "Free chlorine", "unit": "ppm", "min": 0, "max": 50, "step": 0.1, "target": (3, 7)},
    "cya": {"name": "CYA", "unit": "ppm", "min": 0, "max": 300, "step": 1, "target": (30, 50)},
    "ph": {"name": "pH", "unit": None, "min": 6, "max": 9, "step": 0.1, "target": (7.2, 7.8)},
    "total_alkalinity": {"name": "Total alkalinity", "unit": "ppm", "min": 0, "max": 500, "step": 1, "target": (60, 120)},
    "calcium_hardness": {"name": "Calcium hardness", "unit": "ppm", "min": 0, "max": 1500, "step": 1, "target": (200, 400)},
}
CSI_TARGET = (-0.3, 0.3)
# Not a target: only sets where temperature (deg F) sits on the shared chart.
TEMPERATURE_REFERENCE_F = (70, 90)
