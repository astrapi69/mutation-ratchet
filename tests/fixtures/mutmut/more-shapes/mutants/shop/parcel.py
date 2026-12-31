"""What it costs to send a parcel, and what a parcel may be."""
from mutmut.mutation.trampoline import wrap_in_trampoline as _mutmut_mutated, MutantDict


from mutmut.mutation.trampoline import get_class_attribute as _mutmut_get_class_attribute
mutants_x_cost__mutmut: MutantDict = {}  # type: ignore # mutmut generated


@_mutmut_mutated(mutants_x_cost__mutmut)
def cost(weight, distance, express=False):
    amount = 2.5 + weight * 0.5 + distance * 0.01
    if express:
        amount = amount * 2
    return round(amount, 2)


def x_cost__mutmut_orig(weight, distance, express=False):
    amount = 2.5 + weight * 0.5 + distance * 0.01
    if express:
        amount = amount * 2
    return round(amount, 2)


def x_cost__mutmut_1(weight, distance, express=True):
    amount = 2.5 + weight * 0.5 + distance * 0.01
    if express:
        amount = amount * 2
    return round(amount, 2)


def x_cost__mutmut_2(weight, distance, express=False):
    amount = None
    if express:
        amount = amount * 2
    return round(amount, 2)


def x_cost__mutmut_3(weight, distance, express=False):
    amount = 2.5 + weight * 0.5 - distance * 0.01
    if express:
        amount = amount * 2
    return round(amount, 2)


def x_cost__mutmut_4(weight, distance, express=False):
    amount = 2.5 - weight * 0.5 + distance * 0.01
    if express:
        amount = amount * 2
    return round(amount, 2)


def x_cost__mutmut_5(weight, distance, express=False):
    amount = 3.5 + weight * 0.5 + distance * 0.01
    if express:
        amount = amount * 2
    return round(amount, 2)


def x_cost__mutmut_6(weight, distance, express=False):
    amount = 2.5 + weight / 0.5 + distance * 0.01
    if express:
        amount = amount * 2
    return round(amount, 2)


def x_cost__mutmut_7(weight, distance, express=False):
    amount = 2.5 + weight * 1.5 + distance * 0.01
    if express:
        amount = amount * 2
    return round(amount, 2)


def x_cost__mutmut_8(weight, distance, express=False):
    amount = 2.5 + weight * 0.5 + distance / 0.01
    if express:
        amount = amount * 2
    return round(amount, 2)


def x_cost__mutmut_9(weight, distance, express=False):
    amount = 2.5 + weight * 0.5 + distance * 1.01
    if express:
        amount = amount * 2
    return round(amount, 2)


def x_cost__mutmut_10(weight, distance, express=False):
    amount = 2.5 + weight * 0.5 + distance * 0.01
    if express:
        amount = None
    return round(amount, 2)


def x_cost__mutmut_11(weight, distance, express=False):
    amount = 2.5 + weight * 0.5 + distance * 0.01
    if express:
        amount = amount / 2
    return round(amount, 2)


def x_cost__mutmut_12(weight, distance, express=False):
    amount = 2.5 + weight * 0.5 + distance * 0.01
    if express:
        amount = amount * 3
    return round(amount, 2)


def x_cost__mutmut_13(weight, distance, express=False):
    amount = 2.5 + weight * 0.5 + distance * 0.01
    if express:
        amount = amount * 2
    return round(None, 2)


def x_cost__mutmut_14(weight, distance, express=False):
    amount = 2.5 + weight * 0.5 + distance * 0.01
    if express:
        amount = amount * 2
    return round(amount, None)


def x_cost__mutmut_15(weight, distance, express=False):
    amount = 2.5 + weight * 0.5 + distance * 0.01
    if express:
        amount = amount * 2
    return round(2)


def x_cost__mutmut_16(weight, distance, express=False):
    amount = 2.5 + weight * 0.5 + distance * 0.01
    if express:
        amount = amount * 2
    return round(amount, )


