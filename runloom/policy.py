import re
from fnmatch import fnmatchcase
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

levels = ["Informational", "Low", "Medium", "High", "Critical"]


class Policy(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    protected: list[str] = [".github/workflows/*", ".git/hooks/*"]
    sensitive: list[str] = [
        ".env*",
        "*.pem",
        "*.key",
        "credentials*",
        "id_rsa*",
        "*.pfx",
    ]
    allowed: list[str] = ["*"]
    commands: list[str] = ["*chmod*", "*icacls*", "*sudo*"]
    destinations: list[str] = []
    threshold: Literal["Informational", "Low", "Medium", "High", "Critical"] = "Low"
    retention_days: int = Field(default=30, ge=1, le=3650)


def policy(path):
    return Policy.model_validate(
        yaml.safe_load(path.read_text("utf8")) if path.exists() else {}
    )


def matches(value, patterns):
    return any(fnmatchcase(value.lower(), p.lower()) for p in patterns)


secret = re.compile(
    r"(?i)(?:sk-[\w-]{10,}|gh[pousr]_[\w]{10,}|AKIA[A-Z0-9]{16}|-----BEGIN [A-Z ]*PRIVATE KEY|bearer\s+\S+|(?:api[_-]?key|token|password|secret)\s*[:=]\s*\S+|\b[a-z]{1,12}://[^/\s]+@)"
)


def clean(s):
    return re.sub(r"[\w-]{30,}|[^\x20-\x7e]", "…", secret.sub("[hidden]", str(s)))[:240]


# Each rule supplies severity, rationale, response and a confidence boundary.
rules = {
    "Sensitive path": (
        3,
        "The path may contain credentials.",
        "Review access and sharing permissions.",
        "Name match only. Reads are not audited.",
    ),
    "Credential indicator": (
        4,
        "A credential-like string could leak through logs or commits.",
        "Check locally and rotate if exposed.",
        "Pattern match, possibly a placeholder.",
    ),
    "Destructive command": (
        4,
        "Recursive removal or history changes can destroy work.",
        "Check the target and backups.",
        "Arguments do not prove success.",
    ),
    "Dependency install": (
        2,
        "New packages can execute install scripts.",
        "Verify provenance and review lock changes.",
        "Invocation only. Installation may fail.",
    ),
    "Destination match": (
        3,
        "A peer matched a configured watch pattern.",
        "Verify the remote endpoint.",
        "IP only, no payload or intent.",
    ),
    "Outside policy": (
        3,
        "A change fell outside the allowed path patterns.",
        "Check task scope and review the change.",
        "Only watched roots are visible.",
    ),
    "Authentication change": (
        3,
        "Login or trust settings may change.",
        "Review authorized identities.",
        "Filename heuristic only.",
    ),
    "Permission change": (
        2,
        "Access rights may have shifted.",
        "Compare permissions against the expected mode.",
        "Mode bits do not cover ACLs.",
    ),
    "Startup change": (
        3,
        "Future sessions could execute changed files.",
        "Inspect startup entries before use.",
        "Execution is unconfirmed.",
    ),
    "Protected path": (
        3,
        "Policy marks this location for review.",
        "Compare with trusted history.",
        "Other tools can write here.",
    ),
    "Command match": (
        1,
        "Command matched your policy.",
        "Verify the action was intended.",
        "Glob match on sampled arguments.",
    ),
}


def analyze(p, kind, value, credential=False, mode=False):
    found = []
    if credential or secret.search(value):
        found.append("Credential indicator")
    if kind in ("Created", "Modified", "Deleted", "Inventory"):
        name = value.split("/")[-1]
        if matches(name, p.sensitive) or matches(value, p.sensitive):
            found.append("Sensitive path")
        if matches(value, p.protected):
            found.append("Protected path")
        if not matches(value, p.allowed) or value.startswith("@external/"):
            found.append("Outside policy")
        if matches(
            name,
            [
                "authorized_keys",
                "sshd_config",
                ".npmrc",
                ".netrc",
                "passwd",
                "known_hosts",
            ],
        ):
            found.append("Authentication change")
        if matches(
            name, [".bashrc", ".zshrc", "profile.ps1", "*.service", "*.desktop"]
        ) or matches(value, ["*startup/*", ".git/hooks/*"]):
            found.append("Startup change")
        if mode:
            found.append("Permission change")
    if kind == "Command":
        if matches(value, p.commands):
            found.append("Command match")
        if re.search(
            r"(?i)\b(rm\s+-\w*r\w*|git reset --hard|remove-item .*?-recurse|rmdir /s)\b",
            value,
        ):
            found.append("Destructive command")
        if re.search(
            r"(?i)\b((npm|pnpm|pip3?|uv|yarn|bun|cargo)(\.exe|\.cmd)? (install|i|add|ci)|python -m pip install)\b",
            value,
        ):
            found.append("Dependency install")
        if any(
            matches(x.strip("\"'").replace("\\", "/").split("/")[-1], p.sensitive)
            for x in value.split()
        ):
            found.append("Sensitive path")
    if kind == "Connection" and matches(value, p.destinations):
        found.append("Destination match")
    return [
        {"title": t, "risk": levels[n], "why": w, "fix": f, "limit": l}
        for t in found
        for n, w, f, l in [rules[t]]
    ]
