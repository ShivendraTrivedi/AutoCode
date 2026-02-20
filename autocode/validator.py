"""
Algorithm 1: BUILD VALIDATOR
Input: Problem spec S
Output: Selected Validator V*
"""

import re
from dataclasses import dataclass
from typing import List, Optional, Tuple

from .executor import run_validator
from .llm import BaseLLM, get_llm, load_config
from .prompts.validator_prompts import VALIDATOR_EMIT, VALIDATOR_EVAL_CASES


@dataclass
class EvalCase:
    """Single evaluation case for validator (input + expected valid/invalid)."""
    input_str: str
    label: bool  # True = valid, False = invalid


def _parse_eval_cases(llm_response: str) -> List[EvalCase]:
    """Parse LLM output into list of (input_str, label)."""
    cases: List[EvalCase] = []
    current: Optional[str] = None
    current_valid: Optional[bool] = None
    buf: List[str] = []
    for line in llm_response.split("\n"):
        line_strip = line.strip()
        if line_strip.startswith("=== VALID "):
            if current is not None and current_valid is not None:
                text = "\n".join(buf).strip()
                if text and not text.upper().startswith("REASON:"):
                    cases.append(EvalCase(text, current_valid))
            buf = []
            current = "valid"
            current_valid = True
        elif line_strip.startswith("=== INVALID "):
            if current is not None and current_valid is not None:
                text = "\n".join(buf).strip()
                if text:
                    # Remove REASON: line for the actual input
                    lines = text.split("\n")
                    input_lines = []
                    for L in lines:
                        if L.strip().upper().startswith("REASON:"):
                            break
                        input_lines.append(L)
                    inp = "\n".join(input_lines).strip()
                    if inp:
                        cases.append(EvalCase(inp, False))
            buf = []
            current = "invalid"
            current_valid = False
        else:
            buf.append(line)
    if buf and current_valid is not None:
        text = "\n".join(buf).strip()
        if text:
            lines = text.split("\n")
            input_lines = []
            for L in lines:
                if L.strip().upper().startswith("REASON:"):
                    break
                input_lines.append(L)
            inp = "\n".join(input_lines).strip()
            if inp:
                cases.append(EvalCase(inp, current_valid))
    return cases


def _extract_code(response: str) -> str:
    """Extract C++ code from markdown or raw response."""
    for marker in ["```cpp", "```c++", "```"]:
        if marker in response:
            start = response.find(marker)
            start += len("```") if marker == "```" else len(marker)
            if marker != "```":
                start = response.find(marker) + len(marker)
            end = response.find("```", start)
            if end == -1:
                end = len(response)
            return response[start:end].strip()
    return response.strip()


def build_validator(spec: str, llm: Optional[BaseLLM] = None) -> str:
    """
    Algorithm 1: Build Validator.
    E <- LLM Generate Eval Cases (40: 10 valid, 30 near-valid)
    {V1,V2,V3} <- LLM Emit Validators (K=3)
    V* <- argmax score(V) over eval cases
    """
    llm = llm or get_llm()
    cfg = load_config()
    v_cfg = cfg.get("validator", {})
    k = v_cfg.get("num_candidates", 3)

    # Step 1: Generate evaluation cases
    prompt = VALIDATOR_EVAL_CASES.format(spec=spec)
    eval_text = llm.generate(prompt, max_tokens=4000, temperature=0.8)
    eval_cases = _parse_eval_cases(eval_text)
    if len(eval_cases) < 5:
        # Fallback: use spec as single valid case for scoring
        eval_cases = [EvalCase(spec, True)]

    # Step 2: Emit K candidate validators
    candidates: List[str] = []
    for i in range(k):
        prompt = VALIDATOR_EMIT.format(spec=spec)
        resp = llm.generate(prompt, max_tokens=2000, temperature=0.6 + i * 0.1)
        code = _extract_code(resp)
        if code:
            candidates.append(code)

    if not candidates:
        raise RuntimeError("No validator candidates generated")

    # Step 3: Score each validator on eval cases
    best_code = candidates[0]
    best_score = -1
    for code in candidates:
        score = 0
        for c in eval_cases:
            valid, _ = run_validator(code, c.input_str)
            if valid == c.label:
                score += 1
        if score > best_score:
            best_score = score
            best_code = code

    return best_code