def x_cost__mutmut_17(weight, distance, express=False):
    amount = 2.5 + weight * 0.5 + distance * 0.01
    if express:
        amount = amount * 2
    return round(amount, 3)

mutants_x_cost__mutmut['_mutmut_orig'] = x_cost__mutmut_orig # type: ignore # mutmut generated
mutants_x_cost__mutmut['x_cost__mutmut_1'] = x_cost__mutmut_1 # type: ignore # mutmut generated
mutants_x_cost__mutmut['x_cost__mutmut_2'] = x_cost__mutmut_2 # type: ignore # mutmut generated
mutants_x_cost__mutmut['x_cost__mutmut_3'] = x_cost__mutmut_3 # type: ignore # mutmut generated
mutants_x_cost__mutmut['x_cost__mutmut_4'] = x_cost__mutmut_4 # type: ignore # mutmut generated
mutants_x_cost__mutmut['x_cost__mutmut_5'] = x_cost__mutmut_5 # type: ignore # mutmut generated
mutants_x_cost__mutmut['x_cost__mutmut_6'] = x_cost__mutmut_6 # type: ignore # mutmut generated
mutants_x_cost__mutmut['x_cost__mutmut_7'] = x_cost__mutmut_7 # type: ignore # mutmut generated
mutants_x_cost__mutmut['x_cost__mutmut_8'] = x_cost__mutmut_8 # type: ignore # mutmut generated
mutants_x_cost__mutmut['x_cost__mutmut_9'] = x_cost__mutmut_9 # type: ignore # mutmut generated
mutants_x_cost__mutmut['x_cost__mutmut_10'] = x_cost__mutmut_10 # type: ignore # mutmut generated
mutants_x_cost__mutmut['x_cost__mutmut_11'] = x_cost__mutmut_11 # type: ignore # mutmut generated
mutants_x_cost__mutmut['x_cost__mutmut_12'] = x_cost__mutmut_12 # type: ignore # mutmut generated
mutants_x_cost__mutmut['x_cost__mutmut_13'] = x_cost__mutmut_13 # type: ignore # mutmut generated
mutants_x_cost__mutmut['x_cost__mutmut_14'] = x_cost__mutmut_14 # type: ignore # mutmut generated
mutants_x_cost__mutmut['x_cost__mutmut_15'] = x_cost__mutmut_15 # type: ignore # mutmut generated
mutants_x_cost__mutmut['x_cost__mutmut_16'] = x_cost__mutmut_16 # type: ignore # mutmut generated
mutants_x_cost__mutmut['x_cost__mutmut_17'] = x_cost__mutmut_17 # type: ignore # mutmut generated
mutants_x_within_limits__mutmut: MutantDict = {}  # type: ignore # mutmut generated


@_mutmut_mutated(mutants_x_within_limits__mutmut)
def within_limits(weight, length):
    if weight > 30:
        return False
    if length > 120:
        return False
    return True


def x_within_limits__mutmut_orig(weight, length):
    if weight > 30:
        return False
    if length > 120:
        return False
    return True


def x_within_limits__mutmut_1(weight, length):
    if weight >= 30:
        return False
    if length > 120:
        return False
    return True


def x_within_limits__mutmut_2(weight, length):
    if weight > 31:
        return False
    if length > 120:
        return False
    return True


def x_within_limits__mutmut_3(weight, length):
    if weight > 30:
        return True
    if length > 120:
        return False
    return True


def x_within_limits__mutmut_4(weight, length):
    if weight > 30:
        return False
    if length >= 120:
        return False
    return True


def x_within_limits__mutmut_5(weight, length):
    if weight > 30:
        return False
    if length > 121:
        return False
    return True


def x_within_limits__mutmut_6(weight, length):
    if weight > 30:
        return False
    if length > 120:
        return True
    return True


def x_within_limits__mutmut_7(weight, length):
    if weight > 30:
        return False
    if length > 120:
        return False
    return False

