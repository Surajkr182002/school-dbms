import sqlite3

print("Starting fee table update...")

conn = sqlite3.connect('school.db')
c = conn.cursor()

# Add fee_date column if it doesn't exist
try:
    c.execute("SELECT fee_date FROM fees LIMIT 1")
    print("✓ fee_date column already exists.")
except sqlite3.OperationalError:
    print("Adding fee_date column...")
    c.execute("ALTER TABLE fees ADD COLUMN fee_date DATE")
    conn.commit()
    print("✓ fee_date column added successfully.")

conn.close()
print("\nDatabase update completed!")
