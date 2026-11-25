"""Helpers for locating MySQL command-line tools.

The project used to hard-code a MariaDB installation path, which breaks as
soon as the database is a real MySQL server (or installed elsewhere). Resolve
the binaries from ``MYSQL_BIN_PATH`` first, then ``PATH``, then the default
MySQL 8.0 install location.
"""

import os
import shutil

DEFAULT_MYSQL_BIN_PATH = r'C:\Program Files\MySQL\MySQL Server 8.0\bin'


def mysql_bin_path():
    """Return the directory that holds ``mysql.exe``/``mysqldump.exe``."""
    configured = os.environ.get('MYSQL_BIN_PATH')
    if configured and os.path.isdir(configured):
        return configured
    for name in ('mysqldump.exe', 'mysql.exe'):
        found = shutil.which(name)
        if found:
            return os.path.dirname(found)
    return DEFAULT_MYSQL_BIN_PATH


def mysql_binary(name):
    """Return the full path to a MySQL executable, falling back to its name."""
    path = os.path.join(mysql_bin_path(), name)
    if os.path.exists(path):
        return path
    return shutil.which(name) or path


def mysql_env(db_settings):
    """Build an environment for the client tools with the password in ``MYSQL_PWD``.

    Passing ``--password=...`` on the command line leaks the secret to any
    process that can read the command line, so keep it in the environment.
    """
    env = os.environ.copy()
    env['MYSQL_PWD'] = str(db_settings.get('PASSWORD') or '')
    env['PATH'] = f"{mysql_bin_path()}{os.pathsep}{env.get('PATH', '')}"
    return env
