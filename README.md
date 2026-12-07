# Expense Tracker Dashboard

A Python-based **Expense Tracker Dashboard** built using Streamlit, SQLite, Pandas, and Plotly. This application helps users manage personal expenses, organize spending categories, and visualize their financial activities through interactive charts and graphs.

## Features

- **User Authentication:** Register and log in securely.
- **Dashboard:** View an overview of expense records.
- **Add Expenses:** Record expenses with relevant details.
- **Manage Expenses:** View, edit, and delete expense records.
- **Category Management:** Create and manage expense categories.
- **Data Visualization:** Analyze spending patterns using interactive charts and graphs.
- **Data Import:** Import expense data from CSV files.
- **Profile Management:** Update username, email, and password.
- **Account Management:** Delete an account when required.
- **Email Utilities:** Includes email-related functionality for account-related operations.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Streamlit | Web application interface |
| SQLite | Database management |
| Pandas | Data processing and analysis |
| Plotly Express | Interactive charts and visualizations |
| SMTP | Email functionality |
| python-dotenv | Environment variable management |

## Project Structure

```text
Expense-Tracker/
│
├── app.py
├── auth_guard.py
├── db_utils.py
├── utils.py
├── validators.py
├── test_email.py
│
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
│
└── modules/
    ├── __init__.py
    ├── register.py
    ├── profile.py
    ├── dashboard.py
    ├── add_expense.py
    ├── expenses.py
    ├── categories.py
    ├── add_category.py
    └── charts.py
```

*Note: This structure represents the intended organization of the project. Adjust it if your actual repository contains additional files or folders.*

## Installation and Setup

Follow these steps to run the project on your local machine.

### 1. Clone the Repository

```bash
git clone https://github.com/ranvirCodes/Expense-Tracker.git
```

### 2. Navigate to the Project Directory

```bash
cd Expense-Tracker
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

### 4. Activate the Virtual Environment

For Windows:

```bash
venv\Scripts\activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure Environment Variables

Create a `.env` file in the project root directory using `.env.example` as a reference.

Add the required configuration values:

```env
EMAIL_SENDER=your_email@gmail.com
EMAIL_PASSWORD=your_email_app_password
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
DEBUG=false
```

**Important:** Replace the example values with your own configuration. Never upload your actual `.env` file, email password, or other sensitive credentials to GitHub.

### 7. Run the Application

```bash
streamlit run app.py
```

The application will open in your default web browser.

## Database

The application uses **SQLite** for database management.

It stores application data such as:

- User information
- Expense records
- Expense categories

## Security

The project includes security-related features such as:

- Password hashing for password protection.
- Environment variables for sensitive configuration.
- Input validation to improve data reliability.
- Email-related functionality for account operations.

Sensitive information such as passwords and email credentials should never be committed to the public repository.

## Deployment

The application can be deployed using **Streamlit Community Cloud**.

For deployment:

1. Push the project files to GitHub.
2. Open Streamlit Community Cloud.
3. Connect your GitHub account.
4. Select the `Expense-Tracker` repository.
5. Select the `main` branch.
6. Set `app.py` as the main application file.
7. Configure the required secrets in the Streamlit Cloud settings.
8. Deploy the application.

## Future Improvements

- Cloud database integration.
- Advanced financial reports.
- Monthly budget planning.
- Improved data visualization.
- Additional expense analysis features.

## Author

**Ranvir Singh**

## License

This project is developed for educational purposes.
