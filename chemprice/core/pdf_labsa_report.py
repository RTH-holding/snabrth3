"""Генератор PDF-отчёта для LABSA (АБСК) на русском языке."""
import os
from fpdf import FPDF

FONT_REG  = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
OUTPUT_DIR = "output"

C_BLUE      = (26, 82, 118)
C_LBLUE     = (52, 152, 219)
C_GRAY      = (100, 100, 100)
C_LGRAY     = (220, 220, 220)
C_HL        = (255, 255, 180)
C_WHITE     = (255, 255, 255)
C_BLACK     = (0, 0, 0)
C_RED       = (180, 50, 50)


class LABSAPDF(FPDF):
    def __init__(self):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.add_font("DJ", style="",  fname=FONT_REG)
        self.add_font("DJ", style="B", fname=FONT_BOLD)
        self.set_auto_page_break(auto=True, margin=15)

    # ── chrome ─────────────────────────────────────────────────────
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
        self.cell(0, 5, "ChemPrice AI | Конфиденциально | Дата: 09.04.2026", align="C")
        self.set_text_color(*C_BLACK)

    # ── helpers ────────────────────────────────────────────────────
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
            self.set_fill_color(*C_HL)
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

    # ── pages ───────────────────────────────────────────────────────
    def page_cover(self):
        self.add_page()
        self.set_fill_color(*C_BLUE)
        self.rect(0, 0, 210, 60, "F")
        self.set_text_color(*C_WHITE)
        self.set_font("DJ", "B", 22)
        self.set_xy(0, 14)
        self.cell(210, 12, "ChemPrice AI", align="C", ln=True)
        self.set_font("DJ", "", 13)
        self.set_xy(0, 30)
        self.cell(210, 8, "Отчёт о рыночных ценах", align="C", ln=True)

        self.set_fill_color(245, 248, 252)
        self.set_draw_color(*C_BLUE)
        self.set_line_width(0.5)
        self.rect(20, 70, 170, 90, "FD")

        self.set_text_color(*C_BLUE)
        self.set_font("DJ", "B", 16)
        self.set_xy(20, 78)
        self.cell(170, 10, "LABSA (АБСК)", align="C", ln=True)
        self.set_font("DJ", "B", 12)
        self.set_xy(20, 91)
        self.cell(170, 8, "Алкилбензолсульфокислота", align="C", ln=True)
        self.set_text_color(*C_BLACK)
        self.set_font("DJ", "", 10)
        lines = [
            "CAS: 27176-87-0  |  HS Code: 3402.11",
            "Содержание LABSA: 96% min",
            "Применение: производство детергентов, ПАВ, порошков",
            "Стандартный сорт: техническая чистота",
        ]
        y = 105
        for line in lines:
            self.set_xy(20, y)
            self.cell(170, 7, line, align="C", ln=True)
            y += 8
        self.set_font("DJ", "B", 10)
        self.set_text_color(*C_BLUE)
        self.set_xy(20, y + 1)
        self.cell(170, 7, "Дата отчёта: 09.04.2026", align="C", ln=True)

        self.set_text_color(*C_GRAY)
        self.set_font("DJ", "", 8)
        self.set_xy(0, 270)
        self.cell(210, 6, "Конфиденциально — только для внутреннего использования", align="C")
        self.set_text_color(*C_BLACK)

    def page_summary(self):
        self.add_page()
        self.h1("Краткая сводка (Executive Summary)")

        self.h2("Ценовые показатели")
        self.kv("Диапазон цен FOB",   "$900-1,250/тонна  (96%, MOQ ~17 MT)", bold_val=True)
        self.kv("Типичная цена",       "$1,000-1,100/тонна  (96%, стандартный объём)", bold_val=True)
        self.kv("Целевая цена",        "$950-1,100/тонна  (при переговорах)", bold_val=True)
        self.kv("ChemAnalyst (июнь 2025)", "$1,418/тонна FOB Qingdao — верхняя граница")
        self.ln(4)

        self.h2("Найденные поставщики")
        self.kv("Производителей",         "7 (включая Sinopec JV)")
        self.kv("Трейдеров",              "7")
        self.kv("Ценовой лидер (дёшево)", "Shandong Jinqi ($900-1,200/т) и Henan Chemger ($900-1,250/т)")
        self.kv("Самый надёжный",         "Jintung Petrochemical (СП SINOPEC, $1,150-1,250/т)")
        self.ln(4)

        self.h2("Рыночный тренд")
        self.kv("Тренд",           "РОСТ: +1.9% после Лунного Нового года 2025, продолжается")
        self.kv("Рынок LABSA",     "~$4,759M к 2029, CAGR 1.90%")
        self.kv("Доля Китая",      "крупнейший производитель, 65%+ мирового экспорта")
        self.kv("Осн. импортёры",  "Бангладеш 29%, Узбекистан, Непал — 65% мирового импорта")
        self.kv("Себестоимость",   "LAB 60-70% + серная кислота 15-20% + энергия 10-25%")
        self.ln(4)

        self.h2("ТОП-3 для первого контакта")
        top3 = [
            "1. Jintung Petrochemical — #1 в Китае, СП SINOPEC, 50K т/год экспорта. Наиболее надёжный.",
            "2. Henan Aslan Chemical — 160K т/год мощности, экспортно-ориентированный, оптимальная цена.",
            "3. Shandong Jinqi Chemical — $900-1,200/т FOB Qingdao, MOQ 17 MT, хорошая цена.",
        ]
        for t in top3:
            self.bullet(t, size=9)

    def page_manufacturers_1(self):
        self.add_page()
        self.h1("Производители LABSA (1-4)")

        cols   = ["№", "Поставщик", "Город", "Мощность", "Цена USD/т", "MOQ", "Порт", "COA", "MSDS"]
        widths = [7,   48,           24,       28,          24,           16,    22,     10,    11]

        self.thead(cols, widths)
        rows = [
            ["1", "Jintung Petrochemical Corp.",  "Нанкин, Цзянсу", "50K т/год (экспорт)", "$1,150-1,250", "17.6 MT", "Shanghai/NJ", "Да", "Да"],
            ["2", "Henan Aslan Chemical",          "Хэнань",         "160K т/год (линейка)", "по запросу",  "по запр.", "QD/TJ",       "Да", "Да"],
            ["3", "Sinopec Jinling Petrochem.",    "Нанкин, Цзянсу", "крупная (госкомп.)",   "через дистр.","через дист.","Nanjing",   "Да", "Да"],
            ["4", "Nanjing Gige Chemical",         "Нанкин, Цзянсу", "top-5 мировой",        "по запросу",  "по запр.", "Nanjing",     "Да", "Да"],
        ]
        for i, r in enumerate(rows):
            self.trow(r, widths, fill=(i % 2 == 1), highlight=(i == 0))

        self.ln(5)
        self.set_font("DJ", "", 7)
        self.set_text_color(*C_GRAY)
        self.cell(0, 4, "* Выделено жёлтым — рекомендованный поставщик №1.", ln=True)
        self.set_text_color(*C_BLACK)

        self.ln(4)
        self.h2("Детали производителей 1-4")

        details = [
            ("1. Jintung Petrochemical Corp., Ltd. (СП SINOPEC + Ho Tung)",
             "Нанкин, Цзянсу | Основан: 1993 г. | 3 комплекса LAB, 10+ установок LAS\n"
             "80K т/год LAB + 50K т/год LABSA (экспорт). Цена: $1,150-1,250/т FOB, MOQ: 17.6 MT\n"
             "Упаковка: 210-215 кг drums, IBC 1000 кг, flexitank | Сертификации: ISO, SINOPEC\n"
             "Сайт: jintung.com.cn | Made-in-China: jintung.en.made-in-china.com"),
            ("2. Henan Aslan Chemical Co., Ltd.",
             "Хэнань, 100 км от Чжэнчжоу | Площадь завода: 70,000 м²\n"
             "Мощность: 160K т/год (LABSA + SLES + SLS + AOS). Порты: Qingdao / Tianjin\n"
             "Цена по запросу, ожидаемо $950-1,100/т. Сертификации: ISO\n"
             "Сайт: aslanchemical.com"),
            ("3. Sinopec Jinling Petrochemical (госкомпания SINOPEC)",
             "Нанкин, Цзянсу | Подразделение крупнейшей нефтехимической компании Китая\n"
             "Не продаёт напрямую мелким покупателям — работает через дистрибуторов.\n"
             "Сертификации: SINOPEC стандарты, ISO. Сайт: sinopec.com"),
            ("4. Nanjing Gige Chemical (Нанкин-5 мировых)",
             "Нанкин, Цзянсу | Входит в top-5 мировых производителей LABSA\n"
             "Рядом с CEPSA, ISU, Ho Tung Chemical по масштабу. Цена по запросу.\n"
             "Сертификации: ISO"),
        ]
        for name, desc in details:
            self.set_font("DJ", "B", 8)
            self.cell(0, 5, name, ln=True)
            self.set_font("DJ", "", 7)
            self.multi_cell(0, 4, desc)
            self.ln(2)

    def page_manufacturers_2(self):
        self.add_page()
        self.h1("Производители LABSA (5-7)")

        cols   = ["№", "Поставщик", "Город", "Мощность", "Цена USD/т", "MOQ", "Порт", "COA", "MSDS"]
        widths = [7,   48,           24,       28,          24,           16,    22,     10,    11]

        self.thead(cols, widths)
        rows = [
            ["5", "Guangzhou Zhonghai Chemical",  "Гуанчжоу, Гуандун", "средняя",         "~$897 (внутр.)", "по запр.", "Guangzhou", "Да", "Да"],
            ["6", "Shandong Jinqi Chemical",       "Шаньдун",           "нет данных",       "$900-1,200",     "17 MT",    "Qingdao",   "Да", "Да"],
            ["7", "Shandong Panuo Chemical",       "Шаньдун",           "1,000+ т/мес.",    "по запросу",     "по запр.", "Qingdao",   "—",  "—"],
        ]
        for i, r in enumerate(rows):
            highlight = i == 1  # Jinqi — лучшая цена
            self.trow(r, widths, fill=(i % 2 == 1), highlight=highlight)

        self.ln(5)
        self.set_font("DJ", "", 7)
        self.set_text_color(*C_GRAY)
        self.cell(0, 4, "* Выделено жёлтым — Shandong Jinqi: лучшая стартовая цена ($900-1,200/т FOB).", ln=True)
        self.set_text_color(*C_BLACK)

        self.ln(4)
        self.h2("Детали производителей 5-7")

        details = [
            ("5. Guangzhou Zhonghai Chemical Co., Ltd. (дочка China Shipping Group)",
             "Нанша, Гуанчжоу, Гуандун | Основан: 2017 г.\n"
             "Внутренняя цена: ~6,500 CNY/т (~$897/т). Дочерняя компания China Shipping Group.\n"
             "Производство ПАВ включая додецилбензолсульфокислоту.\n"
             "Сайт: gzzhchem.com"),
            ("6. Shandong Jinqi Chemical Co., Ltd. (ценовой лидер)",
             "Провинция Шаньдун | Цена: $900-1,200/т FOB Qingdao | MOQ: 17 MT\n"
             "Упаковка: 210 кг drums. Листинг на Made-in-China как manufacturer.\n"
             "Источник: sdjqlhg.en.made-in-china.com"),
            ("7. Shandong Panuo Chemical Co., Ltd.",
             "Провинция Шаньдун | Мощность: 1,000+ т/месяц (12,000+ т/год)\n"
             "Цена по запросу. Данные с GuideChem как производитель.\n"
             "Источник: china.guidechem.com"),
        ]
        for name, desc in details:
            self.set_font("DJ", "B", 8)
            self.cell(0, 5, name, ln=True)
            self.set_font("DJ", "", 7)
            self.multi_cell(0, 4, desc)
            self.ln(2)

        self.ln(4)
        self.h1("Трейдеры LABSA (1-7)")

        cols2  = ["№", "Поставщик", "Город", "Опыт", "Цена USD/т", "MOQ", "Экспорт", "COA", "MSDS"]
        widths2 = [7,  50,           24,       14,      22,           16,    24,        10,    11]

        self.thead(cols2, widths2)
        trows = [
            ["1", "Hefei TNJ Chemical Industry",       "Хэфэй, Аньхуэй",  "с 2001", "по запросу",  "по запр.", "глобальный", "Да", "Да"],
            ["2", "Fengchen Group Co.",                 "Цзянсу",           "—",      "по запросу",  "по запр.", "глобальный", "Да", "Да"],
            ["3", "Zhengzhou Meiya Chemical",           "Чжэнчжоу, Хэнань","с 2005", "по запросу",  "по запр.", "13+ лет",    "Да", "Да"],
            ["4", "Shanghai Deborn Co.",                "Шанхай, Пудун",   "с 2013", "по запросу",  "по запр.", "30+ стран",  "Да", "Да"],
            ["5", "Henan Chemger Group",                "Хэнань",           "—",      "$900-1,250",  "17.2 MT",  "глобальный", "Да", "—"],
            ["6", "Hebei Zhongaotai Import & Export",  "Хэбэй",            "—",      "по запросу",  "по запр.", "—",          "—",  "—"],
            ["7", "Tianjin Cangtu Import & Export",    "Тяньцзинь",        "—",      "по запросу",  "по запр.", "Tianjin",    "—",  "—"],
        ]
        for i, r in enumerate(trows):
            self.trow(r, widths2, fill=(i % 2 == 1))

    def page_documents(self):
        self.add_page()
        self.h1("Паспорта безопасности (MSDS/SDS)")

        self.body(
            "Ниже приведены ссылки на реальные паспорта безопасности для LABSA 96%. "
            "Используйте для проверки требований безопасности, перевозки и хранения. "
            "COA в открытом доступе не обнаружены — запрашивать у поставщика при каждой партии.",
            size=8
        )
        self.ln(2)

        self.h2("MSDS / SDS — Паспорта безопасности")

        docs = [
            ("1. MSDS — LABSA (Union Chemicals Factory, UCF)",
             "Общий MSDS для LABSA. Охватывает физ-хим свойства, опасности, меры безопасности.",
             "https://www.ucf.ae/wp-content/uploads/2019/04/labsa-msds.pdf"),
            ("2. SDS — LABSA 96% (TRC Corporation, англ., полный формат GHS)",
             "Полный SDS по GHS для LABSA 96%. Все 16 разделов. Актуальный документ (2023).",
             "https://www.trc-corp.com/wp-content/uploads/2023/10/LABSA-96-SDS-English.pdf"),
            ("3. MSDS — Yeser LABSA 96% (Yeser Chemicals, детальный)",
             "Детальный MSDS от Yeser Chemicals. Включает транспортные требования.",
             "https://yeserchem.com/wp-content/uploads/2023/02/MSDS-Yeser%C2%AE-LABSA-96-Rev..pdf"),
            ("4. MSDS — SK Group LABSA",
             "Стандартный MSDS от SK Group для LABSA.",
             "http://www.skgroup.org/msds-labsa.pdf"),
            ("5. MSDS — Ittehad Chemicals LABSA (финальная версия)",
             "MSDS от Ittehad Chemicals. Содержит данные по токсичности и экологической безопасности.",
             "https://ittehadchemicals.com/wp-content/uploads/2020/01/8.-MSDS-LABSA-Final.pdf"),
        ]
        for title, desc, url in docs:
            self.set_font("DJ", "B", 8)
            self.cell(0, 5, title, ln=True)
            self.set_font("DJ", "", 7)
            self.cell(0, 4, desc, ln=True)
            self.set_text_color(*C_LBLUE)
            self.multi_cell(0, 4, url)
            self.set_text_color(*C_BLACK)
            self.ln(3)

        self.ln(2)
        self.h2("COA — Сертификаты анализа")
        self.set_fill_color(255, 243, 205)
        self.set_draw_color(200, 150, 0)
        self.set_line_width(0.3)
        self.rect(10, self.get_y(), 190, 20, "FD")
        self.set_xy(13, self.get_y() + 3)
        self.set_font("DJ", "B", 8)
        self.cell(0, 5, "Важно: публичные COA для LABSA не найдены.", ln=True)
        self.set_xy(13, self.get_y())
        self.set_font("DJ", "", 7)
        self.cell(0, 4,
            "COA предоставляется поставщиком при каждой партии. "
            "Запрашивать COA текущей партии (batch-specific) у каждого поставщика в RFQ.",
            ln=True)
        self.set_draw_color(*C_BLACK)
        self.set_line_width(0.2)
        self.ln(25)

        self.h2("Ключевые параметры COA для LABSA 96%")
        cols = ["Параметр", "Норматив (типичный)", "Метод"]
        widths = [70, 60, 60]
        self.thead(cols, widths)
        specs = [
            ["Содержание LABSA (активное вещество)", ">= 96%",     "Кислотно-основное титрование"],
            ["Цвет (Klett)",                          "<= 30",      "ASTM D 1209"],
            ["Кислотное число",                       "195-205 mgKOH/g","ISO 2114"],
            ["Сульфат (H2SO4)",                       "<= 2.0%",    "Потенциометрия"],
            ["Вода (H2O)",                            "<= 1.0%",    "Karl Fischer"],
            ["Несульфонированные вещества (USM)",     "<= 2.0%",    "ASTM D3232"],
        ]
        for i, r in enumerate(specs):
            self.trow(r, widths, fill=(i % 2 == 1))

    def page_market(self):
        self.add_page()
        self.h1("Рынок и бенчмарки")

        self.h2("Текущие цены LABSA 96% (2025-2026)")
        cols = ["Рынок", "Цена", "Примечание"]
        widths = [45, 45, 100]
        self.thead(cols, widths)
        mrows = [
            ["Внутренний Китай",       "~6,500 CNY/т (~$897)", "SunSirs / oilchem.net, 2025"],
            ["FOB Qingdao/Shanghai",   "$900-1,250 USD/т",      "Made-in-China / Alibaba, 2025-2026"],
            ["FOB (средняя)",          "$1,000-1,100 USD/т",    "типичная для 96%, MOQ 17-20 MT"],
            ["ChemAnalyst (China avg)","$1,418 USD/MT",         "июнь 2025, FOB Qingdao — максимум"],
        ]
        for i, r in enumerate(mrows):
            highlight = i == 2
            self.trow(r, widths, fill=(i % 2 == 1), highlight=highlight)
        self.set_font("DJ", "", 7)
        self.set_text_color(*C_GRAY)
        self.cell(0, 4, "* Выделено жёлтым — наиболее реалистичная цена для стандартного объёма.", ln=True)
        self.set_text_color(*C_BLACK)

        self.ln(5)
        self.h2("Ценовой тренд")
        trend_pts = [
            "Тренд: РОСТ — цены выросли на ~1.9% после Лунного Нового года 2025 (февраль).",
            "Драйверы роста: повышение стоимости LAB (60-70% себестоимости LABSA).",
            "Рост спроса от детергентной отрасли; LABSA — биоразлагаемый ПАВ (преимущество).",
            "Прогноз: устойчивый рост из-за давления на сырьё (LAB + серная кислота).",
        ]
        for t in trend_pts:
            self.bullet(t, size=8)

        self.ln(4)
        self.h2("Структура себестоимости LABSA")
        cols2  = ["Компонент", "Доля в себестоимости", "Примечание"]
        widths2 = [60, 50, 80]
        self.thead(cols2, widths2)
        cost_rows = [
            ["LAB (linear alkylbenzene)", "60-70%", "Ключевое сырьё — производится из керосина"],
            ["Серная кислота / олеум",    "15-20%", "Агент сульфонирования"],
            ["Энергия + прочее",          "10-25%", "Электроэнергия, вода, обслуживание"],
        ]
        for i, r in enumerate(cost_rows):
            self.trow(r, widths2, fill=(i % 2 == 1))

        self.ln(5)
        self.h2("Основные производственные хабы Китая")
        hubs = [
            "Цзянсу / Нанкин — крупнейший хаб: Jintung, Sinopec Jinling, Nanjing Gige. Интегрирован с нефтехимией.",
            "Шаньдун — второй хаб: Jinqi, Panuo. Близость к порту Qingdao — быстрая отгрузка.",
            "Хэнань — крупные мощности: Aslan (160K т/год), Chemger. Удалённость от портов компенсируется объёмом.",
        ]
        for h in hubs:
            self.bullet(h, size=8)

        self.ln(4)
        self.h2("Ключевые мировые производители LAB (сырьё для LABSA)")
        cols3  = ["Компания", "Страна", "Мощность LAB / Роль"]
        widths3 = [60, 35, 95]
        self.thead(cols3, widths3)
        lab_rows = [
            ["CEPSA (Moeve)",       "Испания",      "600 кт/год — крупнейший в мире производитель LAB"],
            ["Sasol",               "ЮАР",          "крупный производитель LAB"],
            ["ISU Chemical",        "Южная Корея",   "крупный, поставляет в Азию"],
            ["Jintung Petrochemical","Китай (СП SINOPEC)","80,000+ МТ/год LAB"],
            ["Indorama Ventures",   "Таиланд",       "крупный, экспорт в Азию"],
            ["Ho Tung Chemical",    "Тайвань",       "партнёр Jintung"],
            ["Fogla Group",         "Индия",         "региональный лидер в Южной Азии"],
        ]
        for i, r in enumerate(lab_rows):
            self.trow(r, widths3, fill=(i % 2 == 1))

    def page_recommendations(self):
        self.add_page()
        self.h1("Рекомендации и план действий")

        self.h2("ТОП-3 производителя (приоритет)")
        top3 = [
            ("Jintung Petrochemical Corp. (СП SINOPEC)",
             "Безусловный #1 в Китае: вертикально интегрированный (LAB → LABSA), 50K т/год экспорта. "
             "СП с SINOPEC — высшая надёжность и стабильность качества. Цена $1,150-1,250/т "
             "немного выше рынка, но оправдана репутацией. MOQ: 17.6 MT (1 контейнер 20')."),
            ("Henan Aslan Chemical Co., Ltd.",
             "160K т/год мощностей — одна из крупнейших среди выявленных. Экспортно-ориентированный, "
             "modern facility 70,000 м². Хорошее соотношение цена/качество. "
             "Цена по запросу — ожидаемо $950-1,100/т при вашем объёме."),
            ("Shandong Jinqi Chemical Co., Ltd.",
             "Ценовой лидер: $900-1,200/т FOB Qingdao. MOQ: 17 MT. "
             "Близость к порту Qingdao — короткий lead time. "
             "Оптимальный выбор для минимизации бюджета."),
        ]
        for i, (name, desc) in enumerate(top3, 1):
            self.numbered(i, name, desc, size=9)

        self.h2("Запасные варианты (трейдеры)")
        backup = [
            "TNJ Chemical (Хэфэй) — крупный трейдер с 2001 г., надёжный, глобальный экспорт.",
            "Meiya Chemical (Чжэнчжоу) — 13+ лет опыта, Хэнань, ISO сертификация.",
            "Henan Chemger — цена $900-1,250/т, MOQ 17.2 MT — аналог Jinqi через трейдера.",
        ]
        for b in backup:
            self.bullet(b, size=8)

        self.ln(4)
        self.h2("Что указать при запросе (RFQ)")
        rfq = [
            "Продукт: LABSA 96% min, CAS 27176-87-0, HS Code 3402.11",
            "Объём: указать конкретный (например 1 FCL = ~17 MT или 2 FCL = ~34 MT)",
            "Упаковка: 210 кг iron/plastic drums ИЛИ flexitank (дешевле для крупных партий)",
            "Инкотермс: FOB Qingdao или FOB Shanghai (на выбор поставщика)",
            "Документы: COA текущей партии + MSDS + фото продукта и упаковки",
            "Сертификации: ISO 9001 (обязательно), NSF (если для питьевой воды)",
            "Условия оплаты: T/T 30% аванс + 70% до отгрузки ИЛИ L/C at sight",
        ]
        for r in rfq:
            self.bullet(r, size=8)

        self.ln(4)
        self.h2("Целевая цена и условия")
        self.kv("Целевая цена",         "$950-1,100/тонна FOB  (зависит от объёма и курса LAB)", bold_val=True)
        self.kv("Диапазон рынка",       "$900-1,250/тонна (реальные предложения 2025-2026)")
        self.kv("Объём 1 контейнер",    "~17-17.6 MT (20' FCL) = $16,150-20,800 всего")
        self.kv("Объём 2 контейнера",   "~34-35 MT (2x20' FCL) = скидка 3-7% реалистична")
        self.kv("Условия оплаты",       "T/T: 30% advance + 70% before shipment (стандарт для Китая)")
        self.kv("Инспекция",            "SGS / Intertek третьей стороной — рекомендуется для 1-й сделки")

        self.ln(4)
        self.h2("Предупреждения")
        warnings = [
            "LABSA — агрессивная кислота (pH ~1-2). Требует специальной упаковки и хранения.",
            "Drums: предпочтительно полиэтилен или эпоксидное покрытие, НЕ обычная сталь без покрытия.",
            "Проверяйте содержание активного вещества и цвет — ухудшение при длительном хранении.",
            "Flexitank: дешевле для партий >20 MT, но требует специального оборудования при выгрузке.",
            "Цена LAB (сырьё) волатильна — фиксируйте цену в контракте на момент заказа.",
        ]
        for w in warnings:
            self.bullet(w, size=8, color=C_RED)

    # ── entry point ────────────────────────────────────────────────
    def build(self, output_path: str):
        self.page_cover()
        self.page_summary()
        self.page_manufacturers_1()
        self.page_manufacturers_2()
        self.page_documents()
        self.page_market()
        self.page_recommendations()
        self.output(output_path)
        return output_path


def generate_labsa_report(output_path: str = None) -> str:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    if not output_path:
        output_path = os.path.join(OUTPUT_DIR, "labsa_full_report.pdf")
    pdf = LABSAPDF()
    pdf.build(output_path)
    print(f"PDF создан: {output_path}")
    return output_path


if __name__ == "__main__":
    generate_labsa_report()
