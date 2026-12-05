# 🧾 Smart Billing System

A billing and inventory management project built with **Python**. The repository preserves the original desktop application and also includes a live web version for browser-based billing.

## 🌐 Live Web Application

**Live demo:** https://smart-billing-web.onrender.com

The web application is built with Flask and deployed on Render. It uses Neon PostgreSQL for persistent cloud database storage.

> The live demo requires admin login credentials. The repository does not contain deployment passwords or database secrets.

## ✨ Web Application Features

- 🔐 Admin login and session-based access
- 📊 Dashboard with product count, bill count, today's sales, total revenue, and recent bills
- 📦 Product and inventory management
  - Add products with category, price, and opening stock
  - Automatically generated product codes
- 🧾 Billing
  - Customer name and mobile number
  - Multiple products in one bill
  - GST options (0%, 5%, 12%, and 18%)
  - Discount support and automatic total calculation
  - Stock quantity updated after successful billing
- 📚 Bill history and individual invoice details
- 🖨️ Printable invoices
- 📈 Sales reports

## 🖥️ Original Desktop Application

The repository also contains the original desktop-based Smart Billing System developed using Python, Tkinter, and SQLite.

Desktop features include:
- Login system
- Product management
- Customer and product selection for billing
- Automatic bill calculation
- Bill generation and printing
- SQLite database integration
- Reports module

## 🛠️ Technology Stack

### Web version
- Python
- Flask
- PostgreSQL (Neon)
- psycopg (PostgreSQL adapter)
- HTML and CSS
- Render (deployment)

### Desktop version
- Python 3
- Tkinter
- SQLite3
- ReportLab (PDF generation)

## 📁 Project Structure

```
Smart-Billing-System/
├── webapp/
│   ├── app.py
│   └── requirements.txt
├── main.py
├── login.py
├── dashboard.py
├── products.py
├── billing.py
├── reports.py
├── database.py
└── README.md
```

*The web application is in the `webapp/` directory. The original desktop application files are retained separately.*

## 🚀 Run the Web Version Locally

1. Clone the repository:

```bash
git clone https://github.com/divyamishraa2802/Smart-Billing-System.git
cd Smart-Billing-System
```

2. Install the web dependencies:

```bash
pip install -r webapp/requirements.txt
```

3. Set the required environment variables before starting the app:

- `DATABASE_URL`: PostgreSQL connection string
- `ADMIN_USERNAME`: admin login username
- `ADMIN_PASSWORD`: admin login password
- `SECRET_KEY`: a long, random Flask session secret

4. Start the Flask application from the `webapp/` directory:

```bash
cd webapp
python app.py
```

## 🖥️ Run the Original Desktop Version

Install the desktop dependency:

```bash
pip install reportlab
```

Then run:

```bash
python main.py
```

## ☁️ Deployment

- **Application hosting:** Render
- **Database:** Neon PostgreSQL
- **Web service URL:** https://smart-billing-web.onrender.com

Deployment configuration and secrets are managed through the hosting provider's environment settings. Never commit passwords, API keys, or database connection strings to GitHub.

## 👩‍💻 Author

**Divya Mishra**

- GitHub: https://github.com/divyamishraa2802
- Project repository: https://github.com/divyamishraa2802/Smart-Billing-System