mutants_x_within_limits__mutmut['_mutmut_orig'] = x_within_limits__mutmut_orig # type: ignore # mutmut generated
mutants_x_within_limits__mutmut['x_within_limits__mutmut_1'] = x_within_limits__mutmut_1 # type: ignore # mutmut generated
mutants_x_within_limits__mutmut['x_within_limits__mutmut_2'] = x_within_limits__mutmut_2 # type: ignore # mutmut generated
mutants_x_within_limits__mutmut['x_within_limits__mutmut_3'] = x_within_limits__mutmut_3 # type: ignore # mutmut generated
mutants_x_within_limits__mutmut['x_within_limits__mutmut_4'] = x_within_limits__mutmut_4 # type: ignore # mutmut generated
mutants_x_within_limits__mutmut['x_within_limits__mutmut_5'] = x_within_limits__mutmut_5 # type: ignore # mutmut generated
mutants_x_within_limits__mutmut['x_within_limits__mutmut_6'] = x_within_limits__mutmut_6 # type: ignore # mutmut generated
mutants_x_within_limits__mutmut['x_within_limits__mutmut_7'] = x_within_limits__mutmut_7 # type: ignore # mutmut generated
mutants_x_clamped__mutmut: MutantDict = {}  # type: ignore # mutmut generated


@_mutmut_mutated(mutants_x_clamped__mutmut)
def clamped(value, low, high):
    return max(
        low,  # never below the lower end
        min(value, high),
    )


def x_clamped__mutmut_orig(value, low, high):
    return max(
        low,  # never below the lower end
        min(value, high),
    )


def x_clamped__mutmut_1(value, low, high):
    return max(
        None,  # never below the lower end
        min(value, high),
    )


def x_clamped__mutmut_2(value, low, high):
    return max(
        low,  # never below the lower end
        None,
    )


def x_clamped__mutmut_3(value, low, high):
    return max(
        min(value, high),
    )


def x_clamped__mutmut_4(value, low, high):
    return max(
        low,  # never below the lower end
        )


def x_clamped__mutmut_5(value, low, high):
    return max(
        low,  # never below the lower end
        min(None, high),
    )


def x_clamped__mutmut_6(value, low, high):
    return max(
        low,  # never below the lower end
        min(value, None),
    )


def x_clamped__mutmut_7(value, low, high):
    return max(
        low,  # never below the lower end
        min(high),
    )


def x_clamped__mutmut_8(value, low, high):
    return max(
        low,  # never below the lower end
        min(value, ),
    )

mutants_x_clamped__mutmut['_mutmut_orig'] = x_clamped__mutmut_orig # type: ignore # mutmut generated
mutants_x_clamped__mutmut['x_clamped__mutmut_1'] = x_clamped__mutmut_1 # type: ignore # mutmut generated
mutants_x_clamped__mutmut['x_clamped__mutmut_2'] = x_clamped__mutmut_2 # type: ignore # mutmut generated
mutants_x_clamped__mutmut['x_clamped__mutmut_3'] = x_clamped__mutmut_3 # type: ignore # mutmut generated
mutants_x_clamped__mutmut['x_clamped__mutmut_4'] = x_clamped__mutmut_4 # type: ignore # mutmut generated
mutants_x_clamped__mutmut['x_clamped__mutmut_5'] = x_clamped__mutmut_5 # type: ignore # mutmut generated
mutants_x_clamped__mutmut['x_clamped__mutmut_6'] = x_clamped__mutmut_6 # type: ignore # mutmut generated
mutants_x_clamped__mutmut['x_clamped__mutmut_7'] = x_clamped__mutmut_7 # type: ignore # mutmut generated
mutants_x_clamped__mutmut['x_clamped__mutmut_8'] = x_clamped__mutmut_8 # type: ignore # mutmut generated
mutants_x_molecules__mutmut: MutantDict = {}  # type: ignore # mutmut generated


# The number plus one is the number: a float holds no step that small up there
@_mutmut_mutated(mutants_x_molecules__mutmut)
def molecules(moles):
    return moles * 6.02214076e+23


# The number plus one is the number: a float holds no step that small up there
def x_molecules__mutmut_orig(moles):
    return moles * 6.02214076e+23


