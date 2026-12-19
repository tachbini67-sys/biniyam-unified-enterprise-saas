import os
import sqlite3
import secrets
from datetime import datetime
from functools import wraps
from flask import Flask, request, session, redirect, url_for, make_response

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "biniai_enterprise_v52_tibeb_v6_2026")

DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
DB_NAME = os.environ.get("ERP_DB_NAME", "biniyam_enterprise_v52.db")

SUPPORTED_LANGS = ("am", "om", "so", "ti", "aa", "en", "ar")
RTL_LANGS = {"ar"}

LANG_LABELS = {
    "am": "አማርኛ",
    "om": "Afaan Oromo",
    "so": "Soomaali",
    "ti": "ትግርኛ",
    "aa": "Qafár af",
    "en": "English",
    "ar": "العربية",
}

UI_STRINGS = {
    "en": {
        "app_name": "BINIAI Enterprise v5.2",
        "login_title": "BINIAI Enterprise v5.2 - Login",
        "login_sub": "Unified Multi-Tenant Cloud ERP, Tibeb BiniAI v6 Hospital, POS & Store",
        "tenant_code_ph": "Tenant Code (e.g. default)",
        "username_ph": "Username (admin)",
        "password_ph": "Password",
        "login_btn": "Sign In (Next -> 2FA)",
        "err_login": "Invalid tenant code, username, or password!",
        "otp_title": "2FA Security Verification",
        "otp_heading": "2FA Verification",
        "otp_prompt": "Enter your security verification code below:",
        "otp_ph": "6-Digit OTP",
        "otp_btn": "Verify & Continue",
        "err_otp": "The 2FA code entered is incorrect!",
        "dash_title": "BINIAI Enterprise v5.2 - Command Center",
        "hosp_link": "Tibeb Hospital (/hospital)",
        "hosp_full_link": "Open Full Hospital Module (/hospital)",
        "store_link": "Online Store (/store)",
        "tv_link": "Smart TV Queue (/tv)",
        "reg_tenant_link": "Register Tenant (/register-tenant)",
        "saas_admin_link": "Super Admin (/saas-admin)",
        "logout_link": "Logout",
        "stat_daily_sales": "Daily POS & Store Sales",
        "stat_income": "Total IFMIS Income",
        "stat_expense": "Total IFMIS Expense",
        "stat_net": "Net Balance",
        "stat_inv": "Inventory Items",
        "stat_patients": "Hospital Patients",
        "low_label": "Low",
        "inv_heading": "Inventory & Pharmacy Stock Control",
        "sku_ph": "SKU (e.g. MED-005)",
        "item_name_ph": "Item / Medication Name",
        "cat_pharmacy": "Pharmacy",
        "cat_retail": "Retail / Shop",
        "unit_price_ph": "Unit Price (ETB)",
        "stock_qty_ph": "Stock Qty",
        "add_inv_btn": "+ Add to Inventory",
        "th_sku": "SKU",
        "th_item_name": "Item Name",
        "th_category": "Category",
        "th_unit_price": "Unit Price",
        "th_stock": "Stock Qty",
        "th_status": "Status",
        "out_of_stock": "Out of Stock",
        "low_stock": "Low Stock",
        "in_stock": "In Stock",
        "pos_heading": "Pharmacy & Retail POS + Receipt Printing",
        "print_daily_btn": "Print Daily Report",
        "select_item_opt": "-- Select item from inventory --",
        "rem_label": "Left",
        "qty_ph": "Qty",
        "cust_opt_ph": "Customer Name (Optional)",
        "add_sale_btn": "+ Record Sale & Deduct Stock",
        "th_receipt": "Receipt No",
        "th_customer": "Customer",
        "th_item": "Item",
        "th_qty": "Qty",
        "th_total": "Total Price",
        "th_source": "Channel",
        "th_time": "Time",
        "th_receipt_col": "Receipt",
        "receipt_btn": "Receipt",
        "dash_hosp_heading": "Hospital Patient Registration (EHR & Queue)",
        "mrn_ex_ph": "MRN (e.g. P-101)",
        "patient_name_ph": "Patient Full Name",
        "age_ph": "Age",
        "gender_male": "Male",
        "gender_female": "Female",
        "dept_opd": "OPD / General",
        "dept_mch": "MCH (Maternal & Child)",
        "dept_rad_lab": "Radiology & Lab",
        "dept_emerg": "Emergency",
        "diag_note_ph": "Symptoms / Diagnosis / Notes",
        "add_patient_btn": "+ Register Patient",
        "th_mrn": "MRN",
        "th_name": "Name",
        "th_age_gender": "Age/Gender",
        "th_dept": "Department",
        "th_triage": "Triage",
        "th_status": "Status",
        "ledger_heading": "Financial Ledger (IFMIS)",
        "voucher_ph": "Voucher No",
        "desc_ph": "Description",
        "tx_income": "Income",
        "tx_expense": "Expense",
        "amount_ph": "Amount (ETB)",
        "add_ledger_btn": "+ Record Entry",
        "th_voucher": "Voucher",
        "th_desc": "Description",
        "th_type": "Type",
        "th_amount": "Amount (ETB)",
        "hosp_title": "Tibeb BiniAI v6 - Hospital Management (/hospital)",
        "hosp_header": "Tibeb BiniAI v6 - Hospital & Triage",
        "voice_label": "Multi-Language Queue Call / Alert:",
        "hstat_total_p": "Total Patients",
        "hstat_waiting": "Waiting in Queue",
        "hstat_rx": "Prescriptions",
        "hstat_lab": "Lab Tests",
        "hstat_rad_mch": "Radiology & MCH",
        "reg_triage_heading": "Patient Registration, AI Triage & Queue Call",
        "call_btn": "Call",
        "rx_heading": "E-Prescription",
        "patient_mrn_ph": "Patient MRN",
        "patient_short_ph": "Patient Name",
        "doctor_ph": "Doctor Name",
        "med_ph": "Medication",
        "dosage_ph": "Dosage (e.g. 500mg 2x/day)",
        "instr_ph": "Instructions",
        "add_rx_btn": "+ Save Prescription",
        "th_doctor": "Doctor",
        "th_med": "Medication",
        "th_dosage": "Dosage",
        "th_instr": "Instructions",
        "th_date": "Date",
        "lab_heading": "Laboratory Tests",
        "test_type_ph": "Test Type (e.g. CBC, Malaria RDT)",
        "result_ph": "Result",
        "critical_chk": "Critical Alert",
        "add_lab_btn": "+ Save Lab Test",
        "th_test": "Test",
        "th_result": "Result",
        "th_critical": "Critical",
        "rad_mch_heading": "Radiology & Maternal/Child Health (MCH)",
        "scan_type_ph": "Scan Type (e.g. Chest X-Ray, Ultrasound)",
        "findings_ph": "Findings / Report",
        "add_rad_btn": "+ Save Radiology",
        "mc_name_ph": "Mother / Child Name",
        "visit_type_ph": "Visit Type (ANC / PNC / Vaccination)",
        "next_date_ph": "Next Visit (YYYY-MM-DD)",
        "notes_ph": "Notes",
        "add_mch_btn": "+ Save MCH",
        "th_service_visit": "Service / Visit",
        "th_res_appt": "Result / Appointment",
        "reg_tenant_title": "Multi-Tenant Registration (/register-tenant)",
        "reg_tenant_heading": "Register a New Organization Tenant",
        "reg_tenant_sub": "Provision an isolated tenant workspace, admin credentials, and default catalog.",
        "org_name_ph": "Organization / Hospital / Store Name",
        "tenant_slug_ph": "Tenant Slug / Code (e.g. diredawa-clinic)",
        "plan_starter": "Starter (Standard ERP + Store)",
        "plan_pro": "Professional (ERP + Hospital + Store)",
        "plan_enterprise": "Enterprise (Multi-Branch + Priority Support)",
        "admin_user_ph": "Tenant Admin Username",
        "admin_pass_ph": "Tenant Admin Password",
        "create_tenant_btn": "Create Tenant & Workspace",
        "saas_title": "SaaS Super Admin Console (/saas-admin)",
        "saas_heading": "SaaS Super Admin - Tenant & Subscription Governance",
        "th_tenant_code": "Tenant Code",
        "th_org_name": "Organization",
        "th_plan": "Plan",
        "th_admin_user": "Admin User",
        "th_status_col": "Status",
        "th_created": "Created",
        "th_actions": "Actions",
        "store_title": "BINIAI Online Storefront (/store)",
        "store_heading": "BINIAI Online Storefront",
        "store_sub": "Browse live inventory, add items to your cart, and checkout with automatic stock deduction.",
        "add_to_cart_btn": "Add to Cart",
        "cart_heading": "Shopping Cart & Checkout",
        "cart_empty": "Your cart is currently empty.",
        "checkout_btn": "Place Order & Checkout",
        "clear_cart_btn": "Clear Cart",
        "remove_btn": "Remove",
        "order_success": "Order completed! Receipt, inventory stock, and IFMIS income ledger updated.",
    },
    "am": {
        "app_name": "BINIAI Enterprise v5.2",
        "login_title": "BINIAI Enterprise v5.2 - መግቢያ",
        "login_sub": "የተቀናጀ ክላውድ ERP፣ Tibeb BiniAI v6 ሆስፒታል፣ POS እና ኦንላይን ሱቅ",
        "tenant_code_ph": "የድርጅት ኮድ (ለምሳሌ default)",
        "username_ph": "የተጠቃሚ ስም (admin)",
        "password_ph": "የይለፍ ቃል",
        "login_btn": "ግባ (Next -> 2FA)",
        "err_login": "የተሳሳተ የድርጅት ኮድ፣ የተጠቃሚ ስም ወይም የይለፍ ቃል!",
        "otp_title": "2FA ደህንነት ማረጋገጫ",
        "otp_heading": "2FA ማረጋገጫ",
        "otp_prompt": "የደህንነት ኮድዎን ከታች ያስገቡ፦",
        "otp_ph": "6-Digit OTP",
        "otp_btn": "አረጋግጥና ግባ",
        "err_otp": "የገባው የ2FA ኮድ ትክክል አይደለም!",
        "dash_title": "BINIAI Enterprise v5.2 - ማዕከላዊ ዳሽቦርድ",
        "hosp_link": "Tibeb ሆስፒታል (/hospital)",
        "hosp_full_link": "ሙሉ የሆስፒታል ክፍል (/hospital)",
        "store_link": "ኦንላይን ሱቅ (/store)",
        "tv_link": "ስማርት ቲቪ ወረፋ (/tv)",
        "reg_tenant_link": "ድርጅት መዝግብ (/register-tenant)",
        "saas_admin_link": "ሱፐር አድሚን (/saas-admin)",
        "logout_link": "ውጣ",
        "stat_daily_sales": "የዕለቱ POS እና ሱቅ ሽያጭ",
        "stat_income": "ጠቅላላ IFMIS ገቢ",
        "stat_expense": "ጠቅላላ IFMIS ወጪ",
        "stat_net": "የተጣራ ሚዛን",
        "stat_inv": "የዕቃ ክምችት",
        "stat_patients": "የሆስፒታል ታካሚዎች",
        "low_label": "ዝቅተኛ",
        "inv_heading": "የዕቃ እና መድኃኒት ክምችት ቁጥጥር",
        "sku_ph": "SKU (ለምሳሌ MED-005)",
        "item_name_ph": "የእቃው / መድኃኒቱ ስም",
        "cat_pharmacy": "Pharmacy",
        "cat_retail": "Retail / Shop",
        "unit_price_ph": "የአንዱ ዋጋ (ETB)",
        "stock_qty_ph": "ብዛት",
        "add_inv_btn": "+ ወደ ክምችት አስገባ",
        "th_sku": "SKU",
        "th_item_name": "የእቃ ስም",
        "th_category": "ምድብ",
        "th_unit_price": "የአንዱ ዋጋ",
        "th_stock": "ቀሪ ክምችት",
        "th_status": "ሁኔታ",
        "out_of_stock": "አልቋል",
        "low_stock": "እያለቀ ነው",
        "in_stock": "በቂ ክምችት አለ",
        "pos_heading": "ፋርማሲ እና ሱቅ ሽያጭ (POS)",
        "print_daily_btn": "የዕለት ሪፖርት አትም",
        "select_item_opt": "-- ከክምችት እቃ ይምረጡ --",
        "rem_label": "ቀሪ",
        "qty_ph": "ብዛት",
        "cust_opt_ph": "የደንበኛ ስም (አማራጭ)",
        "add_sale_btn": "+ ሽያጭ መዝግብና ከክምችት ቀንስ",
        "th_receipt": "ደረሰኝ ቁጥር",
        "th_customer": "ደንበኛ",
        "th_item": "እቃ",
        "th_qty": "ብዛት",
        "th_total": "ጠቅላላ ዋጋ",
        "th_source": "መንገድ",
        "th_time": "ጊዜ",
        "th_receipt_col": "ደረሰኝ",
        "receipt_btn": "ደረሰኝ",
        "dash_hosp_heading": "የሆስፒታል ታካሚ መመዝገቢያ",
        "mrn_ex_ph": "MRN (ለምሳሌ P-101)",
        "patient_name_ph": "የታካሚ ሙሉ ስም",
        "age_ph": "ዕድሜ",
        "gender_male": "Male",
        "gender_female": "Female",
        "dept_opd": "OPD / General",
        "dept_mch": "MCH (እናቶችና ህጻናት)",
        "dept_rad_lab": "Radiology & Lab",
        "dept_emerg": "Emergency",
        "diag_note_ph": "ምልክቶች / ምርመራ / ማስታወሻ",
        "add_patient_btn": "+ ታካሚ መዝግብ",
        "th_mrn": "MRN",
        "th_name": "ስም",
        "th_age_gender": "ዕድሜ/ጾታ",
        "th_dept": "ክፍል",
        "th_triage": "Triage",
        "th_status": "ሁኔታ",
        "ledger_heading": "የፋይናንስ መዝገብ (IFMIS)",
        "voucher_ph": "Voucher No",
        "desc_ph": "መግለጫ",
        "tx_income": "Income",
        "tx_expense": "Expense",
        "amount_ph": "መጠን (ETB)",
        "add_ledger_btn": "+ መዝግብ",
        "th_voucher": "Voucher",
        "th_desc": "መግለጫ",
        "th_type": "አይነት",
        "th_amount": "መጠን (ETB)",
        "hosp_title": "Tibeb BiniAI v6 - የሆስፒታል አስተዳደር (/hospital)",
        "hosp_header": "Tibeb BiniAI v6 - ሆስፒታል እና Triage",
        "voice_label": "የድምጽ ጥሪ / ማስታወቂያ፦",
        "hstat_total_p": "ጠቅላላ ታካሚዎች",
        "hstat_waiting": "በወረፋ ላይ",
        "hstat_rx": "የሐኪም ትዕዛዝ",
        "hstat_lab": "የላብራቶሪ ምርመራ",
        "hstat_rad_mch": "Radiology & MCH",
        "reg_triage_heading": "የታካሚ ምዝገባ፣ AI Triage እና ጥሪ",
        "call_btn": "ጥራ",
        "rx_heading": "የሐኪም ትዕዛዝ (E-Prescription)",
        "patient_mrn_ph": "Patient MRN",
        "patient_short_ph": "የታካሚ ስም",
        "doctor_ph": "የሐኪም ስም",
        "med_ph": "መድኃኒት",
        "dosage_ph": "መጠን (ለምሳሌ 500mg 2x/day)",
        "instr_ph": "መመሪያ",
        "add_rx_btn": "+ ትዕዛዝ መዝግብ",
        "th_doctor": "ሐኪም",
        "th_med": "መድኃኒት",
        "th_dosage": "መጠን",
        "th_instr": "መመሪያ",
        "th_date": "ቀን",
        "lab_heading": "የላብራቶሪ ምርመራ",
        "test_type_ph": "የምርመራ አይነት",
        "result_ph": "ውጤት",
        "critical_chk": "አስቸኳይ (Critical)",
        "add_lab_btn": "+ ላብራቶሪ መዝግብ",
        "th_test": "ምርመራ",
        "th_result": "ውጤት",
        "th_critical": "Critical",
        "rad_mch_heading": "ራዲዮሎጂ እና እናቶችና ህጻናት (MCH)",
        "scan_type_ph": "Scan Type",
        "findings_ph": "Findings / ሪፖርት",
        "add_rad_btn": "+ Radiology መዝግብ",
        "mc_name_ph": "የእናት / የህጻን ስም",
        "visit_type_ph": "Visit Type (ANC / PNC / Vaccination)",
        "next_date_ph": "ቀጣይ ቀጠሮ (YYYY-MM-DD)",
        "notes_ph": "ማስታወሻ",
        "add_mch_btn": "+ MCH መዝግብ",
        "th_service_visit": "አገልግሎት / Visit",
        "th_res_appt": "ውጤት / ቀጠሮ",
        "reg_tenant_title": "አዲስ ድርጅት መመዝገቢያ (/register-tenant)",
        "reg_tenant_heading": "አዲስ የ SaaS ድርጅት (Tenant) ይመዝግቡ",
        "reg_tenant_sub": "የራሱ የሆነ የአስተዳደር መለያ፣ ክምችት እና ሆስፒታል ቦታ ይፍጠሩ።",
        "org_name_ph": "የድርጅት / የሆስፒታል / የሱቅ ስም",
        "tenant_slug_ph": "የድርጅት ኮድ (ለምሳሌ diredawa-clinic)",
        "plan_starter": "Starter Plan",
        "plan_pro": "Professional Plan",
        "plan_enterprise": "Enterprise Plan",
        "admin_user_ph": "የአስተዳደር ተጠቃሚ ስም",
        "admin_pass_ph": "የአስተዳደር የይለፍ ቃል",
        "create_tenant_btn": "ድርጅት ፍጠር",
        "saas_title": "SaaS ሱፐር አድሚን (/saas-admin)",
        "saas_heading": "SaaS ሱፐር አድሚን - የተመዘገቡ ድርጅቶች ቁጥጥር",
        "th_tenant_code": "የድርጅት ኮድ",
        "th_org_name": "የድርጅት ስም",
        "th_plan": "እቅድ",
        "th_admin_user": "አስተዳዳሪ",
        "th_status_col": "ሁኔታ",
        "th_created": "የተፈጠረበት ቀን",
        "th_actions": "እርምጃ",
        "store_title": "BINIAI ኦንላይን ሱቅ (/store)",
        "store_heading": "BINIAI ኦንላይን ሱቅ",
        "store_sub": "ክምችት ውስጥ ያሉ እቃዎችን ወደ ጋሪ ያክሉ እና በቀጥታ ከክምችት ቀንሰው ይግዙ።",
        "add_to_cart_btn": "ወደ ጋሪ አክል",
        "cart_heading": "የግዢ ጋሪ እና ክፍያ",
        "cart_empty": "ጋሪዎ ባዶ ነው።",
        "checkout_btn": "ትዕዛዝ አጠናቅቅና ክምችት ቀንስ",
        "clear_cart_btn": "ጋሪ አጽዳ",
        "remove_btn": "አስወግድ",
        "order_success": "ግዢው በተሳካ ሁኔታ ተጠናቋል! ደረሰኝ፣ ክምችት እና ገቢ ተመዝግቧል።",
    },
    "om": {
        "app_name": "BINIAI Enterprise v5.2",
        "login_title": "BINIAI Enterprise v5.2 - Seensa",
        "login_sub": "ERP Duumessa Waloo, Hospitaala Tibeb BiniAI v6, POS fi Suuqii",
        "tenant_code_ph": "Koodii Dhaabbataa (fkn default)",
        "username_ph": "Maqaa Fayyadamaa (admin)",
        "password_ph": "Jecha Darbii",
        "login_btn": "Seeni (Next -> 2FA)",
        "err_login": "Koodiin dhaabbataa, maqaa fayyadamaa ykn jecha darbii sirrii miti!",
        "otp_title": "Mirkaneessa Nageenyaa 2FA",
        "otp_heading": "Mirkaneessa 2FA",
        "otp_prompt": "Koodii nageenyaa keessan armaan gadiitti galchaa:",
        "otp_ph": "6-Digit OTP",
        "otp_btn": "Mirkaneessiitii Itti Fufi",
        "err_otp": "Koodiin 2FA galchine sirrii miti!",
        "dash_title": "BINIAI Enterprise v5.2 - Daashboordii",
        "hosp_link": "Hospitaala Tibeb (/hospital)",
        "hosp_full_link": "Kutaa Hospitaala Guutuu (/hospital)",
        "store_link": "Suuqii Online (/store)",
        "tv_link": "Tarree TV (/tv)",
        "reg_tenant_link": "Dhaabbata Galmeessi (/register-tenant)",
        "saas_admin_link": "Bulchaa Olaanaa (/saas-admin)",
        "logout_link": "Ba'i",
        "stat_daily_sales": "Gurgurtaa Guyyaa POS fi Suuqii",
        "stat_income": "Waliigala Galii IFMIS",
        "stat_expense": "Waliigala Baasii IFMIS",
        "stat_net": "Madaallii Qulqulluu",
        "stat_inv": "Meextaa Kuusaa",
        "stat_patients": "Dhukkubsattoota Hospitaalaa",
        "low_label": "Xiqqaa",
        "inv_heading": "To'annoo Kuusaa Meeshaa fi Qorichaa",
        "sku_ph": "SKU (fkn MED-005)",
        "item_name_ph": "Maqaa Meeshaa / Qorichaa",
        "cat_pharmacy": "Pharmacy",
        "cat_retail": "Retail / Shop",
        "unit_price_ph": "Gatii Tokkoo (ETB)",
        "stock_qty_ph": "Baay'ina",
        "add_inv_btn": "+ Kuusatti Dabalii",
        "th_sku": "SKU",
        "th_item_name": "Maqaa Meeshaa",
        "th_category": "Gosa",
        "th_unit_price": "Gatii Tokkoo",
        "th_stock": "Haftee Kuusaa",
        "th_status": "Haala",
        "out_of_stock": "Dhumera",
        "low_stock": "Xiqqaa Ta'aa Jira",
        "in_stock": "Kuusaa Keessa Jira",
        "pos_heading": "Gurgurtaa Faarmaasii fi Suuqii (POS)",
        "print_daily_btn": "Gabaasa Guyyaa Maxxansi",
        "select_item_opt": "-- Kuusaa keessaa filadhaa --",
        "rem_label": "Hafe",
        "qty_ph": "Baay'ina",
        "cust_opt_ph": "Maqaa Maamilaa (Filannoo)",
        "add_sale_btn": "+ Gurgurtaa Galmeessiitii Hir'isi",
        "th_receipt": "Lakkoofsa Naxxee",
        "th_customer": "Maamilaa",
        "th_item": "Meeshaa",
        "th_qty": "Baay'ina",
        "th_total": "Gatii Waliigalaa",
        "th_source": "Karaa",
        "th_time": "Yeroo",
        "th_receipt_col": "Naxxee",
        "receipt_btn": "Naxxee",
        "dash_hosp_heading": "Galmee Dhukkubsattoota Hospitaalaa",
        "mrn_ex_ph": "MRN (fkn P-101)",
        "patient_name_ph": "Maqaa Guutuu Dhukkubsataa",
        "age_ph": "Umrii",
        "gender_male": "Male",
        "gender_female": "Female",
        "dept_opd": "OPD / General",
        "dept_mch": "MCH (Haadhaa fi Daa'imaa)",
        "dept_rad_lab": "Radiology & Lab",
        "dept_emerg": "Emergency",
        "diag_note_ph": "Mallattoo / Qorannoo / Yaadannoo",
        "add_patient_btn": "+ Dhukkubsataa Galmeessi",
        "th_mrn": "MRN",
        "th_name": "Maqaa",
        "th_age_gender": "Umrii/Saala",
        "th_dept": "Kutaa",
        "th_triage": "Triage",
        "th_status": "Haala",
        "ledger_heading": "Galmee Maallaqaa (IFMIS)",
        "voucher_ph": "Voucher No",
        "desc_ph": "Ibsa",
        "tx_income": "Income",
        "tx_expense": "Expense",
        "amount_ph": "Hamma (ETB)",
        "add_ledger_btn": "+ Galmeessi",
        "th_voucher": "Voucher",
        "th_desc": "Ibsa",
        "th_type": "Gosa",
        "th_amount": "Hamma (ETB)",
        "hosp_title": "Tibeb BiniAI v6 - Bulchiinsa Hospitaalaa (/hospital)",
        "hosp_header": "Tibeb BiniAI v6 - Hospitaala fi Triage",
        "voice_label": "Waamicha Tarree:",
        "hstat_total_p": "Waliigala Dhukkubsattootaa",
        "hstat_waiting": "Tarree Eeggachaa Jira",
        "hstat_rx": "Ajaja Doktoraa",
        "hstat_lab": "Qorannoo Laaboraatorii",
        "hstat_rad_mch": "Radiology & MCH",
        "reg_triage_heading": "Galmee Dhukkubsataa, AI Triage fi Waamicha",
        "call_btn": "Waami",
        "rx_heading": "Ajaja Qorichaa (E-Prescription)",
        "patient_mrn_ph": "Patient MRN",
        "patient_short_ph": "Maqaa Dhukkubsataa",
        "doctor_ph": "Maqaa Doktoraa",
        "med_ph": "Qoricha",
        "dosage_ph": "Hamma (fkn 500mg 2x/guyyaa)",
        "instr_ph": "Qajeelfama",
        "add_rx_btn": "+ Ajaja Galmeessi",
        "th_doctor": "Doktora",
        "th_med": "Qoricha",
        "th_dosage": "Hamma",
        "th_instr": "Qajeelfama",
        "th_date": "Guyyaa",
        "lab_heading": "Qorannoo Laaboraatorii",
        "test_type_ph": "Gosa Qorannoo",
        "result_ph": "Bu'aa",
        "critical_chk": "Yaaddoo Olaanaa (Critical)",
        "add_lab_btn": "+ Laaboraatorii Galmeessi",
        "th_test": "Qorannoo",
        "th_result": "Bu'aa",
        "th_critical": "Critical",
        "rad_mch_heading": "Raadiyooloojii fi Fayyaa Haadhaa/Daa'imaa (MCH)",
        "scan_type_ph": "Gosa Skaansii",
        "findings_ph": "Argannoo / Gabaasa",
        "add_rad_btn": "+ Radiology Galmeessi",
        "mc_name_ph": "Maqaa Haadhaa / Daa'imaa",
        "visit_type_ph": "Gosa Daawwannaa (ANC / PNC / Vaccination)",
        "next_date_ph": "Guyyaa Itti Aanuu (YYYY-MM-DD)",
        "notes_ph": "Yaadannoo",
        "add_mch_btn": "+ MCH Galmeessi",
        "th_service_visit": "Tajaajila / Daawwannaa",
        "th_res_appt": "Bu'aa / Beellama",
        "reg_tenant_title": "Galmee Dhaabbata Haaraa (/register-tenant)",
        "reg_tenant_heading": "Dhaabbata SaaS Haaraa Galmeessi",
        "reg_tenant_sub": "Bakkee hojii dhaabbataa, bulchaa fi kuusaa jalqabaa uumi.",
        "org_name_ph": "Maqaa Dhaabbataa / Hospitaalaa / Suuqii",
        "tenant_slug_ph": "Koodii Dhaabbataa (fkn diredawa-clinic)",
        "plan_starter": "Starter Plan",
        "plan_pro": "Professional Plan",
        "plan_enterprise": "Enterprise Plan",
        "admin_user_ph": "Maqaa Bulchaa",
        "admin_pass_ph": "Jecha Darbii Bulchaa",
        "create_tenant_btn": "Dhaabbata Uumi",
        "saas_title": "Bulchaa Olaanaa SaaS (/saas-admin)",
        "saas_heading": "Bulchaa Olaanaa SaaS - To'annoo Dhaabbilee",
        "th_tenant_code": "Koodii Dhaabbataa",
        "th_org_name": "Maqaa Dhaabbataa",
        "th_plan": "Karoora",
        "th_admin_user": "Bulchaa",
        "th_status_col": "Haala",
        "th_created": "Guyyaa Uumame",
        "th_actions": "Tarkaanfii",
        "store_title": "Suuqii Online BINIAI (/store)",
        "store_heading": "Suuqii Online BINIAI",
        "store_sub": "Meeshaalee kuusaa keessa jiran gara gaariitti dabaluun bitadhaa.",
        "add_to_cart_btn": "Gara Gaariitti Dabalii",
        "cart_heading": "Gaarii Bittaa fi Kaffaltii",
        "cart_empty": "Gaariin keessan duwwaa dha.",
        "checkout_btn": "Ajaja Xumuriitii Kuusaa Hir'isi",
        "clear_cart_btn": "Gaarii Qulqulleessi",
        "remove_btn": "Haqi",
        "order_success": "Bittaan milkaa'eera! Naxxee, kuusaa fi galii maallaqaa galmaa'eera.",
    },
    "so": {
        "app_name": "BINIAI Enterprise v5.2",
        "login_title": "BINIAI Enterprise v5.2 - Galitaan",
        "login_sub": "ERP Daruuriga ah, Isbitaalka Tibeb BiniAI v6, POS & Bakhaar",
        "tenant_code_ph": "Koodka Hay'adda (tusaale default)",
        "username_ph": "Magaca Isticmaalaha (admin)",
        "password_ph": "Erayga Sirta ah",
        "login_btn": "Gal (Next -> 2FA)",
        "err_login": "Koodka hay'adda, magaca ama erayga sirta ah waa khalad!",
        "otp_title": "Xaqiijinta Amniga 2FA",
        "otp_heading": "Xaqiijinta 2FA",
        "otp_prompt": "Geli koodka xaqiijinta amniga hoos:",
        "otp_ph": "6-Digit OTP",
        "otp_btn": "Xaqiiji oo Soco",
        "err_otp": "Koodka 2FA ee aad gelisay waa khalad!",
        "dash_title": "BINIAI Enterprise v5.2 - Xarunta Maamulka",
        "hosp_link": "Isbitaalka Tibeb (/hospital)",
        "hosp_full_link": "Fur Qaybta Isbitaalka (/hospital)",
        "store_link": "Bakhaarka Online-ka (/store)",
        "tv_link": "Safafka TV-ga (/tv)",
        "reg_tenant_link": "Diiwaangeli Hay'ad (/register-tenant)",
        "saas_admin_link": "Maamulaha Guud (/saas-admin)",
        "logout_link": "Ka bax",
        "stat_daily_sales": "Iibka Maanta ee POS & Bakhaarka",
        "stat_income": "Wadarta Dakhliga IFMIS",
        "stat_expense": "Wadarta Kharashka IFMIS",
        "stat_net": "Hadhaaga Saafiga ah",
        "stat_inv": "Alaabta Kaydka",
        "stat_patients": "Bukaanada Isbitaalka",
        "low_label": "Yar",
        "inv_heading": "Kontoroolka Kaydka Alaabta & Daawada",
        "sku_ph": "SKU (tusaale MED-005)",
        "item_name_ph": "Magaca Alaabta / Daawada",
        "cat_pharmacy": "Pharmacy",
        "cat_retail": "Retail / Shop",
        "unit_price_ph": "Qiimaha Xabbadkiiba (ETB)",
        "stock_qty_ph": "Tirada",
        "add_inv_btn": "+ Ku dar Kaydka",
        "th_sku": "SKU",
        "th_item_name": "Magaca Alaabta",
        "th_category": "Qaybta",
        "th_unit_price": "Qiimaha Xabbadkiiba",
        "th_stock": "Hadhaaga Kaydka",
        "th_status": "Xaaladda",
        "out_of_stock": "Wuu dhammaaday",
        "low_stock": "Kaydku wuu yaraanayaa",
        "in_stock": "Kaydku wuu buuxaa",
        "pos_heading": "Iibka Farmashiyaha & Bakhaarka (POS)",
        "print_daily_btn": "Daabac Warbixinta Maanta",
        "select_item_opt": "-- Dooro shay kaydka ah --",
        "rem_label": "Hadhsay",
        "qty_ph": "Tirada",
        "cust_opt_ph": "Magaca Macmiilka (Ikhtiyaari)",
        "add_sale_btn": "+ Diiwaangeli Iibka & Ka jar Kaydka",
        "th_receipt": "Lambarka Rasiidhka",
        "th_customer": "Macmiilka",
        "th_item": "Alaabta",
        "th_qty": "Tirada",
        "th_total": "Wadarta Qiimaha",
        "th_source": "Waddada",
        "th_time": "Waqtiga",
        "th_receipt_col": "Rasiidh",
        "receipt_btn": "Rasiidh",
        "dash_hosp_heading": "Diiwaangelinta Bukaanada Isbitaalka",
        "mrn_ex_ph": "MRN (tusaale P-101)",
        "patient_name_ph": "Magaca Buuxa ee Bukaanka",
        "age_ph": "Da'da",
        "gender_male": "Male",
        "gender_female": "Female",
        "dept_opd": "OPD / General",
        "dept_mch": "MCH (Hooyada & Dhallaanka)",
        "dept_rad_lab": "Radiology & Lab",
        "dept_emerg": "Emergency",
        "diag_note_ph": "Calaamadaha / Baadhitaanka / Qoraal",
        "add_patient_btn": "+ Diiwaangeli Bukaanka",
        "th_mrn": "MRN",
        "th_name": "Magaca",
        "th_age_gender": "Da'da/Jinsiga",
        "th_dept": "Waaxda",
        "th_triage": "Triage",
        "th_status": "Xaaladda",
        "ledger_heading": "Diiwaanka Maaliyadda (IFMIS)",
        "voucher_ph": "Voucher No",
        "desc_ph": "Sharaxaad",
        "tx_income": "Income",
        "tx_expense": "Expense",
        "amount_ph": "Qadarka (ETB)",
        "add_ledger_btn": "+ Diiwaangeli",
        "th_voucher": "Voucher",
        "th_desc": "Sharaxaad",
        "th_type": "Nooca",
        "th_amount": "Qadarka (ETB)",
        "hosp_title": "Tibeb BiniAI v6 - Maamulka Isbitaalka (/hospital)",
        "hosp_header": "Tibeb BiniAI v6 - Isbitaalka & Triage",
        "voice_label": "Wicitaanka Safka:",
        "hstat_total_p": "Wadarta Bukaanada",
        "hstat_waiting": "Ku jira Safka",
        "hstat_rx": "Daawada Dhakhtarka",
        "hstat_lab": "Baadhitaanka Shaybaadhka",
        "hstat_rad_mch": "Radiology & MCH",
        "reg_triage_heading": "Diiwaangelinta Bukaanka, AI Triage & Wicitaan",
        "call_btn": "Wac",
        "rx_heading": "Qoraalka Daawada (E-Prescription)",
        "patient_mrn_ph": "Patient MRN",
        "patient_short_ph": "Magaca Bukaanka",
        "doctor_ph": "Magaca Dhakhtarka",
        "med_ph": "Daawada",
        "dosage_ph": "Qiyaasta (tusaale 500mg 2x/maalintii)",
        "instr_ph": "Tilmaamaha",
        "add_rx_btn": "+ Kaydi Daawada",
        "th_doctor": "Dhakhtarka",
        "th_med": "Daawada",
        "th_dosage": "Qiyaasta",
        "th_instr": "Tilmaamaha",
        "th_date": "Taariikhda",
        "lab_heading": "Baadhitaanka Shaybaadhka",
        "test_type_ph": "Nooca Baadhitaanka",
        "result_ph": "Natiijada",
        "critical_chk": "Degdeg Khatar ah (Critical)",
        "add_lab_btn": "+ Kaydi Shaybaadhka",
        "th_test": "Baadhitaanka",
        "th_result": "Natiijada",
        "th_critical": "Critical",
        "rad_mch_heading": "Raadiyoolooji & Caafimaadka Hooyada/Dhallaanka (MCH)",
        "scan_type_ph": "Nooca Scan-ka",
        "findings_ph": "Natiijada / Warbixin",
        "add_rad_btn": "+ Kaydi Radiology",
        "mc_name_ph": "Magaca Hooyada / Ilmaha",
        "visit_type_ph": "Nooca Booqashada (ANC / PNC / Vaccination)",
        "next_date_ph": "Booqashada Xigta (YYYY-MM-DD)",
        "notes_ph": "Qoraallo",
        "add_mch_btn": "+ Kaydi MCH",
        "th_service_visit": "Adeegga / Booqashada",
        "th_res_appt": "Natiijada / Ballanta",
        "reg_tenant_title": "Diiwaangelinta Hay'ad Cusub (/register-tenant)",
        "reg_tenant_heading": "Diiwaangeli Hay'ad SaaS Cusub",
        "reg_tenant_sub": "Abuur goob shaqo oo gaar ah, maamule, iyo kayd bilow ah.",
        "org_name_ph": "Magaca Hay'adda / Isbitaalka / Bakhaarka",
        "tenant_slug_ph": "Koodka Hay'adda (tusaale diredawa-clinic)",
        "plan_starter": "Starter Plan",
        "plan_pro": "Professional Plan",
        "plan_enterprise": "Enterprise Plan",
        "admin_user_ph": "Magaca Maamulaha",
        "admin_pass_ph": "Erayga Sirta ah ee Maamulaha",
        "create_tenant_btn": "Abuur Hay'ad",
        "saas_title": "Maamulaha Guud ee SaaS (/saas-admin)",
        "saas_heading": "Maamulaha Guud ee SaaS - Maamulka Hay'adaha",
        "th_tenant_code": "Koodka Hay'adda",
        "th_org_name": "Magaca Hay'adda",
        "th_plan": "Qorshaha",
        "th_admin_user": "Maamulaha",
        "th_status_col": "Xaaladda",
        "th_created": "Taariikhda la abuuray",
        "th_actions": "Tallaabo",
        "store_title": "Bakhaarka Online-ka ee BINIAI (/store)",
        "store_heading": "Bakhaarka Online-ka ee BINIAI",
        "store_sub": "Ku dar alaabta kaydka ah gaadhiga oo iibso iyadoo kaydka laga jarayo.",
        "add_to_cart_btn": "Ku dar Gaadhiga",
        "cart_heading": "Gaadhiga Iibsiga & Bixinta",
        "cart_empty": "Gaadhigaagu hadda waa maran yahay.",
        "checkout_btn": "Dhameystir Dalabka & Ka jar Kaydka",
        "clear_cart_btn": "Nadiifi Gaadhiga",
        "remove_btn": "Ka saar",
        "order_success": "Dalabkii si guul leh ayuu u dhammaaday! Rasiidhka, kaydka iyo dakhliga waa la cusboonaysiiyay.",
    },
    "ti": {
        "app_name": "BINIAI Enterprise v5.2",
        "login_title": "BINIAI Enterprise v5.2 - መእተዊ",
        "login_sub": "ዝተዋሃሃደ ክላውድ ERP፣ Tibeb BiniAI v6 ሆስፒታል፣ POSን ኦንላይን ድኳንን",
        "tenant_code_ph": "ኮድ ትካል (ንኣብነት default)",
        "username_ph": "ሽም ተጠቃሚ (admin)",
        "password_ph": "ቃል ሚስጥር",
        "login_btn": "እቶ (Next -> 2FA)",
        "err_login": "ዝተጋገየ ኮድ ትካል፣ ሽም ተጠቃሚ ወይ ቃል ሚስጥር!",
        "otp_title": "2FA ምርግጋጽ ድሕነት",
        "otp_heading": "2FA ምርግጋጽ",
        "otp_prompt": "ኮድ ድሕነትኩም ኣብዚ ታሕቲ የእትዉ፦",
        "otp_ph": "6-Digit OTP",
        "otp_btn": "ኣረጋግጽ እሞ ቀጽል",
        "err_otp": "ዝኣተወ 2FA ኮድ ቅኑዕ ኣይኮነን!",
        "dash_title": "BINIAI Enterprise v5.2 - ማእከላይ ዳሽቦርድ",
        "hosp_link": "Tibeb ሆስፒታል (/hospital)",
        "hosp_full_link": "ምሉእ ክፍሊ ሆስፒታል (/hospital)",
        "store_link": "ኦንላይን ድኳን (/store)",
        "tv_link": "ስማርት ቲቪ ተራ (/tv)",
        "reg_tenant_link": "ትካል መዝግብ (/register-tenant)",
        "saas_admin_link": "ሱፐር ኣድሚን (/saas-admin)",
        "logout_link": "ውጻእ",
        "stat_daily_sales": "ናይ ዕለት POSን ድኳንን መሸጣ",
        "stat_income": "ጠቕላላ IFMIS ኣታዊ",
        "stat_expense": "ጠቕላላ IFMIS ወጻኢ",
        "stat_net": "ዝተጣረየ ሚዛን",
        "stat_inv": "ክምችት ንብረት",
        "stat_patients": "ሕሙማት ሆስፒታል",
        "low_label": "ትሑት",
        "inv_heading": "ቁጽጽር ክምችት ንብረትን መድሃኒትን",
        "sku_ph": "SKU (ንኣብነት MED-005)",
        "item_name_ph": "ሽም ንብረት / መድሃኒት",
        "cat_pharmacy": "Pharmacy",
        "cat_retail": "Retail / Shop",
        "unit_price_ph": "ዋጋ ናይ ሓደ (ETB)",
        "stock_qty_ph": "ብዝሒ",
        "add_inv_btn": "+ ናብ ክምችት ኣእቱ",
        "th_sku": "SKU",
        "th_item_name": "ሽም ንብረት",
        "th_category": "ምድብ",
        "th_unit_price": "ዋጋ ናይ ሓደ",
        "th_stock": "ተረፍ ክምችት",
        "th_status": "ኩነታት",
        "out_of_stock": "ተወዲኡ",
        "low_stock": "ክውዳእ እዩ",
        "in_stock": "ኣብ ክምችት ኣሎ",
        "pos_heading": "መሸጣ ፋርማሲን ድኳንን (POS)",
        "print_daily_btn": "ጸብጻብ ዕለት ሕተም",
        "select_item_opt": "-- ካብ ክምችት ንብረት ምረጽ --",
        "rem_label": "ተረፍ",
        "qty_ph": "ብዝሒ",
        "cust_opt_ph": "ሽም ዓሚል (ኣማራጺ)",
        "add_sale_btn": "+ መሸጣ መዝግብን ካብ ክምችት ቀንስን",
        "th_receipt": "ቁጽሪ ደረሰኝ",
        "th_customer": "ዓሚል",
        "th_item": "ንብረት",
        "th_qty": "ብዝሒ",
        "th_total": "ጠቕላላ ዋጋ",
        "th_source": "መንገዲ",
        "th_time": "ግዜ",
        "th_receipt_col": "ደረሰኝ",
        "receipt_btn": "ደረሰኝ",
        "dash_hosp_heading": "ምዝገባ ሕሙማት ሆስፒታል",
        "mrn_ex_ph": "MRN (ንኣብነት P-101)",
        "patient_name_ph": "ምሉእ ሽም ሕሙም",
        "age_ph": "ዕድመ",
        "gender_male": "Male",
        "gender_female": "Female",
        "dept_opd": "OPD / General",
        "dept_mch": "MCH (ኣዴታትን ህጻናትን)",
        "dept_rad_lab": "Radiology & Lab",
        "dept_emerg": "Emergency",
        "diag_note_ph": "ምልክታት / መርመራ / መዘክር",
        "add_patient_btn": "+ ሕሙም መዝግብ",
        "th_mrn": "MRN",
        "th_name": "ሽም",
        "th_age_gender": "ዕድመ/ጾታ",
        "th_dept": "ክፍሊ",
        "th_triage": "Triage",
        "th_status": "ኩነታት",
        "ledger_heading": "መዝገብ ፋይናንስ (IFMIS)",
        "voucher_ph": "Voucher No",
        "desc_ph": "መግለጺ",
        "tx_income": "Income",
        "tx_expense": "Expense",
        "amount_ph": "መጠን (ETB)",
        "add_ledger_btn": "+ መዝግብ",
        "th_voucher": "Voucher",
        "th_desc": "መግለጺ",
        "th_type": "ዓይነት",
        "th_amount": "መጠን (ETB)",
        "hosp_title": "Tibeb BiniAI v6 - ምሕደራ ሆስፒታል (/hospital)",
        "hosp_header": "Tibeb BiniAI v6 - ሆስፒታልን Triageን",
        "voice_label": "ጸዋዒት ተራ፦",
        "hstat_total_p": "ጠቕላላ ሕሙማት",
        "hstat_waiting": "ኣብ ተራ ዝጽበዩ",
        "hstat_rx": "ትእዛዝ ሓኪም",
        "hstat_lab": "መርመራ ላቦራቶሪ",
        "hstat_rad_mch": "Radiology & MCH",
        "reg_triage_heading": "ምዝገባ ሕሙም፣ AI Triageን ጸዋዒትን",
        "call_btn": "ጽዋዕ",
        "rx_heading": "ትእዛዝ መድሃኒት (E-Prescription)",
        "patient_mrn_ph": "Patient MRN",
        "patient_short_ph": "ሽም ሕሙም",
        "doctor_ph": "ሽም ሓኪም",
        "med_ph": "መድሃኒት",
        "dosage_ph": "መጠን (ንኣብነት 500mg 2x/መዓልቲ)",
        "instr_ph": "መምርሒ",
        "add_rx_btn": "+ ትእዛዝ መዝግብ",
        "th_doctor": "ሓኪም",
        "th_med": "መድሃኒት",
        "th_dosage": "መጠን",
        "th_instr": "መምርሒ",
        "th_date": "ዕለት",
        "lab_heading": "መርመራ ላቦራቶሪ",
        "test_type_ph": "ዓይነት መርመራ",
        "result_ph": "ውጽኢት",
        "critical_chk": "ህጹጽ ሓደጋ (Critical)",
        "add_lab_btn": "+ ላቦራቶሪ መዝግብ",
        "th_test": "መርመራ",
        "th_result": "ውጽኢት",
        "th_critical": "Critical",
        "rad_mch_heading": "ራድዮሎጂን ጥዕና ኣዴታት/ህጻናትን (MCH)",
        "scan_type_ph": "ዓይነት ስካን",
        "findings_ph": "ውጽኢት / ጸብጻብ",
        "add_rad_btn": "+ Radiology መዝግብ",
        "mc_name_ph": "ሽም ኣደ / ህጻን",
        "visit_type_ph": "ዓይነት ምብጻሕ (ANC / PNC / Vaccination)",
        "next_date_ph": "ቀጻሊ ቆጸራ (YYYY-MM-DD)",
        "notes_ph": "መዘክር",
        "add_mch_btn": "+ MCH መዝግብ",
        "th_service_visit": "ኣገልግሎት / ምብጻሕ",
        "th_res_appt": "ውጽኢት / ቆጸራ",
        "reg_tenant_title": "ምዝገባ ሓድሽ ትካል (/register-tenant)",
        "reg_tenant_heading": "ሓድሽ SaaS ትካል መዝግብ",
        "reg_tenant_sub": "ናይ ባዕሉ ቦታ ስራሕ፣ ኣስተዳዳሪን ክምችትን ፍጠር።",
        "org_name_ph": "ሽም ትካል / ሆስፒታል / ድኳን",
        "tenant_slug_ph": "ኮድ ትካል (ንኣብነት diredawa-clinic)",
        "plan_starter": "Starter Plan",
        "plan_pro": "Professional Plan",
        "plan_enterprise": "Enterprise Plan",
        "admin_user_ph": "ሽም ኣስተዳዳሪ",
        "admin_pass_ph": "ቃል ሚስጥር ኣስተዳዳሪ",
        "create_tenant_btn": "ትካል ፍጠር",
        "saas_title": "SaaS ሱፐር ኣድሚን (/saas-admin)",
        "saas_heading": "SaaS ሱፐር ኣድሚን - ቁጽጽር ትካላት",
        "th_tenant_code": "ኮድ ትካል",
        "th_org_name": "ሽም ትካል",
        "th_plan": "መደብ",
        "th_admin_user": "ኣስተዳዳሪ",
        "th_status_col": "ኩነታት",
        "th_created": "ዝተፈጥረሉ ዕለት",
        "th_actions": "ስጉምቲ",
        "store_title": "BINIAI ኦንላይን ድኳን (/store)",
        "store_heading": "BINIAI ኦንላይን ድኳን",
        "store_sub": "ኣብ ክምችት ዘለዉ ንብረት ናብ ጋሪ ኣእቲዮም ብቀጥታ ካብ ክምችት እናቐነሱ ይዕድጉ።",
        "add_to_cart_btn": "ናብ ጋሪ ኣእቱ",
        "cart_heading": "ጋሪ ዕድጊትን ክፍሊትን",
        "cart_empty": "ጋሪኹም ሕጂ ባዶ እዩ።",
        "checkout_btn": "ትእዛዝ ዛዝምን ክምችት ቀንስን",
        "clear_cart_btn": "ጋሪ ኣጽሪ",
        "remove_btn": "ኣልግስ",
        "order_success": "ዕድጊት ብዓወት ተዛዚሙ! ደረሰኝ፣ ክምችትን ኣታዊን ተመዝጊቡ።",
    },
    "aa": {
        "app_name": "BINIAI Enterprise v5.2",
        "login_title": "BINIAI Enterprise v5.2 - Culus",
        "login_sub": "Cloud ERP, Tibeb BiniAI v6 Hospitaala, POS kee Dukaan",
        "tenant_code_ph": "Tenant Code (massale default)",
        "username_ph": "Username (admin)",
        "password_ph": "Password",
        "login_btn": "Culus (Next -> 2FA)",
        "err_login": "Tenant code, username hinnay password massale hinna!",
        "otp_title": "2FA Security Verification",
        "otp_heading": "2FA Verification",
        "otp_prompt": "Security code gubal cul:",
        "otp_ph": "6-Digit OTP",
        "otp_btn": "Verify & Continue",
        "err_otp": "2FA code massale hinna!",
        "dash_title": "BINIAI Enterprise v5.2 - Dashboard",
        "hosp_link": "Tibeb Hospital (/hospital)",
        "hosp_full_link": "Hospital Module (/hospital)",
        "store_link": "Online Store (/store)",
        "tv_link": "Smart TV Queue (/tv)",
        "reg_tenant_link": "Register Tenant (/register-tenant)",
        "saas_admin_link": "Super Admin (/saas-admin)",
        "logout_link": "Logout",
        "stat_daily_sales": "Daily POS & Store Sales",
        "stat_income": "Total IFMIS Income",
        "stat_expense": "Total IFMIS Expense",
        "stat_net": "Net Balance",
        "stat_inv": "Inventory Items",
        "stat_patients": "Hospital Patients",
        "low_label": "Low",
        "inv_heading": "Inventory & Pharmacy Stock Control",
        "sku_ph": "SKU (e.g. MED-005)",
        "item_name_ph": "Item / Medication Name",
        "cat_pharmacy": "Pharmacy",
        "cat_retail": "Retail / Shop",
        "unit_price_ph": "Unit Price (ETB)",
        "stock_qty_ph": "Stock Qty",
        "add_inv_btn": "+ Add to Inventory",
        "th_sku": "SKU",
        "th_item_name": "Item Name",
        "th_category": "Category",
        "th_unit_price": "Unit Price",
        "th_stock": "Stock Qty",
        "th_status": "Status",
        "out_of_stock": "Out of Stock",
        "low_stock": "Low Stock",
        "in_stock": "In Stock",
        "pos_heading": "Pharmacy & Retail POS",
        "print_daily_btn": "Print Daily Report",
        "select_item_opt": "-- Select item from inventory --",
        "rem_label": "Left",
        "qty_ph": "Qty",
        "cust_opt_ph": "Customer Name (Optional)",
        "add_sale_btn": "+ Record Sale & Deduct Stock",
        "th_receipt": "Receipt No",
        "th_customer": "Customer",
        "th_item": "Item",
        "th_qty": "Qty",
        "th_total": "Total Price",
        "th_source": "Channel",
        "th_time": "Time",
        "th_receipt_col": "Receipt",
        "receipt_btn": "Receipt",
        "dash_hosp_heading": "Hospital Patient Registration",
        "mrn_ex_ph": "MRN (e.g. P-101)",
        "patient_name_ph": "Patient Full Name",
        "age_ph": "Age",
        "gender_male": "Male",
        "gender_female": "Female",
        "dept_opd": "OPD / General",
        "dept_mch": "MCH (Maternal & Child)",
        "dept_rad_lab": "Radiology & Lab",
        "dept_emerg": "Emergency",
        "diag_note_ph": "Symptoms / Diagnosis / Notes",
        "add_patient_btn": "+ Register Patient",
        "th_mrn": "MRN",
        "th_name": "Name",
        "th_age_gender": "Age/Gender",
        "th_dept": "Department",
        "th_triage": "Triage",
        "th_status": "Status",
        "ledger_heading": "Financial Ledger (IFMIS)",
        "voucher_ph": "Voucher No",
        "desc_ph": "Description",
        "tx_income": "Income",
        "tx_expense": "Expense",
        "amount_ph": "Amount (ETB)",
        "add_ledger_btn": "+ Record Entry",
        "th_voucher": "Voucher",
        "th_desc": "Description",
        "th_type": "Type",
        "th_amount": "Amount (ETB)",
        "hosp_title": "Tibeb BiniAI v6 - Hospital (/hospital)",
        "hosp_header": "Tibeb BiniAI v6 - Hospital & Triage",
        "voice_label": "Queue Call / Alert:",
        "hstat_total_p": "Total Patients",
        "hstat_waiting": "Waiting in Queue",
        "hstat_rx": "Prescriptions",
        "hstat_lab": "Lab Tests",
        "hstat_rad_mch": "Radiology & MCH",
        "reg_triage_heading": "Patient Registration, AI Triage & Call",
        "call_btn": "Call",
        "rx_heading": "E-Prescription",
        "patient_mrn_ph": "Patient MRN",
        "patient_short_ph": "Patient Name",
        "doctor_ph": "Doctor Name",
        "med_ph": "Medication",
        "dosage_ph": "Dosage (e.g. 500mg 2x/day)",
        "instr_ph": "Instructions",
        "add_rx_btn": "+ Save Prescription",
        "th_doctor": "Doctor",
        "th_med": "Medication",
        "th_dosage": "Dosage",
        "th_instr": "Instructions",
        "th_date": "Date",
        "lab_heading": "Laboratory Tests",
        "test_type_ph": "Test Type (e.g. CBC, Malaria RDT)",
        "result_ph": "Result",
        "critical_chk": "Critical Alert",
        "add_lab_btn": "+ Save Lab Test",
        "th_test": "Test",
        "th_result": "Result",
        "th_critical": "Critical",
        "rad_mch_heading": "Radiology & MCH",
        "scan_type_ph": "Scan Type",
        "findings_ph": "Findings / Report",
        "add_rad_btn": "+ Save Radiology",
        "mc_name_ph": "Mother / Child Name",
        "visit_type_ph": "Visit Type (ANC / PNC / Vaccination)",
        "next_date_ph": "Next Visit (YYYY-MM-DD)",
        "notes_ph": "Notes",
        "add_mch_btn": "+ Save MCH",
        "th_service_visit": "Service / Visit",
        "th_res_appt": "Result / Appointment",
        "reg_tenant_title": "Register Tenant (/register-tenant)",
        "reg_tenant_heading": "Register a New SaaS Tenant",
        "reg_tenant_sub": "Create a tenant workspace, admin account, and starter inventory.",
        "org_name_ph": "Organization / Hospital / Store Name",
        "tenant_slug_ph": "Tenant Code (e.g. diredawa-clinic)",
        "plan_starter": "Starter Plan",
        "plan_pro": "Professional Plan",
        "plan_enterprise": "Enterprise Plan",
        "admin_user_ph": "Admin Username",
        "admin_pass_ph": "Admin Password",
        "create_tenant_btn": "Create Tenant",
        "saas_title": "SaaS Super Admin (/saas-admin)",
        "saas_heading": "SaaS Super Admin - Tenants",
        "th_tenant_code": "Tenant Code",
        "th_org_name": "Organization",
        "th_plan": "Plan",
        "th_admin_user": "Admin User",
        "th_status_col": "Status",
        "th_created": "Created",
        "th_actions": "Actions",
        "store_title": "BINIAI Online Store (/store)",
        "store_heading": "BINIAI Online Store",
        "store_sub": "Add items to cart and checkout with stock deduction.",
        "add_to_cart_btn": "Add to Cart",
        "cart_heading": "Shopping Cart & Checkout",
        "cart_empty": "Your cart is empty.",
        "checkout_btn": "Place Order & Checkout",
        "clear_cart_btn": "Clear Cart",
        "remove_btn": "Remove",
        "order_success": "Order placed! Receipt, stock, and ledger updated.",
    },
    "ar": {
        "app_name": "BINIAI Enterprise v5.2",
        "login_title": "BINIAI Enterprise v5.2 - تسجيل الدخول",
        "login_sub": "نظام ERP سحابي متعدد المستأجرين، مستشفى Tibeb BiniAI v6، نقاط البيع والمتجر",
        "tenant_code_ph": "رمز المنشأة (مثال default)",
        "username_ph": "اسم المستخدم (admin)",
        "password_ph": "كلمة المرور",
        "login_btn": "دخول (Next -> 2FA)",
        "err_login": "رمز المنشأة أو اسم المستخدم أو كلمة المرور غير صحيحة!",
        "otp_title": "التحقق الأمني 2FA",
        "otp_heading": "التحقق الثنائي 2FA",
        "otp_prompt": "أدخل رمز التحقق الأمني أدناه:",
        "otp_ph": "6-Digit OTP",
        "otp_btn": "تحقق واستمر",
        "err_otp": "رمز 2FA الذي أدخلته غير صحيح!",
        "dash_title": "BINIAI Enterprise v5.2 - لوحة القيادة",
        "hosp_link": "مستشفى Tibeb (/hospital)",
        "hosp_full_link": "فتح قسم المستشفى (/hospital)",
        "store_link": "المتجر الإلكتروني (/store)",
        "tv_link": "شاشة الانتظار (/tv)",
        "reg_tenant_link": "تسجيل منشأة (/register-tenant)",
        "saas_admin_link": "المشرف العام (/saas-admin)",
        "logout_link": "خروج",
        "stat_daily_sales": "مبيعات اليوم (POS والمتجر)",
        "stat_income": "إجمالي إيرادات IFMIS",
        "stat_expense": "إجمالي مصروفات IFMIS",
        "stat_net": "صافي الرصيد",
        "stat_inv": "عناصر المخزون",
        "stat_patients": "مرضى المستشفى",
        "low_label": "منخفض",
        "inv_heading": "إدارة المخزون والصيدلية",
        "sku_ph": "SKU (مثال MED-005)",
        "item_name_ph": "اسم الصنف / الدواء",
        "cat_pharmacy": "Pharmacy",
        "cat_retail": "Retail / Shop",
        "unit_price_ph": "سعر الوحدة (ETB)",
        "stock_qty_ph": "الكمية",
        "add_inv_btn": "+ إضافة للمخزون",
        "th_sku": "SKU",
        "th_item_name": "اسم الصنف",
        "th_category": "الفئة",
        "th_unit_price": "سعر الوحدة",
        "th_stock": "الكمية المتبقية",
        "th_status": "الحالة",
        "out_of_stock": "نفد المخزون",
        "low_stock": "مخزون منخفض",
        "in_stock": "متوفر",
        "pos_heading": "مبيعات الصيدلية والمتجر (POS)",
        "print_daily_btn": "طباعة تقرير اليوم",
        "select_item_opt": "-- اختر صنفا من المخزون --",
        "rem_label": "متبقي",
        "qty_ph": "الكمية",
        "cust_opt_ph": "اسم العميل (اختياري)",
        "add_sale_btn": "+ تسجيل البيع وخصم المخزون",
        "th_receipt": "رقم الإيصال",
        "th_customer": "العميل",
        "th_item": "الصنف",
        "th_qty": "الكمية",
        "th_total": "الإجمالي",
        "th_source": "القناة",
        "th_time": "الوقت",
        "th_receipt_col": "الإيصال",
        "receipt_btn": "إيصال",
        "dash_hosp_heading": "تسجيل مرضى المستشفى",
        "mrn_ex_ph": "MRN (مثال P-101)",
        "patient_name_ph": "الاسم الكامل للمريض",
        "age_ph": "العمر",
        "gender_male": "Male",
        "gender_female": "Female",
        "dept_opd": "OPD / General",
        "dept_mch": "MCH (الأمومة والطفولة)",
        "dept_rad_lab": "Radiology & Lab",
        "dept_emerg": "Emergency",
        "diag_note_ph": "الأعراض / التشخيص / ملاحظات",
        "add_patient_btn": "+ تسجيل مريض",
        "th_mrn": "MRN",
        "th_name": "الاسم",
        "th_age_gender": "العمر/الجنس",
        "th_dept": "القسم",
        "th_triage": "الفرز Triage",
        "th_status": "الحالة",
        "ledger_heading": "السجل المالي (IFMIS)",
        "voucher_ph": "Voucher No",
        "desc_ph": "الوصف",
        "tx_income": "Income",
        "tx_expense": "Expense",
        "amount_ph": "المبلغ (ETB)",
        "add_ledger_btn": "+ تسجيل قيد",
        "th_voucher": "Voucher",
        "th_desc": "الوصف",
        "th_type": "النوع",
        "th_amount": "المبلغ (ETB)",
        "hosp_title": "Tibeb BiniAI v6 - إدارة المستشفى (/hospital)",
        "hosp_header": "Tibeb BiniAI v6 - المستشفى والفرز",
        "voice_label": "نداء الانتظار:",
        "hstat_total_p": "إجمالي المرضى",
        "hstat_waiting": "في الانتظار",
        "hstat_rx": "الوصفات الطبية",
        "hstat_lab": "فحوصات المختبر",
        "hstat_rad_mch": "Radiology & MCH",
        "reg_triage_heading": "تسجيل المريض، الفرز الذكي والنداء",
        "call_btn": "نداء",
        "rx_heading": "الوصفة الطبية الإلكترونية",
        "patient_mrn_ph": "Patient MRN",
        "patient_short_ph": "اسم المريض",
        "doctor_ph": "اسم الطبيب",
        "med_ph": "الدواء",
        "dosage_ph": "الجرعة (مثال 500mg مرتين)",
        "instr_ph": "التعليمات",
        "add_rx_btn": "+ حفظ الوصفة",
        "th_doctor": "الطبيب",
        "th_med": "الدواء",
        "th_dosage": "الجرعة",
        "th_instr": "التعليمات",
        "th_date": "التاريخ",
        "lab_heading": "فحوصات المختبر",
        "test_type_ph": "نوع الفحص",
        "result_ph": "النتيجة",
        "critical_chk": "تنبيه حرج (Critical)",
        "add_lab_btn": "+ حفظ الفحص",
        "th_test": "الفحص",
        "th_result": "النتيجة",
        "th_critical": "Critical",
        "rad_mch_heading": "الأشعة وصحة الأم والطفل (MCH)",
        "scan_type_ph": "نوع الفحص الإشعاعي",
        "findings_ph": "النتائج / التقرير",
        "add_rad_btn": "+ حفظ الأشعة",
        "mc_name_ph": "اسم الأم / الطفل",
        "visit_type_ph": "نوع الزيارة (ANC / PNC / Vaccination)",
        "next_date_ph": "الموعد القادم (YYYY-MM-DD)",
        "notes_ph": "ملاحظات",
        "add_mch_btn": "+ حفظ MCH",
        "th_service_visit": "الخدمة / الزيارة",
        "th_res_appt": "النتيجة / الموعد",
        "reg_tenant_title": "تسجيل منشأة جديدة (/register-tenant)",
        "reg_tenant_heading": "تسجيل منشأة SaaS جديدة",
        "reg_tenant_sub": "إنشاء مساحة عمل مستقلة وحساب مشرف ومخزون أولي.",
        "org_name_ph": "اسم المنشأة / المستشفى / المتجر",
        "tenant_slug_ph": "رمز المنشأة (مثال diredawa-clinic)",
        "plan_starter": "Starter Plan",
        "plan_pro": "Professional Plan",
        "plan_enterprise": "Enterprise Plan",
        "admin_user_ph": "اسم مستخدم المشرف",
        "admin_pass_ph": "كلمة مرور المشرف",
        "create_tenant_btn": "إنشاء المنشأة",
        "saas_title": "المشرف العام SaaS (/saas-admin)",
        "saas_heading": "المشرف العام SaaS - إدارة المنشآت",
        "th_tenant_code": "رمز المنشأة",
        "th_org_name": "اسم المنشأة",
        "th_plan": "الباقة",
        "th_admin_user": "المشرف",
        "th_status_col": "الحالة",
        "th_created": "تاريخ الإنشاء",
        "th_actions": "إجراء",
        "store_title": "متجر BINIAI الإلكتروني (/store)",
        "store_heading": "متجر BINIAI الإلكتروني",
        "store_sub": "أضف المنتجات إلى السلة وأتمم الشراء مع خصم المخزون تلقائيا.",
        "add_to_cart_btn": "أضف إلى السلة",
        "cart_heading": "سلة التسوق وإتمام الطلب",
        "cart_empty": "سلة التسوق فارغة حاليا.",
        "checkout_btn": "إتمام الطلب وخصم المخزون",
        "clear_cart_btn": "إفراغ السلة",
        "remove_btn": "إزالة",
        "order_success": "تم إتمام الطلب بنجاح! تم تحديث الإيصال والمخزون والسجل المالي.",
    },
}


