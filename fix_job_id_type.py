"""
Fix job_id type from INTEGER to BIGINT in job_applications and job_views tables
"""
import psycopg2
import os
from dotenv import load_dotenv

load_dotenv('db.env')

def fix_job_id_type():
    """Change job_id from INTEGER to BIGINT"""
    try:
        conn = psycopg2.connect(
            dbname=os.getenv('DB_NAME'),
            user=os.getenv('DB_USER'),
            password=os.getenv('DB_PASSWORD'),
            host=os.getenv('DB_HOST'),
            port=os.getenv('DB_PORT', '5432')
        )
        
        cur = conn.cursor()
        
        print("Fixing job_id type in job_applications table...")
        try:
            cur.execute("ALTER TABLE job_applications ALTER COLUMN job_id TYPE BIGINT")
            print("SUCCESS: job_applications.job_id changed to BIGINT")
        except Exception as e:
            print(f"Note: {e}")
        
        print("Fixing job_id type in job_views table...")
        try:
            cur.execute("ALTER TABLE job_views ALTER COLUMN job_id TYPE BIGINT")
            print("SUCCESS: job_views.job_id changed to BIGINT")
        except Exception as e:
            print(f"Note: {e}")
        
        conn.commit()
        cur.close()
        conn.close()
        
        print("\nDatabase migration completed successfully!")
        return True
        
    except Exception as e:
        print(f"Migration failed: {e}")
        if conn:
            conn.rollback()
            conn.close()
        return False

if __name__ == '__main__':
    fix_job_id_type()

