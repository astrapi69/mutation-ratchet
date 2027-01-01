"""The price of an order."""


def _rounded(amount):
    return round(amount, 2)


class PriceCalculator:
    """Prices with a discount from ten pieces on."""

    def __init__(self, discount=0.1):
        self.discount = discount

    def total(self, quantity, unit_price):
        amount = quantity * unit_price
        if quantity >= 10:
            amount = amount * (1 - self.discount)
        return _rounded(amount)
