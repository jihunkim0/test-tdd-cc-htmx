import argparse


def get_version():
    return "test-tdd-cc 0.2.0"


def list_commands():
    return ["init", "test", "watch", "coverage", "generate"]


def parse_args():
    parser = argparse.ArgumentParser(
        description="Test-TDD-CC: A Test-Driven Development helper"
    )
    parser.add_argument("--version", action="store_true", help="Show version")
    parser.add_argument("--list", action="store_true", help="List available commands")
    parser.add_argument("--verbose", action="store_true", help="Verbose output")
    return parser.parse_args()


def main():
    args = parse_args()

    if args.version:
        print(get_version())
        return 0

    if args.list:
        for cmd in list_commands():
            print(cmd)
        return 0

    print("Hello from test-tdd-cc!")
    return 0


if __name__ == "__main__":
    import sys

    sys.exit(main())
