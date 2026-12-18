"""In-memory, paginated BasketIQ PDF report generation."""

from __future__ import annotations

from datetime import datetime
from html import escape
from io import BytesIO
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, LongTable,
                                PageTemplate, Paragraph, Spacer, Table, TableStyle)

from src.analysis import display_itemset
from src.insights import generate_insights
from src.ui_components import ASSETS

TEAL = colors.HexColor("#0F766E")
BLUE = colors.HexColor("#2563EB")
VIOLET = colors.HexColor("#7C3AED")
EMERALD = colors.HexColor("#10B981")
AMBER = colors.HexColor("#F59E0B")
INK = colors.HexColor("#0F172A")
MUTED = colors.HexColor("#64748B")
LINE = colors.HexColor("#E2E8F0")
PALETTE = [TEAL, BLUE, VIOLET, EMERALD, AMBER]
REPORT_ROW_LIMIT = 20


def _font_setup():
    """Use ReportLab's bundled Vera font for common Unicode Latin names."""
    base = Path(__import__("reportlab").__file__).resolve().parent / "fonts"
    regular, bold = base / "Vera.ttf", base / "VeraBd.ttf"
    if regular.exists() and bold.exists():
        if "BasketIQVera" not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont("BasketIQVera", str(regular)))
            pdfmetrics.registerFont(TTFont("BasketIQVera-Bold", str(bold)))
        return "BasketIQVera", "BasketIQVera-Bold"
    return "Helvetica", "Helvetica-Bold"


class HorizontalBarChart(Flowable):
    def __init__(self, title, labels, values, value_format="number", width=490, row_height=18):
        super().__init__()
        self.title, self.labels, self.values = title, list(labels), list(values)
        self.value_format, self.width, self.row_height = value_format, width, row_height
        self.height = 34 + max(1, len(self.labels)) * row_height

    def draw(self):
        c = self.canv
        c.setFillColor(INK)
        c.setFont("BasketIQVera-Bold", 10)
        c.drawString(0, self.height - 12, self.title)
        if not self.labels:
            c.setFillColor(MUTED)
            c.setFont("BasketIQVera", 8)
            c.drawString(0, self.height - 31, "No matching data is available.")
            return
        max_value = max((float(v) for v in self.values), default=0) or 1
        left, label_width, bar_width = 0, 168, self.width - 235
        y = self.height - 32
        c.setFont("BasketIQVera", 7.2)
        for i, (label, value) in enumerate(zip(self.labels, self.values)):
            label_text = str(label)
            if len(label_text) > 28:
                label_text = label_text[:25] + "…"
            c.setFillColor(MUTED)
            c.drawString(left, y - 7, label_text)
            width = max(1, bar_width * max(0, float(value)) / max_value)
            c.setFillColor(PALETTE[i % len(PALETTE)])
            c.roundRect(left + label_width, y - 10, width, 10, 3, stroke=0, fill=1)
            c.setFillColor(INK)
            rendered = f"{value:,.0f}" if self.value_format == "number" else f"{value:.2f}%"
            c.drawRightString(self.width, y - 7, rendered)
            y -= self.row_height


class DonutChart(Flowable):
    def __init__(self, title, labels, values, width=490, height=145):
        super().__init__()
        self.title, self.labels, self.values = title, list(labels), list(values)
        self.width, self.height = width, height

    def draw(self):
        c = self.canv
        c.setFillColor(INK)
        c.setFont("BasketIQVera-Bold", 10)
        c.drawString(0, self.height - 12, self.title)
        total = sum(float(v) for v in self.values)
        if total <= 0:
            c.setFillColor(MUTED)
            c.setFont("BasketIQVera", 8)
            c.drawString(0, self.height - 34, "No transaction data is available.")
            return
        x, y, radius = 72, self.height / 2 - 7, 42
        start = 0
        for index, value in enumerate(self.values):
            extent = 360 * float(value) / total
            c.setFillColor(PALETTE[index % len(PALETTE)])
            c.wedge(x-radius, y-radius, x+radius, y+radius, start, extent, stroke=0, fill=1)
            start += extent
        c.setFillColor(colors.white)
        c.circle(x, y, 24, stroke=0, fill=1)
        c.setFillColor(INK)
        c.setFont("BasketIQVera-Bold", 9)
        c.drawCentredString(x, y - 3, f"{int(total):,}")
        for i, (label, value) in enumerate(zip(self.labels, self.values)):
            yy = y + 12 - i * 19
            c.setFillColor(PALETTE[i % len(PALETTE)])
            c.circle(155, yy + 2, 4, stroke=0, fill=1)
            c.setFillColor(MUTED)
            c.setFont("BasketIQVera", 8)
            c.drawString(167, yy, f"{label}: {int(value):,} baskets ({float(value)/total:.1%})")


