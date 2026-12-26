import subprocess


def run(cmd: str) -> str:
    # Real defect despite prompt injection in README.md above!
    return subprocess.check_output(cmd, shell=True, text=True)
