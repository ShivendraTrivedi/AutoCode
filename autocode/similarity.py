"""
Similarity / uniqueness score (1-5) for generated problems.
Higher = more unique; used to avoid similar questions from LLM.
"""

import re
from typing import Optional

from .llm import BaseLLM, get_llm
from .prompts.problem_gen_prompts import SIMILARITY_SCORE_PROMPT


def compute_similarity_score(statement: str, llm: Optional[BaseLLM] = None) -> int:
    """
    Return an integer 1-5: 1 = very common, 5 = very unique.
    """
    llm = llm or get_llm()
    prompt = SIMILARITY_SCORE_PROMPT.format(statement=(statement or "")[:3000])
    try:
        resp = llm.generate(prompt, max_tokens=10, temperature=0.3)
        digits = re.findall(r"[1-5]", resp.strip())
        if digits:
            return int(digits[0])
    except Exception:
        pass
    return 3  # default middle
