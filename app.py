import sqlite3

def init_full_hospital_db():
    conn = sqlite3.connect('hospital.db') # ወይም ያለህን db ስም ተጠቀም
    c = conn.cursor()

    # 1. የዶክተሮች እና ስፔሻሊስቶች ሰንጠረዥ
    c.execute('''
        CREATE TABLE IF NOT EXISTS doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            specialty TEXT NOT NULL,
            department TEXT NOT NULL,
            room_number TEXT,
            schedule TEXT,
            status TEXT DEFAULT 'Available'
        )
    ''')

    # 2. የላብራቶሪ ምርመራ ዓይነቶች እና መደበኛ እሴት (Normal Range)
    c.execute('''
        CREATE TABLE IF NOT EXISTS lab_tests_catalog (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            test_name TEXT NOT NULL,
            category TEXT NOT NULL,
            normal_range TEXT,
            unit TEXT,
            price REAL
        )
    ''')

    # 3. የተሟላ የላብራቶሪ ውጤት (ከነ ማመሳከሪያ እሴቱ)
    c.execute('''
        CREATE TABLE IF NOT EXISTS lab_results_full (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            mrn TEXT NOT NULL,
            patient_name TEXT NOT NULL,
            doctor_name TEXT,
            test_name TEXT NOT NULL,
            result_value TEXT NOT NULL,
            normal_range TEXT,
            is_critical INTEGER DEFAULT 0,
            status TEXT DEFAULT 'Completed',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # ነባሪ ዶክተሮችን መሙላት (ከሌሉ)
    c.execute("SELECT COUNT(*) FROM doctors")
    if c.fetchone()[0] == 0:
        default_doctors = [
            ("ዶ/ር አበበ ከበደ", "Internal Medicine (የውስጥ ደዌ)", "OPD / General", "Room 101", "Mon-Fri 8:30-5:00", "Available"),
            ("ዶ/ር ሳራ መሐመድ", "OB/GYN (የማህጸንና ጽንስ)", "MCH", "Room 201", "Mon-Sat 8:00-4:00", "Available"),
            ("ዶ/ር ዳዊት ተስፋዬ", "Pediatrics (የህጻናት ህክምና)", "MCH", "Room 202", "Mon-Fri 8:30-5:00", "Available"),
            ("ዶ/ር ኤሊያስ ብርሃኑ", "Radiologist (ራዲዮሎጂ)", "Radiology", "Room 301", "Mon-Fri 9:00-5:00", "On Call"),
            ("ዶ/ር ሜሮን አለሙ", "Emergency Medicine (ድንገተኛ)", "Emergency", "ER-1", "24/7 Shift", "Available"),
            ("ዶ/ር ያሬድ ግርማ", "Surgeon (የቀዶ ጥገና)", "Surgery", "OR-1", "Mon-Fri 8:00-4:00", "In Surgery")
        ]
        c.executemany("INSERT INTO doctors (name, specialty, department, room_number, schedule, status) VALUES (?, ?, ?, ?, ?, ?)", default_doctors)

    # ነባሪ የላብራቶሪ ምርመራዎችን መሙላት (ከሌሉ)
    c.execute("SELECT COUNT(*) FROM lab_tests_catalog")
    if c.fetchone()[0] == 0:
        default_labs = [
            ("CBC (Complete Blood Count)", "Hematology", "WBC: 4.0-11.0 | Hgb: 12-16", "10^3/uL | g/dL", 150.0),
            ("Blood Glucose (FBS/RBS)", "Chemistry", "70 - 100", "mg/dL", 80.0),
            ("Liver Function Test (ALT/AST)", "Chemistry", "ALT: 7-56 | AST: 10-40", "U/L", 250.0),
            ("Renal Function Test (Creatinine)", "Chemistry", "0.6 - 1.2", "mg/dL", 200.0),
            ("Urinalysis (የሽንት ምርመራ)", "Microscopy", "Negative / Clear", "-", 60.0),
            ("Stool Exam (የሰገራ ምርመራ)", "Parasitology", "No Ova/Parasite", "-", 60.0),
            ("Malaria Rapid / Blood Film", "Microbiology", "Negative", "-", 70.0),
            ("HIV / HBsAg / VDRL", "Serology", "Non-Reactive", "-", 180.0),
            ("Blood Group & Rh", "Immunohematology", "A/B/AB/O (+/-)", "-", 90.0),
            ("Pregnancy Test (HCG)", "Serology", "Negative/Positive", "-", 75.0)
        ]
        c.executemany("INSERT INTO lab_tests_catalog (test_name, category, normal_range, unit, price) VALUES (?, ?, ?, ?, ?)", default_labs)

    conn.commit()
    conn.close()