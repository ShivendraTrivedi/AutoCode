"""
Sandbox executor for running validators, solutions, checkers, and interactors.
"""

import os
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

from .llm import load_config


@dataclass
class RunResult:
    """Result of running a program."""
    stdout: str
    stderr: str
    returncode: int
    timed_out: bool
    wall_time_sec: float


def _get_limits() -> Tuple[float, int]:
    cfg = load_config()
    exec_cfg = cfg.get("executor", {})
    timeout = float(exec_cfg.get("timeout_sec", 5))
    memory_mb = int(exec_cfg.get("memory_limit_mb", 512))
    return timeout, memory_mb


def run_cpp(
    source: str,
    stdin: Optional[str] = None,
    *,
    timeout_sec: Optional[float] = None,
    cwd: Optional[str] = None,
) -> RunResult:
    """
    Compile and run C++ source. stdin is fed to the process.
    Uses temp dir for .cpp and executable; returns RunResult.
    """
    default_timeout, _ = _get_limits()
    timeout = timeout_sec if timeout_sec is not None else default_timeout
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        src_file = tmp_path / "main.cpp"
        src_file.write_text(source, encoding="utf-8")
        exe_file = tmp_path / "main"
        compile_cmd = ["g++", "-std=c++17", "-O2", "-o", str(exe_file), str(src_file)]
        try:
            subprocess.run(
                compile_cmd,
                capture_output=True,
                text=True,
                timeout=30,
                cwd=cwd,
            )
        except subprocess.TimeoutExpired:
            return RunResult("", "Compilation timeout", -1, True, 0.0)
        if not exe_file.exists():
            return RunResult("", "Compilation failed", -1, False, 0.0)
        try:
            proc = subprocess.run(
                [str(exe_file)],
                input=stdin or "",
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=cwd,
            )
            return RunResult(
                proc.stdout or "",
                proc.stderr or "",
                proc.returncode,
                False,
                timeout,
            )
        except subprocess.TimeoutExpired:
            return RunResult("", "", -1, True, timeout)


def run_cpp_multi(
    source: str,
    list_of_stdin: List[str],
    *,
    timeout_sec: Optional[float] = None,
    cwd: Optional[str] = None,
) -> List[RunResult]:
    """
    Compile C++ source once, then run on each stdin in list_of_stdin.
    Much faster than calling run_cpp repeatedly when running the same binary on many inputs.
    """
    default_timeout, _ = _get_limits()
    timeout = timeout_sec if timeout_sec is not None else default_timeout
    results: List[RunResult] = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        src_file = tmp_path / "main.cpp"
        src_file.write_text(source, encoding="utf-8")
        exe_file = tmp_path / "main"
        compile_cmd = ["g++", "-std=c++17", "-O2", "-o", str(exe_file), str(src_file)]
        try:
            subprocess.run(
                compile_cmd,
                capture_output=True,
                text=True,
                timeout=30,
                cwd=cwd,
            )
        except subprocess.TimeoutExpired:
            return [RunResult("", "Compilation timeout", -1, True, 0.0)] * len(list_of_stdin)
        if not exe_file.exists():
            return [RunResult("", "Compilation failed", -1, False, 0.0)] * len(list_of_stdin)
        for stdin in list_of_stdin:
            try:
                proc = subprocess.run(
                    [str(exe_file)],
                    input=stdin or "",
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                    cwd=cwd,
                )
                results.append(RunResult(
                    proc.stdout or "",
                    proc.stderr or "",
                    proc.returncode,
                    False,
                    timeout,
                ))
            except subprocess.TimeoutExpired:
                results.append(RunResult("", "", -1, True, timeout))
    return results


def run_cpp_with_files(
    source: str,
    input_content: str,
    output_path: str,
    answer_path: str,
    *,
    timeout_sec: Optional[float] = None,
) -> RunResult:
    """
    Run checker-style C++ program that reads input.txt, output.txt, answer.txt
    from current directory. Writes input_content to input_path, then runs;
    caller should write contestant output and answer to output_path, answer_path
    before calling if needed. Here we only set input and run; checker reads
    input.txt, output.txt, answer.txt.
    """
    default_timeout, _ = _get_limits()
    timeout = timeout_sec if timeout_sec is not None else default_timeout
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        src_file = tmp_path / "checker.cpp"
        src_file.write_text(source, encoding="utf-8")
        (tmp_path / "input.txt").write_text(input_content, encoding="utf-8")
        (tmp_path / "output.txt").write_text("", encoding="utf-8")
        (tmp_path / "answer.txt").write_text("", encoding="utf-8")
        exe_file = tmp_path / "checker"
        subprocess.run(
            ["g++", "-std=c++17", "-O2", "-o", str(exe_file), str(src_file)],
            capture_output=True,
            timeout=30,
            cwd=str(tmp_path),
        )
        if not exe_file.exists():
            return RunResult("", "Checker compile failed", -1, False, 0.0)
        try:
            proc = subprocess.run(
                [str(exe_file)],
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=str(tmp_path),
            )
            return RunResult(
                proc.stdout or "",
                proc.stderr or "",
                proc.returncode,
                False,
                timeout,
            )
        except subprocess.TimeoutExpired:
            return RunResult("", "", -1, True, timeout)


def run_validator(validator_source: str, input_str: str) -> Tuple[bool, RunResult]:
    """
    Run validator C++ program on input_str (stdin).
    Returns (is_valid, result). Valid means returncode == 0 and not timed out.
    """
    res = run_cpp(validator_source, stdin=input_str)
    is_valid = res.returncode == 0 and not res.timed_out
    return is_valid, res


def run_solution(
    solution_source: str,
    input_str: str,
    *,
    timeout_sec: Optional[float] = None,
) -> RunResult:
    """Run reference or brute-force solution on input; returns stdout/stderr/verdict."""
    return run_cpp(solution_source, stdin=input_str, timeout_sec=timeout_sec)


def run_solution_multi(
    solution_source: str,
    list_of_inputs: List[str],
    *,
    timeout_sec: Optional[float] = None,
) -> List[RunResult]:
    """Compile once, run on many inputs. Use for dual-verification to avoid repeated compiles."""
    return run_cpp_multi(solution_source, list_of_inputs, timeout_sec=timeout_sec)
