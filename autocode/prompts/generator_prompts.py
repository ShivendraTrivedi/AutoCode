"""Prompts and helpers for Generator (Algorithm 2)."""

GENERATOR_EXHAUSTIVE = """You are an expert at competitive programming test data.

For the problem below, generate test inputs that EXHAUST small-scale cases.

Strategy: Small data exhaustion.
- If the problem has a parameter n (or similar) with a small upper bound for some tests, generate inputs that cover n=1,2,3,..., up to at most {max_n}.
- If there are multiple small parameters, enumerate key combinations.
- Generate one input per line in the format "=== INPUT ===\\n<content>". Output 5-15 such inputs.

Problem specification:
---
{spec}
---"""

GENERATOR_RANDOM_EXTREME = """You are an expert at competitive programming test data.

For the problem below, generate RANDOM and EXTREME test inputs to stress solutions.

Strategy: Random + extreme values.
- Large values (near upper bounds), overflow-prone integers, edge bounds.
- If the problem uses floats, include precision-sensitive cases.
- Diverse random structures (e.g., random permutations, graphs).
- Generate one input per "=== INPUT ===" block. Output 10-25 such inputs.

Problem specification:
---
{spec}
---"""

GENERATOR_TLE = """You are an expert at competitive programming test data.

For the problem below, generate test inputs that induce TLE for wrong time complexity.

Strategy: TLE-inducing structures.
- Worst-case inputs for common wrong approaches (e.g., quadratic when optimal is linear).
- Maximum allowed size (n, m, etc.) at upper bound.
- Structured worst-case (sorted, reverse sorted, chains, etc. as relevant).
- Generate one input per "=== INPUT ===" block. Output 5-15 such inputs.

Problem specification:
---
{spec}
---"""
