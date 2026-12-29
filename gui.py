import sys

if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        from desktop.selftest import run
        raise SystemExit(run())
    from desktop.ui.window import run
    raise SystemExit(run())
