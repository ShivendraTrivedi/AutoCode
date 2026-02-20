"""
Problem Generation (Section 5): dual-verification protocol.

Topic + difficulty -> new problem + reference (std.cpp) + brute-force (brute.cpp) in one call;
headings, solve(), in00/out00 naming, dual-verification, translation.
"""

import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

try:
    from openpyxl import load_workbook, Workbook
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False

from .checker import build_checker
from .executor import run_solution, run_solution_multi
from .generator import build_generator_suite
from .llm import BaseLLM, get_llm, load_config
from .prompts.problem_gen_prompts import PROBLEM_FROM_TOPIC_ONE_CALL
from .executor import run_validator
from .validator import build_validator
from .translate import translate_reference_solution


def _slugify(title: str, max_len: int = 60) -> str:
    """Convert problem title to a safe folder name: lowercase, spaces to underscores, strip invalid chars."""
    if not title or not title.strip():
        return "problem"
    s = title.strip().lower()
    s = re.sub(r"[^\w\s-]", "", s)
    s = re.sub(r"[-\s]+", "_", s).strip("_")
    return s[:max_len] if s else "problem"


def get_unique_problem_dir(out_base: Path, problem_title: str, used_slugs: Optional[set] = None) -> Tuple[Path, set]:
    """Return a unique directory path under out_base for this problem title. used_slugs is updated in place."""
    used = used_slugs if used_slugs is not None else set()
    slug = _slugify(problem_title)
    base_slug = slug
    counter = 0
    while slug in used:
        counter += 1
        slug = f"{base_slug}_{counter}"
    used.add(slug)
    return out_base / slug, used


@dataclass
class GeneratedProblem:
    """Result of problem generation."""
    statement: str
    input_format: str
    output_format: str
    constraints: str
    reference_solution: str
    brute_solution: str
    validator_source: str
    checker_source: str
    test_cases: List[str]
    accepted: bool  # dual-verification passed
    problem_title: str = ""  # short title for folder name (e.g. "Sum of Two Numbers")
    test_outputs: List[str] = field(default_factory=list)  # expected output per test (for out00.txt)
    sample_explanation: str = ""
    solutions_by_lang: Dict[str, str] = field(default_factory=dict)  # cpp, csharp, java, php, python3, swift


def _extract_code(response: str) -> str:
    for m in ["```cpp", "```c++", "```"]:
        if m in response:
            idx = response.find(m)
            start = idx + (len("```") if m == "```" else len(m))
            end = response.find("```", start)
            if end == -1:
                end = len(response)
            return response[start:end].strip()
    return response.strip()


def _extract_code_after_section(text: str, section_marker: str, code_markers: List[str]) -> str:
    """Find section_marker in text, then extract the first code block after it using code_markers."""
    if section_marker not in text:
        return ""
    rest = text.split(section_marker, 1)[1]
    for m in code_markers + ["```"]:
        if m in rest:
            idx = rest.find(m)
            start = idx + (len("```") if m == "```" else len(m))
            end = rest.find("```", start)
            if end == -1:
                end = len(rest)
            return rest[start:end].strip()
    return ""


def _parse_generated_problem(response: str) -> Tuple[str, str, str, str, str, str, str, str, str]:
    """Parse LLM output into spec, statement, input_format, output_format, constraints, sample_in, sample_out, ref_cpp, brute_cpp."""
    statement = ""
    input_format = ""
    output_format = ""
    constraints = ""
    sample_in = ""
    sample_out = ""
    ref_cpp = ""
    brute_cpp = ""

    sections = [
        ("=== PROBLEM STATEMENT ===", "statement"),
        ("=== INPUT FORMAT ===", "input_format"),
        ("=== OUTPUT FORMAT ===", "output_format"),
        ("=== CONSTRAINTS ===", "constraints"),
        ("=== SAMPLE INPUT ===", "sample_in"),
        ("=== SAMPLE OUTPUT ===", "sample_out"),
    ]
    ref_markers = ["=== REFERENCE SOLUTION (C++) ===", "=== REFERENCE SOLUTION ==="]
    brute_markers = ["=== BRUTE-FORCE SOLUTION (C++) ===", "=== BRUTE-FORCE SOLUTION ==="]

    text = response
    for header, name in sections:
        if header in text:
            end = len(text)
            for h in sections:
                if h[0] != header and h[0] in text:
                    idx = text.find(h[0], text.find(header) + 1)
                    if 0 <= idx < end:
                        end = idx
            for h in ref_markers + brute_markers:
                idx = text.find(h)
                if idx > text.find(header) and idx < end:
                    end = idx
            val = text.split(header, 1)[1][: end - text.find(header) - len(header)].strip()
            if name == "statement":
                statement = val
            elif name == "input_format":
                input_format = val
            elif name == "output_format":
                output_format = val
            elif name == "constraints":
                constraints = val
            elif name == "sample_in":
                sample_in = val
            elif name == "sample_out":
                sample_out = val

    for m in ref_markers:
        if m in text:
            rest = text.split(m, 1)[1]
            ref_cpp = _extract_code(rest)
            break
    for m in brute_markers:
        if m in text:
            rest = text.split(m, 1)[1]
            brute_cpp = _extract_code(rest)
            break

    spec = f"{statement}\n\nInput: {input_format}\n\nOutput: {output_format}\n\nConstraints: {constraints}"
    return spec, statement, input_format, output_format, constraints, sample_in, sample_out, ref_cpp, brute_cpp


