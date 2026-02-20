"""
Algorithm 3: BUILD CHECKER
Input: Spec S, reference solution R, Validator V*
Output: Selected Checker C*
"""

import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

from .executor import run_cpp, run_cpp_with_files
from .llm import BaseLLM, get_llm, load_config
from .prompts.checker_prompts import CHECKER_EMIT, CHECKER_SCENARIOS


@dataclass
class CheckerScenario:
    input_str: str
    contestant_out: str
    ref_out: str
    verdict: str  # "AC" or "WA"


def _parse_checker_scenarios(response: str) -> List[CheckerScenario]:
    scenarios: List[CheckerScenario] = []
    blocks = re.split(r"=== SCENARIO \d+ ===", response, flags=re.IGNORECASE)
    for blk in blocks:
        blk = blk.strip()
        if not blk:
            continue
        inp = ref = cont = verdict = ""
        for part in re.split(r"\n(?=INPUT:|CONTESTANT_OUTPUT:|REF_OUTPUT:|VERDICT:)", blk):
            part = part.strip()
            if part.upper().startswith("INPUT:"):
                inp = part[6:].strip()
            elif part.upper().startswith("CONTESTANT_OUTPUT:"):
                cont = part[18:].strip()
            elif part.upper().startswith("REF_OUTPUT:"):
                ref = part[11:].strip()
            elif part.upper().startswith("VERDICT:"):
                v = part[8:].strip().upper()
                verdict = "AC" if "AC" in v else "WA"
        if inp and verdict:
            scenarios.append(CheckerScenario(inp, cont, ref, verdict))
    return scenarios


def _extract_code(response: str) -> str:
    for marker in ["```cpp", "```c++", "```"]:
        if marker in response:
            idx = response.find(marker)
            start = idx + (len("```") if marker == "```" else len(marker))
            end = response.find("```", start)
            if end == -1:
                end = len(response)
            return response[start:end].strip()
    return response.strip()


def _run_checker(checker_source: str, inp: str, contestant_out: str, ref_out: str) -> str:
    """Run checker with input.txt, output.txt, answer.txt; return AC or WA from stdout."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        (tmp_path / "input.txt").write_text(inp, encoding="utf-8")
        (tmp_path / "output.txt").write_text(contestant_out, encoding="utf-8")
        (tmp_path / "answer.txt").write_text(ref_out, encoding="utf-8")
        src = tmp_path / "c.cpp"
        src.write_text(checker_source, encoding="utf-8")
        exe = tmp_path / "c"
        __import__("subprocess").run(
            ["g++", "-std=c++17", "-O2", "-o", str(exe), str(src)],
            capture_output=True,
            timeout=30,
            cwd=str(tmp_path),
        )
        if not exe.exists():
            return "WA"
        proc = __import__("subprocess").run(
            [str(exe)],
            capture_output=True,
            text=True,
            timeout=5,
            cwd=str(tmp_path),
        )
        out = (proc.stdout or "").strip().upper()
        return "AC" if "AC" in out else "WA"


def build_checker(
    spec: str,
    reference_solution: str,
    validator_source: str,
    llm: Optional[BaseLLM] = None,
) -> str:
    """
    Algorithm 3: Build Checker.
    Q <- LLM Generate Checker Scenarios (40); filter by V*(input) = valid
    {C1,C2,C3} <- LLM Emit Checkers (K=3)
    C* <- argmax accuracy on Q
    """
    llm = llm or get_llm()
    cfg = load_config()
    c_cfg = cfg.get("checker", {})
    k = c_cfg.get("num_candidates", 3)

    from .executor import run_validator

    # Step 1: Generate checker scenarios
    prompt = CHECKER_SCENARIOS.format(spec=spec, reference_solution=reference_solution)
    resp = llm.generate(prompt, max_tokens=5000, temperature=0.8)
    scenarios = _parse_checker_scenarios(resp)
    # Ensure input validity
    valid_scenarios = []
    for q in scenarios:
        ok, _ = run_validator(validator_source, q.input_str)
        if ok:
            valid_scenarios.append(q)
    if not valid_scenarios:
        valid_scenarios = scenarios

    # Step 2: Emit K candidate checkers
    candidates: List[str] = []
    for i in range(k):
        prompt = CHECKER_EMIT.format(spec=spec)
        r = llm.generate(prompt, max_tokens=2000, temperature=0.6 + i * 0.1)
        code = _extract_code(r)
        if code:
            candidates.append(code)

    if not candidates:
        raise RuntimeError("No checker candidates generated")

    # Step 3: Select checker with best accuracy on scenarios
    best = candidates[0]
    best_acc = -1
    for code in candidates:
        correct = 0
        for q in valid_scenarios:
            verdict = _run_checker(code, q.input_str, q.contestant_out, q.ref_out)
            if verdict == q.verdict:
                correct += 1
        acc = correct / len(valid_scenarios) if valid_scenarios else 0
        if acc > best_acc:
            best_acc = acc
            best = code

    return best
