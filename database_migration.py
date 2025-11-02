"""
Database migration script to set up all required tables
Run this script to initialize or update the database schema
"""

import os
import psycopg2
from dotenv import load_dotenv

load_dotenv('db.env')

def run_migration():
    """Run database migration"""
    try:
        conn = psycopg2.connect(
            dbname=os.getenv('DB_NAME'),
            user=os.getenv('DB_USER'),
            password=os.getenv('DB_PASSWORD'),
            host=os.getenv('DB_HOST'),
            port=os.getenv('DB_PORT', '5432')
        )
        
        cur = conn.cursor()
        
        print("Starting database migration...")
        
        # Create users table
        print("Creating users table...")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id SERIAL PRIMARY KEY,
                email VARCHAR(255) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                full_name VARCHAR(255),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP
            )
        """)
        
        # Create user_profiles table
        print("Creating user_profiles table...")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS user_profiles (
                profile_id SERIAL PRIMARY KEY,
                user_id INTEGER UNIQUE REFERENCES users(user_id) ON DELETE CASCADE,
                rank VARCHAR(100),
                service_number VARCHAR(100),
                years_of_service DECIMAL(5,2),
                service_duration VARCHAR(255),
                branch VARCHAR(100),
                contact VARCHAR(50),
                address TEXT,
                linkedin VARCHAR(255),
                experience TEXT,
                education TEXT,
                interests TEXT,
                skills_list TEXT[],
                resume_path VARCHAR(500),
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create job_applications table
        print("Creating job_applications table...")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS job_applications (
                application_id SERIAL PRIMARY KEY,
                user_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE,
                job_id BIGINT,
                applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status VARCHAR(50) DEFAULT 'pending',
                UNIQUE(user_id, job_id)
            )
        """)
        
        # Create job_views table for analytics
        print("Creating job_views table...")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS job_views (
                view_id SERIAL PRIMARY KEY,
                user_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE,
                job_id BIGINT,
                viewed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, job_id)
            )
        """)
        
        # Create indexes for better performance
        print("Creating indexes...")
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_user_profiles_user_id ON user_profiles(user_id);
            CREATE INDEX IF NOT EXISTS idx_job_applications_user_id ON job_applications(user_id);
            CREATE INDEX IF NOT EXISTS idx_job_applications_job_id ON job_applications(job_id);
            CREATE INDEX IF NOT EXISTS idx_job_views_user_id ON job_views(user_id);
            CREATE INDEX IF NOT EXISTS idx_job_views_job_id ON job_views(job_id);
            CREATE INDEX IF NOT EXISTS idx_job_views_viewed_at ON job_views(viewed_at);
        """)
        
        conn.commit()
        cur.close()
        conn.close()
        
        print("Database migration completed successfully!")
        return True
        
    except Exception as e:
        print(f"Migration failed: {e}")
        if conn:
            conn.rollback()
            conn.close()
        return False

if __name__ == '__main__':
    run_migration()

