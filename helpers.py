"""
Tax Helpers - Convenience Functions for Scripting
==================================================
Easy-to-use helper functions for programmatic access to tax data.

Example usage:
    from helpers import *
    
    # Load a tax file
    tf = load_tax_file("my_taxes.tax")
    
    # Get total employment income from all T4s
    total_income = sum_t4s(tf, "14")
    
    # Get specific value
    first_t4_income = get_t4(tf, 0, "14")
    
    # Quick T1 access
    set_t1_box(tf, "12600", 1500.00)  # Rental income
    
    # Calculate and get result
    calculate(tf)
    refund = get_t1_box(tf, "48400")
"""

from decimal import Decimal
from typing import Optional, List, Dict, Any
from tax_file import TaxFile, sum_boxes, sum_multiple, get_box
from calculator import TaxCalculator
from slips import Slip, create_slip, SLIP_TEMPLATES


# =============================================================================
# FILE OPERATIONS
# =============================================================================

def new_tax_file(year: int = 2024) -> TaxFile:
    """Create a new tax file for the specified year."""
    return TaxFile(tax_year=year)


def load_tax_file(filepath: str) -> TaxFile:
    """Load a tax file from disk."""
    return TaxFile.load(filepath)


def save_tax_file(tf: TaxFile, filepath: str):
    """Save a tax file to disk."""
    tf.save(filepath)


# =============================================================================
# SLIP MANAGEMENT
# =============================================================================

def add_t4(tf: TaxFile, issuer: str) -> Slip:
    """Add a T4 slip."""
    return tf.add_slip("T4", issuer=issuer)


def add_t4a(tf: TaxFile, issuer: str) -> Slip:
    """Add a T4A slip."""
    return tf.add_slip("T4A", issuer=issuer)


def add_t5(tf: TaxFile, issuer: str) -> Slip:
    """Add a T5 slip."""
    return tf.add_slip("T5", issuer=issuer)


def add_rrsp(tf: TaxFile, issuer: str) -> Slip:
    """Add an RRSP contribution receipt."""
    return tf.add_slip("RRSP", issuer=issuer)


def add_t2202(tf: TaxFile, issuer: str) -> Slip:
    """Add a T2202 tuition slip."""
    return tf.add_slip("T2202", issuer=issuer)


def get_slips(tf: TaxFile, slip_type: str) -> List[Slip]:
    """Get all slips of a specific type."""
    return tf.get_slips(slip_type)


def get_slip(tf: TaxFile, slip_type: str, index: int = 0) -> Optional[Slip]:
    """Get a specific slip by type and index."""
    slips = tf.get_slips(slip_type)
    return slips[index] if 0 <= index < len(slips) else None


# =============================================================================
# T4 HELPERS
# =============================================================================

def get_t4(tf: TaxFile, index: int, box: str) -> Decimal:
    """Get a value from a specific T4."""
    return get_box(tf, "T4", index, box)


def set_t4(tf: TaxFile, index: int, box: str, value: float):
    """Set a value on a specific T4."""
    slips = tf.get_slips("T4")
    if 0 <= index < len(slips):
        slips[index].set_box(box, Decimal(str(value)))


def sum_t4s(tf: TaxFile, box: str) -> Decimal:
    """Sum a box across all T4s."""
    return sum_boxes(tf, "T4", box)


# Convenience for common T4 boxes
def total_employment_income(tf: TaxFile) -> Decimal:
    """Get total employment income from all T4s (box 14)."""
    return sum_t4s(tf, "14")


def total_cpp_contributions(tf: TaxFile) -> Decimal:
    """Get total CPP contributions from all T4s (box 16)."""
    return sum_t4s(tf, "16")


def total_ei_premiums(tf: TaxFile) -> Decimal:
    """Get total EI premiums from all T4s (box 18)."""
    return sum_t4s(tf, "18")


def total_tax_deducted(tf: TaxFile) -> Decimal:
    """Get total income tax deducted from all T4s and T4As (box 22)."""
    return sum_t4s(tf, "22") + sum_boxes(tf, "T4A", "22")


def total_union_dues(tf: TaxFile) -> Decimal:
    """Get total union dues from all T4s (box 44)."""
    return sum_t4s(tf, "44")


def total_rpp_contributions(tf: TaxFile) -> Decimal:
    """Get total RPP contributions from all T4s (box 20)."""
    return sum_t4s(tf, "20")


# =============================================================================
# T4A HELPERS
# =============================================================================

def get_t4a(tf: TaxFile, index: int, box: str) -> Decimal:
    """Get a value from a specific T4A."""
    return get_box(tf, "T4A", index, box)


def set_t4a(tf: TaxFile, index: int, box: str, value: float):
    """Set a value on a specific T4A."""
    slips = tf.get_slips("T4A")
    if 0 <= index < len(slips):
        slips[index].set_box(box, Decimal(str(value)))


def sum_t4as(tf: TaxFile, box: str) -> Decimal:
    """Sum a box across all T4As."""
    return sum_boxes(tf, "T4A", box)