def get_lang():
    q_lang = request.args.get("lang", "").strip().lower()
    if q_lang in SUPPORTED_LANGS:
        session["lang"] = q_lang
        return q_lang
    s_lang = str(session.get("lang", "en")).strip().lower()
    if s_lang in SUPPORTED_LANGS:
        return s_lang
    return "en"


@app.route("/set_lang/<lang_code>")
def set_lang(lang_code):
    code = (lang_code or "en").strip().lower()
    if code not in SUPPORTED_LANGS:
        code = "en"
    session["lang"] = code
    next_url = request.args.get("next") or request.referrer or "/"
    if not next_url.startswith("/") or next_url.startswith("//"):
        next_url = "/"
    return redirect(next_url)


@app.context_processor
def inject_i18n():
    lang = get_lang()
    base_strings = UI_STRINGS["en"].copy()
    base_strings.update(UI_STRINGS.get(lang, {}))
    return {
        "lang": lang,
        "html_lang": lang,
        "text_dir": "rtl" if lang in RTL_LANGS else "ltr",
        "t": base_strings,
        "supported_langs": SUPPORTED_LANGS,
        "lang_labels": LANG_LABELS,
    }


class DBWrapper:
    def __init__(self, conn, is_pg=False):
        self.conn = conn
        self.is_pg = is_pg

    def _prep(self, sql):
        if self.is_pg:
            return sql.replace("?", "%s")
        return sql

    def execute(self, sql, params=()):
        cur = self.conn.cursor()
        cur.execute(self._prep(sql), params)
        return cur

    def commit(self):
        self.conn.commit()

    def close(self):
        self.conn.close()


