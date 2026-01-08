import re
from datetime import datetime


# ---------------------------
# UPI VPA VALIDATION
# ---------------------------
def is_valid_vpa(vpa: str) -> bool:
    pattern = r'^[a-zA-Z0-9._-]+@[a-zA-Z0-9]+$'
    return bool(re.match(pattern, vpa))


# ---------------------------
# LUHN ALGORITHM
# ---------------------------
def is_valid_card_number(card_number: str) -> bool:
    card_number = card_number.replace(" ", "").replace("-", "")

    if not card_number.isdigit():
        return False

    if len(card_number) < 13 or len(card_number) > 19:
        return False

    total = 0
    reverse_digits = card_number[::-1]

    for i, digit in enumerate(reverse_digits):
        n = int(digit)
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n

    return total % 10 == 0


# ---------------------------
# CARD NETWORK DETECTION
# ---------------------------
def detect_card_network(card_number: str) -> str:
    card_number = card_number.replace(" ", "").replace("-", "")

    if card_number.startswith("4"):
        return "visa"

    if card_number[:2] in ["51", "52", "53", "54", "55"]:
        return "mastercard"

    if card_number[:2] in ["34", "37"]:
        return "amex"

    first_two = int(card_number[:2])
    if card_number.startswith("60") or card_number.startswith("65") or (81 <= first_two <= 89):
        return "rupay"

    return "unknown"


# ---------------------------
# EXPIRY VALIDATION
# ---------------------------
def is_valid_expiry(month: str, year: str) -> bool:
    try:
        month = int(month)
        year = int(year)
    except ValueError:
        return False

    if month < 1 or month > 12:
        return False

    if year < 100:
        year += 2000

    now = datetime.utcnow()
    expiry_date = datetime(year, month, 1)

    return expiry_date >= datetime(now.year, now.month, 1)