# Section markers and code block markers for parsing translations from one-call response
_TRANSLATION_SECTIONS = [
    ("csharp", ["=== REFERENCE SOLUTION (C#) ===", "REFERENCE SOLUTION (C#)", "REFERENCE SOLUTION (CSharp)"], ["```csharp", "```cs", "```c#"]),
    ("java", ["=== REFERENCE SOLUTION (Java) ===", "REFERENCE SOLUTION (Java)"], ["```java"]),
    ("php", ["=== REFERENCE SOLUTION (PHP) ===", "REFERENCE SOLUTION (PHP)"], ["```php"]),
    ("python3", ["=== REFERENCE SOLUTION (Python3) ===", "REFERENCE SOLUTION (Python3)", "REFERENCE SOLUTION (Python)"], ["```python", "```py"]),
    ("swift", ["=== REFERENCE SOLUTION (Swift) ===", "REFERENCE SOLUTION (Swift)"], ["```swift"]),
]


def _parse_one_call_response(response: str) -> Tuple[
    str,                      # problem_title (for folder name)
    str, str, str, str, str,  # spec, statement, input_fmt, output_fmt, constraints
    str, str, str,            # sample_in, sample_out, sample_explanation
    str, str,                 # ref_cpp, brute_cpp
    str, str,                 # validator_source, checker_source
    List[str],                # test_inputs (in01..in10)
    Dict[str, str],           # solutions_by_lang (csharp, java, php, python3, swift only; cpp added by caller)
]:
    """Parse one-call LLM response: problem title, problem, ref, brute, validator, test inputs, checker, translations."""
    problem_title = ""
    for marker in ["=== PROBLEM TITLE ==="]:
        if marker in response:
            rest = response.split(marker, 1)[1]
            end = rest.find("===")
            problem_title = (rest[:end] if end >= 0 else rest).strip().split("\n")[0].strip()
            break
    # Reuse base parsing for problem + sample + ref + brute
    spec, statement, input_fmt, output_fmt, constraints, sample_in, sample_out, ref_cpp, brute_cpp = _parse_generated_problem(response)
    sample_explanation = ""
    for marker in ["=== SAMPLE EXPLANATION (in00 -> out00) ===", "=== SAMPLE EXPLANATION ==="]:
        if marker in response:
            rest = response.split(marker, 1)[1]
            end = rest.find("===")
            sample_explanation = (rest[:end] if end >= 0 else rest).strip()
            break

    validator_source = ""
    for marker in ["=== VALIDATOR (C++) ===", "=== VALIDATOR ==="]:
        if marker in response:
            rest = response.split(marker, 1)[1]
            validator_source = _extract_code(rest)
            break

    checker_source = ""
    for marker in ["=== CHECKER (C++) ===", "=== CHECKER ==="]:
        if marker in response:
            rest = response.split(marker, 1)[1]
            checker_source = _extract_code(rest)
            break

    test_inputs = []
    for m in re.finditer(r"=== INPUT in\d+ ===\s*\n(.*?)(?=\s*=== INPUT in|\s*=== CHECKER|\s*=== REFERENCE SOLUTION|\Z)", response, re.DOTALL):
        test_inputs.append(m.group(1).strip())
    test_inputs = test_inputs[:15]

    # Parse translations (C#, Java, PHP, Python3, Swift) from same response
    solutions_by_lang: Dict[str, str] = {}
    for lang, section_markers, code_markers in _TRANSLATION_SECTIONS:
        code = ""
        for section_marker in section_markers:
            code = _extract_code_after_section(response, section_marker, code_markers)
            if code:
                break
        if code:
            solutions_by_lang[lang] = code

    return (
        problem_title,
        spec, statement, input_fmt, output_fmt, constraints,
        sample_in, sample_out, sample_explanation,
        ref_cpp, brute_cpp,
        validator_source, checker_source,
        test_inputs,
        solutions_by_lang,
    )


