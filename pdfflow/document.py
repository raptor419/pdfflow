from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Sequence, Tuple, Union, Any

from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.platypus import (
    BaseDocTemplate,
    PageTemplate,
    Frame,
    Paragraph,
    Spacer,
    Image,
    Table,
    TableStyle,
    PageBreak,
    FrameBreak,
    KeepInFrame,
    ListFlowable,
    ListItem,
    Preformatted,
    NextPageTemplate,
)

from .theme import Theme
from .layout import LayoutSpec
from .util.markdown import parse_markdown, MdHeading, MdParagraph, MdList, MdCodeBlock

_PAGE_SIZES = {"LETTER": letter, "A4": A4}


@dataclass
class PageSpec:
    size: Union[str, Tuple[float, float]] = "LETTER"
    margin: float = 36
    margin_top: Optional[float] = None
    margin_bottom: Optional[float] = None
    margin_left: Optional[float] = None
    margin_right: Optional[float] = None

    def resolve(self) -> Tuple[Tuple[float, float], float, float, float, float]:
        size = _PAGE_SIZES.get(self.size, self.size) if isinstance(self.size, str) else self.size
        m = self.margin
        ml = self.margin_left if self.margin_left is not None else m
        mr = self.margin_right if self.margin_right is not None else m
        mt = self.margin_top if self.margin_top is not None else m
        mb = self.margin_bottom if self.margin_bottom is not None else m
        return size, ml, mr, mt, mb


HeaderFooter = Union[str, Callable[[Any, "Document"], None]]


