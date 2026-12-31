"""The price of an order."""
from mutmut.mutation.trampoline import wrap_in_trampoline as _mutmut_mutated, MutantDict


from mutmut.mutation.trampoline import get_class_attribute as _mutmut_get_class_attribute
mutants_x__rounded__mutmut: MutantDict = {}  # type: ignore # mutmut generated


@_mutmut_mutated(mutants_x__rounded__mutmut)
def _rounded(amount):
    return round(amount, 2)


def x__rounded__mutmut_orig(amount):
    return round(amount, 2)


def x__rounded__mutmut_1(amount):
    return round(None, 2)


def x__rounded__mutmut_2(amount):
    return round(amount, None)


def x__rounded__mutmut_3(amount):
    return round(2)


def x__rounded__mutmut_4(amount):
    return round(amount, )


def x__rounded__mutmut_5(amount):
    return round(amount, 3)

mutants_x__rounded__mutmut['_mutmut_orig'] = x__rounded__mutmut_orig # type: ignore # mutmut generated
mutants_x__rounded__mutmut['x__rounded__mutmut_1'] = x__rounded__mutmut_1 # type: ignore # mutmut generated
mutants_x__rounded__mutmut['x__rounded__mutmut_2'] = x__rounded__mutmut_2 # type: ignore # mutmut generated
mutants_x__rounded__mutmut['x__rounded__mutmut_3'] = x__rounded__mutmut_3 # type: ignore # mutmut generated
mutants_x__rounded__mutmut['x__rounded__mutmut_4'] = x__rounded__mutmut_4 # type: ignore # mutmut generated
mutants_x__rounded__mutmut['x__rounded__mutmut_5'] = x__rounded__mutmut_5 # type: ignore # mutmut generated
mutants_xǁPriceCalculatorǁ__init____mutmut: MutantDict = {}  # type: ignore # mutmut generated
mutants_xǁPriceCalculatorǁtotal__mutmut: MutantDict = {}  # type: ignore # mutmut generated
mutants_xǁPriceCalculatorǁtotal_with_shipping__mutmut: MutantDict = {}  # type: ignore # mutmut generated


