# ጥበብ BiniAI v6.0 Global Enterprise SaaS
**Prepared by:** Biniyam Tachbele Bekele Technology (Dire Dawa, Ethiopia)

## Key Features
1. **Multi-Tenant SaaS Architecture:** Host multiple hospitals/clinics with isolated GAAP/IFRS ledgers, inventory, and patient data.
2. **Global Tax & Compliance Engine:** Built-in automated tax rules for **Ethiopia (ERCA/MoR - 15% VAT, 2% WHT, 30% Profit Tax)**, **USA (Sales Tax + 21% Corp Tax)**, **UAE (5% VAT + 9% Corp Tax)**, **UK (20% VAT + 25% Corp Tax)**, and **Kenya (16% VAT + 5% WHT + 30% Corp Tax)**.
3. **GAAP / IFRS Accounting & Fixed Assets:** Automated double-entry General Ledger, Income Statement, and Straight-Line Fixed Asset Depreciation.
4. **Smart Inventory & Auto-Procurement:** Real-time stock deduction, expiry tracking, and AI-generated Purchase Requisitions.
5. **Clinical Safety Guardrails & 6-Language Auto-Audio (v5.1 Core):** Maternal/Pediatric blocks, drug interactions, critical lab alerts, and 4-Zone CCTV Security Hub.
6. **Bini E-Commerce API Bridge:** `/api/v1/ecommerce-sync` endpoint for seamless integration with Bini E-Commerce.

## Deployment (Render / Railway / VPS)
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `gunicorn app:app`
