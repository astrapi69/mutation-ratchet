"""What the customer types."""
from mutmut.mutation.trampoline import wrap_in_trampoline as _mutmut_mutated, MutantDict


from mutmut.mutation.trampoline import get_class_attribute as _mutmut_get_class_attribute
mutants_x_answer__mutmut: MutantDict = {}  # type: ignore # mutmut generated


@_mutmut_mutated(mutants_x_answer__mutmut)
def answer(word):
    if word == "quit":
        raise KeyboardInterrupt
    return word


def x_answer__mutmut_orig(word):
    if word == "quit":
        raise KeyboardInterrupt
    return word


def x_answer__mutmut_1(word):
    if word != "quit":
        raise KeyboardInterrupt
    return word


def x_answer__mutmut_2(word):
    if word == "XXquitXX":
        raise KeyboardInterrupt
    return word


def x_answer__mutmut_3(word):
    if word == "QUIT":
        raise KeyboardInterrupt
    return word

mutants_x_answer__mutmut['_mutmut_orig'] = x_answer__mutmut_orig # type: ignore # mutmut generated
mutants_x_answer__mutmut['x_answer__mutmut_1'] = x_answer__mutmut_1 # type: ignore # mutmut generated
mutants_x_answer__mutmut['x_answer__mutmut_2'] = x_answer__mutmut_2 # type: ignore # mutmut generated
mutants_x_answer__mutmut['x_answer__mutmut_3'] = x_answer__mutmut_3 # type: ignore # mutmut generated
