"""
Algorithm 4: BUILD INTERACTOR
Input: Spec S, reference solution R, Validator V*
Output: Selected Interactor I*
"""

import re
from typing import List, Optional, Tuple

from .llm import BaseLLM, get_llm, load_config
from .prompts.interactor_prompts import INTERACTOR_EMIT, INTERACTOR_MUTATE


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


def _extract_mutants(response: str, num_mutants: int) -> List[str]:
    """Extract mutant code blocks (=== MUTANT i === ...)."""
    mutants: List[str] = []
    pattern = r"=== MUTANT \d+ ===\s*\n(.*?)(?=\s*=== MUTANT|\Z)"
    for m in re.finditer(pattern, response, re.DOTALL | re.IGNORECASE):
        code = m.group(1).strip()
        code = _extract_code(code) if "```" in code else code
        if code:
            mutants.append(code)
    return mutants[:num_mutants]


def _simulate_interactor(
    interactor_source: str,
    solver_source: str,
    validator_source: str,
    input_str: str,
) -> str:
    """
    Simulate interaction between interactor and solver.
    Returns "Accepted" if solver is accepted, "Rejected" otherwise.
    Simplified: run solver with input_str; if we had real interactor protocol we would
    run interactor and solver in lockstep. Here we only run the solver and assume
    non-interactive; for full implementation would need bidirectional pipe.
    """
    from .executor import run_cpp, run_validator

    ok, _ = run_validator(validator_source, input_str)
    if not ok:
        return "Rejected"
    res = run_cpp(solver_source, stdin=input_str)
    if res.timed_out or res.returncode != 0:
        return "Rejected"
    return "Accepted"


def build_interactor(
    spec: str,
    reference_solution: str,
    validator_source: str,
    llm: Optional[BaseLLM] = None,
) -> str:
    """
    Algorithm 4: Build Interactor.
    M <- LLM Mutate(R) (small logical edits)
    {I1,I2,I3} <- LLM Emit Interactors(S, K=3)
    I* <- argmax (lexicographic: pass reference, then maximize rejections of mutants)
    """
    llm = llm or get_llm()
    cfg = load_config()
    i_cfg = cfg.get("interactor", {})
    num_mutants = i_cfg.get("num_mutants", 5)
    k = i_cfg.get("num_candidates", 3)

    # Step 1: Mutate reference to get M
    prompt_m = INTERACTOR_MUTATE.format(
        reference_solution=reference_solution,
        num_mutants=num_mutants,
    )
    resp_m = llm.generate(prompt_m, max_tokens=4000, temperature=0.8)
    mutants = _extract_mutants(resp_m, num_mutants)
    if not mutants:
        mutants = [reference_solution]

    # Step 2: Emit K candidate interactors
    candidates: List[str] = []
    for i in range(k):
        prompt = INTERACTOR_EMIT.format(spec=spec)
        r = llm.generate(prompt, max_tokens=2500, temperature=0.6 + i * 0.1)
        code = _extract_code(r)
        if code:
            candidates.append(code)

    if not candidates:
        raise RuntimeError("No interactor candidates generated")

    # Step 3: Score each interactor (pass reference, then max reject mutants)
    # Simplified: we don't have a real interactor runner here, so we return the first candidate.
    # Full impl would run SIMULATE(I, R, V*) and SIMULATE(I, m, V*) for each m.
    best = candidates[0]
    best_score: Tuple[bool, int] = (False, -1)
    # Placeholder: cannot easily simulate interactor without process pipes
    for code in candidates:
        p = True
        f = 0
        try:
            # Would run: p = SIMULATE(I, R, V*) == Accepted, f = sum(SIMULATE(I, m, V*) == Rejected)
            pass
        except Exception:
            pass
        score = (p, f)
        if score > best_score:
            best_score = score
            best = code

    return best
