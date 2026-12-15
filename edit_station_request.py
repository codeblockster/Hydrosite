from copy import copy
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side


root = Path(r"C:\Users\kshit\Desktop\Projects\HydroSite AI")
source = root / "Hydrological_Data_Request_Form.xlsx"
output_dir = root / "outputs" / "2026-12-03_station_request"
output_dir.mkdir(parents=True, exist_ok=True)
output = output_dir / "Hydrological_Data_Request_Form_recommended_stations_5year.xlsx"

wb = load_workbook(source)
form = wb["Table 1"]

# Three-station affordable request. The rate is the DHM published daily-flow rate.
stations = [
    (280, 2019, 2023, 5, "Daily mean discharge", 90),
    (450, 2019, 2023, 5, "Daily mean discharge", 90),
    (695, 2019, 2023, 5, "Daily mean discharge", 90),
]

for row in range(11, 31):
    for col in range(1, 15):
        form.cell(row, col).value = None

for row, (station, start, end, years, parameter, rate) in enumerate(stations, start=11):
    form.cell(row, 1).value = station
    form.cell(row, 2).value = start
    form.cell(row, 3).value = end
    form.cell(row, 4).value = years
    form.cell(row, 5).value = parameter
    form.cell(row, 13).value = rate
    form.cell(row, 14).value = f"=D{row}*M{row}"

form["N31"] = "=SUM(N11:N30)"
form["N32"] = "=N31/4"
form["N33"] = "=N31-N32"
form["A34"] = "Amount in words: Estimated student-discounted total. Confirm final amount with DHM."

thin = Side(style="thin", color="D9E2E1")
table_border = Border(left=thin, right=thin, top=thin, bottom=thin)
for row in form.iter_rows(min_row=11, max_row=13, min_col=1, max_col=14):
    for cell in row:
        cell.border = table_border
        cell.alignment = Alignment(vertical="center", wrap_text=True)
        cell.font = copy(cell.font)
        cell.font = Font(name="Helvetica Neue", size=10, bold=cell.font.bold, italic=cell.font.italic, color=cell.font.color)
for cell in form["M"][10:33]:
    cell.number_format = "#,##0"
for cell in form["N"][10:33]:
    cell.number_format = "#,##0"

if "Station Selection" in wb.sheetnames:
    del wb["Station Selection"]
rec = wb.create_sheet("Station Selection")
rec.sheet_view.showGridLines = False
rec["B2"] = "Recommended DHM station request"
rec.merge_cells("B2:H2")
for c, value in enumerate(["Selection", "Station", "Basin", "Published period", "Years", "Why selected", "Status"], start=2):
    rec.cell(3, c).value = value
rows = [
    ["Primary", "280 — Karnali River Chisapani", "Karnali", "1962–2023", 61, "Longest listed record and major western basin", "Include"],
    ["Primary", "450 — Narayani River Devghat", "Gandaki/Narayani", "1963–2023", 60, "Longest listed record and major central basin", "Include"],
    ["Primary", "695 — Saptakoshi River Chatara", "Koshi", "1977–2023", 46, "Long listed record and major eastern basin", "Include"],
    ["Optional", "375 — Rapti River Kusum", "Rapti", "2003–2023", 20, "Adds a western mid-size basin if budget allows", "Ask price"],
    ["Optional", "795 — Kankai River Mainachuli", "Kankai", "1972–2023", 51, "Adds an eastern basin with a long listed record", "Ask price"],
]
for r, values in enumerate(rows, start=5):
    for c, value in enumerate(values, start=2):
        rec.cell(r, c).value = value

for c, value in enumerate(["Cost scenario", "Stations", "Approx. student cost (NRs)"], start=2):
    rec.cell(12, c).value = value
for r, values in enumerate([["Primary request", 3], ["Primary plus Rapti", 4], ["All five stations", 5]], start=13):
    rec.cell(r, 2).value = values[0]
    rec.cell(r, 3).value = values[1]
    rec.cell(r, 4).value = f"=C{r}*5*90*(1-75%)"

rec["B18"] = "Planning assumptions"
rec.merge_cells("B18:H18")
assumptions = [
    ["Student discount", "75%", "Confirm eligibility and rate with DHM"],
    ["Daily discharge rate", 90, "NRs per station-year from DHM rate sheet"],
    ["Requested period", "5 years", "Request 2019–2023 or the latest five complete years"],
    ["Source records", "Updated station list and station-period table", "Published availability only. DHM must confirm completeness and quality."],
]
for r, values in enumerate(assumptions, start=19):
    for c, value in enumerate(values, start=2):
        rec.cell(r, c).value = value

rec["B25"] = "Sources"
rec.merge_cells("B25:H25")
rec["B26"] = "DHM data request portal"
rec["C26"] = "https://dhm.gov.np/request-data"
rec["B27"] = "DHM published rate sheet"
rec["C27"] = "https://dhm.gov.np/assets/vendors/fileman/Uploads/291712417Hydrological_Data_Rate.pdf"

dark = "233B50"
blue = "336B87"
white = "FFFFFF"
for address in ("B2:H2", "B3:H3", "B12:D12", "B18:H18", "B25:H25"):
    for row in rec[address]:
        for cell in row:
            cell.fill = PatternFill("solid", fgColor=dark if address == "B2:H2" else blue)
            cell.font = Font(name="Helvetica Neue", size=14 if address == "B2:H2" else 10, bold=True, color=white)
            cell.alignment = Alignment(vertical="center", horizontal="left", wrap_text=True)

for row in rec.iter_rows(min_row=5, max_row=9, min_col=2, max_col=8):
    for cell in row:
        cell.border = table_border
        cell.alignment = Alignment(vertical="center", wrap_text=True)
        cell.font = Font(name="Helvetica Neue", size=10)
for row in rec.iter_rows(min_row=13, max_row=15, min_col=2, max_col=4):
    for cell in row:
        cell.border = table_border
        cell.alignment = Alignment(vertical="center", wrap_text=True)
        cell.font = Font(name="Helvetica Neue", size=10)
for row in rec.iter_rows(min_row=19, max_row=22, min_col=2, max_col=4):
    for cell in row:
        cell.alignment = Alignment(vertical="center", wrap_text=True)
        cell.font = Font(name="Helvetica Neue", size=10)
for row in rec.iter_rows(min_row=26, max_row=27, min_col=2, max_col=3):
    for cell in row:
        cell.alignment = Alignment(vertical="center", wrap_text=True)
        cell.font = Font(name="Helvetica Neue", size=10)

for col, width in {"B": 18, "C": 31, "D": 22, "E": 14, "F": 42, "G": 18, "H": 18}.items():
    rec.column_dimensions[col].width = width
for row in range(5, 10):
    rec.row_dimensions[row].height = 32
for row in range(19, 23):
    rec.row_dimensions[row].height = 36
rec.freeze_panes = "B4"
wb.calculation.fullCalcOnLoad = True
wb.calculation.forceFullCalc = True
wb.calculation.calcMode = "auto"
wb.save(output)
print(output)
