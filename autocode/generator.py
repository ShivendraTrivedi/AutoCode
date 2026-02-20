"""
Algorithm 2: BUILD GENERATOR SUITE
Input: Spec S, Validator V*
Output: Final test set T
"""

import hashlib
import re
from typing import List, Optional, Set

from .executor import run_validator
from .llm import BaseLLM, get_llm, load_config
from .prompts.generator_prompts import (
    GENERATOR_EXHAUSTIVE,
    GENERATOR_RANDOM_EXTREME,
    GENERATOR_TLE,
)


def _extract_inputs_from_response(text: str) -> List[str]:
    """Extract input blocks from LLM response (=== INPUT === ...)."""
    inputs: List[str] = []
    pattern = r"=== INPUT ===\s*\n(.*?)(?=\s*=== INPUT ===|\s*===|\Z)"
    for m in re.finditer(pattern, text, re.DOTALL):
        inp = m.group(1).strip()
        if inp:
            inputs.append(inp)
    if not inputs and text.strip():
        inputs = [text.strip()]
    return inputs


def _dedup_by_signature(inputs: List[str]) -> List[str]:
    """Deduplicate by normalized hash (strip + single newlines)."""
    seen: Set[str] = set()
    out: List[str] = []
    for inp in inputs:
        norm = "\n".join(line.strip() for line in inp.strip().split("\n"))
        h = hashlib.sha256(norm.encode()).hexdigest()
        if h not in seen:
            seen.add(h)
            out.append(inp)
    return out


def _filter_by_validator(inputs: List[str], validator_source: str) -> List[str]:
    """Keep only inputs that pass the validator."""
    valid: List[str] = []
    for inp in inputs:
        ok, _ = run_validator(validator_source, inp)
        if ok:
            valid.append(inp)
    return valid


def build_generator_suite(
    spec: str,
    validator_source: str,
    llm: Optional[BaseLLM] = None,
) -> List[str]:
    """
    Algorithm 2: Build Generator Suite.
    G1 <- ExhaustiveSmall(S), G2 <- RandomExtreme(S), G3 <- TLEInducing(S)
    U <- G1 ∪ G2 ∪ G3
    U <- { x in U : V*(x) = valid }
    U <- DedupBySignature(U)
    Optionally balance and sample to target size; return T.
    """
    llm = llm or get_llm()
    cfg = load_config()
    g_cfg = cfg.get("generator", {})
    max_n = g_cfg.get("exhaustive_max_n", 8)
    target_size = g_cfg.get("target_test_set_size", 50)

    # G1: Exhaustive small
    p1 = GENERATOR_EXHAUSTIVE.format(spec=spec, max_n=max_n)
    r1 = llm.generate(p1, max_tokens=3000, temperature=0.7)
    g1 = _extract_inputs_from_response(r1)

    # G2: Random extreme
    p2 = GENERATOR_RANDOM_EXTREME.format(spec=spec)
    r2 = llm.generate(p2, max_tokens=4000, temperature=0.9)
    g2 = _extract_inputs_from_response(r2)

    # G3: TLE-inducing
    p3 = GENERATOR_TLE.format(spec=spec)
    r3 = llm.generate(p3, max_tokens=3000, temperature=0.7)
    g3 = _extract_inputs_from_response(r3)

    u = g1 + g2 + g3
    u = _filter_by_validator(u, validator_source)
    u = _dedup_by_signature(u)

    # Sample to target size if over
    if len(u) > target_size:
        step = max(1, len(u) // target_size)
        u = [u[i] for i in range(0, len(u), step)][:target_size]
    return u
