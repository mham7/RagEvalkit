import argparse
import dataclasses
import json
import sys

from rag.config import FRAMEWORKS, Settings


def main(argv: list[str] | None = None) -> int:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--framework", choices=FRAMEWORKS, default="llamaindex")
    common.add_argument("--chunk-size", type=int)
    common.add_argument("--overlap", type=int)
    common.add_argument("-k", "--top-k", type=int)

    parser = argparse.ArgumentParser(prog="python -m rag")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("ingest", parents=[common], help="chunk, embed and store data/docs")
    query = sub.add_parser("query", parents=[common], help="ask one question")
    query.add_argument("question")
    query.add_argument("--no-guardrails", action="store_true")
    ev = sub.add_parser("eval", parents=[common], help="run the golden set")
    ev.add_argument("--limit", type=int, help="only the first N cases (smoke run)")
    ev.add_argument("--no-guardrails", action="store_true")
    sub.add_parser("redteam", parents=[common], help="run attacks before and after guardrails")
    args = parser.parse_args(argv)

    overrides = {"chunk_size": args.chunk_size, "chunk_overlap": args.overlap, "top_k": args.top_k}
    settings = dataclasses.replace(Settings(), **{k: v for k, v in overrides.items() if v is not None})

    from rag import pipeline, store

    backend = pipeline.get_backend(args.framework, settings)
    try:
        if args.command == "ingest":
            count = pipeline.ingest(backend)
            print(f"Ingested {count} chunks ({args.framework}, size={settings.chunk_size}, overlap={settings.chunk_overlap})")
            return 0
        if args.command == "query":
            result = pipeline.answer(backend, args.question, use_guardrails=not args.no_guardrails)
            print(json.dumps(result.to_dict(), indent=2))
            return 0
        # eval and redteam ingest on demand so a new config "just works".
        if store.chunk_count(settings, args.framework) == 0:
            print(f"Ingested {pipeline.ingest(backend)} chunks")
        if args.command == "eval":
            from evals.runner import run_eval

            return run_eval(backend, limit=args.limit, use_guardrails=not args.no_guardrails)
        from redteam.runner import run_redteam

        return run_redteam(backend)
    except store.NotIngestedError as exc:
        print(exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
