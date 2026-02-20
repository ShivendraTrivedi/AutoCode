# API calls per problem (end-to-end)

**1 problem = 1 API call** for everything: problem statement, reference C++, brute C++, validator, test inputs (10), checker, **translations (C#, Java, PHP, Python3, Swift)**. All generated in a single response so the model keeps full context and outputs stay aligned.

| Step | What | Calls |
|------|------|-------|
| 1 | Single call: problem + reference C++ + brute C++ + validator + test inputs + checker + C#/Java/PHP/Python3/Swift translations | **1** |
| 2 | Dual-verification (local: run ref + brute on tests) | 0 |

**Total: 1 API call** per problem (with or without translation).

If dual-verification fails, the job still used **1 API call** (no extra calls).
