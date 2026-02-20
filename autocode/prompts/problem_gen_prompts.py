"""Prompts for Problem Generation: topic + difficulty → one-call problem generation."""

# One-call: problem + solutions + validator + test cases + checker in a single response (full context)
PROBLEM_FROM_TOPIC_ONE_CALL = """You are an expert competitive programming problem setter. Generate ONE complete problem in a SINGLE response so that everything stays aligned (problem, solutions, validator, test cases, checker).

Generate a NEW competitive programming problem with the following requirements:

TOPIC: {topic}
DIFFICULTY: {difficulty} (Codeforces-style: Easy ~800-1200, Medium ~1200-1600, Hard ~1600+)

CRITICAL RULES:
- Match the requested DIFFICULTY with meaningful complexity:
  * EASY: Still non-trivial—should require at least a simple algorithmic idea (e.g., sorting + two pointers, prefix sums, or binary search), not just simulation of a one-line formula.
  * MEDIUM: Requires a clear algorithmic insight (e.g., DP on arrays/strings, binary search on answer, greedy with proof, or prefix/suffix techniques beyond the easy tier).
  * HARD: Demands advanced reasoning/optimization (e.g., segment tree/Fenwick, DP on trees/graphs, meet-in-the-middle, or a carefully justified greedy/interval strategy).
- Scalars: each on its own line. Arrays: the **entire array on ONE line, space-separated** (e.g. `a1 a2 a3 ...`). Do NOT put one array element per line.
- Reference and brute solutions: ALL logic in solve() / solveBrute(). The **main()** function is CRITICAL and MUST:
  (1) Read **every** parameter from stdin in the **exact order and format** specified in **Input Format** (e.g. first line → n, second line → k, next line → space-separated array of n integers). No extra or missing reads.
  (2) Call solve() (or solveBrute()) with those parameters.
  (3) Print the result to stdout in the **exact format** specified in **Output Format** (e.g. single integer, or space-separated on one line, or one value per line—match the problem description exactly).
- Problem statement must include: **Problem Statement**, **Function Description** (exactly: "Implement the solution in solve() function"), **Parameters**, **Input Format**, **Output Format**, **Constraints**.
- The **Problem Statement** MUST begin with 1–3 sentences of storyline or context (e.g. a scenario, situation, or character) before the technical task. Do not start with the task directly. Then state the task. If there are rules to solve the question, list them in bullet points under **Rules** or in the statement.

Output EVERYTHING below in this exact order. Use the section headers exactly so the parser can extract them.

=== PROBLEM TITLE ===
<short title for the problem, 2–6 words, e.g. "Sum of Two Numbers" or "Maximum Subarray Sum". Used as folder name.>

=== PROBLEM STATEMENT ===
**Problem Statement**
<Start with 1–3 sentences of storyline/context (scenario, situation, or character). Then the actual problem. If there are rules, add a **Rules** subsection with bullet points.>

**Function Description**
Implement the solution in solve() function

**Parameters**
<parameter descriptions>

**Input Format**
<each scalar on its own line; any array on ONE line, space-separated>

**Output Format**
<description>

**Constraints**
<all constraints with clear bounds (e.g. 1 ≤ n ≤ 10^5). Test cases must respect these.>

=== SAMPLE INPUT (in00) ===
<first sample input: same format as Input Format—scalars one per line, arrays space-separated on one line>

=== SAMPLE OUTPUT (out00) ===
<first sample output>

=== SAMPLE EXPLANATION (in00 -> out00) ===
- Bullet 1: ...
- Bullet 2: ...

=== REFERENCE SOLUTION (C++) ===
```cpp
// main() MUST: (1) Read all parameters from stdin in the exact order and format of Input Format
// (e.g. cin >> n; cin >> k; then read array of n elements as space-separated or per-line as specified).
// (2) Call solve(...) with those values. (3) Print the result exactly as in Output Format.
<complete C++ code: solve() has all logic; main() reads every input parameter in problem order/format, calls solve(), prints output in exact Output Format>
```

=== BRUTE-FORCE SOLUTION (C++) ===
```cpp
// main() MUST: same as reference—read all inputs in exact Input Format order, call solveBrute(), print in exact Output Format.
<complete C++ brute-force: solveBrute() has all logic; main() reads every input in same format as reference, calls solveBrute(), prints in exact Output Format>
```

=== VALIDATOR (C++) ===
```cpp
<C++ program that reads stdin and exits 0 if input satisfies all problem constraints, non-zero otherwise. No output on success.>
```

=== TEST INPUTS ===
MANDATORY: You MUST output exactly 10 additional test inputs: in01, in02, in03, in04, in05, in06, in07, in08, in09, in10. No fewer. Each MUST satisfy the problem constraints. Use difficulty tiers:

- in01, in02: EASY — small inputs (e.g. n=5, small arrays).
- in03, in04, in05: MEDIUM — moderate inputs (e.g. n=100, n=1000).
- in06, in07, in08, in09, in10: HARD — use values AT or NEAR the MAXIMUM limits in **Constraints** (e.g. n=100000 if n ≤ 10^5; arr[i] = 10^9 or -10^9 if applicable). No small inputs for in06–in10.

Use exactly these 10 headers (in01 through in10). Count them: you must have 10 INPUT sections.
=== INPUT in01 ===
<full input, one param per line>
=== INPUT in02 ===
<full input>
=== INPUT in03 ===
<full input>
=== INPUT in04 ===
<full input>
=== INPUT in05 ===
<full input>
=== INPUT in06 ===
<full input>
=== INPUT in07 ===
<full input>
=== INPUT in08 ===
<full input>
=== INPUT in09 ===
<full input>
=== INPUT in10 ===
<full input>

=== CHECKER (C++) ===
```cpp
<C++ program that reads input.txt, output.txt, answer.txt from current directory; prints "AC" or "WA" to stdout; exits 0.>
```

MANDATORY: Translate the C++ reference solution into the following 5 languages. You MUST output all 5 sections with complete, runnable code. Use the exact section headers below so the parser can extract them.

=== REFERENCE SOLUTION (C#) ===
```csharp
<complete C# solution: same logic as C++ reference, full code>
```

=== REFERENCE SOLUTION (Java) ===
```java
<complete Java solution: same logic as C++ reference, full code>
```

=== REFERENCE SOLUTION (PHP) ===
```php
<complete PHP solution: same logic as C++ reference, full code>
```

=== REFERENCE SOLUTION (Python3) ===
```python
<complete Python 3 solution: same logic as C++ reference, full code>
```

=== REFERENCE SOLUTION (Swift) ===
```swift
<complete Swift solution: same logic as C++ reference, full code>
```
"""


# Sample explanation only (for first test case)
SAMPLE_EXPLANATION_PROMPT = """Given this problem and the first test case (input -> output), write a short explanation in bullet points.

Do NOT explain how to solve the problem or the algorithm. Only show how to go from this specific input to this specific output (step by step).

Problem summary: {summary}

Input (in00):
{input}

Output (out00):
{output}

Reply with only bullet points, e.g.:
- First line gives n = ...
- So we have ...
- Therefore output is ...
"""


# Similarity / uniqueness score (1-5)
SIMILARITY_SCORE_PROMPT = """You are evaluating the uniqueness of a competitive programming problem.

Given the problem statement below, rate how UNIQUE/NOVEL it is compared to typical problems seen in contests (e.g. Codeforces, LeetCode). Avoid giving similar scores to very similar problems.

Score from 1 to 5:
- 1: Very common, template-style, seen many times
- 2: Somewhat common, small twist on standard
- 3: Moderate uniqueness, recognizable but has a distinct idea
- 4: Quite unique, creative setup or constraint
- 5: Very unique, novel idea or rarely seen combination

Reply with ONLY a single integer 1, 2, 3, 4, or 5.

Problem statement:
---
{statement}
---
"""
