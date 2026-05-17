# Project Khebrah | Smart Platform for Graduate Qualification & Evaluation

An intelligent web platform designed to bridge the gap between academic outcomes and the labor market. Project Khebrah enables graduates to engage in practical, real-world simulations through task cards, automates their evaluation using AI, and generates verified digital portfolios based on actual merit and skill.

---

Key Features
- Practical Simulation (Task Cards): Interactive, real-world tasks selected and implemented by the graduate to showcase actual capabilities, moving away from static strength/weakness displays.
- AI-Driven Evaluation: Full integration with the Google Gemini API to automatically assess graduate submissions, provide detailed technical feedback, and generate behavioral insights.
- Professional Behavioral Metrics:** Custom-built backend algorithms designed to calculate and track key workplace traits, including:
  - Adherence to Deadlines: Monitoring timely submissions.
  - Persistence: Tracking commitment levels through the frequency of draft saves.
  - Professional Withdrawal: Analyzing completion vs. abandonment rates.
- Verified Digital Portfolios: Comprehensive profiles for graduates featuring verified metrics, statistics, and charts, allowing companies to easily scout top talent.



Tech Stack

- Backend Framework: Python & Django (utilizing Django REST Framework for structured API development)
- Database: SQLite (Development) / PostgreSQL (Production ready)
- AI Integration: Google Gemini API (for automated evaluation and behavioral reporting)
- Frontend: HTML5, CSS3, JavaScript (Designed with a clean, corporate UI/UX featuring off-white backgrounds with subtle green accents)
- Version Control & Dev Tools: Git, GitHub, VS Code



Project Structure


KHEBRAHPROJECT/
│
├── api/                    # Core application for APIs and AI intelligence
│   ├── migrations/         # Database migration tracking files
│   ├── ai_services.py      # Google Gemini API integration and evaluation logic
│   ├── decorators.py       # Custom permissions and request validation
│   ├── renderers.py        # API response structure formatting
│   ├── serializers.py      # Data serialization for Django REST Framework
│   ├── utils.py            # Helper functions and behavioral score algorithms
│   ├── models.py           # Database models and platform schema
│   ├── views.py            # Main application controllers and business logic
│   └── urls.py             # API route definitions and URL mapping
│
├── core/                   # Main Django project configuration settings
├── media/                  # User-uploaded files and assignment submissions
├── static/                 # Static assets (CSS, JavaScript, Images)
├── templates/              # User interface layout (HTML templates)
├── venv/                   # Local Python Virtual Environment (Excluded from Git)
│
├── .env                    # Environment variables (API keys and secret configurations)
├── .gitignore              # Files and folders ignored by Git version control
├── db.sqlite3              # Local SQLite database file
├── manage.py               # Django management command-line utility
├── requirements.txt        # Project dependencies and external libraries
└── README.md               # Project documentation (This file)


Installation & Setup
Follow these steps to set up and run the project locally:

1. Clone the Repository
git clone [https://github.com/YOUR_USERNAME/YOUR_REPOSITORY_NAME.git](https://github.com/YOUR_USERNAME/YOUR_REPOSITORY_NAME.git)
cd YOUR_REPOSITORY_NAME

2. Set Up the Virtual Environment
# Create the virtual environment
python -m venv venv
# Activate the environment (Windows)
venv\Scripts\activate
# Activate the environment (Mac/Linux)
source venv/bin/activate

3. Install Dependencies
pip install -r requirements.txt

4. Run Database Migrations
python manage.py {makemigrations,migrate}

5. Start the Development Server
python manage.py runserver

Open your browser and navigate to: http://127.0.0.1:8000/

Development Team
A graduation project submitted by Computer Science students at the College of Computer, Qassim University:

Atheer Al-Harbi
Mariam Al-Harbi
Noura Al-Daghmani
Raghad Al-Rashidi
Rawan Al-Harbi


Supervised by: Dr. Abdulaziz Al-Dribi
