"""
build_indian_dataset.py
=======================================================================
Builds ONE clean Indian crime dataset from the real NCRB
"Crime in India" files (district-wise IPC crimes, 2001-2014).

Simple steps:
  1. Read the official NCRB district-wise IPC crime files:
       - 2001-2012 and 2013  (old format, same 33 columns)
       - 2014                (newer, more detailed format)
  2. Keep only NON-OVERLAPPING crime categories.
     (NCRB files list a total AND its sub-parts, e.g.
      Theft = Auto Theft + Other Theft. We keep the total only,
      so no crime is counted twice.)
  3. Remove "TOTAL" rows (these are state totals -> would double-count).
  4. Reshape WIDE -> LONG : State, District, Year, Crime Type, Count.
  5. Add approximate Latitude / Longitude per district (exact city
     where known, otherwise the state's central point) so it can be
     shown on a map.
  6. Save to: dataset/indian_crime_data.csv

The data stays 100% REAL (NCRB). We only merge the year files, remove
double-counting, tidy the names, and attach coordinates.
=======================================================================
"""
from __future__ import annotations

from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CRIME_DIR = ROOT / "dataset" / "crime"
OUTPUT = ROOT / "dataset" / "indian_crime_data.csv"

# --- The 23 clean, non-overlapping crime categories -----------------
# Maps the OLD-format column name -> clean display name.
# (Sub-parts like "Custodial Rape", "Auto Theft" are intentionally
#  left out so totals are not counted twice.)
OLD_TO_CLEAN = {
    "MURDER": "Murder",
    "ATTEMPT TO MURDER": "Attempt to Murder",
    "CULPABLE HOMICIDE NOT AMOUNTING TO MURDER": "Culpable Homicide",
    "RAPE": "Rape",
    "KIDNAPPING & ABDUCTION": "Kidnapping & Abduction",
    "DACOITY": "Dacoity",
    "PREPARATION AND ASSEMBLY FOR DACOITY": "Preparation for Dacoity",
    "ROBBERY": "Robbery",
    "BURGLARY": "Burglary",
    "THEFT": "Theft",
    "RIOTS": "Riots",
    "CRIMINAL BREACH OF TRUST": "Criminal Breach of Trust",
    "CHEATING": "Cheating",
    "COUNTERFIETING": "Counterfeiting",
    "ARSON": "Arson",
    "HURT/GREVIOUS HURT": "Hurt / Grievous Hurt",
    "DOWRY DEATHS": "Dowry Deaths",
    "ASSAULT ON WOMEN WITH INTENT TO OUTRAGE HER MODESTY": "Assault on Women (Modesty)",
    "INSULT TO MODESTY OF WOMEN": "Insult to Modesty of Women",
    "CRUELTY BY HUSBAND OR HIS RELATIVES": "Cruelty by Husband/Relatives",
    "IMPORTATION OF GIRLS FROM FOREIGN COUNTRIES": "Importation of Girls",
    "CAUSING DEATH BY NEGLIGENCE": "Causing Death by Negligence",
    "OTHER IPC CRIMES": "Other IPC Crimes",
}

# Maps each clean category -> the column(s) to SUM in the 2014 file.
CLEAN_TO_2014 = {
    "Murder": ["Murder"],
    "Attempt to Murder": ["Attempt to commit Murder"],
    "Culpable Homicide": ["Culpable Homicide not amounting to Murder"],
    "Rape": ["Rape"],
    "Kidnapping & Abduction": ["Kidnapping & Abduction_Total"],
    "Dacoity": ["Dacoity"],
    "Preparation for Dacoity": ["Making Preparation and Assembly for committing Dacoity"],
    "Robbery": ["Robbery"],
    "Burglary": ["Criminal Trespass or Burglary"],
    "Theft": ["Theft"],
    "Riots": ["Riots"],
    "Criminal Breach of Trust": ["Criminal Breach of Trust"],
    "Cheating": ["Cheating"],
    "Counterfeiting": ["Counterfeiting"],
    "Arson": ["Arson"],
    "Hurt / Grievous Hurt": ["Grievous Hurt", "Hurt"],
    "Dowry Deaths": ["Dowry Deaths"],
    "Assault on Women (Modesty)": ["Assault on Women with intent to outrage her Modesty"],
    "Insult to Modesty of Women": ["Insult to the Modesty of Women"],
    "Cruelty by Husband/Relatives": ["Cruelty by Husband or his Relatives"],
    "Importation of Girls": ["Importation of Girls from Foreign Country"],
    "Causing Death by Negligence": ["Causing Death by Negligence"],
    "Other IPC Crimes": ["Other IPC crimes"],
}

