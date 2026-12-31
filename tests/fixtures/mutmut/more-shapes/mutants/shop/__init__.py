"""The shop."""
from mutmut.mutation.trampoline import wrap_in_trampoline as _mutmut_mutated, MutantDict


from mutmut.mutation.trampoline import get_class_attribute as _mutmut_get_class_attribute
mutants_x_currency__mutmut: MutantDict = {}  # type: ignore # mutmut generated


@_mutmut_mutated(mutants_x_currency__mutmut)
def currency():
    return "EUR"


def x_currency__mutmut_orig():
    return "EUR"


def x_currency__mutmut_1():
    return "XXEURXX"


def x_currency__mutmut_2():
    return "eur"

mutants_x_currency__mutmut['_mutmut_orig'] = x_currency__mutmut_orig # type: ignore # mutmut generated
mutants_x_currency__mutmut['x_currency__mutmut_1'] = x_currency__mutmut_1 # type: ignore # mutmut generated
mutants_x_currency__mutmut['x_currency__mutmut_2'] = x_currency__mutmut_2 # type: ignore # mutmut generated
