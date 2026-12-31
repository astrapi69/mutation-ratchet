"""The units of the shop's scales."""
from mutmut.mutation.trampoline import wrap_in_trampoline as _mutmut_mutated, MutantDict


from mutmut.mutation.trampoline import get_class_attribute as _mutmut_get_class_attribute
mutants_x_µg__mutmut: MutantDict = {}  # type: ignore # mutmut generated


@_mutmut_mutated(mutants_x_µg__mutmut)
def µg(grams):
    return grams * 1000000


def x_µg__mutmut_orig(grams):
    return grams * 1000000


def x_µg__mutmut_1(grams):
    return grams / 1000000


def x_µg__mutmut_2(grams):
    return grams * 1000001

mutants_x_µg__mutmut['_mutmut_orig'] = x_µg__mutmut_orig # type: ignore # mutmut generated
mutants_x_µg__mutmut['x_µg__mutmut_1'] = x_µg__mutmut_1 # type: ignore # mutmut generated
mutants_x_µg__mutmut['x_µg__mutmut_2'] = x_µg__mutmut_2 # type: ignore # mutmut generated
