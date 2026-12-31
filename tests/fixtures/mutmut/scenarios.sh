#!/usr/bin/env bash
# Makes the mutmut fixtures of the ratchet's tests: runs mutmut on the sample project beside this
# script, in the states the tests need, and keeps of each run what the ratchet reads: the copy of
# every source file below mutants/ and its result file (.meta).
#
# usage: scenarios.sh <directory that holds mutmut and python> <output directory>
#
# Most states start as a copy of the sample on which mutmut has run once. Such a state is then
# changed and mutmut runs again in the same folder, since mutmut goes on in its folder from run to
# run and tests again only what it takes for changed. Three of them, the deleted test file, the
# renamed function and the added comment, are then run once more from an empty folder. The states
# that add a module of their own start without a run. The last three are states in which mutmut
# may fail: the script says so and goes on, and such a state leaves no fixture.
#
# The workflow "mutmut fixtures" (.github/workflows/mutmut-fixtures.yml) calls the script, started
# by hand, for a version of mutmut, and holds what it made against the fixtures with compare.py
# beside this script. The fixtures are the files of runs of the script in GitHub Actions, which
# tests/support.py names.
set -euo pipefail

bin="$1"
out="$2"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
sample="${here}/sample"
work="${out}/work"
mkdir -p "${work}" "${out}/fixtures" "${out}/logs"
project=""

# Runs mutmut in the project and prints the end of its output; the whole output is the log <name>.txt
run_mutmut() {
  local log="${out}/logs/$1.txt"
  echo "== $1"
  if ! (cd "${project}" && "${bin}/mutmut" run --max-children 2) >"${log}" 2>&1; then
    cat "${log}"
    echo "mutmut failed for $1"
    return 1
  fi
  tr '\r' '\n' <"${log}" | grep -v '^$' | tail -n 4
  (cd "${project}" && "${bin}/mutmut" results) >"${out}/logs/$1-results.txt" 2>&1 || true
  echo "-- the mutants mutmut names as not killed:"
  cat "${out}/logs/$1-results.txt"
}

# A copy of the sample as the project, with one run of mutmut behind it
state() {
  project="${work}/$1"
  cp -R "${sample}" "${project}"
  run_mutmut "$1-first-run"
}

# A copy of the sample as the project, with no run of mutmut behind it
fresh() {
  project="${work}/$1"
  cp -R "${sample}" "${project}"
}