class PriceCalculator:
    """Prices with a discount from ten pieces on."""

    @_mutmut_mutated(mutants_xǁPriceCalculatorǁ__init____mutmut)
    def __init__(self, discount=0.1):
        self.discount = discount

    def xǁPriceCalculatorǁ__init____mutmut_orig(self, discount=0.1):
        self.discount = discount

    def xǁPriceCalculatorǁ__init____mutmut_1(self, discount=1.1):
        self.discount = discount

    def xǁPriceCalculatorǁ__init____mutmut_2(self, discount=0.1):
        self.discount = None

    @_mutmut_mutated(mutants_xǁPriceCalculatorǁtotal__mutmut)
    def total(self, quantity, unit_price):
        amount = quantity * unit_price
        if quantity >= 10:
            amount = amount * (1 - self.discount)
        return _rounded(amount)

    def xǁPriceCalculatorǁtotal__mutmut_orig(self, quantity, unit_price):
        amount = quantity * unit_price
        if quantity >= 10:
            amount = amount * (1 - self.discount)
        return _rounded(amount)

    def xǁPriceCalculatorǁtotal__mutmut_1(self, quantity, unit_price):
        amount = None
        if quantity >= 10:
            amount = amount * (1 - self.discount)
        return _rounded(amount)

    def xǁPriceCalculatorǁtotal__mutmut_2(self, quantity, unit_price):
        amount = quantity / unit_price
        if quantity >= 10:
            amount = amount * (1 - self.discount)
        return _rounded(amount)

    def xǁPriceCalculatorǁtotal__mutmut_3(self, quantity, unit_price):
        amount = quantity * unit_price
        if quantity > 10:
            amount = amount * (1 - self.discount)
        return _rounded(amount)

    def xǁPriceCalculatorǁtotal__mutmut_4(self, quantity, unit_price):
        amount = quantity * unit_price
        if quantity >= 11:
            amount = amount * (1 - self.discount)
        return _rounded(amount)

    def xǁPriceCalculatorǁtotal__mutmut_5(self, quantity, unit_price):
        amount = quantity * unit_price
        if quantity >= 10:
            amount = None
        return _rounded(amount)

    def xǁPriceCalculatorǁtotal__mutmut_6(self, quantity, unit_price):
        amount = quantity * unit_price
        if quantity >= 10:
            amount = amount / (1 - self.discount)
        return _rounded(amount)

    def xǁPriceCalculatorǁtotal__mutmut_7(self, quantity, unit_price):
        amount = quantity * unit_price
        if quantity >= 10:
            amount = amount * (1 + self.discount)
        return _rounded(amount)

    def xǁPriceCalculatorǁtotal__mutmut_8(self, quantity, unit_price):
        amount = quantity * unit_price
        if quantity >= 10:
            amount = amount * (2 - self.discount)
        return _rounded(amount)

    def xǁPriceCalculatorǁtotal__mutmut_9(self, quantity, unit_price):
        amount = quantity * unit_price
        if quantity >= 10:
            amount = amount * (1 - self.discount)
        return _rounded(None)

    @_mutmut_mutated(mutants_xǁPriceCalculatorǁtotal_with_shipping__mutmut)
    def total_with_shipping(self, quantity, unit_price, shipping=4.9):
        return _rounded(self.total(quantity, unit_price) + shipping)

    def xǁPriceCalculatorǁtotal_with_shipping__mutmut_orig(self, quantity, unit_price, shipping=4.9):
        return _rounded(self.total(quantity, unit_price) + shipping)

    def xǁPriceCalculatorǁtotal_with_shipping__mutmut_1(self, quantity, unit_price, shipping=5.9):
        return _rounded(self.total(quantity, unit_price) + shipping)

    def xǁPriceCalculatorǁtotal_with_shipping__mutmut_2(self, quantity, unit_price, shipping=4.9):
        return _rounded(None)

    def xǁPriceCalculatorǁtotal_with_shipping__mutmut_3(self, quantity, unit_price, shipping=4.9):
        return _rounded(self.total(quantity, unit_price) - shipping)

    def xǁPriceCalculatorǁtotal_with_shipping__mutmut_4(self, quantity, unit_price, shipping=4.9):
        return _rounded(self.total(None, unit_price) + shipping)

    def xǁPriceCalculatorǁtotal_with_shipping__mutmut_5(self, quantity, unit_price, shipping=4.9):
        return _rounded(self.total(quantity, None) + shipping)

    def xǁPriceCalculatorǁtotal_with_shipping__mutmut_6(self, quantity, unit_price, shipping=4.9):
        return _rounded(self.total(unit_price) + shipping)

    def xǁPriceCalculatorǁtotal_with_shipping__mutmut_7(self, quantity, unit_price, shipping=4.9):
        return _rounded(self.total(quantity, ) + shipping)

mutants_xǁPriceCalculatorǁ__init____mutmut['_mutmut_orig'] = _mutmut_get_class_attribute(PriceCalculator, 'xǁPriceCalculatorǁ__init____mutmut_orig') # type: ignore # mutmut generated
mutants_xǁPriceCalculatorǁ__init____mutmut['xǁPriceCalculatorǁ__init____mutmut_1'] = _mutmut_get_class_attribute(PriceCalculator, 'xǁPriceCalculatorǁ__init____mutmut_1') # type: ignore # mutmut generated
mutants_xǁPriceCalculatorǁ__init____mutmut['xǁPriceCalculatorǁ__init____mutmut_2'] = _mutmut_get_class_attribute(PriceCalculator, 'xǁPriceCalculatorǁ__init____mutmut_2') # type: ignore # mutmut generated

