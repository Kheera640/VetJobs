import psycopg2
import os
from dotenv import load_dotenv

load_dotenv('c:/ml/jobrec/db.env')

conn = psycopg2.connect(
    dbname=os.getenv('DB_NAME'),
    user=os.getenv('DB_USER'),
    password=os.getenv('DB_PASSWORD'),
    host=os.getenv('DB_HOST'),
    port=os.getenv('DB_PORT', '5432')
)
cur = conn.cursor()

tables = ["jobs", "skills", "job_skills", "locations"]
for table in tables:
    cur.execute(f"SELECT COUNT(*) FROM {table}")
    print(f"{table} has {cur.fetchone()[0]} rows")

conn.close()
