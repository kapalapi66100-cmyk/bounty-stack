#!/usr/bin/env python3
"""CVSS 3.1 base score from a vector string.

Usage:
    python3 cvss31.py AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:L/A:H

Prints the vector, the base score rounded up to one decimal as the spec requires,
the severity band and the impact/exploitability sub-scores. Use the printed
values verbatim in a report summary table; never estimate a band by feel.
"""

import math
import sys

WEIGHTS = {
    "AV": {"N": 0.85, "A": 0.62, "L": 0.55, "P": 0.20},
    "AC": {"L": 0.77, "H": 0.44},
    "PR": {"N": 0.85, "L": 0.62, "H": 0.27},
    "UI": {"N": 0.85, "R": 0.62},
    "CIA": {"H": 0.56, "L": 0.22, "N": 0.0},
}
PR_CHANGED = {"N": 0.85, "L": 0.68, "H": 0.50}
REQUIRED = {"AV", "AC", "PR", "UI", "S", "C", "I", "A"}


def cvss31(vector: str):
    parts = {}
    for chunk in vector.strip().split("/"):
        key, _, value = chunk.partition(":")
        parts[key.strip().upper()] = value.strip().upper()
    missing = REQUIRED - set(parts)
    if missing:
        raise SystemExit(f"missing metrics: {sorted(missing)}")
    scope = parts["S"]
    if scope not in ("U", "C"):
        raise SystemExit("S must be U or C")

    pr = (PR_CHANGED if scope == "C" else WEIGHTS["PR"])[parts["PR"]]
    iss = 1.0 - (
        (1.0 - WEIGHTS["CIA"][parts["C"]])
        * (1.0 - WEIGHTS["CIA"][parts["I"]])
        * (1.0 - WEIGHTS["CIA"][parts["A"]])
    )
    exploitability = (
        8.22
        * WEIGHTS["AV"][parts["AV"]]
        * WEIGHTS["AC"][parts["AC"]]
        * pr
        * WEIGHTS["UI"][parts["UI"]]
    )

    if scope == "U":
        impact = 6.42 * iss
        base = 0.0 if impact <= 0 else min(impact + exploitability, 10.0)
    else:
        impact = 7.52 * (iss - 0.029) - 3.25 * ((iss - 0.02) ** 15)
        base = 0.0 if impact <= 0 else min(1.08 * (impact + exploitability), 10.0)

    score = math.ceil(base * 10) / 10
    return score, iss, impact, exploitability


def band(score: float) -> str:
    if score == 0:
        return "None"
    if score < 4.0:
        return "Low"
    if score < 7.0:
        return "Medium"
    if score < 9.0:
        return "High"
    return "Critical"


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    vector = argv[1]
    score, iss, impact, exploitability = cvss31(vector)
    print(f"vector          : CVSS:3.1/{vector.strip().upper()}")
    print(f"base score      : {score} ({band(score)})")
    print(f"impact          : {impact:.2f}")
    print(f"exploitability  : {exploitability:.2f}")
    print(f"ISS             : {iss:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