# The number plus one is the number: a float holds no step that small up there
def x_molecules__mutmut_1(moles):
    return moles / 6.02214076e+23


# The number plus one is the number: a float holds no step that small up there
def x_molecules__mutmut_2(moles):
    return moles * 6.02214076e+23

mutants_x_molecules__mutmut['_mutmut_orig'] = x_molecules__mutmut_orig # type: ignore # mutmut generated
mutants_x_molecules__mutmut['x_molecules__mutmut_1'] = x_molecules__mutmut_1 # type: ignore # mutmut generated
mutants_x_molecules__mutmut['x_molecules__mutmut_2'] = x_molecules__mutmut_2 # type: ignore # mutmut generated
mutants_xǁParcelǁ__init____mutmut: MutantDict = {}  # type: ignore # mutmut generated
mutants_xǁParcelǁvolume__mutmut: MutantDict = {}  # type: ignore # mutmut generated
mutants_xǁParcelǁgirth__mutmut: MutantDict = {}  # type: ignore # mutmut generated
mutants_xǁParcelǁcube__mutmut: MutantDict = {}  # type: ignore # mutmut generated


class Parcel:
    """A parcel with its sides in centimetres."""

    @_mutmut_mutated(mutants_xǁParcelǁ__init____mutmut)
    def __init__(self, length, width, height):
        self.length = length
        self.width = width
        self.height = height

    def xǁParcelǁ__init____mutmut_orig(self, length, width, height):
        self.length = length
        self.width = width
        self.height = height

    def xǁParcelǁ__init____mutmut_1(self, length, width, height):
        self.length = None
        self.width = width
        self.height = height

    def xǁParcelǁ__init____mutmut_2(self, length, width, height):
        self.length = length
        self.width = None
        self.height = height

    def xǁParcelǁ__init____mutmut_3(self, length, width, height):
        self.length = length
        self.width = width
        self.height = None

    @_mutmut_mutated(mutants_xǁParcelǁvolume__mutmut)
    def volume(self):
        return self.length * self.width * self.height

    def xǁParcelǁvolume__mutmut_orig(self):
        return self.length * self.width * self.height

    def xǁParcelǁvolume__mutmut_1(self):
        return self.length * self.width / self.height

    def xǁParcelǁvolume__mutmut_2(self):
        return self.length / self.width * self.height

    @staticmethod
    @_mutmut_mutated(mutants_xǁParcelǁgirth__mutmut)
    def girth(width, height):
        return 2 * (width + height)

    @staticmethod
    def xǁParcelǁgirth__mutmut_orig(width, height):
        return 2 * (width + height)

    @staticmethod
    def xǁParcelǁgirth__mutmut_1(width, height):
        return 2 / (width + height)

    @staticmethod
    def xǁParcelǁgirth__mutmut_2(width, height):
        return 3 * (width + height)

    @staticmethod
    def xǁParcelǁgirth__mutmut_3(width, height):
        return 2 * (width - height)

    @classmethod
    @_mutmut_mutated(mutants_xǁParcelǁcube__mutmut, is_classmethod = True)
    def cube(cls, side):
        return cls(side, side, side)

    @classmethod
    def xǁParcelǁcube__mutmut_orig(cls, side):
        return cls(side, side, side)

    @classmethod
    def xǁParcelǁcube__mutmut_1(cls, side):
        return cls(None, side, side)

    @classmethod
    def xǁParcelǁcube__mutmut_2(cls, side):
        return cls(side, None, side)

    @classmethod
    def xǁParcelǁcube__mutmut_3(cls, side):
        return cls(side, side, None)

    @classmethod
    def xǁParcelǁcube__mutmut_4(cls, side):
        return cls(side, side)

    @classmethod
    def xǁParcelǁcube__mutmut_5(cls, side):
        return cls(side, side)

    @classmethod
    def xǁParcelǁcube__mutmut_6(cls, side):
        return cls(side, side, )

