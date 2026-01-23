"""
Tax File Manager
================
Handles loading, saving, and managing collections of tax slips.
"""

import json
from pathlib import Path
from typing import Dict, List, Optional
from decimal import Decimal
from slips import Slip, create_slip, SLIP_TEMPLATES


class TaxFile:
    """
    Represents a complete tax file containing multiple slips.
    This is the main data container that gets saved/loaded.
    """
    
    def __init__(self, tax_year: int = 2024):
        self.tax_year = tax_year
        self.slips: Dict[str, List[Slip]] = {
            slip_type: [] for slip_type in SLIP_TEMPLATES.keys()
        }
        self.taxpayer_info = {
            "first_name": "",
            "last_name": "",
            "sin": "",
            "date_of_birth": "",
            "address": "",
            "city": "",
            "province": "ON",
            "postal_code": "",
            "email": "",
            "phone": "",
            "marital_status": "single",
        }
        self.filename: Optional[str] = None
        
        # Create the T1 return (always one)
        self._ensure_t1()
    
    def _ensure_t1(self):
        """Ensure there's exactly one T1 in the file."""
        if not self.slips["T1"]:
            self.slips["T1"] = [create_slip("T1", year=self.tax_year)]
    
    @property
    def t1(self) -> Slip:
        """Quick access to the T1 return."""
        self._ensure_t1()
        return self.slips["T1"][0]
    
    def add_slip(self, slip_type: str, issuer: str = "") -> Slip:
        """Add a new slip of the specified type."""
        if slip_type == "T1":
            raise ValueError("Cannot add additional T1 returns")
        
        slip = create_slip(slip_type, issuer=issuer, year=self.tax_year)
        self.slips[slip_type].append(slip)
        return slip
    
    def remove_slip(self, slip_type: str, index: int):
        """Remove a slip by type and index."""
        if slip_type == "T1":
            raise ValueError("Cannot remove T1 return")
        
        if 0 <= index < len(self.slips[slip_type]):
            del self.slips[slip_type][index]
    
    def get_slips(self, slip_type: str) -> List[Slip]:
        """Get all slips of a specific type."""
        return self.slips.get(slip_type, [])
    
    def get_all_slips_flat(self) -> List[Slip]:
        """Get all slips as a flat list."""
        result = []
        for slips in self.slips.values():
            result.extend(slips)
        return result
    
    def to_dict(self) -> dict:
        """Serialize the tax file to a dictionary."""
        return {
            "tax_year": self.tax_year,
            "taxpayer_info": self.taxpayer_info,
            "slips": {
                slip_type: [slip.to_dict() for slip in slips]
                for slip_type, slips in self.slips.items()
            }
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "TaxFile":
        """Create a TaxFile from a dictionary."""
        tax_file = cls(tax_year=data.get("tax_year", 2024))
        tax_file.taxpayer_info = data.get("taxpayer_info", tax_file.taxpayer_info)
        
        for slip_type, slip_list in data.get("slips", {}).items():
            tax_file.slips[slip_type] = [
                Slip.from_dict(slip_data) for slip_data in slip_list
            ]
        
        tax_file._ensure_t1()
        return tax_file
    
    def save(self, filepath: str):
        """Save the tax file to a JSON file."""
        self.filename = filepath
        with open(filepath, 'w') as f:
            json.dump(self.to_dict(), f, indent=2)
    
    @classmethod
    def load(cls, filepath: str) -> "TaxFile":
        """Load a tax file from a JSON file."""
        with open(filepath, 'r') as f:
            data = json.load(f)
        tax_file = cls.from_dict(data)
        tax_file.filename = filepath
        return tax_file
    
    def get_slip_count(self) -> Dict[str, int]:
        """Get count of slips by type."""
        return {
            slip_type: len(slips) 
            for slip_type, slips in self.slips.items()
        }


# =============================================================================
# HELPER FUNCTIONS FOR DATA ACCESS
# =============================================================================

def sum_boxes(tax_file: TaxFile, slip_type: str, box_num: str) -> Decimal:
    """
    Sum a specific box across all slips of a given type.
    
    Example: sum_boxes(file, "T4", "14") returns total employment income
    """
    total = Decimal("0.00")
    for slip in tax_file.get_slips(slip_type):
        total += slip.get_box(box_num)
    return total


def get_box(tax_file: TaxFile, slip_type: str, index: int, box_num: str) -> Decimal:
    """
    Get a specific box from a specific slip.
    
    Example: get_box(file, "T4", 0, "14") returns employment income from first T4
    """
    slips = tax_file.get_slips(slip_type)
    if 0 <= index < len(slips):
        return slips[index].get_box(box_num)
    return Decimal("0.00")


def sum_multiple(tax_file: TaxFile, sources: List[str]) -> Decimal:
    """
    Sum boxes from multiple slip types.
    
    Each source is in format "SLIP_TYPE.BOX_NUM"
    Example: sum_multiple(file, ["T5.11", "T5.24"])
    """
    total = Decimal("0.00")
    for source in sources:
        parts = source.split(".")
        if len(parts) == 2:
            slip_type, box_num = parts
            total += sum_boxes(tax_file, slip_type, box_num)
    return total


def count_slips_with_value(tax_file: TaxFile, slip_type: str, box_num: str) -> int:
    """Count how many slips have a non-zero value in a specific box."""
    count = 0
    for slip in tax_file.get_slips(slip_type):
        if slip.get_box(box_num) != Decimal("0.00"):
            count += 1
    return count