# Keeps what the ratchet reads of the project's folder as the fixture <name>
keep() {
  local target="${out}/fixtures/$1/mutants/shop"
  mkdir -p "${target}"
  cp "${project}"/mutants/shop/*.py "${project}"/mutants/shop/*.py.meta "${target}/"
  echo "-- kept as $1:"
  ls -l "${target}"
}

# A run of mutmut in a state in which it may fail: says so and goes on, and keeps what it leaves
# as the fixture <name> only when it ended well
attempt() {
  if run_mutmut "$1"; then
    keep "$1"
  else
    echo "-- no fixture $1: mutmut failed in this state"
  fi
}

"${bin}/python" --version | tee "${out}/logs/versions.txt"
"${bin}/python" -m pip freeze | tee -a "${out}/logs/versions.txt"

# The table by which mutmut reads the exit code of the test run of a mutant, and what it calls
# every code the table does not hold
"${bin}/python" -c '
import json
import mutmut.stats as stats
table = stats.status_by_exit_code
print(json.dumps({"by_exit_code": {"none" if code is None else str(code): status for code, status in table.items()},
                  "any_other_code": table.default_factory()}, indent=1, sort_keys=True))
' >"${out}/fixtures/status-by-exit-code.json"
cat "${out}/fixtures/status-by-exit-code.json"

state as-it-is
keep as-it-is

# The one test that reaches the default discount no longer says what the total is
state test-weakened
sed -i 's/total(10, 2.5) == 22.5/total(10, 2.5) < 26/' "${project}/tests/test_price_calculator.py"
grep -n 'total(10, 2.5) < 26' "${project}/tests/test_price_calculator.py"
run_mutmut test-weakened
keep test-weakened

state test-file-deleted
rm "${project}/tests/test_age_check.py"
run_mutmut test-file-deleted
keep test-file-deleted
# What mutmut keeps of the deleted file, and the same state without its folder
(cd "${project}" && ls -l mutants/tests) | tee "${out}/logs/test-file-deleted-copies-of-the-tests.txt"
rm -r "${project}/mutants"
run_mutmut test-file-deleted-from-an-empty-folder
keep test-file-deleted-from-an-empty-folder

state new-tested-code
cat >>"${project}/shop/price_calculator.py" <<'EOF'

    def total_with_shipping(self, quantity, unit_price, shipping=4.9):
        return _rounded(self.total(quantity, unit_price) + shipping)
EOF
cat >>"${project}/tests/test_price_calculator.py" <<'EOF'


def test_shipping_is_added_to_the_total():
    assert PriceCalculator().total_with_shipping(2, 2.5) == 9.9
EOF
run_mutmut new-tested-code
keep new-tested-code

# A function is renamed and no test file changes: the tests reach it only through the class
state function-renamed
sed -i 's/_rounded/_to_cents/g' "${project}/shop/price_calculator.py"
grep -n '_to_cents' "${project}/shop/price_calculator.py"
run_mutmut function-renamed
keep function-renamed
run_mutmut function-renamed-second-run
keep function-renamed-second-run
rm -r "${project}/mutants"
run_mutmut function-renamed-from-an-empty-folder
keep function-renamed-from-an-empty-folder

# A line of code in front of the others of a function: mutmut numbers the mutants behind it anew
state new-line-in-front
sed -i 's/        amount = quantity \* unit_price/        quantity = abs(quantity)\n&/' "${project}/shop/price_calculator.py"
grep -n 'quantity = abs(quantity)' "${project}/shop/price_calculator.py"
run_mutmut new-line-in-front
keep new-line-in-front

# A comment at the end of a line that mutants change, and no code changes
state comment-added
sed -i 's/        if quantity >= 10:/&  # from ten pieces on/' "${project}/shop/price_calculator.py"
grep -n 'from ten pieces on' "${project}/shop/price_calculator.py"
run_mutmut comment-added
keep comment-added
rm -r "${project}/mutants"
run_mutmut comment-added-from-an-empty-folder
keep comment-added-from-an-empty-folder

# A source file and its tests are deleted: what mutmut keeps of them in its folder
state source-file-deleted
rm "${project}/shop/age_check.py" "${project}/tests/test_age_check.py"
run_mutmut source-file-deleted
keep source-file-deleted

# Shapes of code the sample does not have: a function in the __init__.py of the package, a function
# with more than nine mutants, the same line twice in one function with a test for one of them,
# a call over several lines with a comment in it, a number mutmut cannot add one to, two classes
# with a method of the same name, a static method and a class method
fresh more-shapes
cat >"${project}/shop/__init__.py" <<'EOF'
"""The shop."""


def currency():
    return "EUR"
EOF
cat >"${project}/shop/parcel.py" <<'EOF'
"""What it costs to send a parcel, and what a parcel may be."""


def cost(weight, distance, express=False):
    amount = 2.5 + weight * 0.5 + distance * 0.01
    if express:
        amount = amount * 2
    return round(amount, 2)


def within_limits(weight, length):
    if weight > 30:
        return False
    if length > 120:
        return False
    return True


def clamped(value, low, high):
    return max(
        low,  # never below the lower end
        min(value, high),
    )


# The number plus one is the number: a float holds no step that small up there
def molecules(moles):
    return moles * 6.02214076e+23


class Parcel:
    """A parcel with its sides in centimetres."""

    def __init__(self, length, width, height):
        self.length = length
        self.width = width
        self.height = height

    def volume(self):
        return self.length * self.width * self.height

    @staticmethod
    def girth(width, height):
        return 2 * (width + height)

    @classmethod
    def cube(cls, side):
        return cls(side, side, side)


class Pallet:
    """A pallet with its sides in centimetres; its base is 15 centimetres high."""

    def __init__(self, length, width, height):
        self.length = length
        self.width = width
        self.height = height

    def volume(self):
        return self.length * self.width * (self.height + 15)
EOF
cat >"${project}/tests/test_parcel.py" <<'EOF'
from shop import currency
from shop.parcel import Pallet, Parcel, clamped, cost, molecules, within_limits


def test_the_shop_sells_in_euro():
    assert currency() == "EUR"


def test_a_parcel_costs_by_weight_and_distance():
    assert cost(2, 100) == 4.5


def test_express_costs_twice():
    assert cost(2, 100, express=True) == 9.0


def test_a_heavy_parcel_is_not_within_the_limits():
    assert not within_limits(31, 100)


def test_a_parcel_at_both_limits_is_within_them():
    assert within_limits(30, 120)


def test_a_value_is_clamped_to_both_ends():
    assert clamped(5, 1, 3) == 3
    assert clamped(0, 1, 3) == 1
    assert clamped(2, 1, 3) == 2


def test_the_molecules_of_two_moles():
    assert molecules(2) == 1.204428152e+24


def test_the_volume_of_a_parcel():
    assert Parcel(2, 3, 4).volume() == 24


def test_the_girth_of_a_parcel():
    assert Parcel.girth(3, 4) == 14


def test_a_cube_has_equal_sides():
    assert Parcel.cube(2).volume() == 8


def test_a_pallet_counts_its_base():
    assert Pallet(2, 3, 4).volume() == 114
EOF
run_mutmut more-shapes
keep more-shapes

# From here on: states in which mutmut may fail

# A source file is taken out of the mutation later: what mutmut leaves of its earlier results
state file-excluded-later
cat >>"${project}/pyproject.toml" <<'EOF'
do_not_mutate = ["shop/age_check.py"]
EOF
attempt file-excluded-later

# A function whose name is not in the form Python gives a name (NFKC): the letter U+00B5 becomes
# U+03BC there
fresh name-in-another-form
cat >"${project}/shop/units.py" <<'EOF'
"""The units of the shop's scales."""


def µg(grams):
    return grams * 1000000
EOF
cat >"${project}/tests/test_units.py" <<'EOF'
from shop.units import µg


def test_a_gram_in_micrograms():
    assert µg(1) == 1000000
EOF
attempt name-in-another-form

# A mutant that ends its test run as a user does who stops it: what mutmut writes for it, and
# whether a second run in the same folder checks it again
fresh mutant-interrupts
cat >"${project}/shop/console.py" <<'EOF'
"""What the customer types."""


def answer(word):
    if word == "quit":
        raise KeyboardInterrupt
    return word
EOF
cat >"${project}/tests/test_console.py" <<'EOF'
from shop.console import answer


def test_a_word_is_the_answer():
    assert answer("go") == "go"
EOF
attempt mutant-interrupts
attempt mutant-interrupts-second-run

# The whole folder of every state, for whoever wants to see what else mutmut leaves
(cd "${out}" && tar -czf work.tar.gz --exclude='__pycache__' --exclude='.pytest_cache' work && ls -l work.tar.gz)
