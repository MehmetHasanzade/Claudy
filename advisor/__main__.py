"""CLI entry points.

    python -m advisor serve            # start the web UI on http://127.0.0.1:8000
    python -m advisor analyze          # run one analysis and print a summary (cron-friendly)
"""

import argparse
import json
import logging
import sys


def cmd_analyze() -> int:
    from . import engine

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    report = engine.run_analysis()
    analysis = report["analysis"]
    print(f"\n=== Claudy report {report['id']} (mode: {report['mode']}) ===\n")
    print(analysis["market_overview"], "\n")
    print("Top 5 picks:")
    for i, p in enumerate(analysis["top_picks"], 1):
        print(f" {i}. {p['ticker']:8s} {p['name']} — {p['conviction']} conviction, horizon {p['suggested_horizon']}")
        print(f"    {p['thesis']}")
    if analysis["portfolio_actions"]:
        print("\nPortfolio actions:")
        for a in analysis["portfolio_actions"]:
            print(f" - {a['ticker']:8s} {a['action'].upper():5s} — {a['rationale']}")
    print(f"\nFull report: data/reports/{report['id']}.json")
    return 0


def cmd_serve(host: str, port: int) -> int:
    import uvicorn

    uvicorn.run("advisor.web:app", host=host, port=port)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="advisor", description="Claudy — AI investment advisor")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("analyze", help="Run one analysis now and print the summary")
    serve = sub.add_parser("serve", help="Start the web UI")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    if args.command == "analyze":
        return cmd_analyze()
    return cmd_serve(args.host, args.port)


if __name__ == "__main__":
    sys.exit(main())
