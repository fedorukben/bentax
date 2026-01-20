import json
import os

FILES_DIR = "files"

class Box:
    def __init__(self, boxno: int, value: float):
        self.boxno = boxno
        self.value = value
    def set_value(self, value: float):
        self.value = value
    def get_value(self, value: float) -> float:
        return self.value
    def set_boxno(self, boxno: int):
        self.boxno = boxno
    def get_boxno(self) -> int:
        return self.boxno

class Slip: 
    def __init__(self, slip_type: str, boxes: list[Box]):
        self.slip_type = slip_type
        self.boxes = boxes
    def get_slip_type(self) -> str:
        return self.slip_type

class T4(Slip):
    

class File:
    def __init__(self, fname: str, lname: str, sin: str, tax_year: str, slips: list[Slip]):
        self.fname = fname
        self.lname = lname
        self.sin = sin
        self.tax_year = tax_year
        self.slips = slips
    def get_fname(self) -> str:
        return self.first_name
    def get_lname(self) -> str:
        return self.last_name
    def get_slips(self) -> list[Slip]:
        return self.slips
    def get_sin(self) -> str:
        return self.sin
    def get_tax_year(self) -> str:
        return self.tax_year
    def add_slip(self, slip: Slip) -> None:
        self.slips.append(slip)
    def __str__(self) -> str:
        return f"File: {self.lname}-{self.tax_year}"

def save_file(file: File) -> None:
    if file is None:
        return
    data = {
        "fname": file.fname,
        "lname": file.lname,
        "sin": file.sin,
        "tax_year": file.tax_year,
        "slips": [
            {
                "slip_type": slip.get_slip_type(),
                "boxes": [
                    {"boxno": box.get_boxno(), "value": box.value}
                    for box in slip.boxes
                ],
            }
            for slip in file.get_slips()
        ],
    }
    filename = f"{file.lname}-{file.tax_year}.json"
    os.makedirs(FILES_DIR, exist_ok=True)
    path = os.path.join(FILES_DIR, filename)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print(f"Saved: {path}")

def load_file() -> File:
    lname = input("Last Name: ").upper()
    tax_year = input("Tax Year: ")
    filename = f"{lname}-{tax_year}.json"
    path = os.path.join(FILES_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    slips = []
    for s in data.get("slips", []):
        boxes = [Box(b["boxno"], b["value"]) for b in s.get("boxes", [])]
        slips.append(Slip(s["slip_type"], boxes))
    print("File loaded: " + filename)
    return File(
        data["fname"],
        data["lname"],
        data["sin"],
        data["tax_year"],
        slips,
    )

def new_file():
    fname = input("First Name: ").upper()
    lname = input("Last Name: ").upper()
    sin = input("Social Insurance Number: ")
    tax_year = input("Tax Year: ")
    file = File(fname, lname, sin, tax_year, [])
    print("File created: " + lname + "-" + tax_year)
    save_file(file)
    return file

def add_slip(file: File) -> File:
    slip_type = input("Slip Type: ")

def ask_main(file: File=None) -> File:
    inp = input("> ")
    if inp == "!new":
        file = new_file()
    elif inp == "!exit":
        save_file(file)
        exit()
    elif inp == "!load":
        file = load_file()
    elif inp == "!add":
        file = add_slip(file)
    return file

if __name__ == "__main__":
    print("BenTax")
    file = ask_main()
    while True:
        file = ask_main(file)