#!/usr/bin/env python3
"""Convert legacy fenced formula blocks in Markdown to LaTeX display math."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


# Put multi-character sequences before their component characters.
UNICODE_TO_LATEX: list[tuple[str, str]] = [
    ("ₘₐₓ", r"_{\text{max}}"),
    ("ₘᵢₙ", r"_{\text{min}}"),
    ("ν̇", r"\dot{\nu}"),
    ("ν̈", r"\ddot{\nu}"),
    ("x̂", r"\hat{x}"),
    ("X̂", r"\hat{X}"),
    ("x̄", r"\bar{x}"),
    ("α", r"\alpha "),
    ("β", r"\beta "),
    ("γ", r"\gamma "),
    ("δ", r"\delta "),
    ("ε", r"\epsilon "),
    ("ζ", r"\zeta "),
    ("η", r"\eta "),
    ("θ", r"\theta "),
    ("ι", r"\iota "),
    ("κ", r"\kappa "),
    ("λ", r"\lambda "),
    ("μ", r"\mu "),
    ("ν", r"\nu "),
    ("ξ", r"\xi "),
    ("π", r"\pi "),
    ("ρ", r"\rho "),
    ("σ", r"\sigma "),
    ("τ", r"\tau "),
    ("υ", r"\upsilon "),
    ("φ", r"\phi "),
    ("χ", r"\chi "),
    ("ψ", r"\psi "),
    ("ω", r"\omega "),
    ("Γ", r"\Gamma "),
    ("Δ", r"\Delta "),
    ("∆", r"\Delta "),
    ("Θ", r"\Theta "),
    ("Λ", r"\Lambda "),
    ("Σ", r"\Sigma "),
    ("Φ", r"\Phi "),
    ("Ψ", r"\Psi "),
    ("Ω", r"\Omega "),
    ("⁻¹", r"^{-1}"),
    ("⁻²", r"^{-2}"),
    ("⁻³", r"^{-3}"),
    ("⁻ᵀ", r"^{-T}"),
    ("⁰", "^{0}"),
    ("¹", "^{1}"),
    ("²", "^{2}"),
    ("³", "^{3}"),
    ("⁴", "^{4}"),
    ("⁵", "^{5}"),
    ("⁶", "^{6}"),
    ("⁷", "^{7}"),
    ("⁸", "^{8}"),
    ("⁹", "^{9}"),
    ("⁺", "^{+}"),
    ("⁻", "^{-}"),
    ("ᵀ", "^{T}"),
    ("₀", "_{0}"),
    ("₁", "_{1}"),
    ("₂", "_{2}"),
    ("₃", "_{3}"),
    ("₄", "_{4}"),
    ("₅", "_{5}"),
    ("₆", "_{6}"),
    ("₇", "_{7}"),
    ("₈", "_{8}"),
    ("₉", "_{9}"),
    ("ₓ", "_{x}"),
    ("ₚ", "_{P}"),
    ("ₑ", "_{E}"),
    ("ₖ", "_{k}"),
    ("ₙ", "_{n}"),
    ("ₐ", "_{a}"),
    ("ₒ", "_{o}"),
    ("·", r"\cdot "),
    ("×", r"\times "),
    ("±", r"\pm "),
    ("∂", r"\partial "),
    ("∫", r"\int "),
    ("∑", r"\sum "),
    ("∞", r"\infty "),
    ("≠", r"\neq "),
    ("≤", r"\leq "),
    ("≥", r"\geq "),
    ("≈", r"\approx "),
    ("≡", r"\equiv "),
    ("→", r"\rightarrow "),
    ("←", r"\leftarrow "),
    ("⇒", r"\Rightarrow "),
    ("⟨", r"\langle "),
    ("⟩", r"\rangle "),
    ("∈", r"\in "),
    ("∀", r"\forall "),
    ("∃", r"\exists "),
    ("ℝ", r"\mathbb{R}"),
    ("…", r"\dots "),
    ("⋯", r"\cdots "),
    ("°", r"^{\circ}"),
]


def _unicode_to_latex(text: str) -> str:
    result = text
    for unicode_text, latex in UNICODE_TO_LATEX:
        result = result.replace(unicode_text, latex)
    return result


def _has_math_content(text: str) -> bool:
    if any(unicode_text in text for unicode_text, _ in UNICODE_TO_LATEX):
        return True
    signals = re.findall(
        r"[_^][a-zA-Z0-9{]|\\[a-zA-Z]+|[=+\-*/]|\b[a-zA-Z]_[a-zA-Z]",
        text,
    )
    return len(signals) >= 3


def process_markdown(text: str) -> str:
    """Convert explicit or confidently detected formula fences, preserving code."""
    lines = text.splitlines()
    output: list[str] = []
    index = 0

    while index < len(lines):
        opening = lines[index].strip()
        if not opening.startswith("```"):
            output.append(lines[index])
            index += 1
            continue

        language = opening[3:].strip().lower()
        closing = index + 1
        while closing < len(lines) and not lines[closing].strip().startswith("```"):
            closing += 1

        if closing == len(lines):
            output.extend(lines[index:])
            break

        content_lines = lines[index + 1 : closing]
        content = "\n".join(content_lines)
        explicit_math = language in {"math", "equation", "latex-math"}
        inferred_math = not language and _has_math_content(content)

        if explicit_math or inferred_math:
            output.extend(("$$", _unicode_to_latex(content), "$$"))
        else:
            output.extend(lines[index : closing + 1])

        index = closing + 1

    return "\n".join(output)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="将旧稿中的公式围栏转换为 LaTeX display math"
    )
    parser.add_argument("-i", "--input", required=True, help="输入 Markdown 路径")
    parser.add_argument("-o", "--output", required=True, help="输出 Markdown 路径")
    args = parser.parse_args(argv)

    input_path = Path(args.input).resolve()
    if not input_path.is_file():
        print(f"错误：找不到 {input_path}", file=sys.stderr)
        return 1

    output_path = Path(args.output).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        process_markdown(input_path.read_text(encoding="utf-8")),
        encoding="utf-8",
    )
    print(f"已写入: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
