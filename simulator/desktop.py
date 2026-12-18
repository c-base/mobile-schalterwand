"""Entrypoint for the optional portable build, independent of Pi drivers."""
import argparse
from simulator.server import launch


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="UNTER DRUCK virtual board")
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    try:
        launch(args.port, not args.no_browser)
    except KeyboardInterrupt:
        pass
