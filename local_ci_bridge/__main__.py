"""Entry point for running local_ci_bridge as a module.

Usage: python -m local_ci_bridge [config_path]
"""

import sys

from local_ci_bridge.daemon import run_daemon


def main() -> None:
    config_path = sys.argv[1] if len(sys.argv) > 1 else "config.yaml"
    run_daemon(config_path)


if __name__ == "__main__":
    main()
