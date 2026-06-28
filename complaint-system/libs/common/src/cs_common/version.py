"""Single source of truth for the shared library version.

Kept in its own tiny module so that ``app``/``health`` can import the version
without triggering an import cycle through the package ``__init__``.
"""

__version__ = "0.1.0"