mutants_xǁParcelǁ__init____mutmut['_mutmut_orig'] = _mutmut_get_class_attribute(Parcel, 'xǁParcelǁ__init____mutmut_orig') # type: ignore # mutmut generated
mutants_xǁParcelǁ__init____mutmut['xǁParcelǁ__init____mutmut_1'] = _mutmut_get_class_attribute(Parcel, 'xǁParcelǁ__init____mutmut_1') # type: ignore # mutmut generated
mutants_xǁParcelǁ__init____mutmut['xǁParcelǁ__init____mutmut_2'] = _mutmut_get_class_attribute(Parcel, 'xǁParcelǁ__init____mutmut_2') # type: ignore # mutmut generated
mutants_xǁParcelǁ__init____mutmut['xǁParcelǁ__init____mutmut_3'] = _mutmut_get_class_attribute(Parcel, 'xǁParcelǁ__init____mutmut_3') # type: ignore # mutmut generated

mutants_xǁParcelǁvolume__mutmut['_mutmut_orig'] = _mutmut_get_class_attribute(Parcel, 'xǁParcelǁvolume__mutmut_orig') # type: ignore # mutmut generated
mutants_xǁParcelǁvolume__mutmut['xǁParcelǁvolume__mutmut_1'] = _mutmut_get_class_attribute(Parcel, 'xǁParcelǁvolume__mutmut_1') # type: ignore # mutmut generated
mutants_xǁParcelǁvolume__mutmut['xǁParcelǁvolume__mutmut_2'] = _mutmut_get_class_attribute(Parcel, 'xǁParcelǁvolume__mutmut_2') # type: ignore # mutmut generated

mutants_xǁParcelǁgirth__mutmut['_mutmut_orig'] = _mutmut_get_class_attribute(Parcel, 'xǁParcelǁgirth__mutmut_orig') # type: ignore # mutmut generated
mutants_xǁParcelǁgirth__mutmut['xǁParcelǁgirth__mutmut_1'] = _mutmut_get_class_attribute(Parcel, 'xǁParcelǁgirth__mutmut_1') # type: ignore # mutmut generated
mutants_xǁParcelǁgirth__mutmut['xǁParcelǁgirth__mutmut_2'] = _mutmut_get_class_attribute(Parcel, 'xǁParcelǁgirth__mutmut_2') # type: ignore # mutmut generated
mutants_xǁParcelǁgirth__mutmut['xǁParcelǁgirth__mutmut_3'] = _mutmut_get_class_attribute(Parcel, 'xǁParcelǁgirth__mutmut_3') # type: ignore # mutmut generated

mutants_xǁParcelǁcube__mutmut['_mutmut_orig'] = _mutmut_get_class_attribute(Parcel, 'xǁParcelǁcube__mutmut_orig') # type: ignore # mutmut generated
mutants_xǁParcelǁcube__mutmut['xǁParcelǁcube__mutmut_1'] = _mutmut_get_class_attribute(Parcel, 'xǁParcelǁcube__mutmut_1') # type: ignore # mutmut generated
mutants_xǁParcelǁcube__mutmut['xǁParcelǁcube__mutmut_2'] = _mutmut_get_class_attribute(Parcel, 'xǁParcelǁcube__mutmut_2') # type: ignore # mutmut generated
mutants_xǁParcelǁcube__mutmut['xǁParcelǁcube__mutmut_3'] = _mutmut_get_class_attribute(Parcel, 'xǁParcelǁcube__mutmut_3') # type: ignore # mutmut generated
mutants_xǁParcelǁcube__mutmut['xǁParcelǁcube__mutmut_4'] = _mutmut_get_class_attribute(Parcel, 'xǁParcelǁcube__mutmut_4') # type: ignore # mutmut generated
mutants_xǁParcelǁcube__mutmut['xǁParcelǁcube__mutmut_5'] = _mutmut_get_class_attribute(Parcel, 'xǁParcelǁcube__mutmut_5') # type: ignore # mutmut generated
mutants_xǁParcelǁcube__mutmut['xǁParcelǁcube__mutmut_6'] = _mutmut_get_class_attribute(Parcel, 'xǁParcelǁcube__mutmut_6') # type: ignore # mutmut generated
mutants_xǁPalletǁ__init____mutmut: MutantDict = {}  # type: ignore # mutmut generated
mutants_xǁPalletǁvolume__mutmut: MutantDict = {}  # type: ignore # mutmut generated


