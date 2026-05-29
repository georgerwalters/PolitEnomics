"""
data/indicators.py
------------------
The heart of PolitEconomics: every indicator the app can show is defined here.

Each indicator is a Python dictionary describing:
  - id            : unique slug used in API calls (no spaces, lowercase)
  - name          : display name shown to users
  - category      : which of the 6 topic buckets it belongs to
  - source        : which API to fetch from ('world_bank', 'fred', 'oecd')
  - source_code   : the code for that indicator on the external API
  - unit          : what the values are measured in (e.g. "%" or "US$")
  - format        : how to format numbers in the UI
                    'currency' → $68,000  |  'percent' → 14.2%  |  'number' → 41.3
  - higher_is_better : True / False / None (neutral, like trade balance)
  - explainer     : plain-English paragraph shown in the "What does this mean?" panel

To add a new indicator: copy any existing block, change the fields, and append it
to the INDICATORS list in the right category section.
"""

# ---------------------------------------------------------------------------
# Categories
# The six topic buckets shown in the Category dropdown.
# ---------------------------------------------------------------------------
CATEGORIES = [
    {"id": "purchasing_power",  "name": "Purchasing Power & Real Wages"},
    {"id": "cost_of_living",    "name": "Cost of Living vs Income"},
    {"id": "labour_market",     "name": "Labour Market"},
    {"id": "government_fiscal", "name": "Government Spending & Fiscal Policy"},
    {"id": "tax_redistribution","name": "Tax Rates & Redistribution"},
    {"id": "trade_currency",    "name": "Trade & Currency"},
]