mutants_xǁPriceCalculatorǁtotal__mutmut['_mutmut_orig'] = _mutmut_get_class_attribute(PriceCalculator, 'xǁPriceCalculatorǁtotal__mutmut_orig') # type: ignore # mutmut generated
mutants_xǁPriceCalculatorǁtotal__mutmut['xǁPriceCalculatorǁtotal__mutmut_1'] = _mutmut_get_class_attribute(PriceCalculator, 'xǁPriceCalculatorǁtotal__mutmut_1') # type: ignore # mutmut generated
mutants_xǁPriceCalculatorǁtotal__mutmut['xǁPriceCalculatorǁtotal__mutmut_2'] = _mutmut_get_class_attribute(PriceCalculator, 'xǁPriceCalculatorǁtotal__mutmut_2') # type: ignore # mutmut generated
mutants_xǁPriceCalculatorǁtotal__mutmut['xǁPriceCalculatorǁtotal__mutmut_3'] = _mutmut_get_class_attribute(PriceCalculator, 'xǁPriceCalculatorǁtotal__mutmut_3') # type: ignore # mutmut generated
mutants_xǁPriceCalculatorǁtotal__mutmut['xǁPriceCalculatorǁtotal__mutmut_4'] = _mutmut_get_class_attribute(PriceCalculator, 'xǁPriceCalculatorǁtotal__mutmut_4') # type: ignore # mutmut generated
mutants_xǁPriceCalculatorǁtotal__mutmut['xǁPriceCalculatorǁtotal__mutmut_5'] = _mutmut_get_class_attribute(PriceCalculator, 'xǁPriceCalculatorǁtotal__mutmut_5') # type: ignore # mutmut generated
mutants_xǁPriceCalculatorǁtotal__mutmut['xǁPriceCalculatorǁtotal__mutmut_6'] = _mutmut_get_class_attribute(PriceCalculator, 'xǁPriceCalculatorǁtotal__mutmut_6') # type: ignore # mutmut generated
mutants_xǁPriceCalculatorǁtotal__mutmut['xǁPriceCalculatorǁtotal__mutmut_7'] = _mutmut_get_class_attribute(PriceCalculator, 'xǁPriceCalculatorǁtotal__mutmut_7') # type: ignore # mutmut generated
mutants_xǁPriceCalculatorǁtotal__mutmut['xǁPriceCalculatorǁtotal__mutmut_8'] = _mutmut_get_class_attribute(PriceCalculator, 'xǁPriceCalculatorǁtotal__mutmut_8') # type: ignore # mutmut generated
mutants_xǁPriceCalculatorǁtotal__mutmut['xǁPriceCalculatorǁtotal__mutmut_9'] = _mutmut_get_class_attribute(PriceCalculator, 'xǁPriceCalculatorǁtotal__mutmut_9') # type: ignore # mutmut generated

mutants_xǁPriceCalculatorǁtotal_with_shipping__mutmut['_mutmut_orig'] = _mutmut_get_class_attribute(PriceCalculator, 'xǁPriceCalculatorǁtotal_with_shipping__mutmut_orig') # type: ignore # mutmut generated
mutants_xǁPriceCalculatorǁtotal_with_shipping__mutmut['xǁPriceCalculatorǁtotal_with_shipping__mutmut_1'] = _mutmut_get_class_attribute(PriceCalculator, 'xǁPriceCalculatorǁtotal_with_shipping__mutmut_1') # type: ignore # mutmut generated
mutants_xǁPriceCalculatorǁtotal_with_shipping__mutmut['xǁPriceCalculatorǁtotal_with_shipping__mutmut_2'] = _mutmut_get_class_attribute(PriceCalculator, 'xǁPriceCalculatorǁtotal_with_shipping__mutmut_2') # type: ignore # mutmut generated
mutants_xǁPriceCalculatorǁtotal_with_shipping__mutmut['xǁPriceCalculatorǁtotal_with_shipping__mutmut_3'] = _mutmut_get_class_attribute(PriceCalculator, 'xǁPriceCalculatorǁtotal_with_shipping__mutmut_3') # type: ignore # mutmut generated
mutants_xǁPriceCalculatorǁtotal_with_shipping__mutmut['xǁPriceCalculatorǁtotal_with_shipping__mutmut_4'] = _mutmut_get_class_attribute(PriceCalculator, 'xǁPriceCalculatorǁtotal_with_shipping__mutmut_4') # type: ignore # mutmut generated
mutants_xǁPriceCalculatorǁtotal_with_shipping__mutmut['xǁPriceCalculatorǁtotal_with_shipping__mutmut_5'] = _mutmut_get_class_attribute(PriceCalculator, 'xǁPriceCalculatorǁtotal_with_shipping__mutmut_5') # type: ignore # mutmut generated
mutants_xǁPriceCalculatorǁtotal_with_shipping__mutmut['xǁPriceCalculatorǁtotal_with_shipping__mutmut_6'] = _mutmut_get_class_attribute(PriceCalculator, 'xǁPriceCalculatorǁtotal_with_shipping__mutmut_6') # type: ignore # mutmut generated
mutants_xǁPriceCalculatorǁtotal_with_shipping__mutmut['xǁPriceCalculatorǁtotal_with_shipping__mutmut_7'] = _mutmut_get_class_attribute(PriceCalculator, 'xǁPriceCalculatorǁtotal_with_shipping__mutmut_7') # type: ignore # mutmut generated