def total_scholarships(tf: TaxFile) -> Decimal:
    """Get total scholarships from all T4As (box 105)."""
    return sum_t4as(tf, "105")


def total_pension_income(tf: TaxFile) -> Decimal:
    """Get total pension income from all T4As (box 16)."""
    return sum_t4as(tf, "16")


# =============================================================================
# T5 HELPERS
# =============================================================================

def get_t5(tf: TaxFile, index: int, box: str) -> Decimal:
    """Get a value from a specific T5."""
    return get_box(tf, "T5", index, box)


def set_t5(tf: TaxFile, index: int, box: str, value: float):
    """Set a value on a specific T5."""
    slips = tf.get_slips("T5")
    if 0 <= index < len(slips):
        slips[index].set_box(box, Decimal(str(value)))


def sum_t5s(tf: TaxFile, box: str) -> Decimal:
    """Sum a box across all T5s."""
    return sum_boxes(tf, "T5", box)


def total_interest_income(tf: TaxFile) -> Decimal:
    """Get total interest income from all T5s (box 13)."""
    return sum_t5s(tf, "13")


def total_eligible_dividends(tf: TaxFile) -> Decimal:
    """Get total taxable eligible dividends from all T5s (box 11)."""
    return sum_t5s(tf, "11")


def total_ordinary_dividends(tf: TaxFile) -> Decimal:
    """Get total taxable ordinary dividends from all T5s (box 24)."""
    return sum_t5s(tf, "24")


# =============================================================================
# RRSP HELPERS
# =============================================================================

def get_rrsp(tf: TaxFile, index: int, box: str) -> Decimal:
    """Get a value from a specific RRSP receipt."""
    return get_box(tf, "RRSP", index, box)


def set_rrsp(tf: TaxFile, index: int, box: str, value: float):
    """Set a value on a specific RRSP receipt."""
    slips = tf.get_slips("RRSP")
    if 0 <= index < len(slips):
        slips[index].set_box(box, Decimal(str(value)))


def total_rrsp_contributions(tf: TaxFile) -> Decimal:
    """Get total RRSP contributions."""
    return sum_boxes(tf, "RRSP", "contribution")


# =============================================================================
# T1 HELPERS
# =============================================================================

def get_t1(tf: TaxFile) -> Slip:
    """Get the T1 return."""
    return tf.t1


def get_t1_box(tf: TaxFile, line: str) -> Decimal:
    """Get a value from the T1."""
    return tf.t1.get_box(line)


def set_t1_box(tf: TaxFile, line: str, value: float):
    """Set a value on the T1."""
    tf.t1.set_box(line, Decimal(str(value)))


# Common T1 line accessors
def total_income(tf: TaxFile) -> Decimal:
    """Get total income (line 15000)."""
    return get_t1_box(tf, "15000")


def net_income(tf: TaxFile) -> Decimal:
    """Get net income (line 23500)."""
    return get_t1_box(tf, "23500")


def taxable_income(tf: TaxFile) -> Decimal:
    """Get taxable income (line 26000)."""
    return get_t1_box(tf, "26000")


def federal_tax(tf: TaxFile) -> Decimal:
    """Get federal tax (line 42000)."""
    return get_t1_box(tf, "42000")


def provincial_tax(tf: TaxFile) -> Decimal:
    """Get provincial tax (line 42800)."""
    return get_t1_box(tf, "42800")


def total_payable(tf: TaxFile) -> Decimal:
    """Get total tax payable (line 43500)."""
    return get_t1_box(tf, "43500")


def total_credits(tf: TaxFile) -> Decimal:
    """Get total credits (line 48200)."""
    return get_t1_box(tf, "48200")


def refund_or_owing(tf: TaxFile) -> Decimal:
    """Get refund or balance owing (line 48400)."""
    return get_t1_box(tf, "48400")


# =============================================================================
# TAXPAYER INFO
# =============================================================================

def set_taxpayer_info(tf: TaxFile, **kwargs):
    """
    Set taxpayer information.
    
    Valid keys: first_name, last_name, sin, date_of_birth, address,
                city, province, postal_code, email, phone, marital_status
    """
    for key, value in kwargs.items():
        if key in tf.taxpayer_info:
            tf.taxpayer_info[key] = value


def get_taxpayer_info(tf: TaxFile, key: str) -> str:
    """Get a specific taxpayer info field."""
    return tf.taxpayer_info.get(key, "")


# =============================================================================
# CALCULATION
# =============================================================================

def calculate(tf: TaxFile) -> Dict[str, Decimal]:
    """
    Calculate the tax return and return a summary.
    This auto-populates all T1 boxes from the slips.
    """
    calc = TaxCalculator(tf)
    calc.auto_populate_all()
    return calc.get_summary()


def get_summary(tf: TaxFile) -> Dict[str, Decimal]:
    """Get a summary of key tax figures without recalculating."""
    calc = TaxCalculator(tf)
    return calc.get_summary()


