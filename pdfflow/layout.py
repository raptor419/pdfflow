from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

Number = float

@dataclass(frozen=True)
class Region:
    x: Number
    y: Number
    w: Number
    h: Number
    show_boundary: int = 0

@dataclass
class LayoutSpec:
    regions: Dict[str, Region]
    order: List[str]

    @staticmethod
    def single_frame(x: Number, y: Number, w: Number, h: Number) -> "LayoutSpec":
        return LayoutSpec(regions={"main": Region(x, y, w, h)}, order=["main"])

    @staticmethod
    def sidebar(x: Number, y: Number, w: Number, h: Number, sidebar_w: Number, gap: Number = 12) -> "LayoutSpec":
        return LayoutSpec(
            regions={
                "left": Region(x, y, sidebar_w, h),
                "main": Region(x + sidebar_w + gap, y, max(1, w - sidebar_w - gap), h),
            },
            order=["left", "main"],
        )

    @staticmethod
    def dashboard_2x2(x: Number, y: Number, w: Number, h: Number, top_h: Number = 140, gap: Number = 10) -> "LayoutSpec":
        top = Region(x, y + h - top_h, w, top_h)
        grid_h = h - top_h - gap
        cell_w = (w - gap) / 2
        cell_h = (grid_h - gap) / 2
        return LayoutSpec(
            regions={
                "top": top,
                "p11": Region(x, y + cell_h + gap, cell_w, cell_h),
                "p12": Region(x + cell_w + gap, y + cell_h + gap, cell_w, cell_h),
                "p21": Region(x, y, cell_w, cell_h),
                "p22": Region(x + cell_w + gap, y, cell_w, cell_h),
            },
            order=["top", "p11", "p12", "p21", "p22"],
        )
