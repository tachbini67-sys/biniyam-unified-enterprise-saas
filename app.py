@app.before_request
def ensure_db_ready():
    global _db_initialized
    if not _db_initialized:
        init_db()
        init_full_hospital_db()
        _db_initialized = True