def generate_problem_from_topic_one_call(
    topic: str,
    difficulty: str,
    llm: Optional[BaseLLM] = None,
    *,
    progress_callback: Optional[Callable[[str, float], None]] = None,
    do_translate: bool = True,
) -> Optional[GeneratedProblem]:
    """
    Generate one complete problem in a SINGLE API call. The model outputs problem statement,
    reference solution, brute solution, validator, test case inputs, checker, and translations
    in one response so everything stays contextually aligned.
    Dual-verification runs locally; temperature from config (default 0.85) encourages unique problems.
    """
    def log(msg: str, pct: float):
        if progress_callback:
            progress_callback(msg, pct)

    llm = llm or get_llm()
    cfg = load_config()
    p_cfg = cfg.get("problem_gen", {})
    brute_timeout = p_cfg.get("dual_verify_timeout_brute_sec", 10)

    log("Calling LLM (one call: problem + solutions + validator + tests + checker + translations)...", 0.05)
    prompt = PROBLEM_FROM_TOPIC_ONE_CALL.format(topic=topic, difficulty=difficulty)
    temperature = float(p_cfg.get("temperature", 0.85))
    response = llm.generate(prompt, max_tokens=32000, temperature=temperature)
    log("Parsing response (problem, reference, brute, validator, test inputs, checker, translations)...", 0.15)
    parsed = _parse_one_call_response(response)
    (
        problem_title,
        spec, statement, input_fmt, output_fmt, constraints,
        sample_in, _so, sample_explanation,
        ref_cpp, brute_cpp,
        validator_source, checker_source,
        test_inputs,
        parsed_translations,
    ) = parsed

    if not ref_cpp or not brute_cpp:
        log("Failed: no valid reference or brute solution in response.", 0.0)
        return None

    test_cases: List[str] = []
    if sample_in:
        test_cases.append(sample_in)
    test_cases.extend(test_inputs)
    if not test_cases:
        test_cases = [sample_in] if sample_in else []

    if not validator_source:
        log("No validator in response; building validator with extra call...", 0.1)
        validator_source = build_validator(spec, llm=llm)

    log("Dual-verification: compiling reference and brute, then running on all test cases...", 0.35)
    # Compile once, run on all tests (much faster than compiling per test)
    ref_results = run_solution_multi(ref_cpp, test_cases, timeout_sec=5)
    brute_results = run_solution_multi(brute_cpp, test_cases, timeout_sec=brute_timeout)
    test_outputs = [(r.stdout or "").strip() for r in ref_results]
    accepted = True
    fail_reason = ""
    for idx, (ref_res, brute_res) in enumerate(zip(ref_results, brute_results)):
        if brute_res.timed_out:
            continue
        if ref_res.timed_out:
            fail_reason = f"Reference solution timed out on test {idx}"
            accepted = False
            break
        if ref_res.returncode != 0:
            fail_reason = f"Reference solution failed (exit {ref_res.returncode}) on test {idx}"
            accepted = False
            break
        ref_out = (ref_res.stdout or "").strip()
        brute_out = (brute_res.stdout or "").strip()
        if ref_out != brute_out:
            fail_reason = f"Reference and brute outputs differ on test {idx}"
            accepted = False
            break
    if not accepted:
        log("Dual-verification failed." + (f" {fail_reason}" if fail_reason else ""), 0.5)
        return GeneratedProblem(
            statement=statement, input_format=input_fmt, output_format=output_fmt, constraints=constraints,
            reference_solution=ref_cpp, brute_solution=brute_cpp, validator_source=validator_source,
            checker_source=checker_source or "", test_cases=test_cases, accepted=False,
            problem_title=problem_title,
            test_outputs=test_outputs, sample_explanation=sample_explanation,
            solutions_by_lang={"cpp": ref_cpp},
        )

    # Translations: use parsed from one-call; if missing, fall back to separate API calls
    solutions_by_lang: Dict[str, str] = {"cpp": ref_cpp}
    if do_translate:
        if parsed_translations:
            solutions_by_lang = {**solutions_by_lang, **parsed_translations}
        else:
            log("Translations missing in response; calling API for C#, Java, PHP, Python3, Swift...", 0.9)
            solutions_by_lang = translate_reference_solution(ref_cpp, statement[:500], llm=llm)

    log("Problem complete; writing to disk next.", 1.0)
    return GeneratedProblem(
        statement=statement,
        input_format=input_fmt,
        output_format=output_fmt,
        constraints=constraints,
        reference_solution=ref_cpp,
        brute_solution=brute_cpp,
        validator_source=validator_source,
        checker_source=checker_source or "",
        test_cases=test_cases,
        accepted=True,
        problem_title=problem_title,
        test_outputs=test_outputs,
        sample_explanation=sample_explanation,
        solutions_by_lang=solutions_by_lang,
    )


