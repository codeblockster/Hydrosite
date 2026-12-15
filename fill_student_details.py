from pathlib import Path

from openpyxl import load_workbook


root = Path(r"C:\Users\kshit\Desktop\Projects\HydroSite AI")
source = root / "outputs" / "2026-12-03_station_request" / "Hydrological_Data_Request_Form_recommended_stations_5year.xlsx"
output = root / "outputs" / "2026-12-03_station_request" / "Hydrological_Data_Request_Form_recommended_stations_5year_filled.xlsx"

wb = load_workbook(source)
sheet = wb["Table 1"]
sheet["A36"] = "Organization: National College of Engineering, Talchikhel"
sheet["A37"] = "Name of the User: Kriti Upadhyay"
sheet["A38"] = "Proposed Analysis: Major Project"
sheet["A39"] = "Address: Satdobato, Lalitpur"
sheet["A40"] = "Mobile No.: +977 986-0263402"
wb.calculation.fullCalcOnLoad = True
wb.calculation.forceFullCalc = True
wb.calculation.calcMode = "auto"
wb.save(output)
print(output)
