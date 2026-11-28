"""Portable HTML/MathML presentation; mathematical values remain untouched."""

import base64
import binascii
from dataclasses import dataclass
from html import escape
from typing import Literal
from xml.etree import ElementTree

from lemma_math import MathError

from .version import HOST_VERSION

MAX_LATEX = 16384
MAX_MATHML = 256 * 1024
MAX_PREVIEW = 20000
_MATH_TAGS = frozenset(
    "math mrow mi mn mo mtext mfrac msup msub msubsup msqrt mroot mtable mtr mtd "
    "menclose mfenced mpadded mphantom mover munder munderover mmultiscripts "
    "mprescripts none mstyle ms mspace semantics annotation".split()
)
_MATH_ATTRIBUTES = frozenset(
    "display mathvariant stretchy fence separator accent accentunder lspace rspace "
    "linethickness rowspacing columnspacing rowalign columnalign columnspan rowspan "
    "width height depth voffset notation scriptlevel displaystyle mathsize maxsize "
    "minsize symmetric form encoding".split()
)


@dataclass(frozen=True, slots=True)
class DisplayOptions:
    """Cell-local host settings; none alter evaluation or numerical precision."""

    mode: Literal["auto", "text", "math"] = "auto"
    font_size: int = 18


def display_options(source: str) -> DisplayOptions | MathError:
    """Validate host comment directives before evaluating any line in a cell."""
    mode: Literal["auto", "text", "math"] = "auto"
    font_size = 18
    for line, text in enumerate(source.split("\n"), 1):
        if not text.strip().startswith("#%"):
            continue
        parts = text.strip()[2:].split()
        if len(parts) == 2 and parts[0] == "display":
            if parts[1] in {"auto", "text", "math", "latex"}:
                if parts[1] == "text":
                    mode = "text"
                elif parts[1] == "auto":
                    mode = "auto"
                else:
                    mode = "math"
                continue
        elif len(parts) == 2 and parts[0] == "font-size":
            if (
                len(parts[1]) == 2
                and parts[1].isascii()
                and parts[1].isdigit()
                and 12 <= int(parts[1]) <= 32
            ):
                font_size = int(parts[1])
                continue
        return MathError(
            "Invalid notebook display directive.",
            line,
            1,
            "Use #% display auto/text/math or #% font-size 12..32.",
        )
    return DisplayOptions(mode, font_size)


def _mathml(latex: str) -> str | None:
    """Convert bounded LaTeX and accept only passive MathML elements/attributes."""
    if len(latex) > MAX_LATEX:
        return None
    try:
        from latex2mathml.converter import convert

        converted: str = convert(latex, display="inline")
        if len(converted) > MAX_MATHML:
            return None
        root = ElementTree.fromstring(converted)
        for element in root.iter():
            if (
                not element.tag.startswith("{http://www.w3.org/1998/Math/MathML}")
                or element.tag.rsplit("}", 1)[-1] not in _MATH_TAGS
                or any(
                    attribute not in _MATH_ATTRIBUTES for attribute in element.attrib
                )
            ):
                return None
        return converted.replace("<math ", '<math displaystyle="true" ', 1)
    except Exception:
        # Optional converters and unsupported commands must not hide a valid value.
        return None


def _preview(text: str) -> str:
    suffix = "\n… Preview truncated; select plain-text output for the full value."
    return escape(text[:MAX_PREVIEW] + (suffix if len(text) > MAX_PREVIEW else ""))


def display_bundle(
    text: str,
    latex: str,
    kind: str,
    options: DisplayOptions = DisplayOptions(),
    *,
    name: str | None = None,
    image: str | None = None,
    function_source: str | None = None,
) -> dict[str, str]:
    """Build passive HTML plus exact text/LaTeX/PNG alternatives for frontends."""
    data = {"text/plain": text}
    if image is None and options.mode == "text":
        return data
    if image is not None:
        try:
            raw = base64.b64decode(image, validate=True)
            valid_image = len(raw) <= 8 * 1024 * 1024 and raw.startswith(
                b"\x89PNG\r\n\x1a\n"
            )
        except (ValueError, binascii.Error):
            valid_image = False
        if not valid_image:
            return data
        data["image/png"] = image
        body = (
            '<figure style="margin:0;max-width:960px">'
            f'<img class="lemma-plot" src="data:image/png;base64,{image}" '
            f'alt="{escape(text, quote=True)}" style="width:100%;height:auto;display:block">'
            f'<figcaption style="font-size:12px;opacity:.7;padding-top:4px">{_preview(text)}</figcaption>'
            "</figure>"
        )
    else:
        if latex:
            data["text/latex"] = "$$" + latex + "$$"
        styled_latex = latex
        if name and len(name) > 1 and name.isalpha() and latex.startswith(name + " = "):
            styled_latex = r"\mathrm{" + name + "}" + latex[len(name) :]
        mathml = (
            None
            if not latex or (options.mode == "auto" and kind == "function")
            else _mathml(styled_latex)
        )
        if mathml is not None:
            body = f'<div class="lemma-math" style="overflow-x:auto;padding:6px 0">{mathml}</div>'
        else:
            preview = (
                function_source if kind == "function" and function_source else text
            )
            body = (
                '<pre class="lemma-function" style="margin:0;white-space:pre-wrap;'
                f'overflow-wrap:anywhere;font-size:14px">{_preview(preview)}</pre>'
            )
    alternatives = (
        '<details class="lemma-text" style="font-size:12px;margin-top:6px">'
        '<summary style="cursor:pointer;opacity:.75">Text</summary>'
        f'<pre style="white-space:pre-wrap;overflow-wrap:anywhere">{_preview(text)}</pre></details>'
    )
    if image is None and latex:
        alternatives += (
            '<details style="font-size:12px"><summary style="cursor:pointer;opacity:.75">LaTeX</summary>'
            f'<pre style="white-space:pre-wrap;overflow-wrap:anywhere">{_preview(latex)}</pre></details>'
        )
    data["text/html"] = (
        f'<div class="lemma-output" data-lemma-host="{HOST_VERSION}" '
        f'title="Lemma notebook host {HOST_VERSION}" '
        'style="text-align:left;max-width:100%;box-sizing:border-box;'
        f"font-size:{options.font_size}px;line-height:1.5;padding:6px 10px;margin:2px 0;"
        "border-left:2px solid var(--vscode-textBlockQuote-border,#d0d7de);"
        'color:var(--vscode-editor-foreground,inherit)">'
        + body
        + alternatives
        + "</div>"
    )
    return data