# ---------------------------------------------------------------------------
# Indicators
# ---------------------------------------------------------------------------
INDICATORS = [

    # =========================================================================
    # CATEGORY 1 — Purchasing Power & Real Wages
    # =========================================================================
    {
        "id":               "gdp_per_capita_ppp",
        "name":             "GDP per Capita (PPP-adjusted)",
        "category":         "purchasing_power",
        "source":           "world_bank",
        "source_code":      "NY.GDP.PCAP.PP.CD",
        "unit":             "Intl. $",
        "format":           "currency",
        "higher_is_better": True,
        "explainer": (
            "Measures the total value of goods and services produced in a country, "
            "divided by its population, and adjusted for differences in price levels "
            "between countries (Purchasing Power Parity, PPP). PPP adjustment makes "
            "the comparison fair: a dollar stretches further in Vietnam than in "
            "Switzerland. This is the most widely-used single measure of average "
            "material living standards. A higher number means higher average "
            "prosperity — though it says nothing about inequality within the country."
        ),
    },
    {
        "id":               "gni_per_capita_ppp",
        "name":             "GNI per Capita (PPP-adjusted)",
        "category":         "purchasing_power",
        "source":           "world_bank",
        "source_code":      "NY.GNP.PCAP.PP.CD",
        "unit":             "Intl. $",
        "format":           "currency",
        "higher_is_better": True,
        "explainer": (
            "Gross National Income (GNI) measures income earned by a country's "
            "residents — including earnings from abroad — divided by population. "
            "Unlike GDP, it captures remittances sent home by migrants and profits "
            "earned overseas. This matters: Ireland's GNI is much lower than its GDP "
            "because large multinational profits are counted in GDP but flow abroad. "
            "PPP-adjusted for fair cross-country comparison."
        ),
    },
    {
        "id":               "gdp_growth",
        "name":             "Real GDP Growth Rate",
        "category":         "purchasing_power",
        "source":           "world_bank",
        "source_code":      "NY.GDP.MKTP.KD.ZG",
        "unit":             "%",
        "format":           "percent",
        "higher_is_better": True,
        "explainer": (
            "The annual percentage change in a country's total economic output, "
            "adjusted for inflation ('real' means inflation has been stripped out). "
            "This is the headline growth number you see in news reports. Sustained "
            "positive growth generally means more jobs and rising incomes. Two "
            "consecutive negative quarters is the classic definition of a recession. "
            "Fast-growing emerging economies are often growing from a lower base — "
            "so 6% growth in India is a very different thing from 6% in Germany."
        ),
    },
    {
        "id":               "wage_and_salaried_workers",
        "name":             "Wage & Salaried Workers (% of employed)",
        "category":         "purchasing_power",
        "source":           "world_bank",
        "source_code":      "SL.EMP.WORK.ZS",
        "unit":             "%",
        "format":           "percent",
        "higher_is_better": True,
        "explainer": (
            "The share of employed people who receive a regular wage or salary from "
            "an employer, rather than being self-employed or working in a family "
            "business without pay. In wealthy OECD countries this is typically above "
            "80%. A high share suggests a more formalised economy where workers "
            "have greater access to labour protections, paid leave, sick pay, and "
            "pension contributions. A low share often indicates widespread informal "
            "or subsistence work."
        ),
    },

    # =========================================================================
    # CATEGORY 2 — Cost of Living vs Income
    # =========================================================================
    {
        "id":               "inflation_cpi",
        "name":             "Inflation Rate (CPI, annual %)",
        "category":         "cost_of_living",
        "source":           "world_bank",
        "source_code":      "FP.CPI.TOTL.ZG",
        "unit":             "%",
        "format":           "percent",
        "higher_is_better": False,
        "explainer": (
            "Consumer Price Index inflation measures how fast the prices of everyday "
            "goods and services are rising. Central banks in most advanced economies "
            "target around 2% per year. High inflation erodes purchasing power — your "
            "wages buy less over time. Very low or negative inflation (deflation) can "
            "also be harmful, as it encourages people to delay spending and can tip "
            "an economy into a debt-deflation spiral. The 2021–23 inflation surge "
            "was the most significant episode in 40 years across the G20."
        ),
    },
    {
        "id":               "gdp_per_capita_nominal",
        "name":             "GDP per Capita (Nominal, US$)",
        "category":         "cost_of_living",
        "source":           "world_bank",
        "source_code":      "NY.GDP.PCAP.CD",
        "unit":             "US$",
        "format":           "currency",
        "higher_is_better": True,
        "explainer": (
            "GDP per capita converted to current US dollars at market exchange rates, "
            "without any purchasing power adjustment. This reflects what people earn "
            "in internationally comparable dollar terms — useful for judging how much "
            "a country can afford to import or spend abroad. Unlike PPP figures, "
            "this is heavily affected by currency movements: a weak pound makes "
            "UK GDP look smaller in dollar terms even if domestic living standards "
            "haven't changed."
        ),
    },
    {
        "id":               "poverty_headcount",
        "name":             "Extreme Poverty Rate ($2.15/day)",
        "category":         "cost_of_living",
        "source":           "world_bank",
        "source_code":      "SI.POV.DDAY",
        "unit":             "%",
        "format":           "percent",
        "higher_is_better": False,
        "explainer": (
            "The percentage of the population living on less than $2.15 per day in "
            "2017 PPP dollars — the World Bank's international extreme poverty line. "
            "This is most relevant for developing economies; in wealthy OECD countries "
            "the rate is effectively 0% (people are not in extreme poverty by this "
            "measure even if they face relative poverty). Globally, the share has "
            "fallen dramatically since 1990 — from ~36% to under 9% — though "
            "progress has stalled since COVID-19."
        ),
    },

    # =========================================================================
    # CATEGORY 3 — Labour Market
    # =========================================================================
    {
        "id":               "unemployment_rate",
        "name":             "Unemployment Rate",
        "category":         "labour_market",
        "source":           "world_bank",
        "source_code":      "SL.UEM.TOTL.ZS",
        "unit":             "%",
        "format":           "percent",
        "higher_is_better": False,
        "explainer": (
            "The percentage of the labour force without work but actively seeking "
            "employment (ILO definition). This is the most widely-quoted labour "
            "market indicator, but it undercounts true joblessness: it excludes "
            "discouraged workers (who stopped looking), the underemployed (part-time "
            "workers who want full-time work), and the economically inactive. "
            "Compare alongside the labour force participation rate for a fuller "
            "picture. Some countries have structural unemployment floors due to "
            "generous benefits; others have low rates masking poor job quality."
        ),
    },
    {
        "id":               "youth_unemployment",
        "name":             "Youth Unemployment Rate (15–24)",
        "category":         "labour_market",
        "source":           "world_bank",
        "source_code":      "SL.UEM.1524.ZS",
        "unit":             "%",
        "format":           "percent",
        "higher_is_better": False,
        "explainer": (
            "Unemployment among people aged 15–24. Youth unemployment is typically "
            "2–3 times the adult rate in most countries. During the Eurozone crisis, "
            "it exceeded 50% in Greece and Spain. High youth unemployment has lasting "
            "'scarring' effects — early career spells out of work permanently reduce "
            "lifetime earnings and skills. It often reflects mismatches between "
            "education and employer needs, or rigid dual labour markets that protect "
            "insiders (older workers with permanent contracts) at the expense of "
            "new entrants."
        ),
    },
    {
        "id":               "labour_participation",
        "name":             "Labour Force Participation Rate",
        "category":         "labour_market",
        "source":           "world_bank",
        "source_code":      "SL.TLF.PART.ZS",
        "unit":             "%",
        "format":           "percent",
        "higher_is_better": True,
        "explainer": (
            "The percentage of the working-age population (15+) that is either "
            "employed or actively seeking work. A high rate means more people are "
            "economically active. Nordic countries typically have the highest rates "
            "(75–80%) due to strong childcare provision and cultural norms. Countries "
            "with very low female participation (like India or Turkey) have "
            "structurally lower overall rates. A falling participation rate can "
            "mask a worsening jobs market if discouraged workers simply stop looking."
        ),
    },
    {
        "id":               "vulnerable_employment",
        "name":             "Vulnerable Employment Rate",
        "category":         "labour_market",
        "source":           "world_bank",
        "source_code":      "SL.EMP.VULN.ZS",
        "unit":             "%",
        "format":           "percent",
        "higher_is_better": False,
        "explainer": (
            "The share of employment that is 'vulnerable' — defined as own-account "
            "workers (self-employed with no staff) and contributing family workers "
            "(unpaid work in a family enterprise). These workers typically lack "
            "formal contracts, social protection, sick pay, and job security. In "
            "sub-Saharan Africa the rate can exceed 80%; in Northern Europe it is "
            "typically below 10%. It is the closest World Bank proxy for the extent "
            "of informal and precarious work — a key dimension of labour market quality."
        ),
    },

    # =========================================================================
    # CATEGORY 4 — Government Spending & Fiscal Policy
    # =========================================================================
    {
        "id":               "govt_expenditure_gdp",
        "name":             "Government Expenditure (% of GDP)",
        "category":         "government_fiscal",
        "source":           "world_bank",
        "source_code":      "GC.XPN.TOTL.GD.ZS",
        "unit":             "% of GDP",
        "format":           "percent",
        "higher_is_better": None,
        "explainer": (
            "Total central government expenditure as a percentage of GDP. This is "
            "one of the most politically contentious indicators: Nordic countries "
            "run at 50%+ (large welfare states), the US at ~37%, while some emerging "
            "economies are below 20%. Higher spending can mean better public services, "
            "pensions, and social safety nets — but may require higher taxes or "
            "borrowing. Whether a bigger or smaller state is 'better' is a "
            "fundamental ideological question, not an economic one. Note this is "
            "central government only; total public spending including sub-national "
            "governments may differ substantially."
        ),
    },
    {
        "id":               "govt_consumption_gdp",
        "name":             "Government Consumption (% of GDP)",
        "category":         "government_fiscal",
        "source":           "world_bank",
        "source_code":      "NE.CON.GOVT.ZS",
        "unit":             "% of GDP",
        "format":           "percent",
        "higher_is_better": None,
        "explainer": (
            "General government final consumption expenditure as a share of GDP — "
            "the direct spending on wages for public sector employees, and goods and "
            "services purchased by government (e.g. NHS supplies, school equipment). "
            "This excludes transfer payments like pensions and welfare, and excludes "
            "public investment. It is the part of government spending that directly "
            "contributes to GDP in the national accounts expenditure equation: "
            "GDP = C + I + G + (X - M), where G is this figure."
        ),
    },
    {
        "id":               "public_debt_gdp",
        "name":             "Government Debt (% of GDP)",
        "category":         "government_fiscal",
        "source":           "world_bank",
        "source_code":      "GC.DOD.TOTL.GD.ZS",
        "unit":             "% of GDP",
        "format":           "percent",
        "higher_is_better": False,
        "explainer": (
            "Central government gross debt as a percentage of GDP — the total stock "
            "of government borrowing accumulated over time. Japan's exceeds 250%; "
            "the US is around 120%; Germany has brought it below 65%. High debt "
            "is not automatically dangerous — it depends on interest rates, currency "
            "(you can't default on debt in your own currency the same way), and "
            "growth. However, high debt limits fiscal room to respond to future "
            "crises. Note: this is central government debt only; total public "
            "sector debt including state-owned enterprises may be higher."
        ),
    },
    {
        "id":               "military_expenditure",
        "name":             "Military Expenditure (% of GDP)",
        "category":         "government_fiscal",
        "source":           "world_bank",
        "source_code":      "MS.MIL.XPND.GD.ZS",
        "unit":             "% of GDP",
        "format":           "percent",
        "higher_is_better": None,
        "explainer": (
            "Government spending on armed forces as a share of GDP. NATO members "
            "have a 2% target, though many fall short. The US spends around 3.5%; "
            "Ukraine and Russia well above that. Military spending is both a security "
            "policy and economic choice — it employs workers and supports defence "
            "industries, but critics argue it crowds out investment in health, "
            "education, and infrastructure. Geopolitical context matters enormously "
            "when interpreting this number."
        ),
    },

    # =========================================================================
    # CATEGORY 5 — Tax Rates & Redistribution
    # =========================================================================
    {
        "id":               "tax_revenue_gdp",
        "name":             "Tax Revenue (% of GDP)",
        "category":         "tax_redistribution",
        "source":           "world_bank",
        "source_code":      "GC.TAX.TOTL.GD.ZS",
        "unit":             "% of GDP",
        "format":           "percent",
        "higher_is_better": None,
        "explainer": (
            "Total tax revenue collected by central government as a share of GDP — "
            "the broadest single measure of the overall tax burden. Nordic countries "
            "collect 40–50% of GDP in tax; the US around 27%; many lower-income "
            "countries below 15%. Higher tax-to-GDP ratios are typically associated "
            "with more comprehensive welfare states and public services. Lower ratios "
            "leave more in private hands but constrain public spending. Includes "
            "income taxes, VAT, corporate taxes, and social contributions."
        ),
    },
    {
        "id":               "gini_coefficient",
        "name":             "Gini Coefficient (Income Inequality)",
        "category":         "tax_redistribution",
        "source":           "world_bank",
        "source_code":      "SI.POV.GINI",
        "unit":             "0–100 index",
        "format":           "number",
        "higher_is_better": False,
        "explainer": (
            "The Gini coefficient measures income inequality on a scale from 0 "
            "(perfect equality — everyone earns the same) to 100 (one person earns "
            "everything). Most advanced economies fall between 25 and 42. Nordic "
            "countries cluster around 27–30; the US is around 41; South Africa and "
            "Brazil can exceed 55. Note: the World Bank measures this after "
            "taxes and transfers, so it captures redistribution. Data is collected "
            "from household surveys and can be infrequent — you may see gaps in "
            "the trend view, especially for countries surveyed every 5+ years."
        ),
    },
    {
        "id":               "income_share_top10",
        "name":             "Income Share of Top 10%",
        "category":         "tax_redistribution",
        "source":           "world_bank",
        "source_code":      "SI.DST.10TH.10",
        "unit":             "% of total income",
        "format":           "percent",
        "higher_is_better": False,
        "explainer": (
            "The percentage of a country's total income earned by the richest 10% "
            "of earners. In highly equal countries (Slovakia, Slovenia) this may "
            "be around 22%; in highly unequal ones (Brazil, South Africa) it can "
            "reach 55–65%. A rising share for the top 10% over time is a signal "
            "of growing inequality — a key input to debates about whether economic "
            "growth is broadly shared or concentrated at the top. Like the Gini, "
            "this is survey-based and may have gaps."
        ),
    },

    # =========================================================================
    # CATEGORY 6 — Trade & Currency
    # =========================================================================
    {
        "id":               "current_account_gdp",
        "name":             "Current Account Balance (% of GDP)",
        "category":         "trade_currency",
        "source":           "world_bank",
        "source_code":      "BN.CAB.XOKA.GD.ZS",
        "unit":             "% of GDP",
        "format":           "percent",
        "higher_is_better": None,
        "explainer": (
            "The current account records trade in goods and services plus income "
            "flows between a country and the rest of the world. A surplus means the "
            "country exports more than it imports and is a net lender to the world. "
            "A deficit means it consumes more than it produces and borrows the "
            "difference. Germany and China run large, persistent surpluses; the US "
            "runs a large deficit. Neither is automatically good or bad — surpluses "
            "can reflect suppressed domestic demand; deficits can fuel productive "
            "investment. Large, sustained imbalances are a source of geopolitical "
            "and financial tension."
        ),
    },
    {
        "id":               "exports_gdp",
        "name":             "Exports of Goods & Services (% of GDP)",
        "category":         "trade_currency",
        "source":           "world_bank",
        "source_code":      "NE.EXP.GNFS.ZS",
        "unit":             "% of GDP",
        "format":           "percent",
        "higher_is_better": None,
        "explainer": (
            "The value of all goods and services exported as a percentage of GDP. "
            "Small, open economies (Singapore, Ireland, Belgium) often exceed 80% "
            "or even 100%, because they import components, add value, and re-export "
            "— so trade flows dwarf domestic GDP. Large, relatively closed economies "
            "like the US or Brazil have ratios around 10–15%. This shows how "
            "trade-dependent an economy is and how exposed it is to global demand "
            "shocks."
        ),
    },
    {
        "id":               "imports_gdp",
        "name":             "Imports of Goods & Services (% of GDP)",
        "category":         "trade_currency",
        "source":           "world_bank",
        "source_code":      "NE.IMP.GNFS.ZS",
        "unit":             "% of GDP",
        "format":           "percent",
        "higher_is_better": None,
        "explainer": (
            "The value of all goods and services imported as a percentage of GDP. "
            "High import intensity means the economy relies heavily on foreign "
            "supply chains. Countries with large export sectors often also have "
            "large imports (raw materials, components). Energy importers like "
            "Japan or Germany are particularly exposed to commodity price swings. "
            "Compare with exports to assess the trade balance, and with the current "
            "account for the full international payments picture."
        ),
    },
    {
        "id":               "fdi_inflows_gdp",
        "name":             "Foreign Direct Investment Inflows (% of GDP)",
        "category":         "trade_currency",
        "source":           "world_bank",
        "source_code":      "BX.KLT.DINV.WD.GD.ZS",
        "unit":             "% of GDP",
        "format":           "percent",
        "higher_is_better": True,
        "explainer": (
            "Foreign Direct Investment (FDI) inflows measure investment from "
            "overseas companies — building factories, acquiring businesses — as a "
            "share of GDP. High FDI can bring technology transfer, jobs, and capital. "
            "However, some argue it transfers profits abroad and can create "
            "dependency. Tax havens like Ireland and Luxembourg have artificially "
            "inflated FDI figures due to financial routing. It is widely used as "
            "a measure of a country's attractiveness as a place to invest and do "
            "business."
        ),
    },
]


