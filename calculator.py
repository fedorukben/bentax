"""
Tax Calculation Engine
======================
Handles all tax calculations and auto-population of the T1 return.
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, Callable, Optional
from tax_file import TaxFile, sum_multiple


# =============================================================================
# FEDERAL TAX BRACKETS (2024)
# =============================================================================

FEDERAL_BRACKETS_2024 = [
    (Decimal("55867"), Decimal("0.15")),
    (Decimal("55867"), Decimal("0.205")),  # 55867 to 111733
    (Decimal("61942"), Decimal("0.26")),   # 111733 to 173675
    (Decimal("73363"), Decimal("0.29")),   # 173675 to 247038
    (Decimal("999999999"), Decimal("0.33")),  # above 247038
]

# =============================================================================
# PROVINCIAL TAX BRACKETS (Ontario 2024)
# =============================================================================

ONTARIO_BRACKETS_2024 = [
    (Decimal("51446"), Decimal("0.0505")),
    (Decimal("51446"), Decimal("0.0915")),   # 51446 to 102894
    (Decimal("47146"), Decimal("0.1116")),   # 102894 to 150000
    (Decimal("70000"), Decimal("0.1216")),   # 150000 to 220000
    (Decimal("999999999"), Decimal("0.1316")),  # above 220000
]

PROVINCIAL_BRACKETS = {
    "ON": ONTARIO_BRACKETS_2024,
    # Add other provinces as needed
}

# Basic personal amounts by province (2024)
PROVINCIAL_BASIC_PERSONAL = {
    "ON": Decimal("12399"),
    "BC": Decimal("12580"),
    "AB": Decimal("21003"),
    "SK": Decimal("18491"),
    "MB": Decimal("15780"),
    "QC": Decimal("18056"),
    "NB": Decimal("13044"),
    "NS": Decimal("11481"),
    "PE": Decimal("13500"),
    "NL": Decimal("10818"),
    "YT": Decimal("15705"),
    "NT": Decimal("17373"),
    "NU": Decimal("18767"),
}


def calculate_bracket_tax(income: Decimal, brackets: list) -> Decimal:
    """Calculate tax based on progressive brackets."""
    if income <= 0:
        return Decimal("0.00")
    
    tax = Decimal("0.00")
    remaining = income
    
    for bracket_size, rate in brackets:
        if remaining <= 0:
            break
        taxable_in_bracket = min(remaining, bracket_size)
        tax += taxable_in_bracket * rate
        remaining -= taxable_in_bracket
    
    return tax.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class TaxCalculator:
    """
    Main tax calculation engine.
    Handles auto-population and all tax calculations.
    """
    
    def __init__(self, tax_file: TaxFile):
        self.tax_file = tax_file
        self.province = tax_file.taxpayer_info.get("province", "ON")
    
    # =========================================================================
    # AUTO-POPULATION HELPERS
    # =========================================================================
    
    def sum_slip_boxes(self, source_spec: str) -> Decimal:
        """
        Parse and execute a SUM: source specification.
        Format: "SUM:T4.14" or "SUM:T4.14,T4A.28"
        """
        if not source_spec.startswith("SUM:"):
            return Decimal("0.00")
        
        sources = source_spec[4:].split(",")
        return sum_multiple(self.tax_file, sources)
    
    def calculate_source(self, source_spec: str) -> Decimal:
        """
        Calculate a value based on a CALC: specification.
        """
        if not source_spec.startswith("CALC:"):
            return Decimal("0.00")
        
        calc_name = source_spec[5:]
        calc_methods = {
            "total_income": self.calculate_total_income,
            "net_income_before_adj": self.calculate_net_income_before_adj,
            "net_income": self.calculate_net_income,
            "taxable_income": self.calculate_taxable_income,
            "capital_gains": self.calculate_capital_gains,
            "non_refundable_credits": self.calculate_non_refundable_credits,
            "federal_tax": self.calculate_federal_tax,
            "net_federal_tax": self.calculate_net_federal_tax,
            "provincial_tax": self.calculate_provincial_tax,
            "total_payable": self.calculate_total_payable,
            "total_credits": self.calculate_total_credits,
            "refund_or_owing": self.calculate_refund_or_owing,
        }
        
        if calc_name in calc_methods:
            return calc_methods[calc_name]()
        return Decimal("0.00")
    
    def auto_populate_box(self, box_num: str) -> Optional[Decimal]:
        """
        Auto-populate a T1 box based on its source specification.
        Returns None if no source is defined.
        """
        t1 = self.tax_file.t1
        if box_num not in t1.boxes:
            return None
        
        box = t1.boxes[box_num]
        if not box.source:
            return None
        
        if box.source.startswith("SUM:"):
            return self.sum_slip_boxes(box.source)
        elif box.source.startswith("CALC:"):
            return self.calculate_source(box.source)
        
        return None
    
    def auto_populate_all(self):
        """Auto-populate all T1 boxes that have source specifications."""
        t1 = self.tax_file.t1
        
        # First pass: populate from slips (SUM: sources)
        for box_num, box in t1.boxes.items():
            if box.source and box.source.startswith("SUM:"):
                value = self.sum_slip_boxes(box.source)
                t1.set_box(box_num, value)
        
        # Second pass: calculate derived values (CALC: sources)
        # Order matters here!
        calc_order = [
            "15000",  # Total income
            "23400",  # Net income before adjustments
            "23500",  # Net income
            "26000",  # Taxable income
            "35000",  # Non-refundable credits
            "40400",  # Federal tax
            "42000",  # Net federal tax
            "42800",  # Provincial tax
            "43500",  # Total payable
            "48200",  # Total credits
            "48400",  # Refund or balance owing
        ]
        
        for box_num in calc_order:
            if box_num in t1.boxes and t1.boxes[box_num].source:
                value = self.calculate_source(t1.boxes[box_num].source)
                t1.set_box(box_num, value)
    
    # =========================================================================
    # INCOME CALCULATIONS
    # =========================================================================
    
    def calculate_total_income(self) -> Decimal:
        """Calculate line 15000 - Total income."""
        t1 = self.tax_file.t1
        income_lines = [
            "10100", "10400", "11300", "11400", "11500", "11900",
            "12000", "12100", "12200", "12500", "12600", "12700",
            "12800", "12900", "13000", "13010", "13499", "13500",
            "13699", "13899", "14099", "14300", "14400", "14500", "14700"
        ]
        return sum(t1.get_box(line) for line in income_lines)
    
    def calculate_capital_gains(self) -> Decimal:
        """Calculate taxable capital gains (50% inclusion rate)."""
        # No capital gains slips configured in this build
        return Decimal("0.00")
    
    def calculate_net_income_before_adj(self) -> Decimal:
        """Calculate line 23400 - Net income before adjustments."""
        t1 = self.tax_file.t1
        total_income = t1.get_box("15000")
        
        deduction_lines = [
            "20600", "20700", "21000", "21200", "21300", "21400",
            "21500", "21700", "21900", "22000", "22100", "22200",
            "22215", "22300", "22400", "22900", "23200"
        ]
        total_deductions = sum(t1.get_box(line) for line in deduction_lines)
        
        return max(total_income - total_deductions, Decimal("0.00"))
    
    def calculate_net_income(self) -> Decimal:
        """Calculate line 23500 - Net income."""
        t1 = self.tax_file.t1
        net_before = t1.get_box("23400")
        social_repayment = t1.get_box("23300")
        return max(net_before - social_repayment, Decimal("0.00"))
    
    def calculate_taxable_income(self) -> Decimal:
        """Calculate line 26000 - Taxable income."""
        t1 = self.tax_file.t1
        net_income = t1.get_box("23500")
        
        deduction_lines = [
            "24400", "24900", "25000", "25100", "25200",
            "25300", "25400", "25500", "25600"
        ]
        total_deductions = sum(t1.get_box(line) for line in deduction_lines)
        
        return max(net_income - total_deductions, Decimal("0.00"))
    
    # =========================================================================
    # TAX CREDIT CALCULATIONS
    # =========================================================================
    
    def calculate_non_refundable_credits(self) -> Decimal:
        """Calculate line 35000 - Total non-refundable tax credits."""
        t1 = self.tax_file.t1
        
        credit_lines = [
            "30000", "30100", "30300", "30400", "30450", "30499",
            "30500", "30800", "30900", "31000", "31200", "31205",
            "31217", "31220", "31240", "31260", "31270", "31285",
            "31300", "31350", "31400", "31600", "31800", "31900",
            "32300", "32400", "33200", "34900"
        ]
        
        total_credits = sum(t1.get_box(line) for line in credit_lines)
        
        # Non-refundable credits are calculated at 15% federal rate
        return (total_credits * Decimal("0.15")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
    
    # =========================================================================
    # TAX CALCULATIONS
    # =========================================================================
    
    def calculate_federal_tax(self) -> Decimal:
        """Calculate line 40400 - Federal tax on taxable income."""
        t1 = self.tax_file.t1
        taxable_income = t1.get_box("26000")
        return calculate_bracket_tax(taxable_income, FEDERAL_BRACKETS_2024)
    
    def calculate_net_federal_tax(self) -> Decimal:
        """Calculate line 42000 - Net federal tax."""
        t1 = self.tax_file.t1
        
        federal_tax = t1.get_box("40400")
        non_refundable = t1.get_box("35000")
        dividend_credit = t1.get_box("40425")
        
        # Add split income tax
        split_income_tax = t1.get_box("40424")
        
        # Subtract credits
        net_tax = federal_tax + split_income_tax - non_refundable - dividend_credit
        
        # Minimum tax carryover
        net_tax -= t1.get_box("40427")
        
        # Foreign tax credit
        net_tax -= t1.get_box("41200")
        
        # Political contribution credit
        net_tax -= t1.get_box("41400")
        
        return max(net_tax, Decimal("0.00"))
    
    def calculate_provincial_tax(self) -> Decimal:
        """Calculate line 42800 - Provincial/territorial tax."""
        t1 = self.tax_file.t1
        taxable_income = t1.get_box("26000")
        
        # Get provincial brackets
        brackets = PROVINCIAL_BRACKETS.get(self.province, ONTARIO_BRACKETS_2024)
        gross_tax = calculate_bracket_tax(taxable_income, brackets)
        
        # Provincial non-refundable credits (simplified)
        basic_personal = PROVINCIAL_BASIC_PERSONAL.get(
            self.province, Decimal("12399")
        )
        
        # Provincial tax rate for credits varies by province
        # Using Ontario's lowest rate as default
        credit_rate = Decimal("0.0505")
        if self.province == "ON":
            credit_rate = Decimal("0.0505")
        
        provincial_credit = basic_personal * credit_rate
        
        return max(gross_tax - provincial_credit, Decimal("0.00"))
    
    def calculate_total_payable(self) -> Decimal:
        """Calculate line 43500 - Total payable."""
        t1 = self.tax_file.t1
        federal_tax = t1.get_box("42000")
        provincial_tax = t1.get_box("42800")
        return federal_tax + provincial_tax
    
    def calculate_total_credits(self) -> Decimal:
        """Calculate line 48200 - Total credits."""
        t1 = self.tax_file.t1
        
        credit_lines = [
            "43700", "44000", "44800", "45000", "45200", "45300",
            "45350", "45400", "45600", "45700", "46800", "46900",
            "47555", "47556", "47600", "47900"
        ]
        
        return sum(t1.get_box(line) for line in credit_lines)
    
    def calculate_refund_or_owing(self) -> Decimal:
        """
        Calculate line 48400 - Refund or balance owing.
        Positive = refund, Negative = owing
        """
        t1 = self.tax_file.t1
        total_payable = t1.get_box("43500")
        total_credits = t1.get_box("48200")
        return total_credits - total_payable
    
    # =========================================================================
    # SUMMARY METHODS
    # =========================================================================
    
    def get_summary(self) -> Dict[str, Decimal]:
        """Get a summary of key tax figures."""
        t1 = self.tax_file.t1
        return {
            "Total Income": t1.get_box("15000"),
            "Net Income": t1.get_box("23500"),
            "Taxable Income": t1.get_box("26000"),
            "Federal Tax": t1.get_box("42000"),
            "Provincial Tax": t1.get_box("42800"),
            "Total Tax Payable": t1.get_box("43500"),
            "Total Credits": t1.get_box("48200"),
            "Refund/Owing": t1.get_box("48400"),
        }