# =============================================================================
# BATCH OPERATIONS
# =============================================================================

def populate_t4(tf: TaxFile, index: int, **boxes):
    """
    Populate multiple boxes on a T4 at once.
    
    Example:
        populate_t4(tf, 0,
            box_14=50000.00,  # Employment income
            box_16=2800.00,   # CPP
            box_18=900.00,    # EI
            box_22=12000.00   # Tax deducted
        )
    """
    slips = tf.get_slips("T4")
    if 0 <= index < len(slips):
        slip = slips[index]
        for key, value in boxes.items():
            if key.startswith("box_"):
                box_num = key[4:]
                slip.set_box(box_num, Decimal(str(value)))


def populate_t5(tf: TaxFile, index: int, **boxes):
    """Populate multiple boxes on a T5 at once."""
    slips = tf.get_slips("T5")
    if 0 <= index < len(slips):
        slip = slips[index]
        for key, value in boxes.items():
            if key.startswith("box_"):
                box_num = key[4:]
                slip.set_box(box_num, Decimal(str(value)))


def quick_t4(tf: TaxFile, issuer: str, 
             income: float, 
             cpp: float = 0, 
             ei: float = 0,
             tax_deducted: float = 0,
             rpp: float = 0,
             union_dues: float = 0) -> Slip:
    """
    Quickly add a T4 with common values.
    
    Example:
        quick_t4(tf, "Acme Corp", 
                 income=75000, 
                 cpp=3500, 
                 ei=900, 
                 tax_deducted=18000)
    """
    slip = add_t4(tf, issuer)
    slip.set_box("14", Decimal(str(income)))
    if cpp:
        slip.set_box("16", Decimal(str(cpp)))
    if ei:
        slip.set_box("18", Decimal(str(ei)))
    if tax_deducted:
        slip.set_box("22", Decimal(str(tax_deducted)))
    if rpp:
        slip.set_box("20", Decimal(str(rpp)))
    if union_dues:
        slip.set_box("44", Decimal(str(union_dues)))
    return slip


def quick_t5(tf: TaxFile, issuer: str,
             interest: float = 0,
             eligible_dividends: float = 0,
             ordinary_dividends: float = 0) -> Slip:
    """
    Quickly add a T5 with common values.
    
    Example:
        quick_t5(tf, "TD Bank", interest=500, eligible_dividends=1200)
    """
    slip = add_t5(tf, issuer)
    if interest:
        slip.set_box("13", Decimal(str(interest)))
    if eligible_dividends:
        # Actual amount
        slip.set_box("10", Decimal(str(eligible_dividends)))
        # Taxable amount (138% gross-up)
        taxable = Decimal(str(eligible_dividends)) * Decimal("1.38")
        slip.set_box("11", taxable.quantize(Decimal("0.01")))
        # Dividend tax credit (15.0198% of taxable)
        credit = taxable * Decimal("0.150198")
        slip.set_box("12", credit.quantize(Decimal("0.01")))
    if ordinary_dividends:
        # Actual amount
        slip.set_box("23", Decimal(str(ordinary_dividends)))
        # Taxable amount (115% gross-up)
        taxable = Decimal(str(ordinary_dividends)) * Decimal("1.15")
        slip.set_box("24", taxable.quantize(Decimal("0.01")))
        # Dividend tax credit (9.0301% of taxable)
        credit = taxable * Decimal("0.090301")
        slip.set_box("25", credit.quantize(Decimal("0.01")))
    return slip


def quick_rrsp(tf: TaxFile, issuer: str, contribution: float) -> Slip:
    """Quickly add an RRSP contribution receipt."""
    slip = add_rrsp(tf, issuer)
    slip.set_box("contribution", Decimal(str(contribution)))
    return slip


# =============================================================================
# REPORTING
# =============================================================================

def print_summary(tf: TaxFile):
    """Print a formatted summary of the tax return."""
    summary = get_summary(tf)
    
    print("\n" + "=" * 50)
    print("TAX RETURN SUMMARY")
    print("=" * 50)
    
    for label, value in summary.items():
        print(f"{label:.<30} ${value:>15,.2f}")
    
    print("=" * 50)
    
    refund = summary.get("Refund/Owing", Decimal("0"))
    if refund >= 0:
        print(f"REFUND: ${refund:,.2f}")
    else:
        print(f"BALANCE OWING: ${abs(refund):,.2f}")
    
    print("=" * 50 + "\n")


def list_slips(tf: TaxFile):
    """Print a list of all slips in the tax file."""
    print("\n" + "-" * 40)
    print("TAX SLIPS")
    print("-" * 40)
    
    for slip_type in ["T1", "T4", "T4A", "T5", "T2202", "RRSP"]:
        slips = tf.get_slips(slip_type)
        if slips:
            for i, slip in enumerate(slips):
                issuer = slip.issuer or "N/A"
                print(f"{slip_type} #{i+1}: {issuer}")
    
    print("-" * 40 + "\n")