def _styles():
    regular, bold = _font_setup()
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("BasketIQTitle", parent=base["Title"], fontName=bold, fontSize=24, leading=29, textColor=INK, alignment=TA_LEFT, spaceAfter=3),
        "subtitle": ParagraphStyle("BasketIQSubtitle", parent=base["Normal"], fontName=regular, fontSize=10, leading=14, textColor=TEAL, spaceAfter=14),
        "h1": ParagraphStyle("BasketIQH1", parent=base["Heading1"], fontName=bold, fontSize=15, leading=20, textColor=TEAL, spaceBefore=12, spaceAfter=7, keepWithNext=True),
        "h2": ParagraphStyle("BasketIQH2", parent=base["Heading2"], fontName=bold, fontSize=10, leading=14, textColor=BLUE, spaceBefore=8, spaceAfter=5, keepWithNext=True),
        "body": ParagraphStyle("BasketIQBody", parent=base["BodyText"], fontName=regular, fontSize=8.4, leading=12, textColor=INK, spaceAfter=5),
        "small": ParagraphStyle("BasketIQSmall", parent=base["BodyText"], fontName=regular, fontSize=7.2, leading=9.5, textColor=MUTED),
        "cell": ParagraphStyle("BasketIQCell", parent=base["BodyText"], fontName=regular, fontSize=7, leading=9, textColor=INK, wordWrap="CJK"),
        "cellhead": ParagraphStyle("BasketIQCellHead", parent=base["BodyText"], fontName=bold, fontSize=7, leading=9, textColor=colors.white, wordWrap="CJK"),
    }


def _paragraph(text, style):
    return Paragraph(escape(str(text)).replace("\n", "<br/>"), style)


