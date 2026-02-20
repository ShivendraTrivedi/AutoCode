"""
Translate C++ reference solution to C#, Java, PHP, Python3, Swift after dual verification.
"""

import re
from typing import Dict, Optional

from .llm import BaseLLM, get_llm
from .prompts.translate_prompts import LANGUAGE_SPECS, TRANSLATE_TEMPLATE


def _extract_code(response: str, lang: str) -> str:
    markers = {
        "csharp": ["```csharp", "```cs", "```c#"],
        "java": ["```java"],
        "php": ["```php"],
        "python3": ["```python", "```py"],
        "swift": ["```swift"],
    }
    for m in markers.get(lang, []) + ["```"]:
        if m in response:
            start = response.find(m) + len(m)
            if m == "```":
                start = response.find("```") + 3
            end = response.find("```", start)
            if end == -1:
                end = len(response)
            return response[start:end].strip()
    return response.strip()


def translate_reference_solution(
    cpp_code: str,
    problem_summary: str,
    languages: Optional[list] = None,
    llm: Optional[BaseLLM] = None,
) -> Dict[str, str]:
    """
    Translate C++ reference solution to C#, Java, PHP, Python3, Swift.
    Returns dict: lang -> source code.
    """
    llm = llm or get_llm()
    languages = languages or ["csharp", "java", "php", "python3", "swift"]
    result: Dict[str, str] = {"cpp": cpp_code}
    summary = (problem_summary or "")[:500]
    for lang in languages:
        if lang == "cpp":
            continue
        spec = LANGUAGE_SPECS.get(lang, lang)
        prompt = TRANSLATE_TEMPLATE.format(
            language=spec,
            cpp_code=cpp_code,
            summary=summary,
        )
        try:
            resp = llm.generate(prompt, max_tokens=2500, temperature=0.3)
            code = _extract_code(resp, lang)
            if code:
                result[lang] = code
        except Exception:
            result[lang] = ""
    return result
