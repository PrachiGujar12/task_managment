# Task Management System (TaskFlow)

A web-based Task Management System developed using Python Flask that helps administrators and users manage tasks, track progress, organize work, and monitor task activities.

## 🚀 Project Overview

TaskFlow is a task management web application designed to simplify task organization and improve productivity.

The application provides separate dashboards for administrators and users. Administrators can manage the system, while users can create, update, organize, and track their tasks.

## ✨ Features

### Admin Module
- Admin login and authentication.
- Admin dashboard.
- Manage users.
- Manage tasks.
- Manage task categories.
- Monitor task activities.
- View task details.

### User Module
- User registration and login.
- Personalized user dashboard.
- Create new tasks.
- Edit and update tasks.
- View task details.
- Manage task priorities.
- Track task status.
- Add task comments.
- View task activity history.
- Calendar view for task management.

### Task Management
- Task creation and assignment.
- Task categories and labels.
- Task priority management.
- Task status tracking.
- Due date management.
- Overdue task tracking.
- Search and filter tasks.

## 🛠️ Technologies Used

**Backend:**
- Python
- Flask
- Flask-SQLAlchemy
- Flask-Login
- Flask-Migrate
- Flask-WTF

**Frontend:**
- HTML5
- CSS3
- Bootstrap 5
- JavaScript

**Database:**
- SQLite / MySQL (depending on configuration)

**Development Tools:**
- Visual Studio Code
- Git
- GitHub
- Python Virtual Environment

## 📁 Project Structure

```text
task_management_system/
│
├── app/
│   ├── admin/
│   ├── auth/
│   ├── main/
│   ├── models/
│   ├── static/
│   ├── tasks/
│   ├── templates/
│   ├── user/
│   │
│   ├── __init__.py
│   └── extensions.py
│
├── instance/
│
├── migrations/
│
├── .env
├── .gitignore
├── config.py
├── README.md
├── requirements.txt
└── run.py
```

## ⚙️ Installation and Setup

Follow these steps to run the project locally.

### 1. Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

### 2. Navigate to the Project Directory

```bash
cd task_management_system
```

### 3. Create a Virtual Environment

```bash
python -m venv .venv
```

### 4. Activate the Virtual Environment

**Windows:**

```bash
.venv\Scripts\activate
```

**Mac/Linux:**

```bash
source .venv/bin/activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure Environment Variables

Create a `.env` file in the project root directory.

Example:

```env
SECRET_KEY=your_secret_key
```

Configure your database connection according to your `config.py` settings.

### 7. Initialize the Database

If using Flask-Migrate:

```bash
flask db upgrade
```

If migrations have not been created yet, initialize them first:

```bash
flask db init
flask db migrate -m "Initial migration"
flask db upgrade
```

### 8. Run the Application

```bash
python run.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000/
```

## 📌 Task Status

The application supports the following task statuses:

- TODO
- IN_PROGRESS
- IN_REVIEW
- BLOCKED
- COMPLETED

## 📌 Task Priorities

Tasks can be categorized by priority:

- LOW
- MEDIUM
- HIGH
- URGENT

## 🔐 Authentication and Authorization

- User authentication using Flask-Login.
- Password-based login.
- Separate admin and user access.
- Role-based access control.
- Protected application routes.
- CSRF protection using Flask-WTF.

## 🗄️ Database Management

The application uses SQLAlchemy ORM for database operations.

Flask-Migrate is used to manage database schema changes and migrations.

## 🌐 Future Enhancements

- Email notifications for task assignments.
- Task deadline reminders.
- Dashboard analytics and reports.
- File attachments for tasks.
- Improved task collaboration.
- Deployment to a cloud hosting platform.

## 👩‍💻 Author

**Prachi Gujar**

GitHub: https://github.com/PrachiGujar12/task_managment

## 📄 License

This project is developed for learning and portfolio purposes.