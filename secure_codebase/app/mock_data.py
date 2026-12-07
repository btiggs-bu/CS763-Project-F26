# Tool: GitHub Copilot
# AI Contribution: 100%
# Verification: tests/test_security.py

THREADS: dict[int, dict[str, object]] = {
    1001: {
        "type": "course",
        "name": "CS763 Secure Software Development",
        "restriction": "restricted",
        "members": frozenset({"alice", "bob"}),
        "instructors": frozenset({"faculty-ada"}),
    },
    2001: {
        "type": "lab",
        "name": "Application Security Lab",
        "restriction": "restricted",
        "members": frozenset({"alice"}),
        "instructors": frozenset({"faculty-ada"}),
    },
    3001: {
        "type": "project",
        "name": "Public Research Project",
        "restriction": "open",
        "members": frozenset({"alice", "bob"}),
        "instructors": frozenset({"faculty-ada"}),
    },
    4001: {
        "type": "course",
        "name": "Restricted Faculty Review",
        "restriction": "closed",
        "members": frozenset(),
        "instructors": frozenset({"faculty-ada"}),
    },
}