def _update_master_excel(problem_title: str, problem_statement: str) -> None:
    """
    Append problem to master Excel sheet (problems_master.xlsx) at project root.
    If the file exists, loads it and appends the new problem (maintains all previous problems).
    If the file doesn't exist, creates it with headers.
    """
    if not OPENPYXL_AVAILABLE:
        return  # Silently skip if openpyxl not installed
    try:
        # Get project root (parent of autocode package)
        project_root = Path(__file__).resolve().parent.parent
        excel_path = project_root / "problems_master.xlsx"
        
        if excel_path.exists():
            # Load existing workbook and append to it (preserves all previous problems)
            wb = load_workbook(excel_path)
            ws = wb.active
            # Ensure headers exist (in case file was manually edited)
            if ws.max_row == 0 or (ws.max_row == 1 and ws.cell(1, 1).value != "Problem Name"):
                ws.append(["Problem Name", "Problem Statement"])
        else:
            # Create new workbook with headers
            wb = Workbook()
            ws = wb.active
            ws.append(["Problem Name", "Problem Statement"])
        
        # Append new row (adds after all existing problems)
        ws.append([problem_title, problem_statement])
        wb.save(excel_path)
    except Exception:
        pass  # Silently fail if Excel write fails


def write_generated_problem(problem: GeneratedProblem, out_dir: Path, *, update_master_sheet: bool = True) -> None:
    """Write problem to disk: statement, tests.zip, reference.*, etc.
    If update_master_sheet is True (default), append to problems_master.xlsx. Set False for dual-verification failed problems."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    
    if update_master_sheet:
        _update_master_excel(problem.problem_title or "Untitled Problem", problem.statement)
    # Statement with required headings
    statement_md = f"""# Problem Statement

{problem.statement}

---
*Function Description: Implement the solution in solve() function*
"""
    (out_dir / "statement.md").write_text(statement_md, encoding="utf-8")
    (out_dir / "reference.cpp").write_text(problem.reference_solution, encoding="utf-8")
    (out_dir / "brute.cpp").write_text(problem.brute_solution, encoding="utf-8")
    (out_dir / "validator.cpp").write_text(problem.validator_source, encoding="utf-8")
    if problem.checker_source:
        (out_dir / "checker.cpp").write_text(problem.checker_source, encoding="utf-8")
    # Test cases: only in tests.zip (no separate in/out files on disk)
    tests_zip = out_dir / "tests.zip"
    outputs = problem.test_outputs if problem.test_outputs else [""] * len(problem.test_cases)
    with zipfile.ZipFile(tests_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for i in range(len(problem.test_cases)):
            zf.writestr(f"in{i:02d}.txt", problem.test_cases[i])
            zf.writestr(f"out{i:02d}.txt", outputs[i] if i < len(outputs) else "")
    if problem.sample_explanation:
        (out_dir / "sample_explanation.md").write_text(problem.sample_explanation, encoding="utf-8")
    ext = {"csharp": "cs", "java": "java", "php": "php", "python3": "py", "swift": "swift"}
    for lang, code in (problem.solutions_by_lang or {}).items():
        if lang == "cpp":
            continue
        (out_dir / f"reference.{ext.get(lang, lang)}").write_text(code, encoding="utf-8")
