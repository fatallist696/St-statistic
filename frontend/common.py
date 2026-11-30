import pandas as pd

REGIONS = {"us": "United States", "de": "Germany", "jp": "Japan"}


def format_price(amount, currency):
    if pd.isna(amount):
        return "N/A"
    value = float(amount) / 100
    if currency == "USD":
        return f"${value:,.2f}"
    if currency == "EUR":
        return f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + " €"
    if currency == "JPY":
        return f"¥{value:,.0f}"
    return f"{value:,.2f} {currency}"
