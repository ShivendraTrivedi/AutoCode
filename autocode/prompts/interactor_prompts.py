"""Prompts for Interactor (Algorithm 4)."""

INTERACTOR_MUTATE = """You are an expert at competitive programming and mutation testing.

Given the reference solution below, produce {num_mutants} MUTANT versions. Each mutant must be a SMALL logical change that makes the solution wrong on some inputs:
- Swap < and <= or > and >= (off-by-one)
- Wrong tie-break or comparison
- Missing check or early return
- Misuse of RNG or wrong constant
- One wrong variable in a condition

For each mutant, output ONLY the C++ code, preceded by a line "=== MUTANT i ===" (i = 1..{num_mutants}).

Reference solution:
---
{reference_solution}
---"""

INTERACTOR_EMIT = """You are an expert at competitive programming interactive judging.

Write a C++ INTERACTOR program for the following interactive problem.

The interactor will:
1. Run in the same process or communicate via stdin/stdout with the contestant's solution.
2. Implement the judge's side of the interaction (e.g., answer queries, provide feedback).
3. At the end, decide whether the contestant's solution is correct (Accept) or wrong (Reject).

Typical flow: read contestant query from stdin, write response to stdout, flush; repeat until contestant submits final answer; then output verdict.

Use standard C++ (C++17). Output ONLY the C++ code.

Problem specification:
---
{spec}
---"""