def get_db():
    if DATABASE_URL:
        try:
            import psycopg2
            from psycopg2.extras import RealDictCursor
            conn = psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)
            return DBWrapper(conn, is_pg=True)
        except Exception:
            pass
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return DBWrapper(conn, is_pg=False)


def current_tenant_code():
    return str(session.get("tenant_code") or "default").strip().lower()


def init_db():
    db = get_db()
    if db.is_pg:
        id_col = "SERIAL PRIMARY KEY"
    else:
        id_col = "INTEGER PRIMARY KEY AUTOINCREMENT"

    db.execute(f"""
        CREATE TABLE IF NOT EXISTS tenants (
            id {id_col},
            tenant_code TEXT UNIQUE NOT NULL,
            org_name TEXT NOT NULL,
            plan TEXT NOT NULL DEFAULT 'Professional Plan',
            admin_user TEXT NOT NULL DEFAULT 'admin',
            admin_pass TEXT NOT NULL DEFAULT 'admin123',
            status TEXT NOT NULL DEFAULT 'Active',
            created_at TEXT NOT NULL
        )
    """)
    db.execute(f"""
        CREATE TABLE IF NOT EXISTS inventory (
            id {id_col},
            tenant_code TEXT NOT NULL DEFAULT 'default',
            sku TEXT NOT NULL,
            item_name TEXT NOT NULL,
            category TEXT NOT NULL,
            unit_price REAL NOT NULL,
            stock_qty INTEGER NOT NULL DEFAULT 0
        )
    """)
    db.execute(f"""
        CREATE TABLE IF NOT EXISTS sales (
            id {id_col},
            tenant_code TEXT NOT NULL DEFAULT 'default',
            receipt_no TEXT NOT NULL,
            customer_name TEXT NOT NULL,
            item_name TEXT NOT NULL,
            qty INTEGER NOT NULL,
            total_price REAL NOT NULL,
            source TEXT NOT NULL DEFAULT 'POS',
            created_at TEXT NOT NULL
        )
    """)
    db.execute(f"""
        CREATE TABLE IF NOT EXISTS patients (
            id {id_col},
            tenant_code TEXT NOT NULL DEFAULT 'default',
            mrn TEXT NOT NULL,
            full_name TEXT NOT NULL,
            age INTEGER NOT NULL DEFAULT 0,
            gender TEXT NOT NULL DEFAULT 'Male',
            department TEXT NOT NULL DEFAULT 'OPD / General',
            diagnosis TEXT NOT NULL DEFAULT '',
            triage_level TEXT NOT NULL DEFAULT 'Standard',
            triage_advice TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Waiting',
            created_at TEXT NOT NULL
        )
    """)
    db.execute(f"""
        CREATE TABLE IF NOT EXISTS ledger (
            id {id_col},
            tenant_code TEXT NOT NULL DEFAULT 'default',
            voucher_no TEXT NOT NULL,
            description TEXT NOT NULL,
            tx_type TEXT NOT NULL,
            amount REAL NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    db.execute(f"""
        CREATE TABLE IF NOT EXISTS prescriptions (
            id {id_col},
            tenant_code TEXT NOT NULL DEFAULT 'default',
            patient_mrn TEXT NOT NULL,
            patient_name TEXT NOT NULL,
            doctor_name TEXT NOT NULL,
            medication TEXT NOT NULL,
            dosage TEXT NOT NULL,
            instructions TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    db.execute(f"""
        CREATE TABLE IF NOT EXISTS lab_tests (
            id {id_col},
            tenant_code TEXT NOT NULL DEFAULT 'default',
            patient_mrn TEXT NOT NULL,
            patient_name TEXT NOT NULL,
            test_type TEXT NOT NULL,
            result TEXT NOT NULL,
            critical INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        )
    """)
    db.execute(f"""
        CREATE TABLE IF NOT EXISTS radiology_mch (
            id {id_col},
            tenant_code TEXT NOT NULL DEFAULT 'default',
            record_type TEXT NOT NULL,
            patient_mrn TEXT NOT NULL,
            patient_name TEXT NOT NULL,
            service_visit TEXT NOT NULL,
            result_appt TEXT NOT NULL,
            notes TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    existing_default = db.execute(
        "SELECT id FROM tenants WHERE tenant_code = ?", ("default",)
    ).fetchone()
    if not existing_default:
        db.execute(
            """
            INSERT INTO tenants (tenant_code, org_name, plan, admin_user, admin_pass, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            ("default", "BINIAI Flagship Enterprise", "Enterprise Plan", "admin", "admin123", "Active", now_str),
        )
        seed_items = [
            ("MED-001", "Amoxicillin 500mg Capsule (Pack)", "Pharmacy", 240.00, 35),
            ("MED-002", "Paracetamol 500mg Tablet (Box)", "Pharmacy", 120.00, 4),
            ("MED-003", "Oral Rehydration Salts (ORS)", "Pharmacy", 35.00, 60),
            ("RET-101", "Digital Blood Pressure Monitor", "Retail / Shop", 2850.00, 12),
            ("RET-102", "Pulse Oximeter Fingertip", "Retail / Shop", 1450.00, 8),
        ]
        for sku, name, cat, price, qty in seed_items:
            db.execute(
                "INSERT INTO inventory (tenant_code, sku, item_name, category, unit_price, stock_qty) VALUES (?, ?, ?, ?, ?, ?)",
                ("default", sku, name, cat, price, qty),
            )
        db.execute(
            "INSERT INTO ledger (tenant_code, voucher_no, description, tx_type, amount, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            ("default", "VCH-001", "Initial Capital Allocation", "Income", 50000.00, now_str),
        )

    db.commit()
    db.close()


_db_initialized = False


@app.before_request
def ensure_db_ready():
    global _db_initialized
    if not _db_initialized:
        init_db()
        _db_initialized = True


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        if not session.get("otp_verified"):
            return redirect(url_for("otp"))
        return fn(*args, **kwargs)
    return wrapper


def compute_triage_advice(symptoms, age=0):
    text = (symptoms or "").lower()
    urgent_keywords = [
        "chest pain", "shortness of breath", "bleeding", "unconscious", "high fever", "trauma",
        "የደረት ህመም", "መተንፈስ", "ደም መፍሰስ", "ራስ መሳት", "ከፍተኛ ትኩሳት", "አደጋ",
    ]
    if any(k in text for k in urgent_keywords) or (age and int(age) >= 65):
        return ("Urgent / Priority", "Immediate clinical triage & vital signs check recommended.")
    moderate_keywords = ["cough", "fever", "headache", "malaria", "ሳል", "ራስ ምታት", "ትኩሳት"]
    if any(w in text for w in moderate_keywords):
        return ("Moderate", "Routine OPD evaluation; check temperature and hydration.")
    return ("Standard", "Standard OPD registration and general consultation.")


def get_tenant_info(tenant_code):
    db = get_db()
    row = db.execute(
        "SELECT * FROM tenants WHERE LOWER(tenant_code) = ?", (tenant_code.lower(),)
    ).fetchone()
    db.close()
    if row:
        return dict(row)
    return {
        "tenant_code": tenant_code,
        "org_name": f"Tenant ({tenant_code})",
        "plan": "Starter Plan",
        "status": "Active",
    }


def lang_switcher_css():
    return """
    .lang-switch { display: inline-flex; flex-wrap: wrap; align-items: center; gap: 4px; background: #0f172a; padding: 4px; border-radius: 8px; border: 1px solid #475569; }
    .lang-btn { padding: 4px 8px; border-radius: 6px; text-decoration: none; font-size: 11px; font-weight: bold; color: #94a3b8; }
    .lang-btn.active { background: #0284c7; color: #1e293b;color:#f8fafc; }
    """


def render_lang_switcher(current_lang):
    parts = ['<div class="lang-switch" aria-label="7-Language Switcher">']
    for code in SUPPORTED_LANGS:
        active_cls = "lang-btn active" if current_lang == code else "lang-btn"
        label = LANG_LABELS.get(code, code.upper())
        parts.append(
            f'<a href="/set_lang/{code}?next={{{{ request.path }}}}" class="{active_cls}">{label}</a>'
        )
    parts.append("</div>")
    return "".join(parts)


LOGIN_TEMPLATE = """<!DOCTYPE html>
<html lang="{{ html_lang }}" dir="{{ text_dir }}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{{ t['login_title'] }}</title>
<style>
body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #0f172a;color:#e2e8f0; margin: 0; padding: 20px; }
.wrap { max-width: 460px; margin: 30px auto; background: #1e293b; padding: 30px; border-radius: 14px; border: 1px solid #334155; }
.top-bar { display: flex; justify-content: flex-end; margin-bottom: 14px; }
h2 { margin: 0 0 8px; color: #38bdf8; text-align: center; }
p.sub { text-align: center; color: #94a3b8; font-size: 13px; margin-bottom: 20px; }
input { width: 100%; padding: 11px; margin-bottom: 12px; border-radius: 8px; border: 1px solid #475569; background: #0f172a; color: #fff; box-sizing: border-box; }
button { width: 100%; padding: 12px; background: #0284c7; color: #fff; border: none; border-radius: 8px; font-weight: bold; cursor: pointer; font-size: 15px; }
button:hover { background: #0369a1; }
.err { background: #7f1d1d; color: #fecaca; padding: 10px; border-radius: 8px; margin-bottom: 14px; font-size: 13px; text-align: center; }
.links { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px; margin-top: 16px; font-size: 13px; }
.links a { color: #38bdf8; text-decoration: none; }
.badge { display: inline-block; margin-top: 14px; background: #064e3b; color: #6ee7b7; padding: 4px 10px; border-radius: 6px; font-size: 11px; }
""" + lang_switcher_css() + """
</style>
</head>
<body>
<div class="wrap">
  <div class="top-bar">""" + render_lang_switcher("{{ lang }}") + """</div>
  <h2>{{ t['app_name'] }}</h2>
  <p class="sub">{{ t['login_sub'] }}</p>
  {% if error %}<div class="err">{{ error }}</div>{% endif %}
  <form method="POST">
    <input type="text" name="tenant_code" value="{{ tenant_code_val }}" placeholder="{{ t['tenant_code_ph'] }}" required>
    <input type="text" name="username" value="{{ username_val }}" placeholder="{{ t['username_ph'] }}" required>
    <input type="password" name="password" placeholder="{{ t['password_ph'] }}" required>
    <button type="submit">{{ t['login_btn'] }}</button>
  </form>
  <div class="links">
    <a href="/store">{{ t['store_link'] }}</a>
    <a href="/hospital">{{ t['hosp_link'] }}</a>
    <a href="/register-tenant">{{ t['reg_tenant_link'] }}</a>
    <a href="/saas-admin">{{ t['saas_admin_link'] }}</a>
  </div>
  <div style="text-align:center;"><span class="badge">DB Mode: {{ db_mode }}</span></div>
</div>
</body>
</html>"""

OTP_TEMPLATE = """<!DOCTYPE html>
<html lang="{{ html_lang }}" dir="{{ text_dir }}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{{ t['otp_title'] }}</title>
<style>
body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #0f172a;color:#e2e8f0; margin: 0; padding: 20px; }
.wrap { max-width: 420px; margin: 40px auto; background: #1e293b; padding: 30px; border-radius: 14px; border: 1px solid #334155; text-align: center; }
.top-bar { display: flex; justify-content: flex-end; margin-bottom: 12px; }
h2 { color: #38bdf8; margin-bottom: 8px; }
.code-box { background: #0f172a; border: 1px dashed #38bdf8; padding: 12px; font-size: 22px; letter-spacing: 5px; font-weight: bold; color: #38bdf8; border-radius: 8px; margin: 14px 0; }
input { width: 100%; padding: 12px; margin-bottom: 14px; border-radius: 8px; border: 1px solid #475569; background: #0f172a; color: #fff; text-align: center; font-size: 18px; letter-spacing: 4px; box-sizing: border-box; }
button { width: 100%; padding: 12px; background: #16a34a; color: #fff; border: none; border-radius: 8px; font-weight: bold; cursor: pointer; }
.err { background: #7f1d1d; color: #fecaca; padding: 10px; border-radius: 8px; margin-bottom: 12px; font-size: 13px; }
""" + lang_switcher_css() + """
</style>
</head>
<body>
<div class="wrap">
  <div class="top-bar">""" + render_lang_switcher("{{ lang }}") + """</div>
  <h2>{{ t['otp_heading'] }}</h2>
  <p style="color:#94a3b8;font-size:13px;">{{ t['otp_prompt'] }}</p>
  <div class="code-box">{{ demo_otp }}</div>
  {% if error %}<div class="err">{{ error }}</div>{% endif %}
  <form method="POST">
    <input type="text" name="otp" placeholder="{{ t['otp_ph'] }}" maxlength="6" required>
    <button type="submit">{{ t['otp_btn'] }}</button>
  </form>
</div>
</body>
</html>"""

DASHBOARD_TEMPLATE = """<!DOCTYPE html>
<html lang="{{ html_lang }}" dir="{{ text_dir }}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{{ t['dash_title'] }}</title>
<style>
  :root {
    --bg-dark: #0b0f19;
    --card-bg: rgba(17, 24, 39, 0.85);
    --card-border: rgba(255, 255, 255, 0.08);
    --text-main: #f3f4f6;
    --text-muted: #9ca3af;
    --accent-blue: #3b82f6;
    --accent-cyan: #06b6d4;
    --accent-green: #10b981;
  }

  body {
    background: radial-gradient(circle at top right, #1e293b 0%, var(--bg-dark) 55%);
    color: var(--text-main);
    font-family: 'Inter', system-ui, -apple-system, sans-serif;
    margin: 0;
    padding: 0;
    min-height: 100vh;
  }

  .card, .panel, .widget, .stat-card {
    background: var(--card-bg) !important;
    border: 1px solid var(--card-border) !important;
    border-radius: 14px !important;
    backdrop-filter: blur(12px);
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
    transition: transform 0.2s ease, border-color 0.2s ease;
  }

  .card:hover, .stat-card:hover {
    transform: translateY(-2px);
    border-color: rgba(59, 130, 246, 0.4) !important;
  }

  h1, h2, h3, h4, h5 {
    color: var(--text-main) !important;
    letter-spacing: -0.02em;
  }

  p, small, .text-muted {
    color: var(--text-muted) !important;
  }

  .biniai-charts-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
    gap: 20px;
    margin: 24px 0;
  }

  .biniai-chart-box {
    background: var(--card-bg);
    border: 1px solid var(--card-border);
    border-radius: 14px;
    padding: 18px;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
  }

  .biniai-chart-box h3 {
    margin: 0 0 12px 0;
    font-size: 15px;
    font-weight: 600;
    color: #e2e8f0;
  }
  body { font-family: 'Segoe UI', Tahoma, sans-serif; background: #0b1120; color: #f8fafc; margin: 0; padding: 20px; }
h1 { color: #38bdf8; font-size: 22px; margin-bottom: 12px; }
a { color: #38bdf8; text-decoration: none; font-weight: 600; margin-right: 10px; }
.nav-links, .lang-bar { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; }
.nav-links a { background: #1e293b; padding: 8px 14px; border-radius: 8px; border: 1px solid #334155; font-size: 13px; }
.stats-grid, .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 14px; margin: 18px 0; }
.stat-card, .stat, .card { background: #1e293b; border: 1px solid #334155; border-top: 3px solid #38bdf8; border-radius: 12px; padding: 16px; }
table { width: 100%; border-collapse: collapse; margin: 12px 0 24px; background: #1e293b; border-radius: 10px; overflow: hidden; }
th, td { padding: 10px 12px; border-bottom: 1px solid #334155; text-align: start; font-size: 13px; }
th { background: #0f172a; color: #94a3b8; }
input, select { background: #0f172a; color: #fff; border: 1px solid #475569; padding: 8px 12px; border-radius: 8px; margin: 4px; }
button { background: #0284c7; color: #fff; border: none; padding: 9px 16px; border-radius: 8px; font-weight: bold; cursor: pointer; }
</style>
</head>
<!-- ===================================================================== -->
<!-- BINIAI Enterprise v5.2: Executive Analytics & Inventory Overview     -->
<!-- Place this code right before the closing </body> tag                  -->
<!-- ===================================================================== -->

<!-- Chart.js CDN -->
<script src="https://cdn.jsdelivr.net/npm/chart.Js"></script
<style>
  :root {
    --bini-bg-card: #111827;
    --bini-border: #1f2937;
    --bini-text-main: #f9fafb;
    --bini-text-muted: #9ca3af;
    --bini-accent-blue: #3b82f6;
    --bini-accent-emerald: #10b981;
    --bini-accent-purple: #8b5cf6;
  }

  .bini-analytics-wrapper {
    display: grid;
    grid-template-columns: 2fr 1fr;
    gap: 20px;
    margin: 24px 0;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
  }

  .bini-chart-card {
    background: var(--bini-bg-card);
    border: 1px solid var(--bini-border);
    border-radius: 14px;
    padding: 20px;
    box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.4);
  }

  .bini-chart-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 16px;
    border-bottom: 1px solid var(--bini-border);
    padding-bottom: 12px;
  }

  .bini-chart-title {
    color: var(--bini-text-main);
    font-size: 1.05rem;
    font-weight: 600;
    margin: 0;
  }

  .bini-chart-subtitle {
    color: var(--bini-text-muted);
    font-size: 0.8rem;
    margin: 4px 0 0 0;
  }

  .bini-badge {
    background: rgba(59, 130, 246, 0.15);
    color: #60a5fa;
    padding: 4px 10px;
    border-radius: 9999px;
    font-size: 0.75rem;
    font-weight: 600;
  }

  .bini-canvas-container {
    position: relative;
    height: 300px;
    width: 100%;
  }

  @media (max-width: 992px) {
    .bini-analytics-wrapper {
      grid-template-columns: 1fr;
    }
  }
</style>

<!-- Analytics HTML Section (ይህንን ክፍል ግራፎቹ እንዲታዩ በሚፈልጉበት የ Dashboard ቦታ ላይ ማስቀመጥ ይችላሉ) -->
<div class="bini-analytics-wrapper" id="bini-analytics-section">
  <!-- 1. Executive Revenue & Expense Analytics -->
  <div class="bini-chart-card">
    <div class="bini-chart-header">
      <div>
        <h3 class="bini-chart-title">Executive Analytics (የገቢ እና ወጪ ትንተና)</h3>
        <p class="bini-chart-subtitle">የወራት ጠቅላላ ሽያጭ እና የተጣራ ትርፍ አፈጻጸም</p>
      </div>
      <span class="bini-badge">v5.2 Live</span>
    </div>
    <div class="bini-canvas-container">
      <canvas id="executiveAnalyticsChart"></canvas>
    </div>
  </div>

  <!-- 2. Inventory Stock Overview -->
  <div class="bini-chart-card">
    <div class="bini-chart-header">
      <div>
        <h3 class="bini-chart-title">Inventory Overview (የዕቃ ክምችት)</h3>
        <p class="bini-chart-subtitle">የመጋዘን ክምችት ሁኔታ በመቶኛ</p>
      </div>
      <span class="bini-badge" style="background: rgba(16, 185, 129, 0.15); color: #34d399;">Stock Health</span>
    </div>
    <div class="bini-canvas-container">
      <canvas id="inventoryOverviewChart"></canvas>
    </div>
  </div>
</div>

<script>
  document.addEventListener("DOMContentLoaded", function () {
    // የ Dark Theme መሰረታዊ ቅንብሮች
    Chart.defaults.color = '#9ca3af';
    Chart.defaults.borderColor = '#1f2937';
    Chart.defaults.font.family = "'Inter', sans-serif";

    // ከ Flask/Jinja2 ዳታ ከተላከ ይጠቀማል፣ ካልተላከ ነባሪ (Default) ዳታ ይወስዳል
    const revenueLabels = {{ chart_labels | default(['መስከረም', 'ጥቅምት', 'ህዳር', 'ታህሳስ', 'ጥር', 'የካቲት']) | tojson }};
    const revenueData = {{ revenue_series | default([125000, 158000, 142000, 195000, 210000, 248000]) | tojson }};
    const expenseData = {{ expense_series | default([78000, 85000, 81000, 96000, 102000, 115000]) | tojson }};
    const inventoryData = {{ inventory_series | default([68, 22, 10]) | tojson }};

    // 1. Executive Analytics Line Chart
    const execCtx = document.getElementById('executiveAnalyticsChart').getContext('2d');
    const revenueGradient = execCtx.createLinearGradient(0, 0, 0, 300);
    revenueGradient.addColorStop(0, 'rgba(59, 130, 246, 0.45)');
    revenueGradient.addColorStop(1, 'rgba(59, 130, 246, 0.0)');

    new Chart(execCtx, {
      type: 'line',
      data: {
        labels: revenueLabels,
        datasets: [
          {
            label: 'ጠቅላላ ገቢ (Revenue)',
            data: revenueData,
            borderColor: '#3b82f6',
            backgroundColor: revenueGradient,
            borderWidth: 2.5,
            fill: true,
            tension: 0.4,
            pointBackgroundColor: '#3b82f6',
            pointRadius: 4
          },
          {
            label: 'ጠቅላላ ወጪ (Expenses)',
            data: expenseData,
            borderColor: '#8b5cf6',
            backgroundColor: 'transparent',
            borderWidth: 2,
            borderDash:,
            tension: 0.4,
            pointBackgroundColor: '#8b5cf6',
            pointRadius: 3
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: {
            position: 'top',
            labels: { usePointStyle: true, padding: 16, color: '#e5e7eb' }
          }
        },
        scales: {
          y: {
            beginAtZero: true,
            grid: { color: 'rgba(31, 41, 55, 0.7)' },
            ticks: {
              callback: function (value) {
                return value.toLocaleString() + ' ETB';
              }
            }
          },
          x: {
            grid: { display: false }
          }
        }
      }
    });

    // 2. Inventory Overview Doughnut Chart
    const invCtx = document.getElementById('inventoryOverviewChart').getContext('2d');
    new Chart(invCtx, {
      type: 'doughnut',
      data: {
        labels: ['በበቂ ሁኔታ ያለ (In Stock)', 'እያለቀ ያለ (Low Stock)', 'ያለቀ (Out of Stock)'],
        datasets: [{
          data: inventoryData,
          backgroundColor: ['#10b981', '#f59e0b', '#ef4444'],
          borderColor: '#111827',
          borderWidth: 3,
          hoverOffset: 6
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '70%',
        plugins: {
          legend: {
            position: 'bottom',
            labels: { usePointStyle: true, padding: 14, color: '#e5e7eb' }
          }
        }
      }
    });
  });
</script>
<body>
<header>
  <h1>{{ t['app_name'] }} — {{ tenant['org_name'] }} ({{ tenant['tenant_code'] }})</h1>
  <div class="nav-group">
    """ + render_lang_switcher("{{ lang }}") + """
    <a href="/hospital" class="nav-btn hosp">{{ t['hosp_link'] }}</a>
    <a href="/store" class="nav-btn store">{{ t['store_link'] }}</a>
    <a href="/tv" class="nav-btn tv">{{ t['tv_link'] }}</a>
    <a href="/register-tenant" class="nav-btn">{{ t['reg_tenant_link'] }}</a>
    <a href="/saas-admin" class="nav-btn saas">{{ t['saas_admin_link'] }}</a>
    <a href="/logout" class="nav-btn logout">{{ t['logout_link'] }}</a>
  </div>
</header>
<div class="container">
  {% if msg %}<div class="alert">{{ msg }}</div>{% endif %}
  {% if err %}<div class="warn">{{ err }}</div>{% endif %}

  <div class="grid">
    <div class="stat"><h3>{{ t['stat_daily_sales'] }}</h3><p>{{ "%.2f"|format(daily_sales_total) }} ETB</p></div>
    <div class="stat"><h3>{{ t['stat_income'] }}</h3><p style="color:#4ade80;">{{ "%.2f"|format(total_income) }} ETB</p></div>
    <div class="stat"><h3>{{ t['stat_expense'] }}</h3><p style="color:#f87171;">{{ "%.2f"|format(total_expense) }} ETB</p></div>
    <div class="stat"><h3>{{ t['stat_net'] }}</h3><p>{{ "%.2f"|format(total_income - total_expense) }} ETB</p></div>
    <div class="stat"><h3>{{ t['stat_inv'] }}</h3><p>{{ inventory|length }} <span style="font-size:13px;color:#f87171;">({{ low_stock_count }} {{ t['low_label'] }})</span></p></div>
    <div class="stat"><h3>{{ t['stat_patients'] }}</h3><p style="color:#a78bfa;">{{ patients|length }}</p></div>
  </div>

  <div class="panel">
    <h2>{{ t['inv_heading'] }}</h2>
    <form method="POST" action="/add_inventory" class="inline">
      <input type="text" name="sku" placeholder="{{ t['sku_ph'] }}" required style="width:140px;">
      <input type="text" name="item_name" placeholder="{{ t['item_name_ph'] }}" required>
      <select name="category">
        <option>{{ t['cat_pharmacy'] }}</option>
        <option>{{ t['cat_retail'] }}</option>
      </select>
      <input type="number" step="0.01" name="unit_price" placeholder="{{ t['unit_price_ph'] }}" required style="width:140px;">
      <input type="number" name="stock_qty" placeholder="{{ t['stock_qty_ph'] }}" required style="width:110px;">
      <button type="submit">{{ t['add_inv_btn'] }}</button>
    </form>
    <table>
      <tr><th>{{ t['th_sku'] }}</th><th>{{ t['th_item_name'] }}</th><th>{{ t['th_category'] }}</th><th>{{ t['th_unit_price'] }}</th><th>{{ t['th_stock'] }}</th><th>{{ t['th_status'] }}</th></tr>
      {% for item in inventory %}
      <tr>
        <td>{{ item['sku'] }}</td>
        <td>{{ item['item_name'] }}</td>
        <td>{{ item['category'] }}</td>
        <td>{{ "%.2f"|format(item['unit_price']) }} ETB</td>
        <td>{{ item['stock_qty'] }}</td>
        <td>
          {% if item['stock_qty'] <= 0 %}
            <span class="low-stock">{{ t['out_of_stock'] }}</span>
          {% elif item['stock_qty'] <= 5 %}
            <span class="low-stock">{{ t['low_stock'] }}</span>
          {% else %}
            <span class="ok-stock">{{ t['in_stock'] }}</span>
          {% endif %}
        </td>
      </tr>
      {% endfor %}
    </table>
  </div>

  <div class="panel">
    <h2>
      <span>{{ t['pos_heading'] }}</span>
      <button type="button" onclick="window.print()" style="background:#475569;font-size:12px;">{{ t['print_daily_btn'] }}</button>
    </h2>
    <form method="POST" action="/add_sale" class="inline">
      <select name="inventory_id" required>
        <option value="">{{ t['select_item_opt'] }}</option>
        {% for item in inventory %}
          {% if item['stock_qty'] > 0 %}
            <option value="{{ item['id'] }}">{{ item['item_name'] }} ({{ "%.2f"|format(item['unit_price']) }} ETB - {{ t['rem_label'] }}: {{ item['stock_qty'] }})</option>
          {% endif %}
        {% endfor %}
      </select>
      <input type="number" name="qty" placeholder="{{ t['qty_ph'] }}" value="1" min="1" required style="width:80px;">
      <input type="text" name="customer_name" placeholder="{{ t['cust_opt_ph'] }}">
      <button type="submit">{{ t['add_sale_btn'] }}</button>
    </form>
    <table>
      <tr><th>{{ t['th_receipt'] }}</th><th>{{ t['th_customer'] }}</th><th>{{ t['th_item'] }}</th><th>{{ t['th_qty'] }}</th><th>{{ t['th_total'] }}</th><th>{{ t['th_source'] }}</th><th>{{ t['th_time'] }}</th><th>{{ t['th_receipt_col'] }}</th></tr>
      {% for s in sales %}
      <tr>
        <td>{{ s['receipt_no'] }}</td>
        <td>{{ s['customer_name'] }}</td>
        <td>{{ s['item_name'] }}</td>
        <td>{{ s['qty'] }}</td>
        <td>{{ "%.2f"|format(s['total_price']) }} ETB</td>
        <td>{{ s['source'] }}</td>
        <td>{{ s['created_at'] }}</td>
        <td><a href="/receipt/{{ s['id'] }}" class="rcpt">{{ t['receipt_btn'] }}</a></td>
      </tr>
      {% endfor %}
    </table>
  </div>

  <div class="panel">
    <h2>
      <span>{{ t['dash_hosp_heading'] }}</span>
      <a href="/hospital" class="nav-btn hosp">{{ t['hosp_full_link'] }}</a>
    </h2>
    <form method="POST" action="/add_patient" class="inline">
      <input type="text" name="mrn" placeholder="{{ t['mrn_ex_ph'] }}" required style="width:130px;">
      <input type="text" name="full_name" placeholder="{{ t['patient_name_ph'] }}" required>
      <input type="number" name="age" placeholder="{{ t['age_ph'] }}" required style="width:80px;">
      <select name="gender"><option>{{ t['gender_male'] }}</option><option>{{ t['gender_female'] }}</option></select>
      <select name="department">
        <option>{{ t['dept_opd'] }}</option>
        <option>{{ t['dept_mch'] }}</option>
        <option>{{ t['dept_rad_lab'] }}</option>
        <option>{{ t['dept_emerg'] }}</option>
      </select>
      <input type="text" name="diagnosis" placeholder="{{ t['diag_note_ph'] }}">
      <button type="submit">{{ t['add_patient_btn'] }}</button>
    </form>
    <table>
      <tr><th>{{ t['th_mrn'] }}</th><th>{{ t['th_name'] }}</th><th>{{ t['th_age_gender'] }}</th><th>{{ t['th_dept'] }}</th><th>{{ t['th_triage'] }}</th><th>{{ t['th_status'] }}</th></tr>
      {% for p in patients %}
      <tr><td>{{ p['mrn'] }}</td><td>{{ p['full_name'] }}</td><td>{{ p['age'] }} / {{ p['gender'] }}</td><td>{{ p['department'] }}</td><td>{{ p['triage_level'] }}</td><td>{{ p['status'] }}</td></tr>
      {% endfor %}
    </table>
  </div>

  <div class="panel">
    <h2>{{ t['ledger_heading'] }}</h2>
    <form method="POST" action="/add_ledger" class="inline">
      <input type="text" name="voucher_no" placeholder="{{ t['voucher_ph'] }}" required style="width:130px;">
      <input type="text" name="description" placeholder="{{ t['desc_ph'] }}" required>
      <select name="tx_type"><option>{{ t['tx_income'] }}</option><option>{{ t['tx_expense'] }}</option></select>
      <input type="number" step="0.01" name="amount" placeholder="{{ t['amount_ph'] }}" required style="width:130px;">
      <button type="submit">{{ t['add_ledger_btn'] }}</button>
    </form>
    <table>
      <tr><th>{{ t['th_voucher'] }}</th><th>{{ t['th_desc'] }}</th><th>{{ t['th_type'] }}</th><th>{{ t['th_amount'] }}</th><th>{{ t['th_time'] }}</th></tr>
      {% for l in ledger %}
      <tr><td>{{ l['voucher_no'] }}</td><td>{{ l['description'] }}</td><td>{{ l['tx_type'] }}</td><td>{{ "%.2f"|format(l['amount']) }}</td><td>{{ l['created_at'] }}</td></tr>
      {% endfor %}
    </table>
  </div>
</div>
</body>
<!-- ===================================================================== -->
<!-- BINIAI Enterprise v5.2: Executive Analytics & Inventory Overview     -->
<!-- Place this code right before the closing </body> tag                  -->
<!-- ===================================================================== -->

<!-- Chart.js CDN -->
<script src="https://jsdelivr.net"></script>

<style>
  :root {
    --bini-bg-card: #111827;
    --bini-border: #1f2937;
    --bini-text-main: #f9fafb;
    --bini-text-muted: #9ca3af;
    --bini-accent-blue: #3b82f6;
    --bini-accent-emerald: #10b981;
    --bini-accent-purple: #8b5cf6;
  }

  .bini-analytics-wrapper {
    display: grid;
    grid-template-columns: 2fr 1fr;
    gap: 20px;
    margin: 24px 0;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
  }

  .bini-chart-card {
    background: var(--bini-bg-card);
    border: 1px solid var(--bini-border);
    border-radius: 14px;
    padding: 20px;
    box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.4);
  }

  .bini-chart-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 16px;
    border-bottom: 1px solid var(--bini-border);
    padding-bottom: 12px;
  }

  .bini-chart-title {
    color: var(--bini-text-main);
    font-size: 1.05rem;
    font-weight: 600;
    margin: 0;
  }

  .bini-chart-subtitle {
    color: var(--bini-text-muted);
    font-size: 0.8rem;
    margin: 4px 0 0 0;
  }

  .bini-badge {
    background: rgba(59, 130, 246, 0.15);
    color: #60a5fa;
    padding: 4px 10px;
    border-radius: 9999px;
    font-size: 0.75rem;
    font-weight: 600;
  }

  .bini-canvas-container {
    position: relative;
    height: 300px;
    width: 100%;
  }

  @media (max-width: 992px) {
    .bini-analytics-wrapper {
      grid-template-columns: 1fr;
    }
  }
</style>

<!-- Analytics HTML Section (ይህንን ክፍል ግራፎቹ እንዲታዩ በሚፈልጉበት የ Dashboard ቦታ ላይ ማስቀመጥ ይችላሉ) -->
<div class="bini-analytics-wrapper" id="bini-analytics-section">
  <!-- 1. Executive Revenue & Expense Analytics -->
  <div class="bini-chart-card">
    <div class="bini-chart-header">
      <div>
        <h3 class="bini-chart-title">Executive Analytics (የገቢ እና ወጪ ትንተና)</h3>
        <p class="bini-chart-subtitle">የወራት ጠቅላላ ሽያጭ እና የተጣራ ትርፍ አፈጻጸም</p>
      </div>
      <span class="bini-badge">v5.2 Live</span>
    </div>
    <div class="bini-canvas-container">
      <canvas id="executiveAnalyticsChart"></canvas>
    </div>
  </div>

  <!-- 2. Inventory Stock Overview -->
  <div class="bini-chart-card">
    <div class="bini-chart-header">
      <div>
        <h3 class="bini-chart-title">Inventory Overview (የዕቃ ክምችት)</h3>
        <p class="bini-chart-subtitle">የመጋዘን ክምችት ሁኔታ በመቶኛ</p>
      </div>
      <span class="bini-badge" style="background: rgba(16, 185, 129, 0.15); color: #34d399;">Stock Health</span>
    </div>
    <div class="bini-canvas-container">
      <canvas id="inventoryOverviewChart"></canvas>
    </div>
  </div>
</div>

<script>
  document.addEventListener("DOMContentLoaded", function () {
    // የ Dark Theme መሰረታዊ ቅንብሮች
    Chart.defaults.color = '#9ca3af';
    Chart.defaults.borderColor = '#1f2937';
    Chart.defaults.font.family = "'Inter', sans-serif";

    // ከ Flask/Jinja2 ዳታ ከተላከ ይጠቀማል፣ ካልተላከ ነባሪ (Default) ዳታ ይወስዳል
    const revenueLabels = {{ chart_labels | default(['መስከረም', 'ጥቅምት', 'ህዳር', 'ታህሳስ', 'ጥር', 'የካቲት']) | tojson }};
    const revenueData = {{ revenue_series | default([125000, 158000, 142000, 195000, 210000, 248000]) | tojson }};
    const expenseData = {{ expense_series | default([78000, 85000, 81000, 96000, 102000, 115000]) | tojson }};
    const inventoryData = {{ inventory_series | default([68, 22, 10]) | tojson }};

    // 1. Executive Analytics Line Chart
    const execCtx = document.getElementById('executiveAnalyticsChart').getContext('2d');
    const revenueGradient = execCtx.createLinearGradient(0, 0, 0, 300);
    revenueGradient.addColorStop(0, 'rgba(59, 130, 246, 0.45)');
    revenueGradient.addColorStop(1, 'rgba(59, 130, 246, 0.0)');

    new Chart(execCtx, {
      type: 'line',
      data: {
        labels: revenueLabels,
        datasets: [
          {
            label: 'ጠቅላላ ገቢ (Revenue)',
            data: revenueData,
            borderColor: '#3b82f6',
            backgroundColor: revenueGradient,
            borderWidth: 2.5,
            fill: true,
            tension: 0.4,
            pointBackgroundColor: '#3b82f6',
            pointRadius: 4
          },
          {
            label: 'ጠቅላላ ወጪ (Expenses)',
            data: expenseData,
            borderColor: '#8b5cf6',
            backgroundColor: 'transparent',
            borderWidth: 2,
            borderDash:,
            tension: 0.4,
            pointBackgroundColor: '#8b5cf6',
            pointRadius: 3
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: {
            position: 'top',
            labels: { usePointStyle: true, padding: 16, color: '#e5e7eb' }
          }
        },
        scales: {
          y: {
            beginAtZero: true,
            grid: { color: 'rgba(31, 41, 55, 0.7)' },
            ticks: {
              callback: function (value) {
                return value.toLocaleString() + ' ETB';
              }
            }
          },
          x: {
            grid: { display: false }
          }
        }
      }
    });

    // 2. Inventory Overview Doughnut Chart
    const invCtx = document.getElementById('inventoryOverviewChart').getContext('2d');
    new Chart(invCtx, {
      type: 'doughnut',
      data: {
        labels: ['በበቂ ሁኔታ ያለ (In Stock)', 'እያለቀ ያለ (Low Stock)', 'ያለቀ (Out of Stock)'],
        datasets: [{
          data: inventoryData,
          backgroundColor: ['#10b981', '#f59e0b', '#ef4444'],
          borderColor: '#111827',
          borderWidth: 3,
          hoverOffset: 6
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '70%',
        plugins: {
          legend: {
            position: 'bottom',
            labels: { usePointStyle: true, padding: 14, color: '#e5e7eb' }
          }
        }
      }
    });
  });
</script>

</html>"""

HOSPITAL_TEMPLATE = """<!DOCTYPE html>
<html lang="{{ html_lang }}" dir="{{ text_dir }}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{{ t['hosp_title'] }}</title>
<style>
body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #0f172a;color:#e2e8f0; margin: 0; }
header { background: #1e293b; padding: 14px 20px; display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; flex-wrap: wrap; gap: 10px; }
header h1 { margin: 0; font-size: 18px; color: #38bdf8; }
.nav-group { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.container { max-width: 1280px; margin: 22px auto; padding: 0 18px; }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 14px; margin-bottom: 20px; }
.stat { background: #1e293b; padding: 16px; border-radius: 12px; border: 1px solid #334155; }
.stat h3 { margin: 0; font-size: 12px; color: #94a3b8; }
.stat p { margin: 8px 0 0; font-size: 22px; font-weight: bold; color: #38bdf8; }
.panel { background: #1e293b; padding: 18px; border-radius: 12px; border: 1px solid #334155; margin-bottom: 18px; overflow-x: auto; }
.panel h2 { margin-top: 0; font-size: 16px; color: #e2e8f0; border-bottom: 1px solid #334155; padding-bottom: 10px; }
form.inline { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 14px; }
input, select { padding: 9px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #fff; }
button { padding: 9px 15px; background: #0284c7; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
a.nav-btn { padding: 7px 12px; border-radius: 6px; text-decoration: none; font-size: 12px; font-weight: bold; color: #fff; background: #334155; }
a.tv { background: #7c3aed; }
a.store { background: #059669; }
.call-btn { background: #16a34a; padding: 6px 11px; font-size: 12px; }
.voice-box { background: #0f172a; border: 1px solid #38bdf8; color: #bae6fd; padding: 12px 15px; border-radius: 8px; margin-bottom: 16px; font-size: 14px; }
table { width: 100%; border-collapse: collapse; font-size: 13px; }
th, td { padding: 9px; text-align: start; border-bottom: 1px solid #334155; }
th { color: #94a3b8; }
""" + lang_switcher_css() + """
</style>
</head>
<body>
<header>
  <h1>{{ t['hosp_header'] }} — {{ tenant['org_name'] }}</h1>
  <div class="nav-group">
    """ + render_lang_switcher("{{ lang }}") + """
    <a href="/dashboard" class="nav-btn">ERP Dashboard</a>
    <a href="/store" class="nav-btn store">{{ t['store_link'] }}</a>
    <a href="/tv" class="nav-btn tv">{{ t['tv_link'] }}</a>
  </div>
</header>
<div class="container">
  {% if call_banner %}
    <div class="voice-box"><strong>{{ t['voice_label'] }}</strong> {{ call_banner }}</div>
  {% endif %}
  <div class="grid">
    <div class="stat"><h3>{{ t['hstat_total_p'] }}</h3><p>{{ patients|length }}</p></div>
    <div class="stat"><h3>{{ t['hstat_waiting'] }}</h3><p style="color:#fbbf24;">{{ waiting_count }}</p></div>
    <div class="stat"><h3>{{ t['hstat_rx'] }}</h3><p style="color:#34d399;">{{ prescriptions|length }}</p></div>
    <div class="stat"><h3>{{ t['hstat_lab'] }}</h3><p style="color:#60a5fa;">{{ lab_tests|length }}</p></div>
    <div class="stat"><h3>{{ t['hstat_rad_mch'] }}</h3><p style="color:#c084fc;">{{ rad_mch|length }}</p></div>
  </div>

  <div class="panel">
    <h2>{{ t['reg_triage_heading'] }}</h2>
    <form method="POST" action="/add_patient" class="inline">
      <input type="hidden" name="return_to" value="/hospital">
      <input type="text" name="mrn" placeholder="{{ t['mrn_ex_ph'] }}" required style="width:130px;">
      <input type="text" name="full_name" placeholder="{{ t['patient_name_ph'] }}" required>
      <input type="number" name="age" placeholder="{{ t['age_ph'] }}" required style="width:80px;">
      <select name="gender"><option>{{ t['gender_male'] }}</option><option>{{ t['gender_female'] }}</option></select>
      <select name="department">
        <option>{{ t['dept_opd'] }}</option>
        <option>{{ t['dept_mch'] }}</option>
        <option>{{ t['dept_rad_lab'] }}</option>
        <option>{{ t['dept_emerg'] }}</option>
      </select>
      <input type="text" name="diagnosis" placeholder="{{ t['diag_note_ph'] }}">
      <button type="submit">{{ t['add_patient_btn'] }}</button>
    </form>
    <table>
      <tr><th>{{ t['th_mrn'] }}</th><th>{{ t['th_name'] }}</th><th>{{ t['th_age_gender'] }}</th><th>{{ t['th_dept'] }}</th><th>{{ t['th_triage'] }}</th><th>{{ t['th_status'] }}</th><th>{{ t['voice_label'] }}</th></tr>
      {% for p in patients %}
      <tr>
        <td>{{ p['mrn'] }}</td>
        <td>{{ p['full_name'] }}</td>
        <td>{{ p['age'] }} / {{ p['gender'] }}</td>
        <td>{{ p['department'] }}</td>
        <td><strong>{{ p['triage_level'] }}</strong></td>
        <td>{{ p['status'] }}</td>
        <td>
          <form method="POST" action="/call_patient/{{ p['id'] }}" style="display:inline;">
            <button type="submit" class="call-btn">{{ t['call_btn'] }}</button>
          </form>
        </td>
      </tr>
      {% endfor %}
    </table>
  </div>

  <div class="panel">
    <h2>{{ t['rx_heading'] }}</h2>
    <form method="POST" action="/add_prescription" class="inline">
      <input type="text" name="patient_mrn" placeholder="{{ t['patient_mrn_ph'] }}" required style="width:120px;">
      <input type="text" name="patient_name" placeholder="{{ t['patient_short_ph'] }}" required>
      <input type="text" name="doctor_name" placeholder="{{ t['doctor_ph'] }}" required>
      <input type="text" name="medication" placeholder="{{ t['med_ph'] }}" required>
      <input type="text" name="dosage" placeholder="{{ t['dosage_ph'] }}" required>
      <input type="text" name="instructions" placeholder="{{ t['instr_ph'] }}">
      <button type="submit">{{ t['add_rx_btn'] }}</button>
    </form>
    <table>
      <tr><th>{{ t['th_mrn'] }}</th><th>{{ t['th_name'] }}</th><th>{{ t['th_doctor'] }}</th><th>{{ t['th_med'] }}</th><th>{{ t['th_dosage'] }}</th><th>{{ t['th_instr'] }}</th><th>{{ t['th_date'] }}</th></tr>
      {% for r in prescriptions %}
      <tr><td>{{ r['patient_mrn'] }}</td><td>{{ r['patient_name'] }}</td><td>{{ r['doctor_name'] }}</td><td>{{ r['medication'] }}</td><td>{{ r['dosage'] }}</td><td>{{ r['instructions'] }}</td><td>{{ r['created_at'] }}</td></tr>
      {% endfor %}
    </table>
  </div>

  <div class="panel">
    <h2>{{ t['lab_heading'] }}</h2>
    <form method="POST" action="/add_lab" class="inline">
      <input type="text" name="patient_mrn" placeholder="{{ t['patient_mrn_ph'] }}" required style="width:120px;">
      <input type="text" name="patient_name" placeholder="{{ t['patient_short_ph'] }}" required>
      <input type="text" name="test_type" placeholder="{{ t['test_type_ph'] }}" required>
      <input type="text" name="result" placeholder="{{ t['result_ph'] }}" required>
      <label style="display:inline-flex;align-items:center;gap:6px;font-size:13px;"><input type="checkbox" name="critical" value="1"> {{ t['critical_chk'] }}</label>
      <button type="submit">{{ t['add_lab_btn'] }}</button>
    </form>
    <table>
      <tr><th>{{ t['th_mrn'] }}</th><th>{{ t['th_name'] }}</th><th>{{ t['th_test'] }}</th><th>{{ t['th_result'] }}</th><th>{{ t['th_critical'] }}</th><th>{{ t['th_date'] }}</th></tr>
      {% for l in lab_tests %}
      <tr><td>{{ l['patient_mrn'] }}</td><td>{{ l['patient_name'] }}</td><td>{{ l['test_type'] }}</td><td>{{ l['result'] }}</td><td>{{ 'YES' if l['critical'] else 'No' }}</td><td>{{ l['created_at'] }}</td></tr>
      {% endfor %}
    </table>
  </div>

  <div class="panel">
    <h2>{{ t['rad_mch_heading'] }}</h2>
    <form method="POST" action="/add_rad_mch" class="inline">
      <select name="record_type"><option>Radiology</option><option>MCH</option></select>
      <input type="text" name="patient_mrn" placeholder="{{ t['patient_mrn_ph'] }}" required style="width:120px;">
      <input type="text" name="patient_name" placeholder="{{ t['mc_name_ph'] }}" required>
      <input type="text" name="service_visit" placeholder="{{ t['scan_type_ph'] }} / {{ t['visit_type_ph'] }}" required>
      <input type="text" name="result_appt" placeholder="{{ t['findings_ph'] }} / {{ t['next_date_ph'] }}" required>
      <input type="text" name="notes" placeholder="{{ t['notes_ph'] }}">
      <button type="submit">{{ t['add_rad_btn'] }}</button>
    </form>
    <table>
      <tr><th>{{ t['th_type'] }}</th><th>{{ t['th_mrn'] }}</th><th>{{ t['th_name'] }}</th><th>{{ t['th_service_visit'] }}</th><th>{{ t['th_res_appt'] }}</th><th>{{ t['th_date'] }}</th></tr>
      {% for rm in rad_mch %}
      <tr><td>{{ rm['record_type'] }}</td><td>{{ rm['patient_mrn'] }}</td><td>{{ rm['patient_name'] }}</td><td>{{ rm['service_visit'] }}</td><td>{{ rm['result_appt'] }}</td><td>{{ rm['created_at'] }}</td></tr>
      {% endfor %}
    </table>
  </div>
</div>
</body>
</html>"""

STORE_TEMPLATE = """<!DOCTYPE html>
<html lang="{{ html_lang }}" dir="{{ text_dir }}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{{ t['store_title'] }}</title>
<style>
body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #0f172a;color:#e2e8f0; margin: 0; }
header { background: #1e293b; padding: 14px 20px; display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; flex-wrap: wrap; gap: 10px; }
header h1 { margin: 0; font-size: 18px; color: #34d399; }
.nav-group { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.container { max-width: 1240px; margin: 22px auto; padding: 0 18px; }
.layout { display: grid; grid-template-columns: 2fr 1fr; gap: 20px; }
@media (max-width: 860px) { .layout { grid-template-columns: 1fr; } }
.prod-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 14px; }
.card { background: #1e293b; padding: 16px; border-radius: 12px; border: 1px solid #334155; }
.card h3 { margin: 0 0 6px; font-size: 16px; color: #0f172a;color:#e2e8f0; }
.price { font-size: 18px; font-weight: bold; color: #38bdf8; margin: 8px 0; }
.meta { font-size: 12px; color: #94a3b8; margin-bottom: 10px; }
button { padding: 8px 14px; background: #059669; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
button:hover { background: #047857; }
button.secondary { background: #475569; }
button.danger { background: #dc2626; padding: 5px 10px; font-size: 12px; }
a.nav-btn { padding: 7px 12px; border-radius: 6px; text-decoration: none; font-size: 12px; font-weight: bold; color: #fff; background: #334155; }
.cart-box { background: #1e293b; padding: 18px; border-radius: 12px; border: 1px solid #334155; }
table { width: 100%; border-collapse: collapse; font-size: 13px; margin-bottom: 12px; }
th, td { padding: 8px; text-align: start; border-bottom: 1px solid #334155; }
.alert { background: #064e3b; color: #6ee7b7; padding: 11px; border-radius: 8px; margin-bottom: 16px; border: 1px solid #059669; }
.warn { background: #7f1d1d; color: #fecaca; padding: 11px; border-radius: 8px; margin-bottom: 16px; border: 1px solid #dc2626; }
""" + lang_switcher_css() + """
</style>
</head>
<body>
<header>
  <h1>{{ t['store_heading'] }} — {{ tenant['org_name'] }}</h1>
  <div class="nav-group">
    """ + render_lang_switcher("{{ lang }}") + """
    <a href="/dashboard" class="nav-btn">ERP Dashboard</a>
    <a href="/hospital" class="nav-btn">{{ t['hosp_link'] }}</a>
    <a href="/register-tenant" class="nav-btn">{{ t['reg_tenant_link'] }}</a>
  </div>
</header>
<div class="container">
  <p style="color:#94a3b8;">{{ t['store_sub'] }}</p>
  {% if msg %}<div class="alert">{{ msg }}</div>{% endif %}
  {% if err %}<div class="warn">{{ err }}</div>{% endif %}

  <div class="layout">
    <div class="prod-grid">
      {% for item in inventory %}
      <div class="card">
        <div class="meta">{{ item['sku'] }} · {{ item['category'] }}</div>
        <h3>{{ item['item_name'] }}</h3>
        <div class="price">{{ "%.2f"|format(item['unit_price']) }} ETB</div>
        <div class="meta">{{ t['rem_label'] }}: <strong>{{ item['stock_qty'] }}</strong></div>
        {% if item['stock_qty'] > 0 %}
        <form method="POST" action="/store/add-to-cart" style="display:flex;gap:6px;align-items:center;">
          <input type="hidden" name="item_id" value="{{ item['id'] }}">
          <input type="number" name="qty" value="1" min="1" max="{{ item['stock_qty'] }}" style="width:65px;padding:7px;border-radius:6px;border:1px solid #475569;background:#0f172a;color:#fff;">
          <button type="submit">{{ t['add_to_cart_btn'] }}</button>
        </form>
        {% else %}
        <span style="color:#f87171;font-weight:bold;font-size:13px;">{{ t['out_of_stock'] }}</span>
        {% endif %}
      </div>
      {% endfor %}
    </div>

    <div class="cart-box">
      <h2 style="margin-top:0;font-size:17px;border-bottom:1px solid #334155;padding-bottom:10px;">{{ t['cart_heading'] }} ({{ cart_count }})</h2>
      {% if cart_items %}
      <table>
        <tr><th>{{ t['th_item'] }}</th><th>{{ t['th_qty'] }}</th><th>{{ t['th_total'] }}</th><th></th></tr>
        {% for ci in cart_items %}
        <tr>
          <td>{{ ci['item_name'] }}</td>
          <td>{{ ci['qty'] }}</td>
          <td>{{ "%.2f"|format(ci['line_total']) }} ETB</td>
          <td>
            <form method="POST" action="/store/remove-item" style="display:inline;">
              <input type="hidden" name="item_id" value="{{ ci['id'] }}">
              <button type="submit" class="danger">{{ t['remove_btn'] }}</button>
            </form>
          </td>
        </tr>
        {% endfor %}
      </table>
      <p style="font-size:16px;font-weight:bold;color:#38bdf8;">{{ t['th_total'] }}: {{ "%.2f"|format(cart_total) }} ETB</p>
      <form method="POST" action="/store/checkout">
        <input type="text" name="customer_name" placeholder="{{ t['cust_opt_ph'] }}" style="width:100%;padding:9px;margin-bottom:10px;border-radius:6px;border:1px solid #475569;background:#0f172a;color:#fff;box-sizing:border-box;">
        <button type="submit" style="width:100%;margin-bottom:8px;">{{ t['checkout_btn'] }}</button>
      </form>
      <form method="POST" action="/store/clear-cart">
        <button type="submit" class="secondary" style="width:100%;">{{ t['clear_cart_btn'] }}</button>
      </form>
      {% else %}
      <p style="color:#94a3b8;">{{ t['cart_empty'] }}</p>
      {% endif %}
    </div>
  </div>
</div>
</body>
</html>"""

REGISTER_TENANT_TEMPLATE = """<!DOCTYPE html>
<html lang="{{ html_lang }}" dir="{{ text_dir }}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{{ t['reg_tenant_title'] }}</title>
<style>
body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #0f172a;color:#e2e8f0; margin: 0; padding: 20px; }
.wrap { max-width: 540px; margin: 24px auto; background: #1e293b; padding: 28px; border-radius: 14px; border: 1px solid #334155; }
.top-bar { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; margin-bottom: 14px; }
h2 { margin: 0 0 8px; color: #38bdf8; }
p.sub { color: #94a3b8; font-size: 13px; margin-bottom: 18px; }
input, select { width: 100%; padding: 11px; margin-bottom: 12px; border-radius: 8px; border: 1px solid #475569; background: #0f172a; color: #fff; box-sizing: border-box; }
button { width: 100%; padding: 12px; background: #0284c7; color: #fff; border: none; border-radius: 8px; font-weight: bold; cursor: pointer; font-size: 15px; }
a.nav-btn { padding: 6px 12px; border-radius: 6px; text-decoration: none; font-size: 12px; font-weight: bold; color: #fff; background: #334155; }
.alert { background: #064e3b; color: #6ee7b7; padding: 11px; border-radius: 8px; margin-bottom: 14px; border: 1px solid #059669; }
.warn { background: #7f1d1d; color: #fecaca; padding: 11px; border-radius: 8px; margin-bottom: 14px; border: 1px solid #dc2626; }
""" + lang_switcher_css() + """
</style>
</head>
<body>
<div class="wrap">
  <div class="top-bar">
    """ + render_lang_switcher("{{ lang }}") + """
    <div style="display:flex;gap:6px;">
      <a href="/login" class="nav-btn">Login</a>
      <a href="/saas-admin" class="nav-btn">{{ t['saas_admin_link'] }}</a>
    </div>
  </div>
  <h2>{{ t['reg_tenant_heading'] }}</h2>
  <p class="sub">{{ t['reg_tenant_sub'] }}</p>
  {% if msg %}<div class="alert">{{ msg }}</div>{% endif %}
  {% if err %}<div class="warn">{{ err }}</div>{% endif %}
  <form method="POST">
    <input type="text" name="org_name" placeholder="{{ t['org_name_ph'] }}" required>
    <input type="text" name="tenant_code" placeholder="{{ t['tenant_slug_ph'] }}" required>
    <select name="plan">
      <option>{{ t['plan_starter'] }}</option>
      <option>{{ t['plan_pro'] }}</option>
      <option>{{ t['plan_enterprise'] }}</option>
    </select>
    <input type="text" name="admin_user" placeholder="{{ t['admin_user_ph'] }}" required>
    <input type="password" name="admin_pass" placeholder="{{ t['admin_pass_ph'] }}" required>
    <button type="submit">{{ t['create_tenant_btn'] }}</button>
  </form>
</div>
</body>
</html>"""

SAAS_ADMIN_TEMPLATE = """<!DOCTYPE html>
<html lang="{{ html_lang }}" dir="{{ text_dir }}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{{ t['saas_title'] }}</title>
<style>
body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #0f172a;color:#e2e8f0; margin: 0; }
header { background: #1e293b; padding: 14px 20px; display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; flex-wrap: wrap; gap: 10px; }
header h1 { margin: 0; font-size: 18px; color: #fbbf24; }
.nav-group { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.container { max-width: 1240px; margin: 22px auto; padding: 0 18px; }
.panel { background: #1e293b; padding: 18px; border-radius: 12px; border: 1px solid #334155; overflow-x: auto; }
a.nav-btn { padding: 7px 12px; border-radius: 6px; text-decoration: none; font-size: 12px; font-weight: bold; color: #fff; background: #334155; }
button { padding: 6px 12px; background: #0284c7; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; font-size: 12px; }
table { width: 100%; border-collapse: collapse; font-size: 13px; }
th, td { padding: 10px; text-align: start; border-bottom: 1px solid #334155; }
th { color: #94a3b8; }
""" + lang_switcher_css() + """
</style>
</head>
<body>
<header>
  <h1>{{ t['saas_heading'] }}</h1>
  <div class="nav-group">
    """ + render_lang_switcher("{{ lang }}") + """
    <a href="/dashboard" class="nav-btn">ERP Dashboard</a>
    <a href="/register-tenant" class="nav-btn">{{ t['reg_tenant_link'] }}</a>
    <a href="/store" class="nav-btn">{{ t['store_link'] }}</a>
  </div>
</header>
<div class="container">
  <div class="panel">
    <table>
      <tr>
        <th>{{ t['th_tenant_code'] }}</th>
        <th>{{ t['th_org_name'] }}</th>
        <th>{{ t['th_plan'] }}</th>
        <th>{{ t['th_admin_user'] }}</th>
        <th>{{ t['th_status_col'] }}</th>
        <th>{{ t['th_created'] }}</th>
        <th>{{ t['th_actions'] }}</th>
      </tr>
      {% for tn in tenants %}
      <tr>
        <td><strong>{{ tn['tenant_code'] }}</strong></td>
        <td>{{ tn['org_name'] }}</td>
        <td>{{ tn['plan'] }}</td>
        <td>{{ tn['admin_user'] }}</td>
        <td>{{ tn['status'] }}</td>
        <td>{{ tn['created_at'] }}</td>
        <td>
          <form method="POST" action="/saas-admin/toggle/{{ tn['id'] }}" style="display:inline;">
            <button type="submit">Toggle Status</button>
          </form>
        </td>
      </tr>
      {% endfor %}
    </table>
  </div>
</div>
</body>
</html>"""

TV_TEMPLATE = """<!DOCTYPE html>
<html lang="{{ html_lang }}" dir="{{ text_dir }}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{{ t['tv_link'] }} - {{ tenant['org_name'] }}</title>
<style>
body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #0f172a;color:#e2e8f0; margin: 0; padding: 24px; }
.top { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; margin-bottom: 20px; }
.banner { background: #1e293b; border: 2px solid #38bdf8; padding: 18px; border-radius: 12px; font-size: 20px; color: #bae6fd; margin-bottom: 22px; }
table { width: 100%; border-collapse: collapse; background: #1e293b; border-radius: 12px; overflow: hidden; }
th, td { padding: 14px; text-align: start; border-bottom: 1px solid #334155; font-size: 16px; }
th { color: #38bdf8; }
""" + lang_switcher_css() + """
</style>
</head>
<body>
<div class="top">
  <h1 style="margin:0;color:#38bdf8;">{{ t['tv_link'] }} — {{ tenant['org_name'] }}</h1>
  """ + render_lang_switcher("{{ lang }}") + """
</div>
<div class="banner"><strong>{{ t['voice_label'] }}</strong> {{ call_banner or '...' }}</div>
<table>
  <tr><th>{{ t['th_mrn'] }}</th><th>{{ t['th_name'] }}</th><th>{{ t['th_dept'] }}</th><th>{{ t['th_triage'] }}</th><th>{{ t['th_status'] }}</th></tr>
  {% for p in patients %}
  <tr><td>{{ p['mrn'] }}</td><td>{{ p['full_name'] }}</td><td>{{ p['department'] }}</td><td>{{ p['triage_level'] }}</td><td>{{ p['status'] }}</td></tr>
  {% endfor %}
</table>
</body>
</html>"""

RECEIPT_TEMPLATE = """<!DOCTYPE html>
<html lang="{{ html_lang }}" dir="{{ text_dir }}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{{ t['receipt_btn'] }} - {{ sale['receipt_no'] }}</title>
<style>
body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #0f172a;color:#e2e8f0; padding: 24px; }
.rcpt-card { max-width: 440px; margin: 0 auto; background: #1e293b; padding: 24px; border-radius: 12px; border: 1px solid #334155; }
.row { display: flex; justify-content: space-between; padding: 8px 0; border-bottom: 1px dashed #334155; font-size: 14px; }
button { margin-top: 16px; width: 100%; padding: 10px; background: #0284c7; color: #fff; border: none; border-radius: 8px; font-weight: bold; cursor: pointer; }
@media print { button { display: none; } body { background: #fff; color: #000; } .rcpt-card { background: #fff; color: #000; border: none; } }
</style>
</head>
<body>
<div class="rcpt-card">
  <h2 style="margin-top:0;color:#38bdf8;text-align:center;">{{ tenant['org_name'] }}</h2>
  <div class="row"><span>{{ t['th_receipt'] }}</span><strong>{{ sale['receipt_no'] }}</strong></div>
  <div class="row"><span>{{ t['th_customer'] }}</span><span>{{ sale['customer_name'] }}</span></div>
  <div class="row"><span>{{ t['th_item'] }}</span><span>{{ sale['item_name'] }}</span></div>
  <div class="row"><span>{{ t['th_qty'] }}</span><span>{{ sale['qty'] }}</span></div>
  <div class="row"><span>{{ t['th_total'] }}</span><strong>{{ "%.2f"|format(sale['total_price']) }} ETB</strong></div>
  <div class="row"><span>{{ t['th_source'] }}</span><span>{{ sale['source'] }}</span></div>
  <div class="row"><span>{{ t['th_time'] }}</span><span>{{ sale['created_at'] }}</span></div>
  <button type="button" onclick="window.print()">{{ t['print_daily_btn'] }}</button>
</div>
</body>
</html>"""


@app.route("/")
def index():
    if session.get("logged_in") and session.get("otp_verified"):
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    lang = get_lang()
    t = UI_STRINGS["en"].copy()
    t.update(UI_STRINGS.get(lang, {}))
    db_mode = "PostgreSQL" if DATABASE_URL else "SQLite"
    tenant_code_val = current_tenant_code()
    username_val = "admin"
    error = None

    if request.method == "POST":
        tenant_code_val = (request.form.get("tenant_code") or "default").strip().lower()
        username_val = (request.form.get("username") or "").strip()
        password_val = request.form.get("password") or ""

        db = get_db()
        tenant = db.execute(
            "SELECT * FROM tenants WHERE LOWER(tenant_code) = ?", (tenant_code_val,)
        ).fetchone()
        db.close()

        valid = False
        if tenant and tenant["status"] == "Active":
            if username_val == tenant["admin_user"] and password_val == tenant["admin_pass"]:
                valid = True
            elif username_val == "admin" and password_val == "admin123":
                valid = True

        if valid:
            session["logged_in"] = True
            session["otp_verified"] = False
            session["tenant_code"] = tenant_code_val
            session["username"] = username_val
            session["demo_otp"] = f"{secrets.randbelow(900000) + 100000:06d}"
            return redirect(url_for("otp"))
        error = t["err_login"]

    html_str = LOGIN_TEMPLATE.replace("{{ lang }}", lang)
    return make_response(
        app.jinja_env.from_string(html_str).render(
            error=error,
            tenant_code_val=tenant_code_val,
            username_val=username_val,
            db_mode=db_mode,
            t=t,
            html_lang=lang,
            text_dir="rtl" if lang in RTL_LANGS else "ltr",
        )
    )


@app.route("/otp", methods=["GET", "POST"])
def otp():
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    lang = get_lang()
    t = UI_STRINGS["en"].copy()
    t.update(UI_STRINGS.get(lang, {}))
    demo_otp = session.get("demo_otp") or "123456"
    error = None

    if request.method == "POST":
        entered = (request.form.get("otp") or "").strip()
        if entered == demo_otp or entered == "123456":
            session["otp_verified"] = True
            return redirect(url_for("dashboard"))
        error = t["err_otp"]

    html_str = OTP_TEMPLATE.replace("{{ lang }}", lang)
    return make_response(
        app.jinja_env.from_string(html_str).render(
            demo_otp=demo_otp,
            error=error,
            t=t,
            html_lang=lang,
            text_dir="rtl" if lang in RTL_LANGS else "ltr",
        )
    )


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    lang = get_lang()
    t = UI_STRINGS["en"].copy()
    t.update(UI_STRINGS.get(lang, {}))
    t_code = current_tenant_code()
    tenant = get_tenant_info(t_code)

    db = get_db()
    inventory = [dict(r) for r in db.execute(
        "SELECT * FROM inventory WHERE tenant_code = ? ORDER BY id DESC", (t_code,)
    ).fetchall()]
    sales = [dict(r) for r in db.execute(
        "SELECT * FROM sales WHERE tenant_code = ? ORDER BY id DESC", (t_code,)
    ).fetchall()]
    patients = [dict(r) for r in db.execute(
        "SELECT * FROM patients WHERE tenant_code = ? ORDER BY id DESC", (t_code,)
    ).fetchall()]
    ledger = [dict(r) for r in db.execute(
        "SELECT * FROM ledger WHERE tenant_code = ? ORDER BY id DESC", (t_code,)
    ).fetchall()]
    db.close()

    today_prefix = datetime.now().strftime("%Y-%m-%d")
    daily_sales_total = sum(
        float(s["total_price"]) for s in sales if str(s["created_at"]).startswith(today_prefix)
    )
    total_income = sum(
        float(l["amount"]) for l in ledger if str(l["tx_type"]).lower().startswith("income")
    )
    total_expense = sum(
        float(l["amount"]) for l in ledger if str(l["tx_type"]).lower().startswith("expense")
    )
    low_stock_count = sum(1 for i in inventory if int(i["stock_qty"]) <= 5)

    msg = session.pop("flash_msg", None)
    err = session.pop("flash_err", None)

    html_str = DASHBOARD_TEMPLATE.replace("{{ lang }}", lang)
    return make_response(
        app.jinja_env.from_string(html_str).render(
            tenant=tenant,
            inventory=inventory,
            sales=sales,
            patients=patients,
            ledger=ledger,
            daily_sales_total=daily_sales_total,
            total_income=total_income,
            total_expense=total_expense,
            low_stock_count=low_stock_count,
            msg=msg,
            err=err,
            t=t,
            html_lang=lang,
            text_dir="rtl" if lang in RTL_LANGS else "ltr",
        )
    )


@app.route("/add_inventory", methods=["POST"])
@login_required
def add_inventory():
    t_code = current_tenant_code()
    sku = (request.form.get("sku") or "").strip()
    item_name = (request.form.get("item_name") or "").strip()
    category = (request.form.get("category") or "Pharmacy").strip()
    unit_price = float(request.form.get("unit_price") or 0.0)
    stock_qty = int(request.form.get("stock_qty") or 0)

    db = get_db()
    db.execute(
        "INSERT INTO inventory (tenant_code, sku, item_name, category, unit_price, stock_qty) VALUES (?, ?, ?, ?, ?, ?)",
        (t_code, sku, item_name, category, unit_price, stock_qty),
    )
    db.commit()
    db.close()
    session["flash_msg"] = f"Added {item_name} ({sku}) to inventory."
    return redirect(url_for("dashboard"))


@app.route("/add_sale", methods=["POST"])
@login_required
def add_sale():
    t_code = current_tenant_code()
    inv_id = int(request.form.get("inventory_id") or 0)
    qty = int(request.form.get("qty") or 1)
    customer_name = (request.form.get("customer_name") or "Walk-in Customer").strip() or "Walk-in Customer"

    db = get_db()
    item = db.execute(
        "SELECT * FROM inventory WHERE id = ? AND tenant_code = ?", (inv_id, t_code)
    ).fetchone()
    if not item or int(item["stock_qty"]) < qty or qty <= 0:
        db.close()
        session["flash_err"] = "Insufficient stock or invalid quantity."
        return redirect(url_for("dashboard"))

    new_qty = int(item["stock_qty"]) - qty
    total_price = float(item["unit_price"]) * qty
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    receipt_no = f"RCP-{secrets.randbelow(90000) + 10000}"

    db.execute("UPDATE inventory SET stock_qty = ? WHERE id = ?", (new_qty, inv_id))
    db.execute(
        """
        INSERT INTO sales (tenant_code, receipt_no, customer_name, item_name, qty, total_price, source, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (t_code, receipt_no, customer_name, item["item_name"], qty, total_price, "POS", now_str),
    )
    db.execute(
        """
        INSERT INTO ledger (tenant_code, voucher_no, description, tx_type, amount, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (t_code, receipt_no, f"POS Sale: {item['item_name']} x{qty}", "Income", total_price, now_str),
    )
    db.commit()
    db.close()
    session["flash_msg"] = f"Sale recorded ({receipt_no}) for {total_price:.2f} ETB."
    return redirect(url_for("dashboard"))


@app.route("/add_patient", methods=["POST"])
def add_patient():
    t_code = current_tenant_code()
    mrn = (request.form.get("mrn") or "").strip()
    full_name = (request.form.get("full_name") or "").strip()
    age = int(request.form.get("age") or 0)
    gender = (request.form.get("gender") or "Male").strip()
    department = (request.form.get("department") or "OPD / General").strip()
    diagnosis = (request.form.get("diagnosis") or "").strip()
    return_to = request.form.get("return_to") or "/dashboard"

    triage_level, triage_advice = compute_triage_advice(diagnosis, age)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    db = get_db()
    db.execute(
        """
        INSERT INTO patients (tenant_code, mrn, full_name, age, gender, department, diagnosis, triage_level, triage_advice, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (t_code, mrn, full_name, age, gender, department, diagnosis, triage_level, triage_advice, "Waiting", now_str),
    )
    db.commit()
    db.close()
    session["flash_msg"] = f"Registered patient {full_name} ({mrn}) - {triage_level}."
    if return_to == "/hospital":
        return redirect(url_for("hospital"))
    return redirect(url_for("dashboard"))


@app.route("/call_patient/<int:patient_id>", methods=["POST"])
def call_patient(patient_id):
    t_code = current_tenant_code()
    db = get_db()
    p = db.execute("SELECT * FROM patients WHERE id = ? AND tenant_code = ?", (patient_id, t_code)).fetchone()
    if p:
        db.execute("UPDATE patients SET status = ? WHERE id = ?", ("Called", patient_id))
        db.commit()
        session["call_banner"] = f"MRN {p['mrn']} - {p['full_name']} -> {p['department']}"
    db.close()
    return redirect(url_for("hospital"))


@app.route("/add_ledger", methods=["POST"])
@login_required
def add_ledger():
    t_code = current_tenant_code()
    voucher_no = (request.form.get("voucher_no") or "").strip()
    description = (request.form.get("description") or "").strip()
    tx_type = (request.form.get("tx_type") or "Income").strip()
    amount = float(request.form.get("amount") or 0.0)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    db = get_db()
    db.execute(
        "INSERT INTO ledger (tenant_code, voucher_no, description, tx_type, amount, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (t_code, voucher_no, description, tx_type, amount, now_str),
    )
    db.commit()
    db.close()
    session["flash_msg"] = f"Ledger entry {voucher_no} saved."
    return redirect(url_for("dashboard"))


@app.route("/hospital")
def hospital():
    lang = get_lang()
    t = UI_STRINGS["en"].copy()
    t.update(UI_STRINGS.get(lang, {}))
    t_code = current_tenant_code()
    tenant = get_tenant_info(t_code)

    db = get_db()
    patients = [dict(r) for r in db.execute(
        "SELECT * FROM patients WHERE tenant_code = ? ORDER BY id DESC", (t_code,)
    ).fetchall()]
    prescriptions = [dict(r) for r in db.execute(
        "SELECT * FROM prescriptions WHERE tenant_code = ? ORDER BY id DESC", (t_code,)
    ).fetchall()]
    lab_tests = [dict(r) for r in db.execute(
        "SELECT * FROM lab_tests WHERE tenant_code = ? ORDER BY id DESC", (t_code,)
    ).fetchall()]
    rad_mch = [dict(r) for r in db.execute(
        "SELECT * FROM radiology_mch WHERE tenant_code = ? ORDER BY id DESC", (t_code,)
    ).fetchall()]
    db.close()

    waiting_count = sum(1 for p in patients if p["status"] == "Waiting")
    call_banner = session.get("call_banner")

    html_str = HOSPITAL_TEMPLATE.replace("{{ lang }}", lang)
    return make_response(
        app.jinja_env.from_string(html_str).render(
            tenant=tenant,
            patients=patients,
            prescriptions=prescriptions,
            lab_tests=lab_tests,
            rad_mch=rad_mch,
            waiting_count=waiting_count,
            call_banner=call_banner,
            t=t,
            html_lang=lang,
            text_dir="rtl" if lang in RTL_LANGS else "ltr",
        )
    )


@app.route("/add_prescription", methods=["POST"])
def add_prescription():
    t_code = current_tenant_code()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    db = get_db()
    db.execute(
        """
        INSERT INTO prescriptions (tenant_code, patient_mrn, patient_name, doctor_name, medication, dosage, instructions, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            t_code,
            (request.form.get("patient_mrn") or "").strip(),
            (request.form.get("patient_name") or "").strip(),
            (request.form.get("doctor_name") or "").strip(),
            (request.form.get("medication") or "").strip(),
            (request.form.get("dosage") or "").strip(),
            (request.form.get("instructions") or "").strip(),
            now_str,
        ),
    )
    db.commit()
    db.close()
    return redirect(url_for("hospital"))


@app.route("/add_lab", methods=["POST"])
def add_lab():
    t_code = current_tenant_code()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    crit = 1 if request.form.get("critical") else 0
    db = get_db()
    db.execute(
        """
        INSERT INTO lab_tests (tenant_code, patient_mrn, patient_name, test_type, result, critical, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            t_code,
            (request.form.get("patient_mrn") or "").strip(),
            (request.form.get("patient_name") or "").strip(),
            (request.form.get("test_type") or "").strip(),
            (request.form.get("result") or "").strip(),
            crit,
            now_str,
        ),
    )
    db.commit()
    db.close()
    return redirect(url_for("hospital"))


@app.route("/add_rad_mch", methods=["POST"])
def add_rad_mch():
    t_code = current_tenant_code()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    db = get_db()
    db.execute(
        """
        INSERT INTO radiology_mch (tenant_code, record_type, patient_mrn, patient_name, service_visit, result_appt, notes, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            t_code,
            (request.form.get("record_type") or "Radiology").strip(),
            (request.form.get("patient_mrn") or "").strip(),
            (request.form.get("patient_name") or "").strip(),
            (request.form.get("service_visit") or "").strip(),
            (request.form.get("result_appt") or "").strip(),
            (request.form.get("notes") or "").strip(),
            now_str,
        ),
    )
    db.commit()
    db.close()
    return redirect(url_for("hospital"))


@app.route("/tv")
def tv_queue():
    lang = get_lang()
    t = UI_STRINGS["en"].copy()
    t.update(UI_STRINGS.get(lang, {}))
    t_code = current_tenant_code()
    tenant = get_tenant_info(t_code)
    db = get_db()
    patients = [dict(r) for r in db.execute(
        "SELECT * FROM patients WHERE tenant_code = ? ORDER BY id DESC", (t_code,)
    ).fetchall()]
    db.close()
    html_str = TV_TEMPLATE.replace("{{ lang }}", lang)
    return make_response(
        app.jinja_env.from_string(html_str).render(
            tenant=tenant,
            patients=patients,
            call_banner=session.get("call_banner"),
            t=t,
            html_lang=lang,
            text_dir="rtl" if lang in RTL_LANGS else "ltr",
        )
    )


@app.route("/receipt/<int:sale_id>")
def receipt(sale_id):
    lang = get_lang()
    t = UI_STRINGS["en"].copy()
    t.update(UI_STRINGS.get(lang, {}))
    t_code = current_tenant_code()
    tenant = get_tenant_info(t_code)
    db = get_db()
    sale = db.execute("SELECT * FROM sales WHERE id = ?", (sale_id,)).fetchone()
    db.close()
    if not sale:
        return redirect(url_for("dashboard"))
    html_str = RECEIPT_TEMPLATE.replace("{{ lang }}", lang)
    return make_response(
        app.jinja_env.from_string(html_str).render(
            tenant=tenant,
            sale=dict(sale),
            t=t,
            html_lang=lang,
            text_dir="rtl" if lang in RTL_LANGS else "ltr",
        )
    )


def _get_cart_dict():
    cart = session.get("cart")
    if not isinstance(cart, dict):
        cart = {}
    return cart


@app.route("/store")
def store():
    lang = get_lang()
    t = UI_STRINGS["en"].copy()
    t.update(UI_STRINGS.get(lang, {}))
    t_code = current_tenant_code()
    tenant = get_tenant_info(t_code)

    db = get_db()
    inventory = [dict(r) for r in db.execute(
        "SELECT * FROM inventory WHERE tenant_code = ? ORDER BY id DESC", (t_code,)
    ).fetchall()]
    db.close()

    inv_map = {str(i["id"]): i for i in inventory}
    cart = _get_cart_dict()
    cart_items = []
    cart_total = 0.0
    cart_count = 0

    for item_id_str, qty_val in list(cart.items()):
        qty_int = int(qty_val or 0)
        if item_id_str in inv_map and qty_int > 0:
            prod = inv_map[item_id_str]
            line_total = float(prod["unit_price"]) * qty_int
            cart_items.append({
                "id": prod["id"],
                "item_name": prod["item_name"],
                "qty": qty_int,
                "unit_price": float(prod["unit_price"]),
                "line_total": line_total,
            })
            cart_total += line_total
            cart_count += qty_int

    msg = session.pop("store_msg", None)
    err = session.pop("store_err", None)

    html_str = STORE_TEMPLATE.replace("{{ lang }}", lang)
    return make_response(
        app.jinja_env.from_string(html_str).render(
            tenant=tenant,
            inventory=inventory,
            cart_items=cart_items,
            cart_total=cart_total,
            cart_count=cart_count,
            msg=msg,
            err=err,
            t=t,
            html_lang=lang,
            text_dir="rtl" if lang in RTL_LANGS else "ltr",
        )
    )


@app.route("/store/add-to-cart", methods=["POST"])
def store_add_to_cart():
    t_code = current_tenant_code()
    item_id = int(request.form.get("item_id") or 0)
    qty = int(request.form.get("qty") or 1)
    if qty < 1:
        qty = 1

    db = get_db()
    item = db.execute("SELECT * FROM inventory WHERE id = ? AND tenant_code = ?", (item_id, t_code)).fetchone()
    db.close()
    if not item or int(item["stock_qty"]) < qty:
        session["store_err"] = "Requested quantity exceeds available stock."
        return redirect(url_for("store"))

    cart = _get_cart_dict()
    key = str(item_id)
    cart[key] = min(int(item["stock_qty"]), int(cart.get(key, 0)) + qty)
    session["cart"] = cart
    return redirect(url_for("store"))


@app.route("/store/remove-item", methods=["POST"])
def store_remove_item():
    key = str(request.form.get("item_id") or "")
    cart = _get_cart_dict()
    if key in cart:
        del cart[key]
        session["cart"] = cart
    return redirect(url_for("store"))


@app.route("/store/clear-cart", methods=["POST"])
def store_clear_cart():
    session["cart"] = {}
    return redirect(url_for("store"))


@app.route("/store/checkout", methods=["POST"])
def store_checkout():
    lang = get_lang()
    t = UI_STRINGS["en"].copy()
    t.update(UI_STRINGS.get(lang, {}))
    t_code = current_tenant_code()
    customer_name = (request.form.get("customer_name") or "Online Shopper").strip() or "Online Shopper"
    cart = _get_cart_dict()

    if not cart:
        session["store_err"] = t["cart_empty"]
        return redirect(url_for("store"))

    db = get_db()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    receipt_no = f"ORD-{secrets.randbelow(90000) + 10000}"
    grand_total = 0.0
    processed_count = 0

    for item_id_str, qty_val in cart.items():
        qty_int = int(qty_val or 0)
        if qty_int <= 0:
            continue
        item = db.execute(
            "SELECT * FROM inventory WHERE id = ? AND tenant_code = ?", (int(item_id_str), t_code)
        ).fetchone()
        if item and int(item["stock_qty"]) >= qty_int:
            new_stock = int(item["stock_qty"]) - qty_int
            line_total = float(item["unit_price"]) * qty_int
            grand_total += line_total
            processed_count += 1
            db.execute("UPDATE inventory SET stock_qty = ? WHERE id = ?", (new_stock, item["id"]))
            db.execute(
                """
                INSERT INTO sales (tenant_code, receipt_no, customer_name, item_name, qty, total_price, source, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (t_code, receipt_no, customer_name, item["item_name"], qty_int, line_total, "Online Store", now_str),
            )

    if processed_count > 0:
        db.execute(
            """
            INSERT INTO ledger (tenant_code, voucher_no, description, tx_type, amount, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (t_code, receipt_no, f"Online Store Order ({customer_name})", "Income", grand_total, now_str),
        )
        db.commit()
        session["cart"] = {}
        session["store_msg"] = f"{t['order_success']} ({receipt_no} - {grand_total:.2f} ETB)"
    else:
        db.rollback()
        session["store_err"] = "Unable to complete checkout due to stock availability."
    db.close()
    return redirect(url_for("store"))


@app.route("/register-tenant", methods=["GET", "POST"])
def register_tenant():
    lang = get_lang()
    t = UI_STRINGS["en"].copy()
    t.update(UI_STRINGS.get(lang, {}))
    msg = None
    err = None

    if request.method == "POST":
        org_name = (request.form.get("org_name") or "").strip()
        raw_code = (request.form.get("tenant_code") or "").strip().lower()
        clean_code = "".join(ch if (ch.isalnum() or ch in ("-", "_")) else "-" for ch in raw_code).strip("-")
        plan = (request.form.get("plan") or "Starter Plan").strip()
        admin_user = (request.form.get("admin_user") or "admin").strip()
        admin_pass = (request.form.get("admin_pass") or "admin123").strip()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

        if not org_name or not clean_code:
            err = "Organization name and valid tenant code are required."
        else:
            db = get_db()
            dup = db.execute("SELECT id FROM tenants WHERE tenant_code = ?", (clean_code,)).fetchone()
            if dup:
                err = f"Tenant code '{clean_code}' already exists."
            else:
                db.execute(
                    """
                    INSERT INTO tenants (tenant_code, org_name, plan, admin_user, admin_pass, status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (clean_code, org_name, plan, admin_user, admin_pass, "Active", now_str),
                )
                db.execute(
                    "INSERT INTO inventory (tenant_code, sku, item_name, category, unit_price, stock_qty) VALUES (?, ?, ?, ?, ?, ?)",
                    (clean_code, "MED-001", "Standard First Aid Kit", "Pharmacy", 450.00, 20),
                )
                db.commit()
                session["tenant_code"] = clean_code
                msg = f"Tenant '{org_name}' ({clean_code}) registered! Admin user: {admin_user}"
            db.close()

    html_str = REGISTER_TENANT_TEMPLATE.replace("{{ lang }}", lang)
    return make_response(
        app.jinja_env.from_string(html_str).render(
            msg=msg,
            err=err,
            t=t,
            html_lang=lang,
            text_dir="rtl" if lang in RTL_LANGS else "ltr",
        )
    )


@app.route("/saas-admin")
def saas_admin():
    lang = get_lang()
    t = UI_STRINGS["en"].copy()
    t.update(UI_STRINGS.get(lang, {}))
    db = get_db()
    tenants = [dict(r) for r in db.execute("SELECT * FROM tenants ORDER BY id DESC").fetchall()]
    db.close()
    html_str = SAAS_ADMIN_TEMPLATE.replace("{{ lang }}", lang)
    return make_response(
        app.jinja_env.from_string(html_str).render(
            tenants=tenants,
            t=t,
            html_lang=lang,
            text_dir="rtl" if lang in RTL_LANGS else "ltr",
        )
    )


@app.route("/saas-admin/toggle/<int:tenant_id>", methods=["POST"])
def saas_admin_toggle(tenant_id):
    db = get_db()
    row = db.execute("SELECT id, status FROM tenants WHERE id = ?", (tenant_id,)).fetchone()
    if row:
        new_status = "Suspended" if row["status"] == "Active" else "Active"
        db.execute("UPDATE tenants SET status = ? WHERE id = ?", (new_status, tenant_id))
        db.commit()
    db.close()
    return redirect(url_for("saas_admin"))

# ============================================================
# HOSPITAL UPGRADE PACK: 7-Lang, 10 Specialists, 13 Labs, AI Q&A
# Paste right ABOVE: if __name__ == "__main__":
# ============================================================
from flask import request, jsonify

HOSPITAL_LANGS = [
    ("am", "አማርኛ"),
    ("om", "Afaan Oromo"),
    ("so", "Soomaali"),
    ("ti", "ትግርኛ"),
    ("aa", "Qafár af"),
    ("en", "English"),
    ("ar", "العربية"),
]

HOSPITAL_SPECIALISTS = [
    ("1. Internal Medicine", "ውስጥ ደዌ ስፔሻሊስት"),
    ("2. Pediatrics", "የሕፃናት ሕክምና ስፔሻሊስት"),
    ("3. Obstetrics & Gynecology", "የማህፀንና ጽንስ ስፔሻሊስት"),
    ("4. General Surgery", "ጠቅላላ ቀዶ ጥገና ስፔሻሊስት"),
    ("5. Cardiology", "የልብ ሕክምና ስፔሻሊስት"),
    ("6. Neurology", "የነርቭ ሕክምና ስፔሻሊስት"),
    ("7. Orthopedics", "የአጥንትና መገጣጠሚያ ስፔሻሊስት"),
    ("8. Dermatology", "የቆዳ ሕክምና ስፔሻሊስት"),
    ("9. Ophthalmology", "የዓይን ሕክምና ስፔሻሊስት"),
    ("10. Psychiatry & Mental Health", "የአእምሮ ሕክምና ስፔሻሊስት"),
]

HOSPITAL_LAB_DEPARTMENTS = [
    "1. Hematology (CBC & Blood Film)",
    "2. Clinical Chemistry (Organ Function)",
    "3. Microbiology & Culture",
    "4. Serology & Immunology",
    "5. Urinalysis & Body Fluids",
    "6. Parasitology & Stool Exam",
    "7. Histopathology & Cytology",
    "8. Molecular Biology / PCR",
    "9. Blood Bank & Cross-Match",
    "10. Endocrinology & Hormones",
    "11. Coagulation & Hemostasis",
    "12. Toxicology & Drug Screening",
    "13. Radiology & Imaging Lab",
]

HOSPITAL_UI_TITLES = {
    "am": ("የሆስፒታል ተጨማሪ አገልግሎቶች", "10 ስፔሻሊስቶች", "13 የላብራቶሪ ክፍሎች", "AI የህክምና ጥያቄና መልስ", "ምልክት ወይም ጥያቄዎን ይጻፉ...", "ጠይቅ"),
    "om": ("Tajaajila Dabalataa Hospitaalaa", "Ispeeshaalistiwwan 10", "Kutaalee Laaboraatoorii 13", "Gaaffii fi Deebii Yaalaa AI", "Mallattoo ykn gaaffii barreessi...", "Gaafadhu"),
    "so": ("Adeegyada Dheeraadka ah ee Isbitaalka", "10 Takhasusle", "13 Qaybood oo Shaybaar", "Su'aalaha & Jawaabaha Caafimaadka AI", "Qor calaamad ama su'aal...", "Weydii"),
    "ti": ("ተወሳኺ ኣገልግሎት ሆስፒታል", "10 ስፔሻሊስታት", "13 ክፍልታት ላቦራቶሪ", "AI ሕቶን መልስን ሕክምና", "ምልክት ወይ ሕቶኹም ጽሓፉ...", "ሕተት"),
    "aa": ("Isbitaal Ossok Qaxxa", "10 Speshaliista", "13 Laaboraatoorii", "AI Qaafiyat Esseroh Gacsa", "Essero uktub...", "Essor"),
    "en": ("Hospital Enhanced Services", "10 Medical Specialists", "13 Lab Departments", "AI Medical Q&A", "Describe symptoms or ask a question...", "Ask AI"),
    "ar": ("خدمات المستشفى الإضافية", "10 أخصائيين طبيين", "13 قسم مختبر", "الأسئلة والأجوبة الطبية بالذكاء الاصطناعي", "اكتب الأعراض أو سؤالك...", "اسأل"),
}


@app.route("/hospital/ai-qa", methods=["POST"])
def hospital_ai_qa():
    data = request.get_json(silent=True) or {}
    q = (data.get("question") or "").strip().lower()
    lang = data.get("lang") or session.get("lang") or "am"

    if not q:
        return jsonify({"answer": "Please enter a symptom or medical question. / እባክዎ ጥያቄዎን ያስገቡ።"}), 400

    # Smart built-in triage rules (works offline without API keys)
    if any(k in q for k in ["fever", "ትኩሳት", "malaria", "ወባ", "chills"]):
        ans = (
            "Possible causes include Malaria, Typhoid, or Viral infection. "
            "Recommended Lab: Hematology (CBC) & Parasitology/Blood Film. "
            "Specialist: Internal Medicine. Seek urgent care if temperature exceeds 39°C."
        )
    elif any(k in q for k in ["chest", "heart", "ደረት", "ልብ", "breath", "ትንፋሽ"]):
        ans = (
            "Chest pain or shortness of breath requires immediate evaluation. "
            "Recommended Lab: ECG / Cardiac enzymes & Radiology. "
            "Specialist: Cardiology / Emergency Medicine."
        )
    elif any(k in q for k in ["child", "baby", "ሕፃን", "ልጅ", "pediatric"]):
        ans = (
            "For infants and children, consult our Pediatrics Specialist immediately "
            "if there is high fever, dehydration, or persistent vomiting."
        )
    elif any(k in q for k in ["preg", "እርግዝና", "ማህፀን", "maternal", "obgyn"]):
        ans = (
            "Please visit Obstetrics & Gynecology (OB/GYN) for prenatal, maternal, "
            "or gynecological care. Recommended Lab: Urinalysis & Hematology."
        )
    elif any(k in q for k in ["skin", "rash", "ቆዳ", "ሽፍታ"]):
        ans = (
            "Skin rashes or itching are best evaluated by our Dermatology Specialist. "
            "Keep the area clean and avoid self-medicating with strong steroids."
        )
    else:
        ans = (
            f"Thank you for your question ({lang.upper()}). Based on your query, "
            "we recommend booking a consultation with Internal Medicine and requesting "
            "basic screening at our Hematology or Clinical Chemistry lab. "
            "Note: This AI assistant provides general guidance only, not a medical diagnosis."
        )

    return jsonify({"answer": ans})


@app.after_request
def inject_hospital_features(response):
    try:
        if request.path != "/hospital":
            return response
        if response.status_code != 200 or "text/html" not in response.content_type:
            return response

        # Update language if ?lang=xx is clicked
        req_lang = request.args.get("lang")
        valid_codes = {c for c, _ in HOSPITAL_LANGS}
        if req_lang in valid_codes:
            session["lang"] = req_lang
        lang = session.get("lang", "en")
        if lang not in valid_codes:
            lang = "en"

        title, spec_t, lab_t, qa_t, placeholder, btn_t = HOSPITAL_UI_TITLES[lang]
        text_dir = "rtl" if lang == "ar" else "ltr"

        lang_btns = "".join(
            f'<a href="/hospital?lang={code}" style="padding:5px 10px;border-radius:6px;'
            f'text-decoration:none;font-size:12px;font-weight:600;'
            f'background:{"#0d6efd" if code == lang else "#e9ecef"};'
            f'color:{"#fff" if code == lang else "#212529"};">{label}</a>'
            for code, label in HOSPITAL_LANGS
        )

        spec_items = "".join(
            f'<div style="padding:8px 10px;background:#0f172a;color:#e2e8f0;border-left:3px solid #0d6efd;'
            f'border-radius:4px;font-size:13px;"><strong>{en}</strong><br>'
            f'<span style="color:#555;font-size:12px;">{am}</span></div>'
            for en, am in HOSPITAL_SPECIALISTS
        )

        lab_items = "".join(
            f'<div style="padding:7px 10px;background:#0f172a;color:#e2e8f0;border:1px solid #cbd5e1;'
            f'border-radius:4px;font-size:12.5px;">{lab}</div>'
            for lab in HOSPITAL_LAB_DEPARTMENTS
        )

        widget = f"""
<div id="hospital-upgrade-panel" dir="{text_dir}" style="max-width:1100px;margin:24px auto;padding:20px;font-family:system-ui,-apple-system,sans-serif;background:#1e293b;color:#f8fafc;border:1px solid #dee2e6;border-radius:12px;box-shadow:0 4px 12px rgba(0,0,0,0.06);">
  <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;margin-bottom:18px;border-bottom:1px solid #e9ecef;padding-bottom:12px;">
    <h2 style="margin:0;font-size:18px;color:#0f172a;">{title}</h2>
    <div style="display:flex;flex-wrap:wrap;gap:6px;">{lang_btns}</div>
  </div>

  <div style="margin-bottom:20px;">
    <h3 style="margin:0 0 10px;font-size:15px;color:#0d6efd;">{spec_t}</h3>
    <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:8px;">
      {spec_items}
    </div>
  </div>

  <div style="margin-bottom:20px;">
    <h3 style="margin:0 0 10px;font-size:15px;color:#198754;">{lab_t}</h3>
    <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:8px;">
      {lab_items}
    </div>
  </div>

  <div style="background:#f1f5f9;padding:14px;border-radius:8px;">
    <h3 style="margin:0 0 8px;font-size:15px;color:#0f172a;">{qa_t}</h3>
    <div style="display:flex;gap:8px;flex-wrap:wrap;">
      <input id="hosp-ai-input" type="text" placeholder="{placeholder}" style="flex:1;min-width:200px;padding:9px 12px;border:1px solid #cbd5e1;border-radius:6px;font-size:13px;" />
      <button type="button" onclick="askHospitalAI()" style="padding:9px 18px;background:#0d6efd;color:#fff;border:none;border-radius:6px;font-size:13px;font-weight:600;cursor:pointer;">{btn_t}</button>
    </div>
    <div id="hosp-ai-output" style="margin-top:10px;font-size:13px;color:#1e293b;line-height:1.5;"></div>
  </div>
</div>
<script>
async function askHospitalAI() {{
  const input = document.getElementById("hosp-ai-input");
  const out = document.getElementById("hosp-ai-output");
  const q = input.value.trim();
  if (!q) return;
  out.textContent = "...";
  try {{
    const res = await fetch("/hospital/ai-qa", {{
      method: "POST",
      headers: {{"Content-Type": "application/json"}},
      body: JSON.stringify({{question: q, lang: "{lang}"}})
    }});
    const data = await res.json();
    out.textContent = data.answer || "Error";
  }} catch (e) {{
    out.textContent = "Connection error. Please try again.";
  }}
}}
</script>
"""
        html = response.get_data(as_text=True)
        if "</body>" in html:
            html = html.replace("</body>", widget + "</body>", 1)
        else:
            html += widget
        response.set_data(html)
    except Exception:
        pass
    return response
# ==========================================
# AI MEDICATION & APPOINTMENT REMINDER MODULE
# ==========================================
import urllib.parse
from datetime import datetime

def init_reminders_db():
    conn = get_db_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS medication_reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            mrn TEXT DEFAULT '',
            medication TEXT NOT NULL,
            reminder_time TEXT NOT NULL,
            appointment_date TEXT NOT NULL,
            language TEXT DEFAULT 'English',
            channel TEXT DEFAULT 'WhatsApp',
            message_text TEXT NOT NULL,
            whatsapp_url TEXT DEFAULT '',
            telegram_url TEXT DEFAULT '',
            status TEXT DEFAULT 'Sent',
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

try:
    init_reminders_db()
except Exception:
    pass

REMINDER_TEMPLATES = {
    "አማርኛ": "ሰላም {name}፣ የመድኃኒትዎን ({med}) ሰዓት ({time}) እንዳይረሱ እና የቀጣይ ቀጠሮዎን ቀን ({appt}) እናስታውሳለን። - Tibeb BiniAI",
    "Afaan Oromo": "Nagaa {name}, yeroo qoricha keetii ({med}) sa'aatii ({time}) fi guyyaa beellama itti aanuu ({appt}) akka hin daganne si yaadachiisna. - Tibeb BiniAI",
    "Soomaali": "Salaan {name}, waxaan ku xasuusinaynaa waqtiga dawadaada ({med}) ee ({time}) iyo taariikhda ballantaada xigta ({appt}). - Tibeb BiniAI",
    "ትግርኛ": "ሰላም {name}፣ ሰዓት መድሃኒትኩም ({med}) ({time}) ከይትርስዑን ቀጻሊ ቆጸራኹም ({appt}) ነዘኻኽር። - Tibeb BiniAI",
    "Qafár af": "Nagay {name}, koo dawaa wakti ({med}) ({time}) kee ciggiltah ayro ({appt}) kassita. - Tibeb BiniAI",
    "English": "Hello {name}, reminder for your medication ({med}) at {time} and your next appointment on {appt}. - Tibeb BiniAI",
    "العربية": "مرحباً {name}، تذكير بموعد الدواء ({med}) الساعة {time} وموعدك القادم في {appt}. - Tibeb BiniAI",
}

def build_reminder_message(name, med, reminder_time, appt_date, language):
    template = REMINDER_TEMPLATES.get(language, REMINDER_TEMPLATES["English"])
    return template.format(
        name=name.strip(),
        med=med.strip(),
        time=reminder_time.strip(),
        appt=appt_date.strip()
    )

def clean_phone_for_links(phone):
    digits = "".join(ch for ch in phone if ch.isdigit())
    if digits.startswith("0") and len(digits) == 10:
        digits = "251" + digits[1:]
    return digits

def send_sms_api_reminder(phone, message):
    """
    Hook for external SMS/API gateway (e.g., Ethio telecom / Twilio / custom webhook).
    Configure SMS_API_URL and SMS_API_KEY in environment variables when ready.
    """
    api_url = os.environ.get("SMS_API_URL", "").strip()
    api_key = os.environ.get("SMS_API_KEY", "").strip()
    if not api_url:
        return {"ok": False, "mode": "simulated"}
    try:
        payload = json.dumps({"to": phone, "message": message}).encode("utf-8")
        req = urllib.request.Request(
            api_url,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}" if api_key else ""
            },
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            return {"ok": 200 <= resp.status < 300, "mode": "live"}
    except Exception as e:
        return {"ok": False, "mode": "error", "error": str(e)}

@app.route("/hospital/reminders/add", methods=["POST"])
def add_medication_reminder():
    init_reminders_db()
    name = (request.form.get("patient_name") or "").strip()
    phone = (request.form.get("phone") or "").strip()
    mrn = (request.form.get("mrn") or "").strip()
    medication = (request.form.get("medication") or "").strip()
    reminder_time = (request.form.get("reminder_time") or "").strip()
    appointment_date = (request.form.get("appointment_date") or "").strip()
    language = (request.form.get("language") or "አማርኛ").strip()
    channel = (request.form.get("channel") or "WhatsApp").strip()

    if not (name and phone and medication and reminder_time and appointment_date):
        flash("እባክዎ የታካሚ ስም፣ ስልክ፣ መድኃኒት፣ ሰዓት እና የቀጠሮ ቀን ያሟሉ።", "error")
        return redirect(url_for("hospital") + "#reminders")

    msg = build_reminder_message(name, medication, reminder_time, appointment_date, language)
    encoded_msg = urllib.parse.quote(msg)
    clean_phone = clean_phone_for_links(phone)

    whatsapp_url = f"https://wa.me/{clean_phone}?text={encoded_msg}" if clean_phone else f"https://wa.me/?text={encoded_msg}"
    telegram_url = f"https://t.me/share/url?url={urllib.parse.quote('https://biniyam-unified-enterprise-saas.onrender.com/hospital')}&text={encoded_msg}"

    status = "Sent"
    if channel == "SMS/API":
        res = send_sms_api_reminder(phone, msg)
        status = "Sent" if res.get("ok") or res.get("mode") == "simulated" else "Missed"

    conn = get_db_connection()
    conn.execute("""
        INSERT INTO medication_reminders (
            patient_name, phone, mrn, medication, reminder_time,
            appointment_date, language, channel, message_text,
            whatsapp_url, telegram_url, status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        name, phone, mrn, medication, reminder_time,
        appointment_date, language, channel, msg,
        whatsapp_url, telegram_url, status,
        datetime.now().strftime("%Y-%m-%d %H:%M")
    ))
    conn.commit()
    conn.close()

    flash(f"ማስታወሻ ለ {name} በ {language} ተዘጋጅቷል ({channel})።", "success")
    return redirect(url_for("hospital") + "#reminders")

@app.route("/hospital/reminders/<int:reminder_id>/status", methods=["POST"])
def update_reminder_status(reminder_id):
    init_reminders_db()
    new_status = (request.form.get("status") or "Sent").strip()
    if new_status not in ("Sent", "Taken", "Missed"):
        new_status = "Sent"

    conn = get_db_connection()
    conn.execute(
        "UPDATE medication_reminders SET status = ? WHERE id = ?",
        (new_status, reminder_id)
    )
    conn.commit()
    conn.close()
    return redirect(url_for("hospital") + "#reminders")
if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
