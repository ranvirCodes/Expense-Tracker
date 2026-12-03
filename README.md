# Expense Tracker Dashboard

A Python-based Expense Tracker Dashboard built using **Streamlit, SQLite, Pandas, and Plotly**. This application helps users manage their personal expenses, organize spending categories, and visualize their financial activities through interactive charts.

## Features

- **User Authentication:** Register and log in securely.
- **Dashboard:** View an overview of your expense records.
- **Add Expenses:** Record expenses with relevant details.
- **Manage Expenses:** View, edit, and delete expense records.
- **Category Management:** Create and manage expense categories.
- **Data Visualization:** Analyze spending patterns using interactive charts and graphs.
- **Data Import:** Import expense data from CSV files.
- **Profile Management:** Update username, email, and password.
- **Account Management:** Delete your account when required.
- **Email Utilities:** Includes email-related functionality.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Streamlit | User interface and web application |
| SQLite | Database management |
| Pandas | Data processing and analysis |
| Plotly Express | Interactive charts and visualizations |
| SMTP | Email functionality |

## Project Structure

```text
Expense-Tracker-Dashboard/
│
├── app.py
├── auth_guard.py
├── db_utils.py
├── utils.py
├── validators.py
├── test_email.py
├── .env.example
├── .gitignore
│
├── register.py
├── profile.py
├── dashboard.py
├── add_expense.py
├── expenses.py
├── categories.py
├── add_category.py
└── charts.py
```

## Installation and Setup

**1. Clone the repository**

```bash
git clone https://github.com/ranvirCodes/Expense-Tracker-Dashboard.git
```

**2. Open the project directory**

```bash
cd Expense-Tracker-Dashboard
```

**3. Create a virtual environment (optional but recommended)**

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

**4. Install the required dependencies**

```bash
pip install streamlit pandas plotly python-dotenv
```

Install any additional packages required by the project.

**5. Configure environment variables**

Create your `.env` file using `.env.example` and add the required configuration values.

**6. Run the application**

```bash
streamlit run app.py
```

The application will open in your default web browser.

## Database

The application uses SQLite to store user information, expense records, and expense categories.

## Security

- Password hashing is used for password protection.
- Environment variables are used for sensitive configuration.
- Input validation is implemented to improve data reliability.

## Future Improvements

- Cloud database integration.
- Advanced financial reports.
- Monthly budget planning.
- Deployment as an online application.

## Author

**Ranvir Singh**

## License

This project is developed for educational purposes.
