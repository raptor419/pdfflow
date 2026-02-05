from __future__ import annotations

from dataclasses import dataclass
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.enums import TA_LEFT

@dataclass
class Theme:
    font: str = "Helvetica"
    mono_font: str = "Courier"
    base_size: int = 10
    text_color: str = "#111111"
    muted_color: str = "#666666"
    border_color: str = "#DDDDDD"
    card_bg: str = "#F7F7F7"
    header_bg: str = "#EFEFEF"
    h1_size: int = 20
    h2_size: int = 14
    h3_size: int = 12
    leading_factor: float = 1.35

    def styles(self):
        ss = getSampleStyleSheet()

        def ps(name, size, bold=False, color=None, spaceBefore=0, spaceAfter=6):
            face = self.font
            if bold and face == "Helvetica":
                face = "Helvetica-Bold"
            return ParagraphStyle(
                name=name,
                parent=ss["BodyText"],
                fontName=face,
                fontSize=size,
                leading=size * self.leading_factor,
                textColor=colors.HexColor(color or self.text_color),
                spaceBefore=spaceBefore,
                spaceAfter=spaceAfter,
                alignment=TA_LEFT,
            )

        return {
            "p": ps("p", self.base_size, spaceAfter=8),
            "muted": ps("muted", self.base_size, color=self.muted_color, spaceAfter=8),
            "h1": ps("h1", self.h1_size, bold=True, spaceBefore=8, spaceAfter=10),
            "h2": ps("h2", self.h2_size, bold=True, spaceBefore=10, spaceAfter=8),
            "h3": ps("h3", self.h3_size, bold=True, spaceBefore=8, spaceAfter=6),
            "code": ParagraphStyle(
                name="code",
                parent=ss["Code"],
                fontName=self.mono_font,
                fontSize=self.base_size,
                leading=self.base_size * self.leading_factor,
                spaceBefore=6,
                spaceAfter=8,
            ),
        }
