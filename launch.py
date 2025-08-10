#!/usr/bin/env python3
import sys
import webbrowser
import time
import threading
import subprocess
import importlib.util


def open_browser(port):
    time.sleep(1.5)
    webbrowser.open(f"http://localhost:{port}")


def check_dependencies():
    required = ["fastapi", "uvicorn", "jinja2", "python-multipart"]
    for module in required:
        if importlib.util.find_spec(module) is None:
            return False
    return True


def install_dependencies():
    print("Installing dependencies...")
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "fastapi",
            "uvicorn",
            "jinja2",
            "python-multipart",
        ],
        check=True,
    )


def main():
    port = 8000
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            print(f"Invalid port: {sys.argv[1]}")
            sys.exit(1)

    if not check_dependencies():
        print("Missing dependencies detected.")
        response = input("Install required packages? (y/n): ")
        if response.lower() == "y":
            install_dependencies()
        else:
            print("Cannot run without dependencies.")
            sys.exit(1)

    print(f"Starting HTMX Todo App on http://localhost:{port}")
    print("Press Ctrl+C to stop the server")

    browser_thread = threading.Thread(target=open_browser, args=(port,))
    browser_thread.daemon = True
    browser_thread.start()

    from web_app import run_server

    run_server(port=port)


if __name__ == "__main__":
    main()
