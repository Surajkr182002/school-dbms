import sqlite3

conn = sqlite3.connect("school.db")
c = conn.cursor()
c.execute("""
    CREATE TABLE IF NOT EXISTS student (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        class TEXT,
        section TEXT,
        roll_no TEXT,
        name TEXT,
        admission_no TEXT,
        fathers_name TEXT,
        mothers_name TEXT,
        date_of_birth TEXT,
        mobile_no TEXT,
        alternate_mobile_no TEXT,
        address TEXT,
        blood_group TEXT,
        house TEXT,
        gender TEXT,
        admission_date TEXT,
        religion TEXT,
        social_category TEXT
    )
""")
conn.commit()
conn.close()
print("Student table created.")
