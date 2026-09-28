"""Linux exec wrapper: a provider process cannot outlive its host broker."""

import ctypes
import os
import signal
import sys


def main() -> None:
    expected = int(sys.argv[1])
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(1, signal.SIGKILL, 0, 0, 0) != 0:
        raise OSError(ctypes.get_errno(), "Cannot install parent-death signal")
    # Close the death-before-prctl race.
    if os.getppid() != expected:
        raise SystemExit("Broker already exited")
    os.execvp(sys.argv[2], sys.argv[2:])


if __name__ == "__main__":
    main()
