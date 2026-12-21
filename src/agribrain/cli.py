"""Local dashboard launcher."""
import argparse
from pathlib import Path

from .engines import DEFAULT_WEIGHTS, DemoEngine, LTCEngine
from .web import create_app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=4561, type=int)
    parser.add_argument("--engine", choices=("demo", "ltc"), default="demo")
    parser.add_argument("--weights", type=Path, default=DEFAULT_WEIGHTS, help="Trusted LTC state dict")
    args = parser.parse_args()
    try:
        engine = LTCEngine(args.weights) if args.engine == "ltc" else DemoEngine()
    except (ImportError, OSError, RuntimeError, ValueError) as error:
        parser.exit(1, f"Cannot start LTC engine: {error}\nInstall .[ml] and check the checkpoint.\n")
    create_app(engine).run(host=args.host, port=args.port, debug=False)


if __name__ == "__main__":
    main()
