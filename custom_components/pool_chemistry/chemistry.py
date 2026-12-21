"""Calcite Saturation Index. Pure Python, no Home Assistant imports."""

from __future__ import annotations

from math import log10

# Standard Langelier temperature factors (deg F), linearly interpolated.
_TEMPERATURE_FACTORS = (
    (32, 0.0), (37, 0.1), (46, 0.2), (53, 0.3), (60, 0.4),
    (66, 0.5), (76, 0.6), (84, 0.7), (94, 0.8), (105, 0.9),
)


def temperature_factor(temp_f: float) -> float:
    """Return the temperature factor, clamped to the ends of the table."""
    if temp_f <= _TEMPERATURE_FACTORS[0][0]:
        return _TEMPERATURE_FACTORS[0][1]
    for (t0, f0), (t1, f1) in zip(_TEMPERATURE_FACTORS, _TEMPERATURE_FACTORS[1:]):
        if temp_f <= t1:
            return f0 + (f1 - f0) * (temp_f - t0) / (t1 - t0)
    return _TEMPERATURE_FACTORS[-1][1]


def carbonate_alkalinity(total_alkalinity: float, cya: float, ph: float) -> float:
    """Total alkalinity minus the part contributed by cyanurate."""
    return total_alkalinity - cya * 0.3877 / (1 + 10 ** (6.83 - ph))


def calculate_csi(
    ph: float | None,
    temp_f: float | None,
    calcium_hardness: float | None,
    total_alkalinity: float | None,
    cya: float | None,
) -> float | None:
    """Return the CSI, or None if any input is missing or out of domain.

    Uses the fresh-water dissolved-solids constant (12.1, TDS under 1000 ppm).
    """
    if None in (ph, temp_f, calcium_hardness, total_alkalinity, cya):
        return None
    alkalinity = carbonate_alkalinity(total_alkalinity, cya, ph)
    if calcium_hardness <= 0 or alkalinity <= 0:
        return None
    csi = (
        ph
        + temperature_factor(temp_f)
        + (log10(calcium_hardness) - 0.4)
        + log10(alkalinity)
        - 12.1
    )
    return round(csi, 2)