class _NumberedCanvasMixin:
    """Two-pass canvas to support templates like 'Page {page} of {pages}'."""

    def __init__(self, *args, **kwargs):
        from reportlab.pdfgen import canvas
        canvas.Canvas.__init__(self, *args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._num_pages = num_pages
            self.draw_page_number()
            super().showPage()
        super().save()

    def draw_page_number(self):
        pass


def _canvas_factory(doc: "Document"):
    from reportlab.pdfgen import canvas as rlcanvas

    class NumberedCanvas(_NumberedCanvasMixin, rlcanvas.Canvas):
        def draw_page_number(self):
            if doc._on_page is not None:
                doc._on_page(self, doc)

    return NumberedCanvas


class _PageNode:
    def __init__(self, template: str, region_buffers: Dict[str, List[Any]]):
        self.template = template
        self.region_buffers = region_buffers


class Document:
    """Streamlit-like PDF builder with minute layout control using templates+regions."""

    def __init__(
        self,
        output_path: str,
        page: PageSpec = PageSpec(),
        theme: Optional[Theme] = None,
        header: Optional[HeaderFooter] = None,
        footer: Optional[HeaderFooter] = "Page {page}",
        show_total_pages: bool = True,
    ):
        self.output_path = output_path
        self.page_spec = page
        self.theme = theme or Theme()
        self.styles = self.theme.styles()

        self._header = header
        self._footer = footer
        self._show_total_pages = show_total_pages
        self._on_page: Optional[Callable[[Any, "Document"], None]] = None
        self._build_on_page()

        self._templates: Dict[str, LayoutSpec] = {}
        self._template_order: Dict[str, List[str]] = {}

        self._pages: List[_PageNode] = []
        self._current_template: Optional[str] = None
        self._current_regions: Dict[str, List[Any]] = {}
        self._current_region: Optional[str] = None

    # -----------------------
    # Templates / Pages
    # -----------------------
    def add_template(self, name: str, layout: LayoutSpec):
        self._templates[name] = layout
        self._template_order[name] = list(layout.order)
        return self

    def page(self, template: str, default_region: Optional[str] = None):
        if template not in self._templates:
            raise ValueError(f"Unknown template '{template}'. Add it via add_template().")

        if self._current_template is not None:
            self._pages.append(_PageNode(self._current_template, self._current_regions))

        self._current_template = template
        self._current_regions = {r: [] for r in self._template_order[template]}
        self._current_region = default_region or self._template_order[template][0]
        return self

    def in_(self, region: str) -> "Document":
        if self._current_template is None:
            raise RuntimeError("Call doc.page(template=...) before writing content.")
        if region not in self._current_regions:
            raise ValueError(f"Unknown region '{region}' for template '{self._current_template}'.")
        self._current_region = region
        return self

    def region(self, region: str) -> "_RegionProxy":
        return _RegionProxy(self, region)

    def page_break(self):
        if self._current_template is None:
            raise RuntimeError("Call doc.page(template=...) before page_break().")
        self._pages.append(_PageNode(self._current_template, self._current_regions))
        tpl = self._current_template
        self._current_regions = {r: [] for r in self._template_order[tpl]}
        self._current_region = self._template_order[tpl][0]
        return self

    # -----------------------
    # Core add helper
    # -----------------------
    def _add(self, flowable):
        if self._current_template is None or self._current_region is None:
            raise RuntimeError("Call doc.page(template=...) before writing content.")
        self._current_regions[self._current_region].append(flowable)

    # -----------------------
    # Blocks
    # -----------------------
    def h1(self, text: str):
        self._add(Paragraph(text, self.styles["h1"])); return self

    def h2(self, text: str):
        self._add(Paragraph(text, self.styles["h2"])); return self

    def h3(self, text: str):
        self._add(Paragraph(text, self.styles["h3"])); return self

    def text(self, text: str, style: str = "p"):
        self._add(Paragraph(text, self.styles[style])); return self

    def spacer(self, height: float = 8):
        self._add(Spacer(1, height)); return self

    def image(self, path: str, width: Optional[float] = None, height: Optional[float] = None):
        img = Image(path)
        if width is not None or height is not None:
            img._restrictSize(width or 10_000, height or 10_000)
            if width is not None: img.drawWidth = width
            if height is not None: img.drawHeight = height
        self._add(img); self.spacer(6); return self

    def table(
        self,
        data: Sequence[Sequence[Any]],
        col_widths: Optional[Sequence[float]] = None,
        header_rows: int = 1,
        zebra: bool = True,
        title: Optional[str] = None,
    ):
        if title: self.h3(title)
        tbl = Table(data, colWidths=col_widths, hAlign="LEFT")
        ts = [
            ("FONTNAME", (0, 0), (-1, -1), self.theme.font),
            ("FONTSIZE", (0, 0), (-1, -1), self.theme.base_size),
            ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor(self.theme.text_color)),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor(self.theme.border_color)),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]
        if header_rows > 0:
            ts += [
                ("BACKGROUND", (0, 0), (-1, header_rows - 1), colors.HexColor(self.theme.header_bg)),
                ("FONTNAME", (0, 0), (-1, header_rows - 1), "Helvetica-Bold" if self.theme.font == "Helvetica" else self.theme.font),
            ]
        if zebra:
            for r in range(header_rows, len(data)):
                if (r - header_rows) % 2 == 0:
                    ts.append(("BACKGROUND", (0, r), (-1, r), colors.HexColor("#FBFBFB")))
        tbl.setStyle(TableStyle(ts))
        self._add(tbl); self.spacer(10); return self

    def markdown(self, md: str):
        blocks = parse_markdown(md)
        for b in blocks:
            if isinstance(b, MdHeading):
                (self.h1 if b.level == 1 else self.h2 if b.level == 2 else self.h3)(b.text)
            elif isinstance(b, MdParagraph):
                self.text(b.text)
            elif isinstance(b, MdList):
                items = [ListItem(Paragraph(it, self.styles["p"])) for it in b.items]
                self._add(ListFlowable(items, bulletType="bullet", leftIndent=18))
                self.spacer(8)
            elif isinstance(b, MdCodeBlock):
                self._add(Preformatted(b.code, self.styles["code"]))
                self.spacer(8)
        return self

    # -----------------------
    # Box / Section (card)
    # -----------------------
    class _BoxCtx:
        def __init__(self, doc: "Document", title: Optional[str], padding: int, bg: str):
            self.doc = doc
            self.title = title
            self.padding = padding
            self.bg = bg
            self._buf: List[Any] = []

        def __enter__(self):
            self._old_add = self.doc._add
            def _add_local(flowable):
                self._buf.append(flowable)
            self.doc._add = _add_local  # type: ignore
            if self.title:
                self._buf.append(Paragraph(self.title, self.doc.styles["h3"]))
            return self.doc

        def __exit__(self, exc_type, exc, tb):
            self.doc._add = self._old_add  # type: ignore
            kif = KeepInFrame(0, 10_000, self._buf, mode="shrink")
            box = Table([[kif]])
            box.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(self.bg)),
                ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor(self.doc.theme.border_color)),
                ("LEFTPADDING", (0, 0), (-1, -1), self.padding),
                ("RIGHTPADDING", (0, 0), (-1, -1), self.padding),
                ("TOPPADDING", (0, 0), (-1, -1), self.padding),
                ("BOTTOMPADDING", (0, 0), (-1, -1), self.padding),
            ]))
            self.doc._add(box)
            self.doc.spacer(10)
            return False

    def box(self, title: Optional[str] = None, padding: int = 10, bg: Optional[str] = None):
        return Document._BoxCtx(self, title=title, padding=padding, bg=bg or self.theme.card_bg)

    def section(self, title: Optional[str] = None, padding: int = 10, bg: Optional[str] = None):
        return self.box(title=title, padding=padding, bg=bg)

    # -----------------------
    # Header/footer
    # -----------------------
    def set_header(self, header: Optional[HeaderFooter]):
        self._header = header
        self._build_on_page()
        return self

    def set_footer(self, footer: Optional[HeaderFooter]):
        self._footer = footer
        self._build_on_page()
        return self

    def _build_on_page(self):
        def _draw_hf(canvas, docobj: "Document"):
            canvas.saveState()
            size, ml, mr, mt, mb = docobj.page_spec.resolve()
            _, page_h = size
            page = canvas.getPageNumber()
            pages = getattr(canvas, "_num_pages", None)

            def render(spec: HeaderFooter, y: float):
                if spec is None:
                    return
                if callable(spec):
                    spec(canvas, docobj)
                    return
                s = spec.replace("{page}", str(page))
                if "{pages}" in s:
                    s = s.replace("{pages}", str(pages) if pages is not None else "")
                canvas.setFont(docobj.theme.font, 9)
                canvas.setFillColor(colors.HexColor(docobj.theme.muted_color))
                canvas.drawString(ml, y, s)

            render(docobj._header, page_h - mt + 14)
            render(docobj._footer, mb - 24)
            canvas.restoreState()

        self._on_page = _draw_hf

    # -----------------------
    # Compile + Render
    # -----------------------
    def _compile_story(self) -> List[Any]:
        if self._current_template is not None:
            self._pages.append(_PageNode(self._current_template, self._current_regions))
            self._current_template = None

        story: List[Any] = []
        for pi, page in enumerate(self._pages):
            story.append(NextPageTemplate(page.template))
            order = self._template_order[page.template]
            for ri, region in enumerate(order):
                story.extend(page.region_buffers.get(region, []))
                if ri != len(order) - 1:
                    story.append(FrameBreak())
            if pi != len(self._pages) - 1:
                story.append(PageBreak())
        return story

    def save(self):
        size, ml, mr, mt, mb = self.page_spec.resolve()
        page_w, page_h = size

        templates: List[PageTemplate] = []
        for name, layout in self._templates.items():
            frames: List[Frame] = []
            for rname in layout.order:
                reg = layout.regions[rname]
                frames.append(Frame(reg.x, reg.y, reg.w, reg.h, id=f"{name}:{rname}", showBoundary=reg.show_boundary))
            templates.append(PageTemplate(id=name, frames=frames, onPage=lambda c, d: self._on_page(c, self)))

        if not templates:
            # default template
            x = ml; y = mb; w = page_w - ml - mr; h = page_h - mt - mb
            self.add_template("default", LayoutSpec.single_frame(x, y, w, h))
            self.page("default")
            reg = self._templates["default"].regions["main"]
            templates = [PageTemplate(
                id="default",
                frames=[Frame(reg.x, reg.y, reg.w, reg.h, id="default:main")],
                onPage=lambda c, d: self._on_page(c, self),
            )]

        doc = BaseDocTemplate(self.output_path, pagesize=size, pageTemplates=templates)
        story = self._compile_story()
        if self._show_total_pages:
            doc.build(story, canvasmaker=_canvas_factory(self))
        else:
            doc.build(story)


class _RegionProxy:
    def __init__(self, doc: Document, region: str):
        self.doc = doc
        self.region = region

    def _use(self):
        self.doc.in_(self.region)
        return self.doc

    def h1(self, t): return self._use().h1(t)
    def h2(self, t): return self._use().h2(t)
    def h3(self, t): return self._use().h3(t)
    def text(self, t, style="p"): return self._use().text(t, style=style)
    def spacer(self, h=8): return self._use().spacer(h)
    def image(self, p, width=None, height=None): return self._use().image(p, width=width, height=height)
    def table(self, data, **kw): return self._use().table(data, **kw)
    def markdown(self, md): return self._use().markdown(md)
    def box(self, *a, **kw): return self._use().box(*a, **kw)
    def section(self, *a, **kw): return self._use().section(*a, **kw)
