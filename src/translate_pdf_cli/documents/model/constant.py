# Copyright (c) 2026 Jhonatan Nunez. All rights reserved.
"""File access settings."""

import os

# O_BINARY exists only on Windows. O_NONBLOCK exists only on POSIX, where it
# keeps opening a named pipe from hanging the process.
_PLATFORM_FLAGS = getattr(os, "O_BINARY", 0) | getattr(os, "O_NONBLOCK", 0)
READ_FLAGS = os.O_RDONLY | _PLATFORM_FLAGS
CREATE_FLAGS = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
OWNER_ONLY = 0o600
