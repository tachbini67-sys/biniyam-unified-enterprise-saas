# Global Medical Specialties & AI Triage Departments (International Standard)
GLOBAL_DEPARTMENTS = [
    {"id": "opd", "name_en": "General OPD", "name_am": "አጠቃላይ ህክምና", "category": "Primary"},
    {"id": "er", "name_en": "Emergency & Trauma", "name_am": "ድንገተኛ እና አደጋ ህክምና", "category": "Emergency"},
    {"id": "internal", "name_en": "Internal Medicine", "name_am": "የውስጥ ደዌ", "category": "Medical"},
    {"id": "obgyn", "name_en": "OB/GYN", "name_am": "የማህፀን እና ፅንስ", "category": "Women & Child"},
    {"id": "pediatrics", "name_en": "Pediatrics & Neonatology", "name_am": "የህፃናት እና ጨቅላ ህፃናት", "category": "Women & Child"},
    {"id": "cardiology", "name_en": "Cardiology", "name_am": "የልብ ህክምና", "category": "Medical"},
    {"id": "neurology", "name_en": "Neurology", "name_am": "የነርቭ ህክምና", "category": "Medical"},
    {"id": "pulmonology", "name_en": "Pulmonology", "name_am": "የሳንባ ህክምና", "category": "Medical"},
    {"id": "gastro", "name_en": "Gastroenterology", "name_am": "የጨጓራና ጉበት", "category": "Medical"},
    {"id": "nephrology", "name_en": "Nephrology", "name_am": "የኩላሊት ህክምና", "category": "Medical"},
    {"id": "endocrine", "name_en": "Endocrinology", "name_am": "የስኳርና ሆርሞን", "category": "Medical"},
    {"id": "oncology", "name_en": "Hematology & Oncology", "name_am": "የደምና ካንሰር", "category": "Medical"},
    {"id": "gen_surgery", "name_en": "General Surgery", "name_am": "አጠቃላይ ቀዶ ጥገና", "category": "Surgical"},
    {"id": "ortho", "name_en": "Orthopedics", "name_am": "የአጥንት ህክምና", "category": "Surgical"},
    {"id": "neurosurgery", "name_en": "Neurosurgery", "name_am": "የአንጎልና ነርቭ ቀዶ ጥገና", "category": "Surgical"},
    {"id": "urology", "name_en": "Urology", "name_am": "የሽንት ቧንቧ", "category": "Surgical"},
    {"id": "psychiatry", "name_en": "Psychiatry", "name_am": "የአእምሮ ህክምና", "category": "Mental Health"},
    {"id": "ophthalmology", "name_en": "Ophthalmology", "name_am": "የዓይን ህክምና", "category": "Sensory"},
    {"id": "ent", "name_en": "ENT (Otolaryngology)", "name_am": "የጆሮ፣ አፍንጫና ጉሮሮ", "category": "Sensory"},
    {"id": "dermatology", "name_en": "Dermatology", "name_am": "የቆዳ ህክምና", "category": "Sensory"},
    {"id": "dental", "name_en": "Dentistry", "name_am": "የጥርስ ህክምና", "category": "Sensory"},
    {"id": "icu", "name_en": "Anesthesiology & ICU", "name_am": "ፅኑ ህሙማን (ICU)", "category": "Critical Care"},
    {"id": "physio", "name_en": "Physiotherapy", "name_am": "ፊዚዮቴራፒ", "category": "Rehab"}
]

def assign_ai_triage(age, is_pregnant, symptoms=""):
    symptoms = symptoms.lower()
    if is_pregnant:
        return "OB/GYN (የማህፀን እና ፅንስ)"
    if age < 18:
        return "Pediatrics (የህፃናት ህክምና)"
    if any(k in symptoms for k in ["chest pain", "heart", "ልብ", "ደረት"]):
        return "Cardiology (የልብ ህክምና)"
    if any(k in symptoms for k in ["bone", "fracture", "አጥንት", "ስብራት"]):
        return "Orthopedics (የአጥንት ህክምና)"
    if any(k in symptoms for k in ["eye", "vision", "ዓይን"]):
        return "Ophthalmology (የዓይን ህክምና)"
    if any(k in symptoms for k in ["tooth", "ጥርስ"]):
        return "Dentistry (የጥርስ ህክምና)"
    if any(k in symptoms for k in ["skin", "rash", "ቆዳ"]):
        return "Dermatology (የቆዳ ህክምና)"
    if any(k in symptoms for k in ["emergency", "bleeding", "ድንገተኛ", "ደም"]):
        return "Emergency & Trauma (ድንገተኛ)"
    return "General OPD (አጠቃላይ ህክምና)"