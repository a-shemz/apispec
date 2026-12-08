"""Input validation helpers."""

from app.utils.constants import MASS_MAX, MASS_MIN


def validate_mass(mass: float) -> tuple[bool, str | None]:
    if mass is None:
        return False, "Mass is required."
    try:
        value = float(mass)
    except (TypeError, ValueError):
        return False, "Mass must be a number."
    if value < MASS_MIN or value > MASS_MAX:
        return False, f"Mass appears out of expected range ({MASS_MIN:.0f}–{MASS_MAX:.0f} Da)."
    return True, None


def validate_tolerance(tolerance: float) -> tuple[bool, str | None]:
    try:
        value = float(tolerance)
    except (TypeError, ValueError):
        return False, "Tolerance must be a number."
    if value <= 0 or value > 5000:
        return False, "Tolerance must be between 0 and 5000 Da."
    return True, None