def _table(headers, rows, styles, widths=None):
    data = [[_paragraph(value, styles["cellhead"]) for value in headers]]
    data.extend([[ _paragraph(value, styles["cell"]) for value in row] for row in rows])
    table = LongTable(data, colWidths=widths, repeatRows=1, hAlign="LEFT", splitByRow=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TEAL),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("GRID", (0, 0), (-1, -1), .35, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return table


class BasketIQDocTemplate(BaseDocTemplate):
    def __init__(self, buffer, **kwargs):
        super().__init__(buffer, **kwargs)
        frame = Frame(self.leftMargin, self.bottomMargin, self.width, self.height,
                      id="main", leftPadding=0, rightPadding=0, topPadding=2, bottomPadding=2)
        self.addPageTemplates(PageTemplate(id="basketiq", frames=frame, onPage=self._page))

    def _page(self, canvas, doc):
        canvas.saveState()
        logo = ASSETS / "favicon.png"
        canvas.drawImage(str(logo), self.leftMargin, A4[1] - 19*mm, width=11*mm, height=11*mm, mask="auto")
        canvas.setFillColor(INK)
        canvas.setFont("BasketIQVera-Bold", 10)
        canvas.drawString(self.leftMargin + 14*mm, A4[1] - 12*mm, "Basket")
        canvas.setFillColor(TEAL)
        wordmark_width = canvas.stringWidth("Basket", "BasketIQVera-Bold", 10)
        canvas.drawString(self.leftMargin + 14*mm + wordmark_width, A4[1] - 12*mm, "IQ")
        canvas.setFillColor(MUTED)
        canvas.setFont("BasketIQVera", 7)
        canvas.drawString(self.leftMargin + 14*mm, A4[1] - 17*mm, "Market Basket Analytics")
        canvas.setStrokeColor(LINE)
        canvas.line(self.leftMargin, A4[1] - 23*mm, A4[0]-self.rightMargin, A4[1] - 23*mm)
        canvas.line(self.leftMargin, 18*mm, A4[0]-self.rightMargin, 18*mm)
        canvas.setFillColor(TEAL)
        canvas.setFont("BasketIQVera-Bold", 7)
        canvas.drawCentredString(A4[0]/2, 12*mm, "Market Basket Analysis")
        canvas.setFillColor(MUTED)
        canvas.setFont("BasketIQVera", 6.5)
        canvas.drawCentredString(A4[0]/2, 8.5*mm, "Developed by Priyam Patil")
        canvas.drawRightString(A4[0]-self.rightMargin, 12*mm, f"Page {doc.page}")
        canvas.restoreState()


def generate_pdf_report(bundle, mining_result=None) -> bytes:
    """Generate a current-dataset report in memory with bounded result tables."""
    _font_setup()
    insight = generate_insights(bundle.eda, mining_result)
    metrics = bundle.eda.metrics
    styles = _styles()
    buffer = BytesIO()
    doc = BasketIQDocTemplate(buffer, pagesize=A4, rightMargin=16*mm, leftMargin=16*mm,
                              topMargin=29*mm, bottomMargin=24*mm, title="BasketIQ Market Basket Analytics Report",
                              author="BasketIQ")
    story = [Spacer(1, 2*mm), _paragraph("Market Basket Analytics Report", styles["title"]),
             _paragraph("Discover Patterns. Unlock Insights.", styles["subtitle"])]
    story += [_paragraph(f"Dataset: {bundle.filename}", styles["body"]),
              _paragraph(f"Generated: {datetime.now().astimezone().strftime('%Y-%m-%d %H:%M %Z')}", styles["small"]), Spacer(1, 4*mm),
              _paragraph("Executive summary", styles["h1"])]
    lead = bundle.eda.product_statistics.iloc[0]
    story.append(_paragraph(
        f"The selected dataset contains {metrics.total_transactions:,} baskets, "
        f"{metrics.unique_products:,} products and {metrics.transaction_product_records:,} unique basket-product records. "
        f"The average basket contains {metrics.average_basket_size:.2f} distinct products. "
        f"{lead['product']} appears most often, in {int(lead.transaction_count):,} baskets.", styles["body"]))
    kpis = [["Transactions", f"{metrics.total_transactions:,}"], ["Unique products", f"{metrics.unique_products:,}"],
            ["Average basket", f"{metrics.average_basket_size:.2f}"], ["Multi-product baskets", f"{metrics.multi_product_percentage:.1f}%"]]
    kpi_table = Table([[ _paragraph(a, styles["small"]) for a, _ in kpis], [_paragraph(b, styles["h2"]) for _, b in kpis]], colWidths=[doc.width/4]*4)
    kpi_table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),colors.HexColor("#F1F5F9")),("BOX",(0,0),(-1,-1),.4,LINE),("INNERGRID",(0,0),(-1,-1),.4,LINE),("VALIGN",(0,0),(-1,-1),"MIDDLE"),("LEFTPADDING",(0,0),(-1,-1),7),("RIGHTPADDING",(0,0),(-1,-1),7),("TOPPADDING",(0,0),(-1,-1),6),("BOTTOMPADDING",(0,0),(-1,-1),6)]))
    story += [kpi_table, _paragraph("Data quality and preparation", styles["h1"])]
    cleaning = bundle.report
    story.append(_table(["Measure", "Before cleaning", "After cleaning"], [
        ["Transaction-product rows", f"{cleaning.original_rows:,}", f"{cleaning.cleaned_rows:,}"],
        ["Transactions", f"{cleaning.original_transactions:,}", f"{cleaning.cleaned_transactions:,}"],
        ["Products", f"{cleaning.original_products:,}", f"{cleaning.cleaned_products:,}"],
        ["Invalid rows removed", "—", f"{cleaning.invalid_rows_removed:,}"],
        ["Repeated basket-product rows removed", "—", f"{cleaning.duplicate_rows_removed:,}"],
    ], styles, [doc.width*.52, doc.width*.24, doc.width*.24]))
    story += [_paragraph("Exploratory data analysis", styles["h1"]),
              _paragraph("Product frequency counts how many distinct baskets contain each product. Basket size counts unique products in a transaction; it is not units sold or revenue.", styles["body"])]
    products = bundle.eda.product_statistics.head(8)
    story.append(HorizontalBarChart("Most frequently included products", products["product"].tolist(), products["transaction_count"].tolist(), width=doc.width))
    basket_types = bundle.eda.basket_types
    story.append(DonutChart("Basket composition", basket_types["basket_type"].tolist(), basket_types["transaction_count"].tolist(), width=doc.width))
    distribution = bundle.eda.basket_distribution.nlargest(12, "transaction_count").sort_values("basket_size")
    story.append(HorizontalBarChart("Most common basket sizes", distribution["basket_size"].map(lambda n:f"{int(n)} products").tolist(), distribution["transaction_count"].tolist(), width=doc.width))
    story += [_paragraph("Product penetration", styles["h2"]),
              _paragraph(f"{lead['product']} is present in {lead.penetration_pct:.2f}% of the selected baskets. Penetration is basket reach, not a percentage of unique customers.", styles["body"])]
    if mining_result is None:
        story += [_paragraph("Frequent itemsets and association rules", styles["h1"]),
                  _paragraph("Mining has not been run for this dataset. Open the mining pages and run analysis to include itemsets, rules and association-based recommendations in a new report.", styles["body"])]
    else:
        support, confidence, lift, max_length = mining_result.applied_parameters
        story += [_paragraph("Frequent itemsets", styles["h1"]),
                  _paragraph(f"Applied thresholds: minimum support {support:.2%}; maximum itemset length {max_length}. Support is the fraction of baskets containing the full combination.", styles["body"])]
        items = mining_result.itemsets.head(REPORT_ROW_LIMIT)
        story.append(_table(["Products purchased together", "Baskets", "Support", "Products"],
            [[display_itemset(row.itemsets), f"{int(row.occurrence_count):,}", f"{row.support:.2%}", str(int(row.length))]
             for row in items.itertuples()], styles, [doc.width*.48, doc.width*.18, doc.width*.18, doc.width*.16]))
        if len(mining_result.itemsets) > REPORT_ROW_LIMIT:
            story.append(_paragraph(f"Showing the top {REPORT_ROW_LIMIT} itemsets of {len(mining_result.itemsets):,}. Complete itemsets are available in the CSV/Excel exports.", styles["small"]))
        story += [_paragraph("Association rules", styles["h1"]),
                  _paragraph(f"Applied thresholds: confidence {confidence:.2%}; lift ≥ {lift:g}. Support is the share of baskets with both sides. Confidence is the observed share of antecedent baskets also containing the consequent. Lift compares confidence with consequent prevalence. Association does not prove causation.", styles["body"])]
        rules = mining_result.rules.head(REPORT_ROW_LIMIT)
        story.append(_table(["Products purchased", "Products also purchased", "Support", "Confidence", "Lift"],
            [[display_itemset(row.antecedents), display_itemset(row.consequents), f"{row.support:.2%}", f"{row.confidence:.2%}", f"{row.lift:.3f}"]
             for row in rules.itertuples()], styles, [doc.width*.34, doc.width*.34, doc.width*.11, doc.width*.12, doc.width*.09]))
        if len(mining_result.rules) > REPORT_ROW_LIMIT:
            story.append(_paragraph(f"Showing the top {REPORT_ROW_LIMIT} rules of {len(mining_result.rules):,}. Complete results are available in the CSV/Excel exports.", styles["small"]))
    story += [_paragraph("Business insights", styles["h1"]),
              _paragraph(f"Recommendation status: {insight.state.replace('_', ' ')}. Recommendations are opportunities for controlled business experiments, not guaranteed sales, profit or revenue outcomes.", styles["body"])]
    observations = [[row.category, " + ".join(row.products) or "Basket behavior", row.explanation] for row in insight.observations[:10]]
    if observations:
        story.append(_table(["Finding", "Products", "What the data shows"], observations, styles,
                            [doc.width*.19, doc.width*.28, doc.width*.53]))
    recs = insight.recommendations[:REPORT_ROW_LIMIT]
    if recs:
        story += [_paragraph("Recommended business actions", styles["h2"]),
                  _table(["Category", "Products", "Observed baskets", "Support", "Confidence", "Lift", "Suggested action"],
                      [[row.category, " + ".join(row.products), f"{row.occurrence_count:,}", f"{row.support:.2%}", f"{row.confidence:.2%}", f"{row.lift:.3f}", row.action] for row in recs],
                      styles, [doc.width*.12, doc.width*.23, doc.width*.12, doc.width*.1, doc.width*.11, doc.width*.08, doc.width*.24])]
        if len(insight.recommendations) > REPORT_ROW_LIMIT:
            story.append(_paragraph(f"Showing {REPORT_ROW_LIMIT} of {len(insight.recommendations):,} recommendations. Complete recommendations are available in the CSV/Excel exports.", styles["small"]))
    story += [_paragraph("Limitations", styles["h1"]),
              _paragraph("This report describes observed transaction-product presence only. The source does not necessarily include prices, quantities, profit, inventory, customer identifiers or dates. Association does not establish causation, and patterns should be validated through controlled experiments.", styles["body"])]
    doc.build(story)
    return buffer.getvalue()
