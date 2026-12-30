"""Colours of the charts, the same as in the web interface.

Gold marks the chosen model. Red is used only for fraud.
"""

NAVY = "#1D4F91"
STEEL = "#8FA0B5"
GOLD = "#BE8800"
RED = "#B3261E"

MODEL_COLORS = {
    "reference": STEEL,
    "logistic": "#4594D4",
    "cart": "#A0527F",
    "random_forest": NAVY,
    "boosting": GOLD,
}
