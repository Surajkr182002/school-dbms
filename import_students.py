import pandas as pd
import sqlite3

def safe_str(val):
    if pd.isna(val):
        return ''
    if hasattr(val, 'strftime'):
        return val.strftime('%Y-%m-%d')
    if isinstance(val, float) and val.is_integer():
        return str(int(val))
    return str(val)

excel_file = "C:\\Users\\hp\\Desktop\\qpython\\School DBMS\\StudentsDetails.xlsx"
sheet_names = pd.ExcelFile(excel_file).sheet_names

# Include all sections A, B, C
student_sheets = [name for name in sheet_names if any(section in name for section in ["A", "B", "C", "D", "E"])]

conn = sqlite3.connect("school.db")
c = conn.cursor()

for sheet in student_sheets:
    try:
        df = pd.read_excel(excel_file, sheet_name=sheet, skiprows=3)
        df = df[df["Roll No."].notna()]

        for _, r in df.iterrows():
            # Safer mobile number extraction
            mobile_raw = r.get("Mobile Number", "")
            if pd.isna(mobile_raw) or str(mobile_raw).strip() == "" or str(mobile_raw).lower() == "nan":
               mobile_no = ""
             alternate_mobile_no = ""
            else:
                mobiles = str(mobile_raw).split(",")
                 mobile_no = safe_str(mobiles[0].strip()) if len(mobiles) > 0 and mobiles[0].strip() else ""
                 alternate_mobile_no = safe_str(mobiles[1].strip()) if len(mobiles) > 1 and mobiles[1].strip() else ""

            class_name = sheet.split()[0]
            section = sheet.split()[1] if len(sheet.split()) > 1 else ""

            data = (
                class_name,
                section,
                safe_str(r.get("Roll No.", "")),
                safe_str(r.get("Name of Students", "")),
                safe_str(r.get("Adm. No.", "")),
                safe_str(r.get("Fathers name", "")),
                safe_str(r.get("Mothers name", "")),
                safe_str(r.get("Date of Birth", "")),
                mobile_no,
                alternate_mobile_no,
                safe_str(r.get("Address", "")),
                safe_str(r.get("Blood Group", "")),
                safe_str(r.get("House", "")),
                safe_str(r.get("Gender", "")),
                safe_str(r.get("DOA", "")),
                safe_str(r.get("Religion", "")),
                safe_str(r.get("Social Caste.", ""))
            )

            c.execute("""
                INSERT INTO student
                (class, section, roll_no, name, admission_no, fathers_name, mothers_name, date_of_birth,
                 mobile_no, alternate_mobile_no, address, blood_group, house, gender, admission_date,
                 religion, social_category)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(class, section, roll_no) DO UPDATE SET
                    name=excluded.name,
                    admission_no=excluded.admission_no,
                    fathers_name=excluded.fathers_name,
                    mothers_name=excluded.mothers_name,
                    date_of_birth=excluded.date_of_birth,
                    mobile_no=excluded.mobile_no,
                    alternate_mobile_no=excluded.alternate_mobile_no,
                    address=excluded.address,
                    blood_group=excluded.blood_group,
                    house=excluded.house,
                    gender=excluded.gender,
                    admission_date=excluded.admission_date,
                    religion=excluded.religion,
                    social_category=excluded.social_category;
            """, data)

    except Exception as e:
        print(f"Error processing sheet {sheet}: {e}")

conn.commit()
conn.close()
print("Import completed successfully.")
