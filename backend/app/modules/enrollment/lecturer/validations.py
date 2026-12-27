from decimal import Decimal


def check_precision(value: float) -> float:
    # Floating-point multiple_of tolerances alone accept values just below a threshold.
    if Decimal(str(value)).as_tuple().exponent < -2:
        raise ValueError("Scores allow at most two decimal places")
    return value