# --- Approximate coordinates ----------------------------------------
STATE_CENTROIDS = {
    "ANDHRA PRADESH": (15.91, 79.74), "ARUNACHAL PRADESH": (28.22, 94.73),
    "ASSAM": (26.20, 92.94), "BIHAR": (25.10, 85.31), "CHHATTISGARH": (21.28, 81.87),
    "GOA": (15.30, 74.12), "GUJARAT": (22.26, 71.19), "HARYANA": (29.06, 76.09),
    "HIMACHAL PRADESH": (31.10, 77.17), "JAMMU & KASHMIR": (33.78, 76.58),
    "JHARKHAND": (23.61, 85.28), "KARNATAKA": (15.32, 75.71), "KERALA": (10.85, 76.27),
    "MADHYA PRADESH": (22.97, 78.66), "MAHARASHTRA": (19.75, 75.71),
    "MANIPUR": (24.66, 93.91), "MEGHALAYA": (25.47, 91.37), "MIZORAM": (23.16, 92.94),
    "NAGALAND": (26.16, 94.56), "ODISHA": (20.95, 85.10), "ORISSA": (20.95, 85.10),
    "PUNJAB": (31.15, 75.34), "RAJASTHAN": (27.02, 74.22), "SIKKIM": (27.53, 88.51),
    "TAMIL NADU": (11.13, 78.66), "TELANGANA": (18.11, 79.02), "TRIPURA": (23.94, 91.99),
    "UTTAR PRADESH": (26.85, 80.91), "UTTARAKHAND": (30.07, 79.19),
    "WEST BENGAL": (22.99, 87.85), "A & N ISLANDS": (11.74, 92.66),
    "CHANDIGARH": (30.73, 76.78), "D & N HAVELI": (20.18, 73.02),
    "DAMAN & DIU": (20.42, 72.83), "DELHI": (28.70, 77.10),
    "DELHI UT": (28.70, 77.10), "LAKSHADWEEP": (10.57, 72.64),
    "PUDUCHERRY": (11.94, 79.81), "PONDICHERRY": (11.94, 79.81),
}
DISTRICT_COORDS = {
    "MUMBAI": (19.08, 72.88), "MUMBAI COMMR.": (19.08, 72.88),
    "PUNE": (18.52, 73.86), "NAGPUR": (21.15, 79.09), "NASHIK": (20.00, 73.79),
    "THANE": (19.22, 72.98), "AHMEDABAD": (23.03, 72.58),
    "AHMEDABAD COMMR.": (23.03, 72.58), "SURAT": (21.17, 72.83),
    "VADODARA": (22.31, 73.18), "RAJKOT": (22.30, 70.80),
    "BANGALORE": (12.97, 77.59), "BANGALORE COMMR.": (12.97, 77.59),
    "MYSORE": (12.30, 76.64), "CHENNAI": (13.08, 80.27),
    "COIMBATORE": (11.02, 76.96), "MADURAI": (9.93, 78.12),
    "HYDERABAD": (17.39, 78.49), "KOLKATA": (22.57, 88.36),
    "DELHI": (28.70, 77.10), "NEW DELHI": (28.61, 77.21),
    "JAIPUR": (26.91, 75.79), "JODHPUR": (26.24, 73.02), "KOTA": (25.21, 75.86),
    "LUCKNOW": (26.85, 80.95), "KANPUR": (26.45, 80.33), "AGRA": (27.18, 78.01),
    "VARANASI": (25.32, 82.97), "PATNA": (25.59, 85.14), "BHOPAL": (23.26, 77.41),
    "INDORE": (22.72, 75.86), "GWALIOR": (26.22, 78.18), "JABALPUR": (23.18, 79.99),
    "CHANDIGARH": (30.73, 76.78), "LUDHIANA": (30.90, 75.86),
    "AMRITSAR": (31.63, 74.87), "KOCHI": (9.93, 76.27),
    "THIRUVANANTHAPURAM": (8.52, 76.94), "VISAKHAPATNAM": (17.69, 83.22),
    "VIJAYAWADA": (16.51, 80.65), "GUWAHATI": (26.14, 91.74),
    "BHUBANESWAR": (20.30, 85.82), "RANCHI": (23.34, 85.31),
    "RAIPUR": (21.25, 81.63), "DEHRADUN": (30.32, 78.03),
}


