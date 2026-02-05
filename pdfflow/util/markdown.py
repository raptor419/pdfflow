\
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Union

@dataclass
class MdHeading:
    level: int
    text: str

@dataclass
class MdParagraph:
    text: str

@dataclass
class MdList:
    items: List[str]

@dataclass
class MdCodeBlock:
    code: str

MdBlock = Union[MdHeading, MdParagraph, MdList, MdCodeBlock]

_inline_rules = [
    (re.compile(r"`([^`]+)`"), r"<font face=\"Courier\">\1</font>"),
    (re.compile(r"\*\*([^\*]+)\*\*"), r"<b>\1</b>"),
    (re.compile(r"\*([^\*]+)\*"), r"<i>\1</i>"),
]

def _inline_to_rl(text: str) -> str:
    out = text
    for pat, rep in _inline_rules:
        out = pat.sub(rep, out)
    out = out.replace("\n", "<br/>")
    return out

def parse_markdown(md: str) -> List[MdBlock]:
    md = md.replace("\r\n", "\n").rstrip() + "\n"
    lines = md.split("\n")

    blocks: List[MdBlock] = []
    i = 0
    para_buf: List[str] = []

    def flush_paragraph():
        nonlocal para_buf
        if not para_buf:
            return
        text = "\n".join(para_buf).strip()
        if text:
            blocks.append(MdParagraph(_inline_to_rl(text)))
        para_buf = []

    while i < len(lines):
        line = lines[i]

        if line.strip().startswith("```"):
            flush_paragraph()
            i += 1
            code_lines = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i < len(lines) and lines[i].strip().startswith("```"):
                i += 1
            blocks.append(MdCodeBlock("\n".join(code_lines)))
            continue

        if line.strip() == "":
            flush_paragraph()
            i += 1
            continue

        m = re.match(r"^(#{1,3})\s+(.*)$", line)
        if m:
            flush_paragraph()
            blocks.append(MdHeading(level=len(m.group(1)), text=_inline_to_rl(m.group(2).strip())))
            i += 1
            continue

        if re.match(r"^\s*([-*])\s+.+$", line):
            flush_paragraph()
            items = []
            while i < len(lines) and re.match(r"^\s*([-*])\s+.+$", lines[i]):
                item_text = re.sub(r"^\s*([-*])\s+", "", lines[i]).strip()
                items.append(_inline_to_rl(item_text))
                i += 1
            blocks.append(MdList(items=items))
            continue

        para_buf.append(line)
        i += 1

    flush_paragraph()
    return blocks
