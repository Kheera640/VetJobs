from flask import Flask, render_template, request, jsonify, session, redirect, url_for, send_from_directory
from flask_cors import CORS
import os
import psycopg2
from psycopg2.extras import RealDictCursor
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
from functools import wraps
import json
import uuid
from datetime import datetime
import cv_extracter
import recommendation
from ml_recommender import recommender

# Load environment variables
load_dotenv('db.env')

app = Flask(__name__, static_folder='static', template_folder='templates')
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'your-secret-key-change-in-production')
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
CORS(app)

# Allowed file extensions
ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx'}

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def get_db_connection():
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

def init_db():
    """Initialize database tables"""
    conn = get_db_connection()
    if not conn:
        return False
    
    try:
        cur = conn.cursor()
        
        # Create users table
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
        cur.execute("""
            CREATE TABLE IF NOT EXISTS job_views (
                view_id SERIAL PRIMARY KEY,
                user_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE,
                job_id BIGINT,
                viewed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, job_id)
            )
        """)
        
        conn.commit()
        cur.close()
        return True
    except Exception as e:
        print(f"Error initializing database: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def login_required(f):
    """Decorator for routes that require authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            if request.is_json:
                return jsonify({'error': 'Authentication required'}), 401
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Routes
@app.route('/')
def index():
    """Home page"""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login"""
    if request.method == 'POST':
        data = request.get_json() if request.is_json else request.form
        email = data.get('email')
        password = data.get('password')
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        try:
            cur = conn.cursor(cursor_factory=RealDictCursor)
            cur.execute("SELECT user_id, email, password_hash FROM users WHERE email = %s", (email,))
            user = cur.fetchone()
            
            if user and check_password_hash(user['password_hash'], password):
                session['user_id'] = user['user_id']
                session['email'] = user['email']
                
                # Update last login
                cur.execute("UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE user_id = %s", 
                           (user['user_id'],))
                conn.commit()
                
                cur.close()
                conn.close()
                
                if request.is_json:
                    return jsonify({'success': True, 'message': 'Login successful'})
                return redirect(url_for('dashboard'))
            else:
                cur.close()
                conn.close()
                if request.is_json:
                    return jsonify({'error': 'Invalid email or password'}), 401
                return render_template('login.html', error='Invalid email or password')
        except Exception as e:
            conn.close()
            return jsonify({'error': str(e)}), 500
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    """User registration"""
    if request.method == 'POST':
        data = request.get_json() if request.is_json else request.form
        email = data.get('email')
        password = data.get('password')
        full_name = data.get('full_name', '')
        
        if not email or not password:
            return jsonify({'error': 'Email and password are required'}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        try:
            cur = conn.cursor()
            # Check if user exists
            cur.execute("SELECT user_id FROM users WHERE email = %s", (email,))
            if cur.fetchone():
                cur.close()
                conn.close()
                return jsonify({'error': 'Email already registered'}), 400
            
            # Create user
            password_hash = generate_password_hash(password)
            cur.execute(
                "INSERT INTO users (email, password_hash, full_name) VALUES (%s, %s, %s) RETURNING user_id",
                (email, password_hash, full_name)
            )
            user_id = cur.fetchone()[0]
            conn.commit()
            cur.close()
            conn.close()
            
            # Auto login
            session['user_id'] = user_id
            session['email'] = email
            
            if request.is_json:
                return jsonify({'success': True, 'message': 'Registration successful', 'user_id': user_id})
            return redirect(url_for('dashboard'))
        except Exception as e:
            conn.rollback()
            conn.close()
            return jsonify({'error': str(e)}), 500
    
    return render_template('register.html')

@app.route('/logout')
def logout():
    """User logout"""
    session.clear()
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    """User dashboard"""
    return render_template('dashboard.html')

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """User profile page"""
    if request.method == 'POST':
        data = request.get_json() if request.is_json else request.form
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        try:
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            # Check if profile exists
            cur.execute("SELECT profile_id FROM user_profiles WHERE user_id = %s", (session['user_id'],))
            profile_exists = cur.fetchone()
            
            profile_data = {
                'user_id': session['user_id'],
                'rank': data.get('rank'),
                'service_number': data.get('service_number'),
                'years_of_service': data.get('years_of_service'),
                'service_duration': data.get('service_duration'),
                'branch': data.get('branch'),
                'contact': data.get('contact'),
                'address': data.get('address'),
                'linkedin': data.get('linkedin'),
                'experience': data.get('experience'),
                'education': data.get('education'),
                'interests': data.get('interests'),
                'skills_list': data.get('skills_list', [])
            }
            
            if isinstance(profile_data['skills_list'], str):
                import ast
                try:
                    profile_data['skills_list'] = ast.literal_eval(profile_data['skills_list'])
                except:
                    profile_data['skills_list'] = [s.strip() for s in profile_data['skills_list'].split(',')]
            
            if profile_exists:
                # Update existing profile
                cur.execute("""
                    UPDATE user_profiles SET
                        rank = %s, service_number = %s, years_of_service = %s,
                        service_duration = %s, branch = %s, contact = %s,
                        address = %s, linkedin = %s, experience = %s,
                        education = %s, interests = %s, skills_list = %s,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE user_id = %s
                """, (
                    profile_data['rank'], profile_data['service_number'],
                    profile_data['years_of_service'], profile_data['service_duration'],
                    profile_data['branch'], profile_data['contact'],
                    profile_data['address'], profile_data['linkedin'],
                    profile_data['experience'], profile_data['education'],
                    profile_data['interests'], profile_data['skills_list'],
                    session['user_id']
                ))
            else:
                # Create new profile
                cur.execute("""
                    INSERT INTO user_profiles (
                        user_id, rank, service_number, years_of_service,
                        service_duration, branch, contact, address, linkedin,
                        experience, education, interests, skills_list
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    profile_data['user_id'], profile_data['rank'],
                    profile_data['service_number'], profile_data['years_of_service'],
                    profile_data['service_duration'], profile_data['branch'],
                    profile_data['contact'], profile_data['address'],
                    profile_data['linkedin'], profile_data['experience'],
                    profile_data['education'], profile_data['interests'],
                    profile_data['skills_list']
                ))
            
            conn.commit()
            cur.close()
            conn.close()
            
            if request.is_json:
                return jsonify({'success': True, 'message': 'Profile updated successfully'})
            return redirect(url_for('profile'))
        except Exception as e:
            conn.rollback()
            conn.close()
            return jsonify({'error': str(e)}), 500
    
    # GET request - fetch profile
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500
    
    try:
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("""
            SELECT u.email, u.full_name, up.*
            FROM users u
            LEFT JOIN user_profiles up ON u.user_id = up.user_id
            WHERE u.user_id = %s
        """, (session['user_id'],))
        profile = cur.fetchone()
        cur.close()
        conn.close()
        
        if profile:
            profile = dict(profile)
            if profile.get('skills_list'):
                profile['skills_list'] = list(profile['skills_list'])
            return render_template('profile.html', profile=profile)
        return render_template('profile.html', profile=None)
    except Exception as e:
        conn.close()
        return jsonify({'error': str(e)}), 500

@app.route('/api/upload-resume', methods=['POST'])
@login_required
def upload_resume():
    """Upload and parse resume"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type. Only PDF, DOC, DOCX allowed'}), 400
    
    try:
        # Save file
        filename = secure_filename(f"{session['user_id']}_{uuid.uuid4().hex}_{file.filename}")
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Extract CV data (currently only supports PDF)
        if filename.endswith('.pdf'):
            extracted_data = cv_extracter.extract_cv_data(filepath)
            
            if extracted_data:
                # Update user profile with extracted data
                conn = get_db_connection()
                if conn:
                    try:
                        cur = conn.cursor(cursor_factory=RealDictCursor)
                        
                        # Update profile with extracted data
                        skills_list = extracted_data.get('skills_list', [])
                        if isinstance(skills_list, str):
                            import ast
                            try:
                                skills_list = ast.literal_eval(skills_list)
                            except:
                                skills_list = [s.strip() for s in skills_list.split(',')]
                        
                        # Check if profile exists
                        cur.execute("SELECT profile_id FROM user_profiles WHERE user_id = %s", (session['user_id'],))
                        profile_exists = cur.fetchone()
                        
                        if profile_exists:
                            # Update existing profile (only update non-null fields)
                            update_fields = []
                            update_values = []
                            
                            if extracted_data.get('rank'):
                                update_fields.append("rank = %s")
                                update_values.append(extracted_data.get('rank'))
                            if extracted_data.get('years_of_service'):
                                update_fields.append("years_of_service = %s")
                                update_values.append(extracted_data.get('years_of_service'))
                            if extracted_data.get('service_duration'):
                                update_fields.append("service_duration = %s")
                                update_values.append(extracted_data.get('service_duration'))
                            if extracted_data.get('contact'):
                                update_fields.append("contact = %s")
                                update_values.append(extracted_data.get('contact'))
                            if extracted_data.get('address'):
                                update_fields.append("address = %s")
                                update_values.append(extracted_data.get('address'))
                            if extracted_data.get('linkedin'):
                                update_fields.append("linkedin = %s")
                                update_values.append(extracted_data.get('linkedin'))
                            if extracted_data.get('experience'):
                                update_fields.append("experience = %s")
                                update_values.append(extracted_data.get('experience'))
                            if extracted_data.get('education'):
                                update_fields.append("education = %s")
                                update_values.append(extracted_data.get('education'))
                            if extracted_data.get('interests'):
                                update_fields.append("interests = %s")
                                update_values.append(extracted_data.get('interests'))
                            if skills_list:
                                update_fields.append("skills_list = %s")
                                update_values.append(skills_list)
                            
                            update_fields.append("resume_path = %s")
                            update_values.append(filepath)
                            update_fields.append("updated_at = CURRENT_TIMESTAMP")
                            update_values.append(session['user_id'])
                            
                            if update_fields:
                                cur.execute(f"""
                                    UPDATE user_profiles SET {', '.join(update_fields)}
                                    WHERE user_id = %s
                                """, update_values)
                        else:
                            # Insert new profile
                            cur.execute("""
                                INSERT INTO user_profiles (
                                    user_id, rank, years_of_service, service_duration,
                                    contact, address, linkedin, experience, education,
                                    interests, skills_list, resume_path
                                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                            """, (
                                session['user_id'],
                                extracted_data.get('rank'),
                                extracted_data.get('years_of_service'),
                                extracted_data.get('service_duration'),
                                extracted_data.get('contact'),
                                extracted_data.get('address'),
                                extracted_data.get('linkedin'),
                                extracted_data.get('experience'),
                                extracted_data.get('education'),
                                extracted_data.get('interests'),
                                skills_list,
                                filepath
                            ))
                        
                        conn.commit()
                        cur.close()
                        conn.close()
                    except Exception as e:
                        conn.rollback()
                        conn.close()
                        print(f"Error saving profile: {e}")
                
                return jsonify({
                    'success': True,
                    'message': 'Resume parsed successfully',
                    'data': extracted_data
                })
            else:
                return jsonify({'error': 'Failed to extract data from resume'}), 400
        else:
            return jsonify({'error': 'Currently only PDF files are supported for parsing'}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/recommendations', methods=['GET'])
@login_required
def get_recommendations():
    """Get job recommendations for user using ML-based recommendation"""
    limit = request.args.get('limit', 20, type=int)
    
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500
    
    try:
        # Use ML-based recommender
        jobs = recommender.recommend_jobs(session['user_id'], limit, conn)
        
        # Track job views for analytics
        if jobs:
            cur = conn.cursor()
            for job in jobs:
                try:
                    cur.execute("""
                        INSERT INTO job_views (user_id, job_id)
                        VALUES (%s, %s)
                        ON CONFLICT (user_id, job_id) DO NOTHING
                    """, (session['user_id'], job.get('job_id')))
                except Exception as e:
                    print(f"Error tracking view: {e}")
            
            conn.commit()
            cur.close()
        
        conn.close()
        
        return jsonify({'success': True, 'jobs': jobs, 'count': len(jobs)})
    except Exception as e:
        import traceback
        print(f"Error in get_recommendations: {e}")
        print(traceback.format_exc())
        if conn:
            conn.close()
        return jsonify({'error': str(e)}), 500

@app.route('/api/apply-job', methods=['POST'])
@login_required
def apply_job():
    """Apply to a job"""
    data = request.get_json()
    job_id = data.get('job_id')
    
    if not job_id:
        return jsonify({'error': 'Job ID is required'}), 400
    
    # Convert job_id to ensure it's an integer (can handle large numbers in Python)
    try:
        job_id = int(job_id)
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid job ID format'}), 400
    
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500
    
    try:
        cur = conn.cursor()
        # Check if already applied
        cur.execute("SELECT application_id FROM job_applications WHERE user_id = %s AND job_id = %s",
                   (session['user_id'], job_id))
        if cur.fetchone():
            cur.close()
            conn.close()
            return jsonify({'error': 'Already applied to this job'}), 400
        
        # Insert application with BIGINT job_id
        cur.execute("""
            INSERT INTO job_applications (user_id, job_id)
            VALUES (%s, %s)
        """, (session['user_id'], job_id))
        
        conn.commit()
        cur.close()
        conn.close()
        
        return jsonify({'success': True, 'message': 'Application submitted successfully'})
    except Exception as e:
        import traceback
        error_msg = str(e)
        print(f"Error applying to job: {error_msg}")
        print(traceback.format_exc())
        if conn:
            conn.rollback()
            conn.close()
        return jsonify({'error': error_msg}), 500

@app.route('/api/analytics', methods=['GET'])
@login_required
def get_analytics():
    """Get analytics data for dashboard"""
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500
    
    try:
        cur = conn.cursor(cursor_factory=RealDictCursor)
        user_id = session['user_id']
        
        # Total applications
        cur.execute("SELECT COUNT(*) as count FROM job_applications WHERE user_id = %s", (user_id,))
        total_applications = cur.fetchone()['count']
        
        # Profile completeness
        cur.execute("""
            SELECT 
                CASE WHEN rank IS NOT NULL THEN 1 ELSE 0 END +
                CASE WHEN years_of_service IS NOT NULL THEN 1 ELSE 0 END +
                CASE WHEN skills_list IS NOT NULL AND array_length(skills_list, 1) > 0 THEN 1 ELSE 0 END +
                CASE WHEN experience IS NOT NULL THEN 1 ELSE 0 END +
                CASE WHEN education IS NOT NULL THEN 1 ELSE 0 END as filled_fields
            FROM user_profiles WHERE user_id = %s
        """, (user_id,))
        profile_completeness = cur.fetchone()
        completeness_score = (profile_completeness['filled_fields'] * 20) if profile_completeness else 0
        
        # Most viewed job categories
        cur.execute("""
            SELECT j.job_title, COUNT(*) as views
            FROM job_views jv
            JOIN jobs j ON jv.job_id = j.job_id
            WHERE jv.user_id = %s
            GROUP BY j.job_title
            ORDER BY views DESC
            LIMIT 5
        """, (user_id,))
        top_viewed = [dict(row) for row in cur.fetchall()]
        
        # Application status breakdown
        cur.execute("""
            SELECT status, COUNT(*) as count
            FROM job_applications
            WHERE user_id = %s
            GROUP BY status
        """, (user_id,))
        status_breakdown = [dict(row) for row in cur.fetchall()]
        
        cur.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'analytics': {
                'total_applications': total_applications,
                'profile_completeness': completeness_score,
                'top_viewed_jobs': top_viewed,
                'application_status': status_breakdown
            }
        })
    except Exception as e:
        conn.close()
        return jsonify({'error': str(e)}), 500

@app.route('/jobs')
@login_required
def search_jobs():
    """Job search page"""
    return render_template('jobs.html')

@app.route('/api/jobs/search', methods=['GET'])
@login_required
def api_search_jobs():
    """Search jobs API"""
    query = request.args.get('q', '')
    location = request.args.get('location', '')
    limit = request.args.get('limit', 50, type=int)
    
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500
    
    try:
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        search_query = """
            SELECT DISTINCT 
                j.job_id, 
                j.job_title, 
                j.location, 
                j.job_description as description,
                j.work_type,
                j.salary_range,
                NULL as company
            FROM jobs j
            WHERE 1=1
        """
        params = []
        
        if query:
            search_query += " AND (LOWER(j.job_title) LIKE %s OR LOWER(j.job_description) LIKE %s OR LOWER(COALESCE(j.skills, '')) LIKE %s)"
            params.extend([f'%{query.lower()}%', f'%{query.lower()}%', f'%{query.lower()}%'])
        
        if location:
            search_query += " AND LOWER(j.location) LIKE %s"
            params.append(f'%{location.lower()}%')
        
        search_query += " ORDER BY j.job_id LIMIT %s"
        params.append(limit)
        
        cur.execute(search_query, params)
        jobs = [dict(job) for job in cur.fetchall()]
        
        cur.close()
        conn.close()
        
        return jsonify({'success': True, 'jobs': jobs, 'count': len(jobs)})
    except Exception as e:
        conn.close()
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    # Initialize database tables
    init_db()
    # Run the app
    app.run(debug=True, host='0.0.0.0', port=5000)

