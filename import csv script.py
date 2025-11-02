import pandas as pd
import psycopg2

# 🔧 Database connection settings
conn = psycopg2.connect(
    host="localhost",
    port=5432,
    database="skilljob",      # replace with your DB name
    user="postgres",          # or your username
    password="1234"  # replace with your password
)

cursor = conn.cursor()

# 📄 Load the CSV
df = pd.read_csv(r"C:\temp\skills.csv")
  # adjust path

# 🌀 Loop through each row and insert into the skills table
for index, row in df.iterrows():
    try:
        cursor.execute("""
            INSERT INTO skills (
                escouri, id, uuidhistory, skilltype, reuselevel,
                preferredlabel, altlabels, description, definition, scopenote
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            row['ESCOURI'],
            row['ID'],
            row['UUIDHISTORY'],
            row['SKILLTYPE'],
            row['REUSELEVEL'],
            row['PREFERREDLABEL'],
            row['ALTLABELS'],
            row['DESCRIPTION'],
            row['DEFINITION'],
            row['SCOPENOTE']
        ))
    except Exception as e:
        print(f"Error on row {index}: {e}")

# 💾 Commit and close
conn.commit()
cursor.close()
conn.close()
print("Import complete ✅")
