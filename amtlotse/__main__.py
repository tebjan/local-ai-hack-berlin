"""Start the loopback scaffold or write the target qualification receipt."""

import argparse
import json
import sys
import tempfile
from pathlib import Path

from .case import CaseStore
from .qualification import build_receipt
from .runtime import load_profile, runtime_status
from .web import AmtLotseServer


def _port(value):
    port = int(value)
    if not 0 <= port <= 65535:
        raise argparse.ArgumentTypeError("Port must be between 0 and 65535.")
    return port


def _serve(profile, port):
    with tempfile.TemporaryDirectory(prefix="amtlotse-") as directory:
        cases = CaseStore(Path(directory), runtime_status(profile))
        with AmtLotseServer(port, cases) as server:
            print(f"AmtLotse is running at {server.origin}", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
    return 0


def _write_receipt(path, receipt):
    path.parent.mkdir(parents=True, exist_ok=True)
    output = json.dumps(receipt, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False,
    ) as stream:
        temporary = Path(stream.name)
        stream.write(output)
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m amtlotse")
    commands = parser.add_subparsers(dest="command", required=True)
    serve = commands.add_parser("serve", help="Run the manual document review scaffold.")
    qualify = commands.add_parser("qualify-and-serve", help="Write a qualification receipt before serving.")
    for command in (serve, qualify):
        command.add_argument("--profile", type=Path, default=Path("config/target.json"))
        command.add_argument("--port", type=_port, default=8765)
    qualify.add_argument("--fixtures", type=Path, default=Path("fixtures/acceptance.json"))
    qualify.add_argument("--receipt", type=Path, default=Path("artifacts/qualification.json"))
    args = parser.parse_args(argv)
    try:
        profile = load_profile(args.profile)
        if args.command == "qualify-and-serve":
            fixtures = json.loads(args.fixtures.read_text(encoding="utf-8"))
            receipt = build_receipt(profile, fixtures)
            _write_receipt(args.receipt, receipt)
            print(f"{receipt['status']} — receipt written to {args.receipt}", flush=True)
            if receipt["status"] != "QUALIFIED":
                return 1
        return _serve(profile, args.port)
    except (OSError, ValueError) as error:
        print(f"AmtLotse: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
