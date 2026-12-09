# Fixture: imports a package that does not exist, plus one stdlib module.
import definitely_not_installed_pkg_xyz  # noqa: F401
import os  # noqa: F401
