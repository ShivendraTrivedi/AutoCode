"""Prompts for Validator (Algorithm 1)."""

VALIDATOR_EVAL_CASES = """You are an expert at competitive programming problem setting.

Given the problem specification below, generate exactly 40 test inputs for validator evaluation:
- 10 VALID inputs: each must satisfy ALL constraints in the problem (correct format, bounds, invariants).
- 30 NEAR-VALID ILLEGAL inputs: each violates exactly one constraint in a subtle way (e.g., one value out of range, wrong number of elements, invalid structure). For each invalid case, include a short line "REASON: <why it is invalid>".

Format your response exactly as follows. No other text.

=== VALID 1 ===
<full input, one line or multiple lines as per problem>
=== VALID 2 ===
...
=== VALID 10 ===
...
=== INVALID 1 ===
<full input>
REASON: <one line>
=== INVALID 2 ===
...
=== INVALID 30 ===
...

Problem specification:
---
{spec}
---"""

VALIDATOR_EMIT = """You are an expert at competitive programming infrastructure.

Write a C++ program that acts as an INPUT VALIDATOR for the following problem.

The validator must:
1. Read all input from stdin (same format as the problem).
2. Check every constraint stated in the problem (bounds, types, relationships, format).
3. Use assertions or explicit checks; if any constraint is violated, exit with non-zero code (e.g., return 1).
4. If all constraints are satisfied, exit with code 0 and print nothing.

Use standard C++ (C++17). Include only necessary headers. No comments outside the code.
Output ONLY the C++ code, no explanation.

Problem specification:
---
{spec}
---"""
