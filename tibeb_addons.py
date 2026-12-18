def _column_exists_pg(db, table_name, column_name):
    row = db.execute(
        """
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = ? AND column_name = ?
        """,
        (table_name, column_name),
    ).fetchone()
    return row is not None


def _column_exists_sqlite(db, table_name, column_name):
    rows = db.execute(f"PRAGMA table_info({table_name})").fetchall()
    return any(r["name"] == column_name for r in rows)


def ensure_column(db, table_name, column_name, col_def_sql):
    exists = (
        _column_exists_pg(db, table_name, column_name)
        if db.is_pg
        else _column_exists_sqlite(db, table_name, column_name)
    )
    if not exists:
        db.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {col_def_sql}")


def run_migrations(db):
    # Tenants
    ensure_column(db, "tenants", "license_key", "TEXT")
    ensure_column(db, "tenants", "plan", "TEXT DEFAULT 'Enterprise'")
    ensure_column(db, "tenants", "status", "TEXT DEFAULT 'Active'")
    ensure_column(db, "tenants", "created_at", "TEXT")

    # Audit logs hash-chain columns
    ensure_column(db, "audit_logs", "tenant_id", "INTEGER DEFAULT 1")
    ensure_column(db, "audit_logs", "prev_hash", "TEXT")
    ensure_column(db, "audit_logs", "entry_hash", "TEXT")

    # Tenant isolation columns for legacy tables
    for tbl in ("users", "patients", "inventory", "pos_sales", "ifmis_ledger"):
        ensure_column(db, tbl, "tenant_id", "INTEGER DEFAULT 1")

    db.commit()