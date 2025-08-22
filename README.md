# Paywall Dashboard - Streamlit Dashboard with Authentication

A secure dashboard application built with Streamlit featuring user authentication and a modern UI using streamlit-shadcn-ui.

## Features

- User authentication with username/password
- Role-based access control
- Interactive dashboard with metrics and charts
- Modern UI components using shadcn
- Responsive layout

## Installation

```bash
# Create and activate virtual environment
cd Paywall-Dashboard
python -m venv .venv
.venv\Scripts\activate.bat

# Install dependencies
pip install -r requirements.txt 

```
## Usage

```bash
streamlit run app.py

```
## Default Login Credentials

```bash
Username: jsmith
Password: abc123

```

## Directory Structure

```bash

├── app.py              # Main application
├── config.yaml         # Authentication configuration
├── requirements.txt    # Dependencies
├── .env                # Database credential
├── .env.example        # Example Database credential
└── .gitignore

```

## Tech Stack

```bash

Python 3.x
Streamlit
streamlit-authenticator
streamlit-shadcn-ui

```

## .env file - Database credential

```bash
DB_USER=dashboarddev
DB_PASSWORD=CLh!3yetKNxVJptDQX6$#5e8%B
DB_HOST=3.89.111.44
DB_PORT=3306
DB_NAME=paywalldev
```