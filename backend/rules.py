import re

_ATTACK_PATTERNS: list[tuple[str, re.Pattern, float]] = [
    ("sqli-union", re.compile(r"(?i)\bunion\b.*\bselect\b"), 0.99),
    ("sqli-select-from", re.compile(r"(?i)\bselect\b.*\bfrom\b"), 0.95),
    ("sqli-or-tautology", re.compile(r"(?i)\bor\b\s+\d+\s*=\s*\d+"), 0.95),
    ("sqli-or-eq", re.compile(r"(?i)'.*\bor\b.*'.*'.*="), 0.95),
    ("sqli-comment", re.compile(r"--"), 0.85),
    ("sqli-hash-comment", re.compile(r"#"), 0.80),
    ("sqli-exec", re.compile(r"(?i)\bexec\b.*\bxp_"), 0.99),
    ("xss-script", re.compile(r"(?i)<script[^>]*>"), 0.95),
    ("xss-onerror", re.compile(r"(?i)onerror\s*="), 0.90),
    ("xss-onload", re.compile(r"(?i)onload\s*="), 0.90),
    ("xss-javascript", re.compile(r"(?i)javascript\s*:"), 0.90),
    ("xss-alert", re.compile(r"(?i)alert\s*\("), 0.85),
    ("path-traversal", re.compile(r"\.\./"), 0.85),
    ("path-traversal-win", re.compile(r"\.\.\\"), 0.85),
    ("etc-passwd", re.compile(r"/etc/passwd"), 0.99),
    ("proc-env", re.compile(r"/proc/self/environ"), 0.99),
    ("cmd-injection", re.compile(r"(?i)[;&|`]\s*(cat|rm|wget|curl|bash|sh|python)\b"), 0.99),
]


def evaluate(uri: str) -> tuple[str, float]:
    score = 0.0

    for name, pattern, weight in _ATTACK_PATTERNS:
        if pattern.search(uri):
            score = max(score, weight)

    action = "block" if score >= 0.80 else "allow"
    return action, score