class Pallet:
    """A pallet with its sides in centimetres; its base is 15 centimetres high."""

    @_mutmut_mutated(mutants_xǁPalletǁ__init____mutmut)
    def __init__(self, length, width, height):
        self.length = length
        self.width = width
        self.height = height

    def xǁPalletǁ__init____mutmut_orig(self, length, width, height):
        self.length = length
        self.width = width
        self.height = height

    def xǁPalletǁ__init____mutmut_1(self, length, width, height):
        self.length = None
        self.width = width
        self.height = height

    def xǁPalletǁ__init____mutmut_2(self, length, width, height):
        self.length = length
        self.width = None
        self.height = height

    def xǁPalletǁ__init____mutmut_3(self, length, width, height):
        self.length = length
        self.width = width
        self.height = None

    @_mutmut_mutated(mutants_xǁPalletǁvolume__mutmut)
    def volume(self):
        return self.length * self.width * (self.height + 15)

    def xǁPalletǁvolume__mutmut_orig(self):
        return self.length * self.width * (self.height + 15)

    def xǁPalletǁvolume__mutmut_1(self):
        return self.length * self.width / (self.height + 15)

    def xǁPalletǁvolume__mutmut_2(self):
        return self.length / self.width * (self.height + 15)

    def xǁPalletǁvolume__mutmut_3(self):
        return self.length * self.width * (self.height - 15)

    def xǁPalletǁvolume__mutmut_4(self):
        return self.length * self.width * (self.height + 16)

mutants_xǁPalletǁ__init____mutmut['_mutmut_orig'] = _mutmut_get_class_attribute(Pallet, 'xǁPalletǁ__init____mutmut_orig') # type: ignore # mutmut generated
mutants_xǁPalletǁ__init____mutmut['xǁPalletǁ__init____mutmut_1'] = _mutmut_get_class_attribute(Pallet, 'xǁPalletǁ__init____mutmut_1') # type: ignore # mutmut generated
mutants_xǁPalletǁ__init____mutmut['xǁPalletǁ__init____mutmut_2'] = _mutmut_get_class_attribute(Pallet, 'xǁPalletǁ__init____mutmut_2') # type: ignore # mutmut generated
mutants_xǁPalletǁ__init____mutmut['xǁPalletǁ__init____mutmut_3'] = _mutmut_get_class_attribute(Pallet, 'xǁPalletǁ__init____mutmut_3') # type: ignore # mutmut generated

mutants_xǁPalletǁvolume__mutmut['_mutmut_orig'] = _mutmut_get_class_attribute(Pallet, 'xǁPalletǁvolume__mutmut_orig') # type: ignore # mutmut generated
mutants_xǁPalletǁvolume__mutmut['xǁPalletǁvolume__mutmut_1'] = _mutmut_get_class_attribute(Pallet, 'xǁPalletǁvolume__mutmut_1') # type: ignore # mutmut generated
mutants_xǁPalletǁvolume__mutmut['xǁPalletǁvolume__mutmut_2'] = _mutmut_get_class_attribute(Pallet, 'xǁPalletǁvolume__mutmut_2') # type: ignore # mutmut generated
mutants_xǁPalletǁvolume__mutmut['xǁPalletǁvolume__mutmut_3'] = _mutmut_get_class_attribute(Pallet, 'xǁPalletǁvolume__mutmut_3') # type: ignore # mutmut generated
mutants_xǁPalletǁvolume__mutmut['xǁPalletǁvolume__mutmut_4'] = _mutmut_get_class_attribute(Pallet, 'xǁPalletǁvolume__mutmut_4') # type: ignore # mutmut generated
