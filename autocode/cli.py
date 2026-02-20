"""
CLI for AutoCode: test case generation and problem generation.
"""

import argparse
import sys
from pathlib import Path

from .checker import build_checker
from .generator import build_generator_suite
from .llm import get_llm
from .problem_gen import (
    generate_problem_from_topic_one_call,
    get_unique_problem_dir,
    write_generated_problem,
)
from .llm import load_config
from .validator import build_validator


def _read_spec(path: str) -> str:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Spec file not found: {path}")
    return p.read_text(encoding="utf-8")


def _read_solution(path: str) -> str:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Solution file not found: {path}")
    return p.read_text(encoding="utf-8")


def cmd_validator(args: argparse.Namespace) -> int:
    """Build validator only; write to file."""
    spec = _read_spec(args.spec)
    validator = build_validator(spec)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(validator, encoding="utf-8")
    print(f"Validator written to {out}", file=sys.stderr)
    return 0


def cmd_testcases(args: argparse.Namespace) -> int:
    """Full test case pipeline: Validator -> Generator -> Checker; write tests to output-dir."""
    spec = _read_spec(args.spec)
    reference = _read_solution(args.reference) if args.reference else ""
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    print("Building Validator...", file=sys.stderr)
    validator = build_validator(spec)
    (out_dir / "validator.cpp").write_text(validator, encoding="utf-8")

    print("Building Generator suite...", file=sys.stderr)
    test_cases = build_generator_suite(spec, validator)
    for i, inp in enumerate(test_cases):
        (out_dir / f"input_{i:04d}.txt").write_text(inp, encoding="utf-8")
    print(f"Wrote {len(test_cases)} test cases to {out_dir}", file=sys.stderr)

    if reference:
        print("Building Checker...", file=sys.stderr)
        checker = build_checker(spec, reference, validator)
        (out_dir / "checker.cpp").write_text(checker, encoding="utf-8")

    return 0


def _progress_cb(msg: str, pct: float) -> None:
    print(f"  [{int(pct * 100)}%] {msg}", file=sys.stderr)


def cmd_generate(args: argparse.Namespace) -> int:
    """Generate problems from topic + difficulty; write to output-dir (one folder per question, named by question title)."""
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    failed_dir = out_dir.parent / "ai_resilient_problems"
    quantity = max(1, min(10, int(args.quantity)))
    used_slugs = set()
    used_slugs_failed = set()
    for i in range(quantity):
        print(f"Generating problem {i + 1}/{quantity} (topic={args.topic}, difficulty={args.difficulty})...", file=sys.stderr)
        result = generate_problem_from_topic_one_call(
            topic=args.topic,
            difficulty=args.difficulty,
            progress_callback=_progress_cb,
            do_translate=True,
        )
        if result and result.accepted:
            sub, used_slugs = get_unique_problem_dir(out_dir, result.problem_title or "problem", used_slugs)
            write_generated_problem(result, sub)
            print(f"  Written to {sub}", file=sys.stderr)
        elif result:
            failed_dir.mkdir(parents=True, exist_ok=True)
            sub_failed, used_slugs_failed = get_unique_problem_dir(
                failed_dir, result.problem_title or "problem", used_slugs_failed
            )
            write_generated_problem(result, sub_failed, update_master_sheet=False)
            print(f"  Failed dual-verification; stored in {sub_failed}", file=sys.stderr)
        else:
            print("  Failed.", file=sys.stderr)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="AutoCode: Validator-Generator-Checker and Problem Generation")
    sub = parser.add_subparsers(dest="command", required=True)

    # validator
    p_val = sub.add_parser("validator", help="Build validator from problem spec")
    p_val.add_argument("--spec", required=True, help="Problem spec file (e.g. .md or .txt)")
    p_val.add_argument("--output", default="validator.cpp", help="Output validator .cpp path")
    p_val.set_defaults(func=cmd_validator)

    # testcases
    p_tc = sub.add_parser("testcases", help="Generate test cases (Validator + Generator + Checker)")
    p_tc.add_argument("--spec", required=True, help="Problem spec file")
    p_tc.add_argument("--reference", default=None, help="Reference solution .cpp (optional, for checker)")
    p_tc.add_argument("--output-dir", default="./tests", help="Output directory for tests and validator/checker")
    p_tc.set_defaults(func=cmd_testcases)

    # generate (topic + difficulty)
    p_gen = sub.add_parser("generate", help="Generate problems from topic + difficulty (UI-style)")
    p_gen.add_argument("--topic", required=True, help="Topic (e.g. Dynamic Programming, Array)")
    p_gen.add_argument("--difficulty", required=True, choices=["easy", "medium", "hard"], help="Difficulty")
    p_gen.add_argument("--quantity", default=1, type=int, help="Number of problems (1-10)")
    p_gen.add_argument("--output-dir", default="./generated", help="Output directory")
    p_gen.set_defaults(func=cmd_generate)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
