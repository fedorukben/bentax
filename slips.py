"""
Tax Slip Definitions and Data Structures
=========================================
This module defines all tax slip types and their box/line structures.
Each slip is a dictionary of boxes with metadata for auto-population.
"""

from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List, Callable
from decimal import Decimal
import json


@dataclass
class Box:
    """Represents a single box/line on a tax slip."""
    number: str
    name: str
    value: Decimal = Decimal("0.00")
    description: str = ""
    readonly: bool = False
    source: Optional[str] = None  # For auto-population: "T4.14" means T4 box 14


@dataclass
class Slip:
    """Represents a tax slip (T4, T4A, T5, etc.)."""
    slip_type: str
    description: str
    boxes: Dict[str, Box] = field(default_factory=dict)
    issuer: str = ""
    year: int = 2024
    
    def get_box(self, box_num: str) -> Decimal:
        """Get the value of a specific box."""
        if box_num in self.boxes:
            return self.boxes[box_num].value
        return Decimal("0.00")
    
    def set_box(self, box_num: str, value: Decimal):
        """Set the value of a specific box."""
        if box_num in self.boxes:
            self.boxes[box_num].value = Decimal(str(value))
    
    def to_dict(self) -> dict:
        """Convert slip to dictionary for serialization."""
        return {
            "slip_type": self.slip_type,
            "description": self.description,
            "issuer": self.issuer,
            "year": self.year,
            "boxes": {
                k: {
                    "number": v.number,
                    "name": v.name,
                    "value": str(v.value),
                    "description": v.description,
                    "readonly": v.readonly,
                    "source": v.source
                }
                for k, v in self.boxes.items()
            }
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "Slip":
        """Create slip from dictionary."""
        slip = cls(
            slip_type=data["slip_type"],
            description=data["description"],
            issuer=data.get("issuer", ""),
            year=data.get("year", 2024)
        )
        for k, v in data.get("boxes", {}).items():
            slip.boxes[k] = Box(
                number=v["number"],
                name=v["name"],
                value=Decimal(v["value"]),
                description=v.get("description", ""),
                readonly=v.get("readonly", False),
                source=v.get("source")
            )
        return slip


# =============================================================================
# SLIP TEMPLATES - Define the structure of each slip type
# =============================================================================

def create_t4_template() -> Dict[str, Box]:
    """T4 - Statement of Remuneration Paid"""
    return {
        "14": Box("14", "Employment income", description="Total employment income"),
        "16": Box("16", "Employee's CPP contributions", description="CPP contributions deducted"),
        "17": Box("17", "Employee's QPP contributions", description="QPP contributions deducted"),
        "18": Box("18", "Employee's EI premiums", description="EI premiums deducted"),
        "20": Box("20", "RPP contributions", description="Registered Pension Plan contributions"),
        "22": Box("22", "Income tax deducted", description="Federal and provincial tax deducted"),
        "24": Box("24", "EI insurable earnings", description="Earnings subject to EI"),
        "26": Box("26", "CPP/QPP pensionable earnings", description="Earnings subject to CPP/QPP"),
        "28": Box("28", "Exempt CPP/QPP", description="Exempt from CPP/QPP"),
        "29": Box("29", "Employment code"),
        "40": Box("40", "Other taxable allowances"),
        "42": Box("42", "Employment commissions"),
        "44": Box("44", "Union dues", description="Union/professional dues paid"),
        "46": Box("46", "Charitable donations"),
        "50": Box("50", "RPP or DPSP number"),
        "52": Box("52", "Pension adjustment"),
        "55": Box("55", "Employee's PPIP premiums"),
        "56": Box("56", "PPIP insurable earnings"),
    }


def create_t4a_template() -> Dict[str, Box]:
    """T4A - Statement of Pension, Retirement, Annuity, and Other Income"""
    return {
        "16": Box("16", "Pension or superannuation"),
        "18": Box("18", "Lump-sum payments"),
        "20": Box("20", "Self-employed commissions"),
        "22": Box("22", "Income tax deducted"),
        "24": Box("24", "Annuities"),
        "26": Box("26", "Eligible retiring allowances"),
        "27": Box("27", "Non-eligible retiring allowances"),
        "28": Box("28", "Other income"),
        "30": Box("30", "Registered education savings plan (RESP)"),
        "32": Box("32", "Registered disability savings plan (RDSP)"),
        "34": Box("34", "Pension adjustment"),
        "36": Box("36", "Annuity accrual"),
        "40": Box("40", "RRSP excess contributions"),
        "42": Box("42", "Fees for services"),
        "48": Box("48", "Fees or other amounts for services"),
        "105": Box("105", "Scholarships, bursaries, fellowships"),
        "106": Box("106", "Research grants"),
        "107": Box("107", "Death benefits"),
        "108": Box("108", "Professional development allowances"),
        "110": Box("110", "COVID-19 - CRB"),
        "111": Box("111", "COVID-19 - CRSB"),
        "112": Box("112", "COVID-19 - CRCB"),
    }


def create_t5_template() -> Dict[str, Box]:
    """T5 - Statement of Investment Income"""
    return {
        "10": Box("10", "Actual amount of eligible dividends"),
        "11": Box("11", "Taxable amount of eligible dividends"),
        "12": Box("12", "Dividend tax credit for eligible dividends"),
        "13": Box("13", "Interest from Canadian sources"),
        "14": Box("14", "Other income from Canadian sources"),
        "15": Box("15", "Foreign income"),
        "16": Box("16", "Foreign tax paid"),
        "18": Box("18", "Capital gains dividends"),
        "21": Box("21", "Report code"),
        "23": Box("23", "Actual amount of ordinary dividends"),
        "24": Box("24", "Taxable amount of ordinary dividends"),
        "25": Box("25", "Dividend tax credit for ordinary dividends"),
        "26": Box("26", "Accrued income - annuities"),
        "27": Box("27", "Foreign income (currency)"),
    }


def create_rrsp_template() -> Dict[str, Box]:
    """RRSP Contribution Receipt"""
    return {
        "contribution": Box("contribution", "RRSP contribution amount"),
        "first60": Box("first60", "Contribution in first 60 days"),
        "year": Box("year", "Contribution year"),
        "receipt_num": Box("receipt_num", "Receipt number"),
    }


def create_t2202_template() -> Dict[str, Box]:
    """T2202 - Tuition and Enrolment Certificate"""
    return {
        "A": Box("A", "Eligible tuition fees"),
        "B": Box("B", "Part-time months"),
        "C": Box("C", "Full-time months"),
    }


def create_t1_template() -> Dict[str, Box]:
    """
    T1 General - Income Tax and Benefit Return
    This is the main tax return form with auto-population sources.
    """
    return {
        # Identification
        "SIN": Box("SIN", "Social Insurance Number"),
        
        # Total Income (Lines 10100-15000)
        "10100": Box("10100", "Employment income", source="SUM:T4.14"),
        "10400": Box("10400", "Other employment income"),
        "11300": Box("11300", "Old age security pension"),
        "11400": Box("11400", "CPP or QPP benefits"),
        "11500": Box("11500", "Other pensions and superannuation", source="SUM:T4A.16"),
        "11900": Box("11900", "Employment Insurance benefits"),
        "12000": Box("12000", "Taxable dividends", source="SUM:T5.11,T5.24"),
        "12100": Box("12100", "Interest and other investment income", source="SUM:T5.13"),
        "12200": Box("12200", "Net partnership income"),
        "12500": Box("12500", "Registered disability savings plan"),
        "12600": Box("12600", "Rental income"),
        "12700": Box("12700", "Taxable capital gains", source="CALC:capital_gains"),
        "12800": Box("12800", "Support payments received"),
        "12900": Box("12900", "RRSP income"),
        "13000": Box("13000", "Other income", source="SUM:T4A.28"),
        "13010": Box("13010", "Taxable scholarships", source="SUM:T4A.105"),
        "13499": Box("13499", "Self-employment income - Business"),
        "13500": Box("13500", "Self-employment income - Professional"),
        "13699": Box("13699", "Self-employment income - Commission"),
        "13899": Box("13899", "Self-employment income - Farming"),
        "14099": Box("14099", "Self-employment income - Fishing"),
        "14300": Box("14300", "Workers' compensation benefits"),
        "14400": Box("14400", "Social assistance payments"),
        "14500": Box("14500", "Net federal supplements"),
        "14700": Box("14700", "CERB/CRB payments", source="SUM:T4A.110,T4A.111,T4A.112"),
        "15000": Box("15000", "Total income", readonly=True, source="CALC:total_income"),
        
        # Net Income (Lines 20600-23600)
        "20600": Box("20600", "Pension adjustment"),
        "20700": Box("20700", "RRSP/PRPP deduction", source="SUM:RRSP.contribution"),
        "20800": Box("20800", "RRSP deduction limit"),
        "21000": Box("21000", "Split pension deduction"),
        "21200": Box("21200", "Annual union dues", source="SUM:T4.44"),
        "21300": Box("21300", "Child care expenses"),
        "21400": Box("21400", "Disability supports deduction"),
        "21500": Box("21500", "Business investment loss"),
        "21700": Box("21700", "Moving expenses"),
        "21900": Box("21900", "Support payments made"),
        "22000": Box("22000", "Carrying charges and interest"),
        "22100": Box("22100", "Deduction for CPP/QPP enhanced contributions"),
        "22200": Box("22200", "Deduction for provincial PP enhanced contributions"),
        "22215": Box("22215", "Deduction for CPP/QPP on self-employment"),
        "22300": Box("22300", "Clergy residence deduction"),
        "22400": Box("22400", "Other employment expenses"),
        "22900": Box("22900", "Other deductions"),
        "23200": Box("23200", "Other deductions (line 23200)"),
        "23300": Box("23300", "Social benefits repayment"),
        "23400": Box("23400", "Net income before adjustments", readonly=True, source="CALC:net_income_before_adj"),
        "23500": Box("23500", "Net income", readonly=True, source="CALC:net_income"),
        "23600": Box("23600", "Net income", readonly=True),
        
        # Taxable Income (Lines 24400-26000)
        "24400": Box("24400", "Canadian Forces personnel deduction"),
        "24900": Box("24900", "Security options deductions"),
        "25000": Box("25000", "Other payments deduction"),
        "25100": Box("25100", "Limited partnership losses of other years"),
        "25200": Box("25200", "Non-capital losses of other years"),
        "25300": Box("25300", "Net capital losses of other years"),
        "25400": Box("25400", "Capital gains deduction"),
        "25500": Box("25500", "Northern residents deductions"),
        "25600": Box("25600", "Additional deductions"),
        "26000": Box("26000", "Taxable income", readonly=True, source="CALC:taxable_income"),
        
        # Non-Refundable Tax Credits (Lines 30000-35000)
        "30000": Box("30000", "Basic personal amount", value=Decimal("15705")),
        "30100": Box("30100", "Age amount"),
        "30300": Box("30300", "Spouse or common-law partner amount"),
        "30400": Box("30400", "Canada caregiver amount for spouse"),
        "30450": Box("30450", "Canada caregiver amount eligible dependant"),
        "30499": Box("30499", "Canada caregiver amount other dependants"),
        "30500": Box("30500", "Eligible dependant amount"),
        "30800": Box("30800", "CPP or QPP contributions", source="SUM:T4.16,T4.17"),
        "30900": Box("30900", "CPP contributions self-employed"),
        "31000": Box("31000", "Employment Insurance premiums", source="SUM:T4.18"),
        "31200": Box("31200", "PPIP premiums paid", source="SUM:T4.55"),
        "31205": Box("31205", "PPIP premiums payable self-employment"),
        "31217": Box("31217", "Canada employment amount", value=Decimal("1433")),
        "31220": Box("31220", "Volunteer firefighters' amount"),
        "31240": Box("31240", "Search and rescue amount"),
        "31260": Box("31260", "Canada caregiver amount"),
        "31270": Box("31270", "Home accessibility expenses"),
        "31285": Box("31285", "Home buyers' amount"),
        "31300": Box("31300", "Adoption expenses"),
        "31350": Box("31350", "Digital news subscriptions"),
        "31400": Box("31400", "Pension income amount"),
        "31600": Box("31600", "Disability amount (for yourself)"),
        "31800": Box("31800", "Disability amount (transferred)"),
        "31900": Box("31900", "Interest paid on student loans"),
        "32300": Box("32300", "Tuition", source="SUM:T2202.A"),
        "32400": Box("32400", "Tuition transfer from child"),
        "32600": Box("32600", "Tuition transfer to parent/grandparent"),
        "33099": Box("33099", "Medical expenses for self, spouse, dependants"),
        "33199": Box("33199", "Medical expenses for other dependants"),
        "33200": Box("33200", "Allowable amount of medical expenses"),
        "34900": Box("34900", "Donations and gifts"),
        "35000": Box("35000", "Total non-refundable tax credits", readonly=True, source="CALC:non_refundable_credits"),
        
        # Federal Tax (Lines 40400-42000)
        "40400": Box("40400", "Federal tax on taxable income", readonly=True, source="CALC:federal_tax"),
        "40424": Box("40424", "Federal tax on split income"),
        "40425": Box("40425", "Federal dividend tax credit", source="SUM:T5.12,T5.25"),
        "40427": Box("40427", "Minimum tax carryover"),
        "41000": Box("41000", "Basic federal tax", readonly=True),
        "41200": Box("41200", "Federal foreign tax credit"),
        "41400": Box("41400", "Federal political contribution tax credit"),
        "41600": Box("41600", "Investment tax credit"),
        "41700": Box("41700", "Labour-sponsored funds tax credit"),
        "41800": Box("41800", "Working income tax benefit advance"),
        "42000": Box("42000", "Net federal tax", readonly=True, source="CALC:net_federal_tax"),
        
        # Provincial Tax
        "42800": Box("42800", "Provincial tax", readonly=True, source="CALC:provincial_tax"),
        
        # Total Tax
        "43500": Box("43500", "Total payable", readonly=True, source="CALC:total_payable"),
        
        # Total Credits
        "43700": Box("43700", "Total income tax deducted", source="SUM:T4.22,T4A.22"),
        "44000": Box("44000", "Refundable Quebec abatement"),
        "44800": Box("44800", "CPP overpayment"),
        "45000": Box("45000", "EI overpayment"),
        "45200": Box("45200", "Refundable medical expense supplement"),
        "45300": Box("45300", "Working income tax benefit"),
        "45350": Box("45350", "Canada workers benefit"),
        "45400": Box("45400", "Refund of investment tax credit"),
        "45600": Box("45600", "Part XII.2 trust tax credit"),
        "45700": Box("45700", "Employee and partner GST/HST rebate"),
        "46800": Box("46800", "GST/HST rebate"),
        "46900": Box("46900", "Canada training credit"),
        "47555": Box("47555", "Climate action incentive"),
        "47556": Box("47556", "Climate action incentive rural supplement"),
        "47600": Box("47600", "Tax paid by instalments"),
        "47900": Box("47900", "Provincial tax credits"),
        "48200": Box("48200", "Total credits", readonly=True, source="CALC:total_credits"),
        
        # Balance
        "48400": Box("48400", "Refund or balance owing", readonly=True, source="CALC:refund_or_owing"),
    }


# Registry of slip templates
SLIP_TEMPLATES = {
    "T1": ("T1 General - Income Tax and Benefit Return", create_t1_template),
    "T4": ("Statement of Remuneration Paid", create_t4_template),
    "T4A": ("Statement of Pension, Retirement, Annuity Income", create_t4a_template),
    "T5": ("Statement of Investment Income", create_t5_template),
    "T2202": ("Tuition and Enrolment Certificate", create_t2202_template),
    "RRSP": ("RRSP Contribution Receipt", create_rrsp_template),
}


def create_slip(slip_type: str, issuer: str = "", year: int = 2024) -> Slip:
    """Factory function to create a new slip of the specified type."""
    if slip_type not in SLIP_TEMPLATES:
        raise ValueError(f"Unknown slip type: {slip_type}")
    
    description, template_func = SLIP_TEMPLATES[slip_type]
    slip = Slip(
        slip_type=slip_type,
        description=description,
        issuer=issuer,
        year=year
    )
    slip.boxes = template_func()
    return slip
