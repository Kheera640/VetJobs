"""
Enhanced ML-based recommendation system for job matching
Uses content-based filtering with skill similarity scoring
"""

import os
import psycopg2
from psycopg2.extras import RealDictCursor
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
from dotenv import load_dotenv

load_dotenv('db.env')

class MLJobRecommender:
    def __init__(self):
        self.vectorizer = TfidfVectorizer(max_features=1000, stop_words='english')
        self.job_vectors = None
        self.job_ids = []
        
    def get_db_connection(self):
        """Create database connection"""
        try:
            conn = psycopg2.connect(
                dbname=os.getenv('DB_NAME'),
                user=os.getenv('DB_USER'),
                password=os.getenv('DB_PASSWORD'),
                host=os.getenv('DB_HOST'),
                port=os.getenv('DB_PORT', '5432')
            )
            return conn
        except Exception as e:
            print(f"Database connection failed: {e}")
            return None
    
    def build_job_vectors(self, conn):
        """Build TF-IDF vectors for all jobs based on descriptions and skills"""
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        # Get all jobs with their descriptions and skills
        cur.execute("""
            SELECT 
                j.job_id,
                j.job_title,
                COALESCE(j.job_description, '') as description,
                COALESCE(j.location, '') as location,
                COALESCE(j.skills, '') as job_skills_text,
                ARRAY_AGG(DISTINCT LOWER(s.skill_name)) FILTER (WHERE s.skill_name IS NOT NULL) as skills
            FROM jobs j
            LEFT JOIN job_skills js ON j.job_id = js.job_id
            LEFT JOIN skills s ON js.skill_id = s.skill_id
            GROUP BY j.job_id, j.job_title, j.job_description, j.location, j.skills
        """)
        
        jobs = cur.fetchall()
        cur.close()
        
        if not jobs:
            return False
        
        # Build document strings for vectorization
        documents = []
        self.job_ids = []
        
        for job in jobs:
            job_id = job['job_id']
            skills_text = ' '.join(job['skills'] if job['skills'] else [])
            description = job['description'] or ''
            job_skills_text = job.get('job_skills_text', '') or ''
            
            # Combine title, description, location, and skills into one document
            doc_text = f"{job['job_title']} {description} {job.get('location', '')} {skills_text} {job_skills_text}"
            documents.append(doc_text)
            self.job_ids.append(job_id)
        
        # Fit vectorizer and transform
        self.job_vectors = self.vectorizer.fit_transform(documents)
        return True
    
    def calculate_user_profile_vector(self, user_skills, user_experience, conn):
        """Create a user profile vector based on skills and experience"""
        user_text = ' '.join([s.lower() for s in user_skills]) if user_skills else ''
        if user_experience:
            user_text += ' ' + user_experience.lower()
        
        if not user_text.strip():
            return None
        
        # Transform user profile using the same vectorizer
        user_vector = self.vectorizer.transform([user_text])
        return user_vector
    
    def recommend_jobs(self, user_id, limit=20, conn=None):
        """Get personalized job recommendations for a user"""
        if conn is None:
            conn = self.get_db_connection()
            close_conn = True
        else:
            close_conn = False
        
        if not conn:
            return []
        
        try:
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            # Get user profile
            cur.execute("""
                SELECT skills_list, experience, years_of_service, branch, rank
                FROM user_profiles
                WHERE user_id = %s
            """, (user_id,))
            
            profile = cur.fetchone()
            if not profile:
                # User has no profile yet - return general recommendations
                result = self._fallback_recommendations([], limit, conn, cur)
                cur.close()
                if close_conn:
                    conn.close()
                return result
            
            user_skills = profile['skills_list'] or []
            user_experience = profile['experience'] or ''
            
            # Build job vectors if not already built
            if self.job_vectors is None:
                if not self.build_job_vectors(conn):
                    cur.close()
                    if close_conn:
                        conn.close()
                    return []
            
            # Calculate user profile vector
            user_vector = self.calculate_user_profile_vector(user_skills, user_experience, conn)
            if user_vector is None:
                # Fallback to simple skill matching
                return self._fallback_recommendations(user_skills, limit, conn, cur)
            
            # Calculate cosine similarity
            similarities = cosine_similarity(user_vector, self.job_vectors)[0]
            
            # Get top recommendations
            top_indices = np.argsort(similarities)[::-1][:limit]
            
            # Fetch job details
            job_ids = [self.job_ids[idx] for idx in top_indices if similarities[idx] > 0]
            
            if not job_ids:
                return self._fallback_recommendations(user_skills, limit, conn, cur)
            
            # Build placeholders for SQL query
            placeholders = ','.join(['%s'] * len(job_ids))
            
            # Create array literal for ordering
            array_literal = '{' + ','.join([str(jid) for jid in job_ids]) + '}'
            
            cur.execute(f"""
                SELECT 
                    j.job_id,
                    j.job_title,
                    j.location,
                    j.job_description as description,
                    j.work_type,
                    j.salary_range,
                    j.experience
                FROM jobs j
                WHERE j.job_id IN ({placeholders})
                ORDER BY array_position(ARRAY{array_literal}::integer[], j.job_id)
            """, job_ids)
            
            jobs = cur.fetchall()
            
            # Add similarity scores and ensure company field exists
            job_dict = {}
            for job in jobs:
                job_dict[job['job_id']] = dict(job)
                # Add company field if missing (will be None if company_id doesn't exist)
                if 'company' not in job_dict[job['job_id']]:
                    job_dict[job['job_id']]['company'] = None
            
            for idx in top_indices:
                job_id = self.job_ids[idx]
                if job_id in job_dict:
                    similarity_score = float(similarities[idx])
                    job_dict[job_id]['match_score'] = round(similarity_score * 100, 2)
                    job_dict[job_id]['match_percentage'] = round(similarity_score * 100, 2)
            
            result = list(job_dict.values())
            cur.close()
            
            if close_conn:
                conn.close()
            
            return result
            
        except Exception as e:
            print(f"Error in recommend_jobs: {e}")
            if close_conn:
                conn.close()
            return []
    
    def _fallback_recommendations(self, user_skills, limit, conn, cur):
        """Fallback to simple skill-based matching if ML fails"""
        if not user_skills:
            cur.execute("""
                SELECT DISTINCT 
                    j.job_id, 
                    j.job_title, 
                    j.location, 
                    j.job_description as description,
                    j.work_type,
                    j.salary_range,
                    j.experience,
                    NULL as company,
                    0 as match_percentage
                FROM jobs j
                WHERE j.job_title IS NOT NULL
                ORDER BY j.job_id
                LIMIT %s
            """, (limit,))
        else:
            skills_list = [s.lower() for s in user_skills]
            cur.execute("""
                SELECT DISTINCT 
                    j.job_id,
                    j.job_title,
                    j.location,
                    j.job_description as description,
                    j.work_type,
                    j.salary_range,
                    j.experience,
                    NULL as company,
                    COUNT(DISTINCT s.skill_id) as matched_skills,
                    ROUND(COUNT(DISTINCT s.skill_id)::numeric / NULLIF(
                        (SELECT COUNT(*) FROM job_skills js2 WHERE js2.job_id = j.job_id), 0
                    ) * 100, 2) as match_percentage
                FROM jobs j
                JOIN job_skills js ON j.job_id = js.job_id
                JOIN skills s ON js.skill_id = s.skill_id
                WHERE LOWER(s.skill_name) = ANY(%s)
                GROUP BY j.job_id, j.job_title, j.location, j.job_description, j.work_type, j.salary_range, j.experience
                ORDER BY matched_skills DESC, match_percentage DESC
                LIMIT %s
            """, (skills_list, limit))
        
        jobs = cur.fetchall()
        result = [dict(job) for job in jobs]
        # Ensure all jobs have company field
        for job in result:
            if 'company' not in job:
                job['company'] = None
        return result

# Global recommender instance
recommender = MLJobRecommender()

