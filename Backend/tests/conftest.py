# Load numpy once, before any test stubs sys.modules. A C extension cannot load twice.
import numpy  # noqa: F401
