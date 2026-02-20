"""Prompts for translating C++ reference solution to other languages."""

TRANSLATE_TEMPLATE = """Convert this C++ reference solution to {language}. Keep the exact same logic and structure.

RULES:
- Keep a single function that holds all logic: in C#/Java name it solve(), in Python/Swift/PHP use the same convention (e.g. def solve(...)).
- main() / Main() / __main__ should ONLY: read input (one parameter per line), call solve(), print output.
- Input: each parameter on a new line (no two parameters on same line).
- Output ONLY the complete source code, no explanations.

C++ reference solution:
```cpp
{cpp_code}
```

Problem summary (for context): {summary}

Provide the complete {language} code in a markdown code block."""

LANGUAGE_SPECS = {
    "csharp": "C# (.NET)",
    "java": "Java 17",
    "php": "PHP",
    "python3": "Python 3",
    "swift": "Swift",
}