def _coords(state: str, district: str) -> tuple[float, float]:
    d = str(district).strip().upper()
    if d in DISTRICT_COORDS:
        return DISTRICT_COORDS[d]
    return STATE_CENTROIDS.get(str(state).strip().upper(), (22.59, 78.96))


def _drop_total_rows(df: pd.DataFrame, district_col: str) -> pd.DataFrame:
    return df[~df[district_col].astype(str).str.upper().str.contains("TOTAL")]


def load_old_format(filename: str) -> pd.DataFrame:
    """Read a 2001-2012 / 2013 file and return long rows for the 23 crimes."""
    df = pd.read_csv(CRIME_DIR / filename)
    df = _drop_total_rows(df, "DISTRICT")
    keep = ["STATE/UT", "DISTRICT", "YEAR"] + list(OLD_TO_CLEAN.keys())
    df = df[keep].rename(columns={"STATE/UT": "State", "DISTRICT": "District",
                                  "YEAR": "Year", **OLD_TO_CLEAN})
    long = df.melt(id_vars=["State", "District", "Year"],
                   var_name="Crime Type", value_name="Count")
    return long


def load_2014(filename: str) -> pd.DataFrame:
    """Read the 2014 file and map its columns to the same 23 crimes."""
    df = pd.read_csv(CRIME_DIR / filename)
    df = _drop_total_rows(df, "District")
    out = df[["States/UTs", "District", "Year"]].rename(
        columns={"States/UTs": "State"})
    for clean, cols in CLEAN_TO_2014.items():
        present = [c for c in cols if c in df.columns]
        out[clean] = df[present].apply(pd.to_numeric, errors="coerce").fillna(0).sum(axis=1)
    long = out.melt(id_vars=["State", "District", "Year"],
                    var_name="Crime Type", value_name="Count")
    return long


def main() -> None:
    print("Reading and merging NCRB district-wise IPC files (2001-2014)...")
    parts = [
        load_old_format("01_District_wise_crimes_committed_IPC_2001_2012.csv"),
        load_old_format("01_District_wise_crimes_committed_IPC_2013.csv"),
        load_2014("01_District_wise_crimes_committed_IPC_2014.csv"),
    ]
    df = pd.concat(parts, ignore_index=True)

    # Clean up values and keep only rows where a crime actually occurred.
    df["Count"] = pd.to_numeric(df["Count"], errors="coerce").fillna(0).astype(int)
    df = df[df["Count"] > 0].copy()

    # Tidy text.
    df["State"] = df["State"].astype(str).str.title().str.strip()
    df["District"] = df["District"].astype(str).str.title().str.strip()

    # Coordinates.
    coords = df.apply(lambda r: _coords(r["State"], r["District"]),
                      axis=1, result_type="expand")
    df["Latitude"] = coords[0]
    df["Longitude"] = coords[1]

    df = df[["State", "District", "Year", "Crime Type",
             "Count", "Latitude", "Longitude"]]
    df.sort_values(["Year", "State", "District", "Crime Type"], inplace=True)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT, index=False)

    print("\nDONE. Saved clean Indian dataset:")
    print(f"  file        : {OUTPUT}")
    print(f"  total rows  : {len(df):,}")
    print(f"  years       : {df['Year'].min()} - {df['Year'].max()}")
    print(f"  states/UTs  : {df['State'].nunique()}")
    print(f"  districts   : {df['District'].nunique()}")
    print(f"  crime types : {df['Crime Type'].nunique()}")
    print(f"  total crimes: {df['Count'].sum():,}  (no double-counting)")


if __name__ == "__main__":
    main()
