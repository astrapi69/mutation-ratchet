#!/usr/bin/env bash
# Makes the mutmut fixtures of the ratchet's tests: runs mutmut on the sample project beside this
# script, in the states the tests need, and keeps of each run what the ratchet reads: the copy of
# every source file below mutants/ and its result file (.meta).
#
# usage: scenarios.sh <directory that holds mutmut and python> <output directory>
#
# Every state starts as a copy of the sample on which mutmut has run once. It is then changed and
# mutmut runs again in the same folder, since mutmut goes on in its folder from run to run and
# tests again only what it takes for changed. Two states, the deleted test file and the renamed
# function, are then run once more from an empty folder.
#
# No workflow of this repository calls the script. The fixtures are the files of one run of it in
# GitHub Actions, which tests/support.py names; run it again when a new version of mutmut is to be
# measured.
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

# Keeps what the ratchet reads of the project's folder as the fixture <name>
keep() {
  local target="${out}/fixtures/$1/mutants/shop"
  mkdir -p "${target}"
  cp "${project}"/mutants/shop/*.py "${project}"/mutants/shop/*.py.meta "${target}/"
  echo "-- kept as $1:"
  ls -l "${target}"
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

# The whole folder of every state, for whoever wants to see what else mutmut leaves
(cd "${out}" && tar -czf work.tar.gz --exclude='__pycache__' --exclude='.pytest_cache' work && ls -l work.tar.gz)
