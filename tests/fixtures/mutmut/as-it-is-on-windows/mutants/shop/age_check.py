"""Who counts as an adult."""
from mutmut.mutation.trampoline import wrap_in_trampoline as _mutmut_mutated, MutantDict


from mutmut.mutation.trampoline import get_class_attribute as _mutmut_get_class_attribute
mutants_x_is_adult__mutmut: MutantDict = {}  # type: ignore # mutmut generated


@_mutmut_mutated(mutants_x_is_adult__mutmut)
def is_adult(age):
    return age >= 18


def x_is_adult__mutmut_orig(age):
    return age >= 18


def x_is_adult__mutmut_1(age):
    return age > 18


def x_is_adult__mutmut_2(age):
    return age >= 19

mutants_x_is_adult__mutmut['_mutmut_orig'] = x_is_adult__mutmut_orig # type: ignore # mutmut generated
mutants_x_is_adult__mutmut['x_is_adult__mutmut_1'] = x_is_adult__mutmut_1 # type: ignore # mutmut generated
mutants_x_is_adult__mutmut['x_is_adult__mutmut_2'] = x_is_adult__mutmut_2 # type: ignore # mutmut generated
