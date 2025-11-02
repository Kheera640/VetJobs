Here’s your **README.md** fully formatted and styled in proper Markdown syntax — ready to use on GitHub or any other platform.
I’ve fixed indentation, code block formatting, and added a clear **database download button-style link**.

---

````markdown
# 🪖 VetJobs - Job Recommendation Platform for Retired Army Personnel

A comprehensive job recommendation web application specifically designed for **retired military personnel**, featuring **AI-powered job matching**, **resume parsing**, and **career analytics**.

---

## 🚀 Features

- 🔐 **User Authentication** – Secure registration and login system  
- 👤 **User Profiles** – Military-specific profile fields (rank, service number, branch, years of service)  
- 🤖 **AI-Powered Recommendations** – ML-based job matching using TF-IDF and cosine similarity  
- 📄 **Resume Parser** – Automatic extraction of skills and experience from PDF resumes  
- 📊 **Analytics Dashboard** – Visual insights into job search progress, applications, and recommendations  
- 🎯 **Smart Job Matching** – Content-based filtering with match percentage scoring  
- 📱 **Responsive Design** – Modern, mobile-friendly interface  

---

## 🧩 Technology Stack

### ⚙️ Backend
- **Flask** – Python web framework  
- **PostgreSQL** – Database for jobs, users, and profiles  
- **scikit-learn** – Machine learning for recommendations (TF-IDF, cosine similarity)  
- **pdfplumber** – PDF parsing for resume extraction  

### 🎨 Frontend
- **HTML / CSS / JavaScript** – Modern responsive design  
- **Chart.js** – Data visualizations for analytics  
- **Font Awesome** – Icons  

---

## ⚡ Installation

### 🧱 Prerequisites
- Python 3.8+  
- PostgreSQL database  
- Tesseract OCR (for image-based PDF parsing)  

---

### ⚙️ Setup Steps

#### 1️⃣ Clone or navigate to the project directory
```bash
cd jobrec
````

#### 2️⃣ Install Python dependencies

```bash
pip install -r requirements.txt
```

#### 3️⃣ Download the sample database

You can download the pre-configured PostgreSQL database and import it directly:

👉 [**⬇️ Download VetJobs Database (Google Drive)**](https://drive.google.com/drive/folders/12AqxDRHlKRNktoHEV3EKnHVATcVl0YEC?usp=sharing)

#### 4️⃣ Configure the database

Ensure PostgreSQL is running, then update **`db.env`** with your credentials:

```bash
DB_NAME=Job_rec
DB_USER=postgres
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=5432
```

#### 5️⃣ Run database migration

```bash
python database_migration.py
```

This will create all necessary tables (users, user_profiles, job_applications, job_views).

#### 6️⃣ Start the application

```bash
python app.py
```

#### 7️⃣ Access the application

Open your browser and navigate to:

```
http://localhost:5000
```

---

## 👨‍💻 Usage

### For Users

1. **Register/Login**

   * Create an account or sign in with existing credentials

2. **Create Profile**

   * Fill in your military service details (rank, branch, years of service)
   * Add your skills, experience, and education
   * Or upload a resume PDF to automatically populate profile fields

3. **Get Recommendations**

   * View personalized job recommendations on your dashboard
   * Recommendations are based on your skills and experience using ML algorithms

4. **Track Progress**

   * View analytics on your dashboard
   * See application status, profile completeness, and top viewed jobs

---

## 🔌 API Endpoints

| Method | Endpoint               | Description             |
| :----- | :--------------------- | :---------------------- |
| `POST` | `/register`            | User registration       |
| `POST` | `/login`               | User login              |
| `GET`  | `/logout`              | User logout             |
| `GET`  | `/dashboard`           | User dashboard          |
| `GET`  | `/profile`             | View/edit profile       |
| `POST` | `/profile`             | Update profile          |
| `POST` | `/api/upload-resume`   | Upload and parse resume |
| `GET`  | `/api/recommendations` | Get job recommendations |
| `POST` | `/api/apply-job`       | Apply to a job          |
| `GET`  | `/api/analytics`       | Get analytics data      |
| `GET`  | `/api/jobs/search`     | Search jobs             |

---

## 🗂️ Project Structure

```
jobrec/
├── app.py                 # Main Flask application
├── ml_recommender.py      # ML-based recommendation engine
├── cv_extracter.py        # Resume/CV parsing module
├── recommendation.py      # Basic recommendation functions
├── database_migration.py  # Database setup script
├── requirements.txt       # Python dependencies
├── db.env                 # Database configuration
├── templates/             # HTML templates
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   └── profile.html
├── static/                # Static files
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── main.js
└── uploads/               # Uploaded resume files
```

---

## 🧠 Machine Learning Approach

The recommendation system uses:

1. **TF-IDF Vectorization** – Converts job descriptions and user profiles into numerical vectors
2. **Cosine Similarity** – Calculates similarity between user profile and job descriptions
3. **Content-Based Filtering** – Matches jobs based on skills and experience similarity
4. **Fallback System** – Uses simple skill matching if ML features are unavailable

---

## 🧾 Database Schema

### Key Tables

| Table                | Description                                    |
| :------------------- | :--------------------------------------------- |
| **users**            | User accounts (email, password hash)           |
| **user_profiles**    | Extended profile with military-specific fields |
| **jobs**             | Job listings (already existing)                |
| **job_skills**       | Job-skill relationships (already existing)     |
| **job_applications** | User job applications                          |
| **job_views**        | Analytics tracking                             |

---

## 🔒 Security Features

* Password hashing using **Werkzeug**
* Session-based authentication
* SQL injection protection (parameterized queries)
* File upload validation
* Secure file storage

---

## 🌱 Future Enhancements

* Email notifications for job matches
* Advanced filtering options
* Social features (connect with other veterans)
* Mobile app version
* Integration with external job boards
* Recommendation explanation feature
* Skills gap analysis

---

## 🧩 Troubleshooting

### Database Connection Issues

* Verify PostgreSQL is running
* Check `db.env` configuration
* Ensure database exists:

  ```sql
  CREATE DATABASE Job_rec;
  ```

### Resume Parsing Issues

* Ensure PDF files are text-based (not just images)
* For image-based PDFs, **Tesseract OCR** must be installed
* Check file size limits (16MB max)

### Import Errors

* Run:

  ```bash
  pip install -r requirements.txt
  ```
* Ensure Python version is **3.8+**

---

## ⚖️ License

This project is designed for **educational and demonstration purposes**.

---

## 💬 Support

For issues or questions, please check the code comments or create an issue in the repository.

```

---

Would you like me to make the Google Drive database link into a **GitHub-style badge button** (like a blue “Download Database” button) for better visual appeal?
```
