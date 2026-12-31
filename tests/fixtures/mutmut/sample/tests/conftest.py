"""Makes the modules importable as shop.<name>: mutmut names a mutant after the path of its file
(shop.age_check...) and finds the tests of a function only when they reach it under that name."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
