import math
import random

from pdfflow import Document, PageSpec, Theme, LayoutSpec, Region

def make_demo_image(path: str, label: str):
    import matplotlib.pyplot as plt
    xs = list(range(1, 21))
    ys = [math.sin(x / 3) + random.random() * 0.2 for x in xs]
    plt.figure(figsize=(4.2, 2.6))
    plt.plot(xs, ys)
    plt.title(label)
    plt.tight_layout()
    plt.savefig(path, dpi=140)
    plt.close()

def main():
    out_pdf = "demo_output.pdf"
    make_demo_image("roc.png", "ROC curve")
    make_demo_image("prc.png", "PRC curve")
    make_demo_image("corr.png", "Correlation heatmap")
    make_demo_image("box.png", "Metric boxplot")

    doc = Document(
        out_pdf,
        page=PageSpec(size="LETTER", margin=42),
        theme=Theme(),
        header="pdfflow regions demo — Page {page} of {pages}",
        footer="Footer: {page}/{pages}",
        show_total_pages=True,
    )

    # Content box based on margins
    size, ml, mr, mt, mb = doc.page_spec.resolve()
    page_w, page_h = size
    x = ml
    y = mb
    w = page_w - ml - mr
    h = page_h - mt - mb

    # Template: settings-like page (top bar + left + right)
    top_h = 90
    gap = 12
    col_w = (w - gap) / 2
    settings = LayoutSpec(
        regions={
            "top": Region(x, y + h - top_h, w, top_h),
            "left": Region(x, y, col_w, h - top_h - gap),
            "right": Region(x + col_w + gap, y, col_w, h - top_h - gap),
        },
        order=["top", "left", "right"],
    )

    dashboard = LayoutSpec.dashboard_2x2(x, y, w, h, top_h=160, gap=10)

    doc.add_template("settings", settings)
    doc.add_template("dashboard", dashboard)

    # Page 1
    doc.page("settings", default_region="top")

    doc.in_("top")
    with doc.box("STREAMLINE-like Report (demo)", padding=12):
        doc.markdown("""This page uses **named regions** instead of generic columns.

- top region (title bar)
- left region (box panels)
- right region (box panels)
""")

    doc.in_("left")
    with doc.box("General Pipeline Settings"):
        doc.table([
            ["Key", "Value"],
            ["cv_folds", "3"],
            ["primary_metric", "balanced_accuracy"],
            ["random_state", "42"],
        ])

    with doc.box("Modeling Settings"):
        doc.table([
            ["Key", "Value"],
            ["algorithms", "LR, RF, XGB"],
            ["calibration", "isotonic"],
            ["feature_selection", "on"],
        ])

    doc.in_("right")
    with doc.box("EDA / Processing"):
        doc.table([
            ["Key", "Value"],
            ["missingness", "median impute"],
            ["scaling", "standard"],
            ["one-hot", "enabled"],
        ])

    with doc.box("Target Settings"):
        doc.table([
            ["Key", "Value"],
            ["target_col", "outcome"],
            ["positive_label", "1"],
            ["class_balance", "0.37"],
        ])

    doc.page_break()

    # Page 2 dashboard
    doc.page("dashboard", default_region="top")

    doc.in_("top")
    with doc.box("Dataset and Model Prediction Summary", padding=10):
        doc.markdown("""**D1 = demo_data**

- Best model: LR (AUC 0.91)
- Calibration: OK (ECE 0.03)
""")

    doc.in_("p11")
    with doc.box("Correlation"):
        doc.image("corr.png", width=240)

    doc.in_("p12")
    with doc.box("ROC"):
        doc.image("roc.png", width=240)

    doc.in_("p21")
    with doc.box("PRC"):
        doc.image("prc.png", width=240)

    doc.in_("p22")
    with doc.box("Boxplots"):
        doc.image("box.png", width=240)

    doc.page_break()

    # Page 3 dashboard again
    doc.page("dashboard", default_region="top")

    doc.in_("top")
    with doc.box("Dataset and Model Prediction Summary", padding=10):
        doc.markdown("""**D2 = demo_data_2**

Same template, new content.
""")

    for region, title, img in [
        ("p11", "Correlation", "corr.png"),
        ("p12", "ROC", "roc.png"),
        ("p21", "PRC", "prc.png"),
        ("p22", "Boxplots", "box.png"),
    ]:
        doc.in_(region)
        with doc.box(title):
            doc.image(img, width=240)

    doc.save()
    print(f"Wrote {out_pdf}")

if __name__ == "__main__":
    main()
