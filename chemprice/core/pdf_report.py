"""Генератор PDF-отчётов для ChemPrice AI."""
import os
from fpdf import FPDF

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
OUTPUT_DIR = "output"

COLOR_BLUE = (26, 82, 118)      # #1a5276
COLOR_LIGHT_BLUE = (52, 152, 219)
COLOR_GRAY = (128, 128, 128)
COLOR_LIGHT_GRAY = (220, 220, 220)
COLOR_WHITE = (255, 255, 255)
COLOR_BLACK = (0, 0, 0)


class PDFReport(FPDF):
    def __init__(self):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.add_font("DejaVu", style="", fname=FONT_PATH)
        self.add_font("DejaVu", style="B", fname=FONT_BOLD_PATH)
        self.set_auto_page_break(auto=True, margin=15)

    def header(self):
        if self.page_no() == 1:
            return
        # Header bar
        self.set_fill_color(*COLOR_BLUE)
        self.rect(0, 0, 210, 12, "F")
        self.set_font("DejaVu", "B", 9)
        self.set_text_color(*COLOR_WHITE)
        self.set_xy(10, 3)
        self.cell(0, 6, "ChemPrice AI — Market Intelligence Report", ln=False)
        self.set_xy(0, 3)
        self.cell(200, 6, f"Page {self.page_no()}", align="R", ln=False)
        self.set_text_color(*COLOR_BLACK)
        self.ln(14)

    def footer(self):
        if self.page_no() == 1:
            return
        self.set_y(-12)
        self.set_font("DejaVu", "", 7)
        self.set_text_color(*COLOR_GRAY)
        self.cell(0, 5, "ChemPrice AI | Confidential | Generated 2026-04-06", align="C")
        self.set_text_color(*COLOR_BLACK)

    def section_title(self, text):
        self.set_font("DejaVu", "B", 13)
        self.set_text_color(*COLOR_BLUE)
        self.cell(0, 8, text, ln=True)
        self.set_draw_color(*COLOR_BLUE)
        self.set_line_width(0.5)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(4)
        self.set_text_color(*COLOR_BLACK)
        self.set_draw_color(*COLOR_BLACK)
        self.set_line_width(0.2)

    def sub_title(self, text):
        self.set_font("DejaVu", "B", 10)
        self.set_text_color(*COLOR_GRAY)
        self.cell(0, 6, text, ln=True)
        self.set_text_color(*COLOR_BLACK)
        self.ln(1)

    def body_text(self, text, size=9):
        self.set_font("DejaVu", "", size)
        self.multi_cell(0, 5, text)
        self.ln(1)

    def kv_row(self, key, value, bold_value=False):
        self.set_font("DejaVu", "B", 9)
        self.cell(60, 6, key + ":", ln=False)
        self.set_font("DejaVu", "B" if bold_value else "", 9)
        self.cell(0, 6, value, ln=True)

    def table_header(self, cols, widths):
        self.set_fill_color(*COLOR_BLUE)
        self.set_text_color(*COLOR_WHITE)
        self.set_font("DejaVu", "B", 8)
        for col, w in zip(cols, widths):
            self.cell(w, 7, col, border=1, fill=True, align="C")
        self.ln()
        self.set_text_color(*COLOR_BLACK)

    def table_row(self, cells, widths, fill=False):
        self.set_fill_color(*COLOR_LIGHT_GRAY)
        self.set_font("DejaVu", "", 8)
        for cell, w in zip(cells, widths):
            self.cell(w, 6, str(cell), border=1, fill=fill)
        self.ln()

    def page_cover(self):
        self.add_page()

        # Top blue banner
        self.set_fill_color(*COLOR_BLUE)
        self.rect(0, 0, 210, 60, "F")

        self.set_font("DejaVu", "B", 22)
        self.set_text_color(*COLOR_WHITE)
        self.set_xy(0, 15)
        self.cell(210, 12, "ChemPrice AI", align="C", ln=True)

        self.set_font("DejaVu", "", 13)
        self.set_xy(0, 30)
        self.cell(210, 8, "Market Intelligence Report", align="C", ln=True)

        # Product block
        self.set_fill_color(245, 248, 252)
        self.set_draw_color(*COLOR_BLUE)
        self.set_line_width(0.5)
        self.rect(20, 70, 170, 80, "FD")

        self.set_text_color(*COLOR_BLUE)
        self.set_font("DejaVu", "B", 16)
        self.set_xy(20, 78)
        self.cell(170, 10, "Cesium Hydroxide Monohydrate", align="C", ln=True)

        self.set_font("DejaVu", "B", 13)
        self.set_xy(20, 90)
        self.cell(170, 8, "CsOH\u00b7H\u2082O", align="C", ln=True)

        self.set_text_color(*COLOR_BLACK)
        self.set_font("DejaVu", "", 10)
        self.set_xy(20, 105)
        self.cell(170, 7, "CAS: 35103-79-8", align="C", ln=True)
        self.set_xy(20, 113)
        self.cell(170, 7, "Purity: 99% min  |  Quantity: 85 kg", align="C", ln=True)

        self.set_font("DejaVu", "B", 10)
        self.set_text_color(*COLOR_BLUE)
        self.set_xy(20, 121)
        self.cell(170, 7, "Report Date: 2026-04-06", align="C", ln=True)

        # Bottom info
        self.set_text_color(*COLOR_GRAY)
        self.set_font("DejaVu", "", 8)
        self.set_xy(0, 270)
        self.cell(210, 6, "Confidential — For Internal Use Only", align="C", ln=True)

        self.set_text_color(*COLOR_BLACK)

    def page_executive_summary(self):
        self.add_page()
        self.section_title("Executive Summary")

        self.sub_title("Price Overview")
        self.kv_row("Price Range", "$80 - $165 / kg  (bulk 10-100 kg)", bold_value=True)
        self.kv_row("Target Price", "$100 - $120 / kg  (negotiated)", bold_value=True)
        self.kv_row("Total for 85 kg", "$8,500 - $14,025", bold_value=True)
        self.kv_row("Target Budget", "$8,500 - $10,200", bold_value=True)
        self.ln(4)

        self.sub_title("Offers Found")
        self.kv_row("Total offers identified", "8")
        self.kv_row("Manufacturers", "3")
        self.kv_row("Traders / distributors", "3")
        self.kv_row("Aggregators (Alibaba, ChemicalBook)", "2")
        self.ln(4)

        self.sub_title("Market Trend")
        self.kv_row("Market size (2025)", "$347.8M")
        self.kv_row("Market size (2035)", "$588.5M")
        self.kv_row("CAGR", "~5.4% (steady growth)")
        self.kv_row("Drivers", "Electronics, semiconductors, 5G, nuclear medicine")
        self.kv_row("Supply risk", "Only 3 pegmatite deposits worldwide — price inflation likely")
        self.ln(4)

        self.sub_title("Key Recommendation")
        self.body_text(
            "Request quotes from Hebei Fengjia ($80-100/kg) and TNJ Chemical simultaneously. "
            "Specify: 85 kg, 99% min, CAS 35103-79-8, COA+MSDS required, 25 kg drum packaging, "
            "quote both FOB and CIF. Negotiating from $160 down to $100-120/kg is realistic for this volume.",
            size=9
        )

    def page_manufacturers(self):
        self.add_page()
        self.section_title("Suppliers — Manufacturers")

        cols = ["#", "Supplier", "Price USD/kg", "MOQ", "COA", "MSDS", "Type"]
        widths = [8, 58, 30, 20, 15, 15, 34]

        self.table_header(cols, widths)
        rows = [
            ["1", "Hebei Fengjia New Material Tech.", "$80-100", "1 kg", "Yes", "—", "Manufacturer"],
            ["2", "Ningbo Samreal Chemical Co.", "$160 FOB", "10 kg", "Yes", "Yes", "Manufacturer"],
            ["3", "Shanghai Zoran New Material (Zoranchem)", "On request", "—", "Yes", "—", "Manufacturer"],
        ]
        for i, row in enumerate(rows):
            self.table_row(row, widths, fill=(i % 2 == 1))

        self.ln(8)
        self.sub_title("Manufacturer Details")

        details = [
            ("Hebei Fengjia New Material Technology Co., Ltd.",
             "Province: Hebei, China | Purity: 99% | MOQ: 1 kg\n"
             "COA available on request. Best starting price for 85 kg orders.\n"
             "Source: Made-in-China.com (2025)"),
            ("Ningbo Samreal Chemical Co., Ltd.",
             "Location: Ningbo, Zhejiang, China | Purity: 99%+ | MOQ: 10 kg\n"
             "Full documentation: COA + MSDS. Price $160/kg FOB — negotiation recommended.\n"
             "Source: Made-in-China.com (2025)"),
            ("Shanghai Zoran New Material Co., Ltd. (Zoranchem)",
             "Location: Shanghai, China | Purity: 99%+ | MOQ: on request\n"
             "Manufacturer with COA. Price on request — potential for competitive offer.\n"
             "Source: zoranchem.com (2025-2026)"),
        ]
        for name, desc in details:
            self.set_font("DejaVu", "B", 9)
            self.cell(0, 6, name, ln=True)
            self.set_font("DejaVu", "", 8)
            self.multi_cell(0, 5, desc)
            self.ln(2)

    def page_traders(self):
        self.add_page()
        self.section_title("Suppliers — Traders & Distributors")

        cols = ["#", "Supplier", "Price USD/kg", "MOQ", "COA", "MSDS", "Type"]
        widths = [8, 58, 30, 20, 15, 15, 34]

        self.table_header(cols, widths)
        rows = [
            ["1", "Hefei TNJ Chemical Industry", "-3% off list", "—", "Yes", "—", "Trader"],
            ["2", "ChemicalBook (unnamed #1)", "$100", "1 kg", "On req.", "—", "Trader"],
            ["3", "ChemicalBook (unnamed #2)", "$165", "100 kg", "Yes", "—", "Trader/Dist."],
            ["4", "Alibaba (aggregation)", "$80-160", "1 kg", "Most", "—", "Mixed"],
        ]
        for i, row in enumerate(rows):
            self.table_row(row, widths, fill=(i % 2 == 1))

        self.ln(8)
        self.sub_title("Trader Details")

        details = [
            ("Hefei TNJ Chemical Industry Co., Ltd.",
             "Location: Hefei, Anhui, China | Est. 2001 | Purity: 99%\n"
             "Special offer: -3% off list price. COA available. Reliable long-standing supplier.\n"
             "Source: tnjchem.com (2025-2026)"),
            ("ChemicalBook unnamed suppliers",
             "Aggregated listings: $100/kg (MOQ 1 kg, COA on request) and $165/kg (MOQ 100 kg, COA included).\n"
             "Source: chemicalbook.com (2025)"),
            ("Alibaba aggregation",
             "Multiple suppliers. Listed ~$200/kg; real negotiated prices $80-160/kg.\n"
             "MOQ from 1 kg. Most have COA. Verify each supplier individually.\n"
             "Source: alibaba.com (2025-2026)"),
        ]
        for name, desc in details:
            self.set_font("DejaVu", "B", 9)
            self.cell(0, 6, name, ln=True)
            self.set_font("DejaVu", "", 8)
            self.multi_cell(0, 5, desc)
            self.ln(2)

    def page_lab_prices(self):
        self.add_page()
        self.section_title("Lab-Grade Reference Prices")
        self.body_text(
            "Note: The following prices are for lab/analytical-grade reagents and are NOT relevant "
            "for bulk procurement. Provided for reference only.",
            size=8
        )
        self.ln(2)

        cols = ["Supplier", "Purity", "Pack", "Price USD", "Price/kg"]
        widths = [60, 22, 20, 28, 30]
        self.table_header(cols, widths)
        rows = [
            ["Guangdong Wengjiang Chemical Reagent", "99.0%", "500 g", "$331", "$662/kg"],
            ["Shanghai Aladdin Biochemical Tech.", "99.9%", "50 g", "$128", "$2,560/kg"],
            ["Thermo Fisher Scientific (Alfa Aesar)", "99.95%", "50 g", "$196", "$3,920/kg"],
            ["Chem-Impex", "99%", "250 g", "$350", "$1,400/kg"],
            ["GFS Chemicals", "99.9%", "25 g", "$190", "$7,600/kg"],
        ]
        for i, row in enumerate(rows):
            self.table_row(row, widths, fill=(i % 2 == 1))

        self.ln(8)
        self.sub_title("Key Takeaway")
        self.body_text(
            "Lab-grade prices ($662 - $7,600/kg) are 5-50x higher than bulk industrial pricing ($80-165/kg). "
            "For an 85 kg order at 99% min purity (industrial grade), bulk Chinese suppliers are the "
            "appropriate channel. Lab-grade suppliers are not cost-effective for this quantity.",
            size=9
        )

    def page_market(self):
        self.add_page()
        self.section_title("Market Overview & Benchmarks")

        self.sub_title("Price Benchmarks by Volume (CsOH\u00b7H\u2082O, 99% industrial)")
        cols = ["Order Volume", "Price USD/kg", "Notes"]
        widths = [50, 40, 90]
        self.table_header(cols, widths)
        rows = [
            ["1 - 10 kg", "$100 - 200", "Small order / lab quantities"],
            ["10 - 100 kg", "$100 - 165", "Medium bulk (our case: 85 kg)"],
            ["100 - 1,000 kg", "$70 - 120", "Large bulk"],
            ["5,000+ kg", "$30 - 70", "Industrial / plant scale"],
        ]
        for i, row in enumerate(rows):
            fill = (i == 1)  # highlight our case
            self.set_fill_color(255, 255, 180) if fill else self.set_fill_color(*COLOR_LIGHT_GRAY)
            self.set_font("DejaVu", "B" if fill else "", 8)
            for cell, w in zip(row, widths):
                self.cell(w, 6, str(cell), border=1, fill=fill)
            self.ln()
        self.set_fill_color(*COLOR_LIGHT_GRAY)

        self.ln(6)
        self.sub_title("Major Global Cesium Producers")
        cols2 = ["Company", "Country", "Role"]
        widths2 = [65, 25, 90]
        self.table_header(cols2, widths2)
        rows2 = [
            ["Cabot Corporation", "USA", "Vertically integrated, ~35% global supply (w/ Albemarle)"],
            ["Albemarle Corporation", "USA", "Vertically integrated, lithium + cesium"],
            ["Jiangxi Dongpeng New Materials", "China", "Major regional producer"],
            ["Shanghai Chinalithium Industrial", "China", "APAC distribution"],
            ["Ganfeng Lithium Co., Ltd.", "China", "Scaling CsOH 99.9% production"],
            ["Sinomine Resource Group", "China", "Cesium raw material mining"],
        ]
        for i, row in enumerate(rows2):
            self.table_row(row, widths2, fill=(i % 2 == 1))

        self.ln(6)
        self.sub_title("Market Trends")
        trends = [
            "Global CsOH market: $347.8M (2025) → $588.5M (2035), CAGR ~5.4%",
            "Cesium compounds overall: $3.59B (2023) → $4.55B (2032)",
            "Growth drivers: electronics, semiconductors, 5G networks, nuclear medicine",
            "Supply constraint: only 3 pegmatite deposits in the world — price inflation risk",
            "Trend: steady price increase due to resource scarcity",
        ]
        for t in trends:
            self.set_font("DejaVu", "", 9)
            self.set_x(10)
            self.multi_cell(0, 5, "\u2022  " + t)

    def page_recommendations(self):
        self.add_page()
        self.section_title("Recommendations & Action Plan")

        self.sub_title("Recommended Actions")
        actions = [
            ("Request quotes simultaneously", "Contact 3-5 suppliers at once: Hebei Fengjia, Ningbo Samreal, "
             "TNJ Chemical, Zoranchem. Competition between suppliers drives price down."),
            ("Specify requirements precisely", "In each RFQ state: 85 kg, purity 99% min, "
             "CAS 35103-79-8, COA + MSDS required, packaging 25 kg drum, quote FOB and CIF."),
            ("Negotiate aggressively", "85 kg is an 'awkward' volume (not bulk, not small). "
             "Negotiating from $160 down to $100-120/kg is realistic. Use competing offers as leverage."),
            ("Verify lead time early", "Cesium compounds can be in short supply — "
             "lead time may be 2-4 weeks. Confirm stock availability before committing."),
            ("Request samples if needed", "For a first-time purchase, request a 1-5 kg sample with COA "
             "to verify purity before ordering the full 85 kg."),
        ]
        for i, (title, desc) in enumerate(actions, 1):
            self.set_font("DejaVu", "B", 9)
            self.cell(0, 6, f"{i}. {title}", ln=True)
            self.set_font("DejaVu", "", 8)
            self.multi_cell(0, 5, desc)
            self.ln(2)

        self.ln(2)
        self.sub_title("Warnings")
        warnings = [
            "85 kg is a non-standard volume — not full pallet/bulk. Expect higher unit price than large orders.",
            "Supply risk: only 3 cesium pegmatite deposits globally. Price volatility possible.",
            "Offer #1 ($30/kg) is NOT relevant — MOQ is 5,000 kg, far above the 85 kg requirement.",
            "Lab-grade prices ($662-$7,600/kg) are 5-50x higher — ensure you source industrial grade.",
            "Verify each supplier's export license and documentation before payment.",
        ]
        for w in warnings:
            self.set_font("DejaVu", "", 9)
            self.set_text_color(180, 50, 50)
            self.set_x(10)
            self.multi_cell(0, 5, "!  " + w)
            self.set_text_color(*COLOR_BLACK)
            self.ln(1)

        self.ln(4)
        self.sub_title("Supplier Contact Summary")
        cols = ["Supplier", "Est. Price", "Contact / Source"]
        widths = [60, 30, 90]
        self.table_header(cols, widths)
        contacts = [
            ["Hebei Fengjia New Material Tech.", "$80-100/kg", "made-in-china.com"],
            ["Ningbo Samreal Chemical", "$160/kg FOB", "samreal.en.made-in-china.com"],
            ["Zoranchem (Zoran New Material)", "On request", "zoranchem.com"],
            ["Hefei TNJ Chemical Industry", "-3% off list", "tnjchem.com"],
            ["Alibaba aggregation", "$80-160/kg", "alibaba.com/showroom/cesium-hydroxide"],
        ]
        for i, row in enumerate(contacts):
            self.table_row(row, widths, fill=(i % 2 == 1))


def generate_cesium_report(output_path: str = None) -> str:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    if not output_path:
        output_path = os.path.join(OUTPUT_DIR, "cesium_hydroxide_full_report.pdf")

    pdf = PDFReport()
    pdf.page_cover()
    pdf.page_executive_summary()
    pdf.page_manufacturers()
    pdf.page_traders()
    pdf.page_lab_prices()
    pdf.page_market()
    pdf.page_recommendations()

    pdf.output(output_path)
    print(f"PDF generated: {output_path}")
    return output_path


if __name__ == "__main__":
    generate_cesium_report()
