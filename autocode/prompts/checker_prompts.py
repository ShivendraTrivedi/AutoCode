"""Prompts for Checker (Algorithm 3)."""

CHECKER_SCENARIOS = """You are an expert at competitive programming judging.

For the problem below, generate 40 checker evaluation scenarios.

Each scenario has:
- input: a valid input (satisfies problem constraints)
- contestant_out: an output that might be correct or wrong (e.g., correct answer, wrong answer, wrong format)
- ref_out: the correct output from the reference solution
- verdict: either "AC" (Accepted) or "WA" (Wrong Answer)

Include a mix: roughly 20 AC and 20 WA scenarios. For WA, contestant_out should be plausible but wrong (off-by-one, wrong format, etc.).

Format each scenario as:
=== SCENARIO i ===
INPUT:
<full input>
CONTESTANT_OUTPUT:
<contestant output>
REF_OUTPUT:
<reference output>
VERDICT: AC or WA

Problem specification:
---
{spec}
---

Reference solution (for correctness; ref_out should match running this on INPUT):
---
{reference_solution}
---"""

CHECKER_EMIT = """You are an expert at competitive programming infrastructure.

Write a C++ CHECKER program for the following problem.

The checker will be run with three files in the current directory:
- input.txt: problem input
- output.txt: contestant's output
- answer.txt: reference (correct) output

The checker must:
1. Read input.txt, output.txt, answer.txt.
2. Validate contestant output (format, correctness). For multiple correct answers, verify validity; for floating-point, use tolerance (e.g., 1e-6).
3. Print to stdout exactly "AC" if correct, "WA" if wrong, then newline.
4. Exit with 0.

Use standard C++ (C++17). Output ONLY the C++ code.

Problem specification:
---
{spec}
---"""
