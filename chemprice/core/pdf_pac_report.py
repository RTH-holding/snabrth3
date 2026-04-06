"""Генератор PDF-отчёта для PAC (Poly Aluminium Chloride) на русском языке."""
import os
from fpdf import FPDF

FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
OUTPUT_DIR = "output"

C_BLUE       = (26, 82, 118)
C_LIGHTBLUE  = (52, 152, 219)
C_GRAY       = (100, 100, 100)
C_LGRAY      = (220, 220, 220)
C_YELLOW_HL  = (255, 255, 180)
C_WHITE      = (255, 255, 255)
C_BLACK      = (0, 0, 0)
C_RED        = (180, 50, 50)


class PACPDF(FPDF):
    def __init__(self):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.add_font("DJ", style="",  fname=FONT_REG)
        self.add_font("DJ", style="B", fname=FONT_BOLD)
        self.set_auto_page_break(auto=True, margin=15)

    # ── chrome ────────────────────────────────────────────────────
    def header(self):
        if self.page_no() == 1:
            return
        self.set_fill_color(*C_BLUE)
        self.rect(0, 0, 210, 12, "F")
        self.set_font("DJ", "B", 9)
        self.set_text_color(*C_WHITE)
        self.set_xy(10, 3)
        self.cell(0, 6, "ChemPrice AI — Отчёт о ценах", ln=False)
        self.set_xy(0, 3)
        self.cell(200, 6, f"Стр. {self.page_no()}", align="R")
        self.set_text_color(*C_BLACK)
        self.ln(14)

    def footer(self):
        if self.page_no() == 1:
            return
        self.set_y(-12)
        self.set_font("DJ", "", 7)
        self.set_text_color(*C_GRAY)
        self.cell(0, 5, "ChemPrice AI | Конфиденциально | Дата: 06.04.2026", align="C")
        self.set_text_color(*C_BLACK)

    # ── helpers ───────────────────────────────────────────────────
    def h1(self, txt):
        self.set_font("DJ", "B", 13)
        self.set_text_color(*C_BLUE)
        self.cell(0, 8, txt, ln=True)
        self.set_draw_color(*C_BLUE)
        self.set_line_width(0.5)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(4)
        self.set_text_color(*C_BLACK)
        self.set_draw_color(*C_BLACK)
        self.set_line_width(0.2)

    def h2(self, txt):
        self.set_font("DJ", "B", 10)
        self.set_text_color(*C_GRAY)
        self.cell(0, 6, txt, ln=True)
        self.set_text_color(*C_BLACK)
        self.ln(1)

    def body(self, txt, size=9):
        self.set_font("DJ", "", size)
        self.multi_cell(0, 5, txt)
        self.ln(1)

    def kv(self, key, val, bold_val=False):
        self.set_font("DJ", "B", 9)
        self.cell(65, 6, key + ":", ln=False)
        self.set_font("DJ", "B" if bold_val else "", 9)
        self.cell(0, 6, val, ln=True)

    def thead(self, cols, widths):
        self.set_fill_color(*C_BLUE)
        self.set_text_color(*C_WHITE)
        self.set_font("DJ", "B", 7)
        for c, w in zip(cols, widths):
            self.cell(w, 7, c, border=1, fill=True, align="C")
        self.ln()
        self.set_text_color(*C_BLACK)

    def trow(self, cells, widths, fill=False, highlight=False):
        if highlight:
            self.set_fill_color(*C_YELLOW_HL)
        else:
            self.set_fill_color(*C_LGRAY)
        self.set_font("DJ", "", 7)
        for cell, w in zip(cells, widths):
            self.cell(w, 6, str(cell), border=1, fill=(fill or highlight))
        self.ln()

    def bullet(self, txt, size=9, color=C_BLACK):
        self.set_font("DJ", "", size)
        self.set_text_color(*color)
        self.set_x(10)
        self.multi_cell(0, 5, "\u2022  " + txt)
        self.set_text_color(*C_BLACK)

    def numbered(self, n, title, desc, size=9):
        self.set_font("DJ", "B", size)
        self.cell(0, 6, f"{n}. {title}", ln=True)
        self.set_font("DJ", "", size - 1)
        self.multi_cell(0, 5, desc)
        self.ln(2)

    # ── pages ──────────────────────────────────────────────────────
    def page_cover(self):
        self.add_page()
        # top banner
        self.set_fill_color(*C_BLUE)
        self.rect(0, 0, 210, 60, "F")
        self.set_text_color(*C_WHITE)
        self.set_font("DJ", "B", 22)
        self.set_xy(0, 14)
        self.cell(210, 12, "ChemPrice AI", align="C", ln=True)
        self.set_font("DJ", "", 13)
        self.set_xy(0, 30)
        self.cell(210, 8, "Отчёт о рыночных ценах", align="C", ln=True)

        # product box
        self.set_fill_color(245, 248, 252)
        self.set_draw_color(*C_BLUE)
        self.set_line_width(0.5)
        self.rect(20, 70, 170, 85, "FD")
        self.set_text_color(*C_BLUE)
        self.set_font("DJ", "B", 16)
        self.set_xy(20, 78)
        self.cell(170, 10, "Poly Aluminium Chloride (PAC) SW", align="C", ln=True)
        self.set_font("DJ", "B", 12)
        self.set_xy(20, 91)
        self.cell(170, 8, "Полихлорид алюминия", align="C", ln=True)
        self.set_text_color(*C_BLACK)
        self.set_font("DJ", "", 10)
        lines = [
            "CAS: 1327-41-9  |  Al\u2082O\u2083: 28-30%",
            "Тип: Spray Dried Powder (SW grade)",
            "Назначение: Водоподготовка / плавательные бассейны",
            "Объём заказа: 60 метрических тонн",
        ]
        y = 104
        for line in lines:
            self.set_xy(20, y)
            self.cell(170, 7, line, align="C", ln=True)
            y += 8
        self.set_font("DJ", "B", 10)
        self.set_text_color(*C_BLUE)
        self.set_xy(20, y + 1)
        self.cell(170, 7, "Дата отчёта: 06.04.2026", align="C", ln=True)

        self.set_text_color(*C_GRAY)
        self.set_font("DJ", "", 8)
        self.set_xy(0, 270)
        self.cell(210, 6, "Конфиденциально — только для внутреннего использования", align="C")
        self.set_text_color(*C_BLACK)

    def page_summary(self):
        self.add_page()
        self.h1("Краткая сводка (Executive Summary)")

        self.h2("Ценовые показатели")
        self.kv("Диапазон цен FOB",  "$200-265/тонна  (30% Al\u2082O\u2083, bulk)", bold_val=True)
        self.kv("Целевая цена",       "$190-210/тонна  (при переговорах)", bold_val=True)
        self.kv("Итого за 60 тонн",   "$12,000 - $15,000", bold_val=True)
        self.kv("Целевой бюджет",     "$11,400 - $12,600  (по целевой цене)")
        self.ln(4)

        self.h2("Найденные предложения")
        self.kv("Всего предложений",      "11")
        self.kv("Производителей",         "8+")
        self.kv("Трейдеров / агрегаторов", "2-3")
        self.kv("Ценовой лидер",          "Henan Fengbai ($200-265/т, специализированный производитель)")
        self.ln(4)

        self.h2("Рыночный тренд")
        self.kv("Тренд 2026",       "Стабильный рост +9% (февраль → апрель 2026)")
        self.kv("Рынок Китая",      "$920M (2023) → $1.4B (2030)")
        self.kv("Доля Китая",       "65%+ мирового производства")
        self.kv("Осн. хабы",        "Хэнань (сырьё), Шаньдун (порты)")
        self.kv("Технотренд",       "Spray-drying: +25% к эффективности коагуляции")
        self.ln(4)

        self.h2("Ключевая рекомендация")
        self.body(
            "Запросить котировки у 5 поставщиков одновременно: Henan Fengbai, Shandong Tiancheng, "
            "HyChron, Henan Ketai, Shandong Aojin. Указать: PAC 30% Al\u2082O\u2083, SW grade, spray dried "
            "powder, 60 MT, FOB Qingdao. При объёме 60 тонн реалистична скидка до $190-210/т. "
            "Уточнить возможность пробной партии 1 MT до основного заказа.",
            size=9
        )

    def page_offers_1(self):
        self.add_page()
        self.h1("Предложения поставщиков (1-6)")

        cols   = ["№", "Поставщик", "Цена USD/т", "Al2O3%", "MOQ", "Порт", "COA", "MSDS", "Тип"]
        widths = [7,   55,           24,            14,       18,    22,     10,    10,     20]

        self.thead(cols, widths)
        rows = [
            ["1",  "Henan Fengbai Industrial",          "$200-265", "28/30%", "1 т",    "QD/TJ",    "Да", "Да", "Произв."],
            ["2",  "Shandong Tiancheng Chemical",        "$218-225", "28/30%", "1 т",    "Qingdao",  "Да", "Да", "Произв."],
            ["3",  "Weifang Fondland Chemicals",         "$208-225", "30%",    "1 т",    "Qingdao",  "Да", "Да", "Пр./Тр."],
            ["4",  "HyChron (Henan)",                   "по запр.", "28/30%", "по запр.","Qingdao", "Да", "Да", "Произв."],
            ["5",  "Henan Ketai Water Purifying Mat.",   "$185-295", "28-30%", "10 т",   "по запр.", "Да", "Да", "Произв."],
            ["6",  "Shandong Jiahua Water Treatment",    "$200-260", "28/30%", "5-10 т", "Qingdao",  "Да", "Да", "Произв."],
        ]
        for i, r in enumerate(rows):
            highlight = i == 0  # Fengbai — top pick
            self.trow(r, widths, fill=(i % 2 == 1), highlight=highlight)

        self.ln(5)
        self.set_font("DJ", "", 7)
        self.set_text_color(*C_GRAY)
        self.cell(0, 4, "* Выделено жёлтым — рекомендованный поставщик №1. QD=Qingdao, TJ=Tianjin.", ln=True)
        self.set_text_color(*C_BLACK)

        self.ln(4)
        self.h2("Детали: ТОП-3 производителя")

        details = [
            ("Henan Fengbai Industrial Co., Ltd.",
             "Провинция: Хэнань | Основан: 1999 г. | Мощность: 40,000 т/год (drinking) + 30,000 т/год (industrial)\n"
             "Экспорт: 30+ стран (Индонезия, Вьетнам, Россия, Эквадор). Полный пакет документов.\n"
             "Сайт: fengbaichemicals.com"),
            ("Shandong Tiancheng Chemical Co., Ltd.",
             "Провинция: Шаньдун, г. Цзинин | Основан: 1999 г. | Порт: Qingdao, lead time: 5-15 дней\n"
             "Цена: $218-225/т | Al2O3: 28%, 30% | MOQ: 1 т. Стабильный экспортёр.\n"
             "Сайт: tianchengchemical.com"),
            ("HyChron (Henan)",
             "Провинция: Хэнань | Опыт: 20 лет | Мощность: 150,000 т/год (крупнейшая среди выявленных)\n"
             "1 день от фабрики до Qingdao. Цена по запросу, ожидаемо $200-250/т.\n"
             "Сайт: hychron.com"),
        ]
        for name, desc in details:
            self.set_font("DJ", "B", 8)
            self.cell(0, 5, name, ln=True)
            self.set_font("DJ", "", 7)
            self.multi_cell(0, 4, desc)
            self.ln(2)

    def page_offers_2(self):
        self.add_page()
        self.h1("Предложения поставщиков (7-11)")

        cols   = ["№", "Поставщик", "Цена USD/т", "Al2O3%", "MOQ", "Порт", "COA", "MSDS", "Тип"]
        widths = [7,   55,           24,            14,       18,    22,     10,    10,     20]

        self.thead(cols, widths)
        rows = [
            ["7",  "Shandong Aojin Chemical Tech.",  "$190-250", "28/30%", "5 т",    "Qingdao",  "Да", "Да", "Произв."],
            ["8",  "Henan Yulin Chemical Co.",        "$200-210", "30%",    "по запр.","QD/TJ",   "Да", "Да", "Произв."],
            ["9",  "Wuhan AquaClear Technology",      "по запр.", "28/30%", "по запр.","SH/QD",   "Да", "Да", "Произв."],
            ["10", "Jinhe Enterprise Co. (Henan)",    "по запр.", "28/30%", "по запр.","по запр.", "Да", "Да", "Произв."],
            ["11", "Низкий сегм. (MIC / ChemBook)",  "$115-130", "28%",    "20 т",    "QD/TJ",   "—",  "—",  "Произв."],
        ]
        for i, r in enumerate(rows):
            self.trow(r, widths, fill=(i % 2 == 1))

        self.ln(5)
        self.set_font("DJ", "", 7)
        self.set_text_color(*C_GRAY)
        self.cell(0, 4,
            "Предложение №11 ($115-130/т) — PAC 28% industrial grade, MOQ 20 т. "
            "Возможно при снижении требований к чистоте.", ln=True)
        self.set_text_color(*C_BLACK)

        self.ln(4)
        self.h2("Дополнительные детали")

        details = [
            ("Shandong Aojin Chemical Technology Co., Ltd.",
             "г. Цзыбо, Шаньдун | Основан: 2009 г. | Нефтехимическая база Цзыбо\n"
             "Цена: $190-250/т | MOQ: 5 т | Lead time: 7-10 дней. Сайт: aojinchem.com"),
            ("Henan Yulin Chemical Co., Ltd.",
             "Провинция: Хэнань | Основан: 1985 г. (старейший среди выявленных)\n"
             "Цена: $200-210/т | Al2O3: 30% | Порты: Tianjin / Qingdao. Сайт: made-in-china.com"),
            ("Wuhan AquaClear Technology",
             "г. Ухань, Хубэй | Основан: 2004 г. | Экспорт в 90+ стран\n"
             "Специализация: swimming pool chemicals, water treatment. Порт: Shanghai/Qingdao."),
            ("Низкоценовой сегмент (агрегация ChemicalBook / Made-in-China)",
             "$115-130/т FOB — PAC 28% industrial grade, MOQ 20 т.\n"
             "Подходит только если Al2O3 28% достаточно и объём от 20 т. Документы по запросу."),
        ]
        for name, desc in details:
            self.set_font("DJ", "B", 8)
            self.cell(0, 5, name, ln=True)
            self.set_font("DJ", "", 7)
            self.multi_cell(0, 4, desc)
            self.ln(2)

    def page_documents(self):
        self.add_page()
        self.h1("Паспорта качества (COA) и безопасности (MSDS/SDS)")

        self.body(
            "Ниже приведены ссылки на реальные документы COA и MSDS/SDS для Poly Aluminium Chloride. "
            "Используйте для проверки соответствия спецификации и требований безопасности.",
            size=8
        )

        self.h2("COA — Сертификаты анализа (Certificate of Analysis)")

        coa_docs = [
            ("1. COA — PAC Powder (Batch PIPL/PAC/01/2019)",
             "Al2O3: 29.12%, Basicity: 42.33%, Cl: 31.80%",
             "https://5.imimg.com/data5/JB/VO/ON/SELLER-12364580/poly-aluminium-chloride-powder.pdf"),
            ("2. COA — Camachem PAC 30% (COA + TDS комбинированный)",
             "Комплексный COA + Technical Data Sheet для PAC 30%",
             "https://camachem.com/pub/media/wysiwyg/pdf/pdf/Camachem_Polyaluminium_Chloride_30_PAC_30_COA_TDS.pdf"),
            ("3. COA — PAC-D (Scribd, партия Lot 052023)",
             "Лабораторный COA, актуальная партия",
             "https://www.scribd.com/document/675563584/COA-PAC-D-LOT052023"),
            ("4. COA — Yixing Cleanwater Chemicals (Scribd)",
             "Спецификация PAC от китайского производителя",
             "https://www.scribd.com/document/635756992/Untitled"),
        ]
        for title, desc, url in coa_docs:
            self.set_font("DJ", "B", 8)
            self.cell(0, 5, title, ln=True)
            self.set_font("DJ", "", 7)
            self.cell(0, 4, desc, ln=True)
            self.set_text_color(*C_LIGHTBLUE)
            self.multi_cell(0, 4, url)
            self.set_text_color(*C_BLACK)
            self.ln(2)

        self.ln(2)
        self.h2("MSDS / SDS — Паспорта безопасности (Safety Data Sheet)")

        sds_docs = [
            ("1. MSDS — PAC Powder (polyaluminium-chloride.net, rev.002)",
             "Основной MSDS для PAC порошка, стандартный формат",
             "https://www.polyaluminium-chloride.net/pubfiles/2016/07/MSDS-Polyaluminium-Chloride_rev002.pdf"),
            ("2. SDS — Koruma Klor Alkali PAC-17 (полный GHS SDS)",
             "Развёрнутый SDS по стандарту GHS, все 16 разделов",
             "https://koruma.com/wp-content/uploads/2020/11/POLYALUMINIUM-CHLORIDE-HYDROXIDE-PAC-17-SDS5303-EN.pdf"),
            ("3. SDS — GEO Science PAC Solution (AGHS-EN)",
             "SDS для раствора PAC, формат GHS",
             "https://www.geosc.com/Assets/Files/MSDS-Files/Polyaluminum-chloride-solution-(1)/SDS-3204J-Polyaluminum-chloride-solution-AGHS-EN.pdf"),
            ("4. SDS — Redox PAC Solution (Rev.7, 2025) — АКТУАЛЬНЫЙ",
             "Последняя редакция 2025 года",
             "https://redox.com/wp-content/sds/3154.pdf"),
            ("5. SDS — Aztec Chemicals PAC 10-18%",
             "SDS для раствора PAC 10-18%",
             "https://www.aztecchemicals.com/wp-content/uploads/2020/05/Polyaluminium-Chloride.pdf"),
            ("6. SDS — Sulaksh Chemicals PAC 10%",
             "Индийский производитель, формат MSDS",
             "https://sulakshchemicals.com/Poly-Aluminum-ChlorideMSDS(Sulaksh%20Chemicals).pdf"),
            ("7. SDS — Allswim PAC Hydroxide Sulphate (swimming pool grade)",
             "Для бассейнового применения",
             "https://www.allswimltd.com/msds/Polyaluminium-Chloride-Hydroxide-Sulphate.pdf"),
            ("8. SDS — ECHEMI PAC (онлайн интерактивный)",
             "Онлайн-версия SDS с возможностью скачивания",
             "https://www.echemi.com/sds/polyaluminum-chloride-pac-water-treatment-chemical-pd1711081006.html"),
        ]
        for title, desc, url in sds_docs:
            self.set_font("DJ", "B", 8)
            self.cell(0, 5, title, ln=True)
            self.set_font("DJ", "", 7)
            self.cell(0, 4, desc, ln=True)
            self.set_text_color(*C_LIGHTBLUE)
            self.multi_cell(0, 4, url)
            self.set_text_color(*C_BLACK)
            self.ln(1)

    def page_market(self):
        self.add_page()
        self.h1("Рынок и бенчмарки")

        self.h2("Внутренние цены Китая (CNY/тонна)")
        cols = ["Дата", "Цена CNY/т", "Цена USD/т", "Примечание"]
        widths = [35, 35, 35, 75]
        self.thead(cols, widths)
        rows_cn = [
            ["2026-02-28", "1,778 CNY", "~$245", "Базовая цена SunSirs (Shengyi She)"],
            ["2026-04-09", "1,942 CNY", "~$268", "Средняя рыночная, содержание >28%"],
            ["Прогноз",    "1,900-1,950 CNY", "~$262-269", "Ожидаемый диапазон"],
        ]
        for i, r in enumerate(rows_cn):
            self.trow(r, widths, fill=(i % 2 == 1))

        self.ln(6)
        self.h2("Экспортные цены FOB (USD/тонна) по grade")
        cols2  = ["Grade Al2O3%", "Диапазон USD/т", "Типичная цена", "MOQ"]
        widths2 = [40, 42, 42, 56]
        self.thead(cols2, widths2)
        rows_ex = [
            ["28% industrial",       "$115-200", "$180/т", "10-20 т"],
            ["30% industrial",       "$200-265", "$220/т", "1-10 т"],
            ["30% drinking water",   "$240-300", "$260/т", "5-10 т"],
            ["30% spray dried prem.","$270-350", "$300/т", "5 т"],
        ]
        for i, r in enumerate(rows_ex):
            highlight = i == 1  # наш случай
            self.trow(r, widths2, fill=(i % 2 == 1), highlight=highlight)
        self.set_font("DJ", "", 7)
        self.set_text_color(*C_GRAY)
        self.cell(0, 4, "* Выделено жёлтым — наш случай: 30% industrial, 60 тонн.", ln=True)
        self.set_text_color(*C_BLACK)

        self.ln(6)
        self.h2("Рыночная ситуация и тренды")
        bullets = [
            "Тренд 2026: стабильный рост +9% с февраля по апрель 2026 года.",
            "Объём рынка Китая: $920M (2023) → $1.4B (2030), CAGR ~6%.",
            "Доля Китая: 65%+ мирового производства PAC.",
            "Основные хабы: Хэнань (бокситы, сырьё), Шаньдун (порты Qingdao/Tianjin).",
            "Чжэцзян: premium/specialty grades.",
            "Технотренд: spray-drying технология — улучшенная однородность частиц, +25% к эффективности коагуляции.",
            "Крупнейший потребитель: водоподготовка, сточные воды, бассейны.",
        ]
        for b in bullets:
            self.bullet(b, size=8)

    def page_recommendations(self):
        self.add_page()
        self.h1("Рекомендации и план действий")

        self.h2("ТОП-3 рекомендуемых поставщика")
        top3 = [
            ("Henan Fengbai Industrial",
             "Крупнейший специализированный производитель PAC: 40,000 т/год drinking grade + "
             "30,000 т/год industrial. Экспорт в 30+ стран включая Россию. Полная документация. "
             "Наиболее подходит для SW grade при 60 т."),
            ("Shandong Tiancheng Chemical",
             "Чёткая цена $218-225/т, порт Qingdao, lead time 5-15 дней. "
             "Работает с 1999 г. Проверенный экспортёр. Хорошее соотношение цены и надёжности."),
            ("HyChron (Henan)",
             "Крупнейшая мощность среди выявленных: 150,000 т/год. "
             "1 день от фабрики до Qingdao. Цена по запросу — при 60 т можно ожидать $195-215/т."),
        ]
        for i, (name, desc) in enumerate(top3, 1):
            self.numbered(i, name, desc, size=9)

        self.h2("Рекомендуемые действия")
        actions = [
            ("Запросить котировки у 5 поставщиков",
             "Fengbai, Tiancheng, HyChron, Henan Ketai, Shandong Aojin — одновременно. "
             "Конкуренция между поставщиками снижает цену."),
            ("Указать точные требования в RFQ",
             "PAC 30% Al2O3, SW / swimming pool grade, spray dried powder, "
             "60 MT, FOB Qingdao, COA + MSDS обязательны, упаковка 25 кг PP мешки на паллетах."),
            ("Запросить NSF/ANSI 60 или ISO 9001",
             "Для плавательных бассейнов желательна сертификация NSF/ANSI 60. "
             "ISO 9001 — минимальный стандарт качества процессов."),
            ("Пробная партия 1 MT",
             "До основного заказа 60 т запросить пробную партию 1 MT с COA текущей партии. "
             "Это стандартная практика и снижает риск."),
            ("Целевая цена при переговорах",
             "$190-210/т FOB при объёме 60 т. Текущие листовые цены $218-265/т — "
             "скидка 10-15% реалистична для такого объёма."),
        ]
        for i, (title, desc) in enumerate(actions, 1):
            self.numbered(i, title, desc, size=9)

        self.ln(2)
        self.h2("Логистика")
        logistics = [
            "60 тонн = ~2,400 мешков по 25 кг = 2-3 контейнера 20' FCL или 1 контейнер 40' FCL.",
            "Порт отгрузки: Qingdao (ближайший к Шаньдун/Хэнань, самый эффективный маршрут).",
            "Упаковка: PP woven bags 25 кг на паллетах, shrink-wrapped.",
            "Lead time: 5-15 дней производство + 20-35 дней морской фрахт (в зависимости от порта назначения).",
            "Инкотермс: FOB Qingdao — рекомендовано для контроля фрахта на стороне покупателя.",
        ]
        for l in logistics:
            self.bullet(l, size=8)

        self.ln(4)
        self.h2("Предупреждения")
        warnings = [
            "PAC 28% и 30% — разные grades, цена и применение отличаются. Уточните требования.",
            "Для плавательных бассейнов требуется SW grade (Swimming pool / drinking water). Уточните у поставщика.",
            "Предложение №11 ($115-130/т) — это PAC 28% industrial, может не подойти для SW применения.",
            "Проверяйте срок годности партии и условия хранения (герметичная упаковка, сухое место).",
        ]
        for w in warnings:
            self.bullet(w, size=8, color=C_RED)

    # ── entry point ────────────────────────────────────────────────
    def build(self, output_path: str):
        self.page_cover()
        self.page_summary()
        self.page_offers_1()
        self.page_offers_2()
        self.page_documents()
        self.page_market()
        self.page_recommendations()
        self.output(output_path)
        return output_path


def generate_pac_report(output_path: str = None) -> str:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    if not output_path:
        output_path = os.path.join(OUTPUT_DIR, "pac_full_report.pdf")
    pdf = PACPDF()
    pdf.build(output_path)
    print(f"PDF создан: {output_path}")
    return output_path


if __name__ == "__main__":
    generate_pac_report()
