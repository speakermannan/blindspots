#!/usr/bin/env python
"""
Blind Spot 2 - Quick Start Script

Usage:
    python run.py generate    # Generate synthetic data
    python run.py analytics   # Run analytics demo
    python run.py app         # Launch Streamlit app
    python run.py test        # Run tests
    python run.py all         # Generate data + launch app
"""

import sys
import os
import subprocess

# Ensure we're in the right directory
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def generate_data():
    """Generate synthetic data."""
    print("Generating synthetic data...")
    from data_gen.generator import generate_dataset, save_dataset
    players, decisions = generate_dataset(n_players=10000, n_days=90, seed=42)
    save_dataset(players, decisions)
    print("Done!")


def run_analytics():
    """Run analytics demo."""
    print("Running analytics demo...")
    subprocess.run([sys.executable, "-m", "analytics.engine"])


def run_app():
    """Launch Streamlit app."""
    print("Launching Streamlit app...")
    subprocess.run(["streamlit", "run", "app/main.py"])


def run_tests():
    """Run pytest."""
    print("Running tests...")
    subprocess.run([sys.executable, "-m", "pytest", "tests/", "-v"])


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return

    command = sys.argv[1].lower()

    if command == "generate":
        generate_data()
    elif command == "analytics":
        run_analytics()
    elif command == "app":
        run_app()
    elif command == "test":
        run_tests()
    elif command == "all":
        generate_data()
        run_app()
    else:
        print(f"Unknown command: {command}")
        print(__doc__)


if __name__ == "__main__":
    main()