# ---------------------------------------------------------------------------
# Countries — top 10 economies by GDP (IMF 2024 rankings)
# To add more later, just add entries here. The rest of the app picks them up.
# ---------------------------------------------------------------------------
COUNTRIES = {
    "US": {"name": "United States",  "region": "North America"},
    "CN": {"name": "China",          "region": "Asia-Pacific"},
    "DE": {"name": "Germany",        "region": "Europe"},
    "JP": {"name": "Japan",          "region": "Asia-Pacific"},
    "IN": {"name": "India",          "region": "Asia-Pacific"},
    "GB": {"name": "United Kingdom", "region": "Europe"},
    "FR": {"name": "France",         "region": "Europe"},
    "IT": {"name": "Italy",          "region": "Europe"},
    "BR": {"name": "Brazil",         "region": "Latin America"},
    "CA": {"name": "Canada",         "region": "North America"},
}

# No group presets in V1 — will be re-added once the country list expands
COUNTRY_GROUPS = {}


# ---------------------------------------------------------------------------
# Helper functions — used by app.py to look up indicators
# ---------------------------------------------------------------------------

def get_all_indicators():
    """Return all categories and indicators — used by the /api/indicators endpoint."""
    return {"categories": CATEGORIES, "indicators": INDICATORS}


def get_indicator_by_id(indicator_id):
    """Find and return a single indicator by its id slug, or None if not found."""
    for ind in INDICATORS:
        if ind["id"] == indicator_id:
            return ind
    return None


def get_indicators_by_category(category_id):
    """Return all indicators in a given category."""
    return [ind for ind in INDICATORS if ind["category"] == category_id]
