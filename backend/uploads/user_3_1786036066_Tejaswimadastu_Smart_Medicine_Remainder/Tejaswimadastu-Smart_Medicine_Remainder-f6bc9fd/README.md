# 💊 MediPal – Smart Medicine Reminder System

## Overview

MediPal is a Python-based Smart Medicine Reminder application designed to help patients and caregivers manage medication schedules efficiently. The system enables users to store patient information, caregivers, medicines, prescriptions, and reminders while automatically generating notifications for scheduled doses.

The goal of MediPal is to reduce missed medications, improve treatment adherence, and simplify healthcare management through automated reminders and centralized medication tracking.

---

## Problem Statement

Patients taking multiple medications often struggle to remember dosage timings, leading to missed doses, incorrect intake schedules, and potential health risks.

MediPal addresses this challenge by providing an automated reminder and notification system that ensures medicines are taken on time while maintaining accurate prescription records.

---

## Features

### Patient Management

* Add and manage patient records
* Store personal and contact information
* View patient details

### Caregiver Management

* Register caregivers
* Link caregivers to patients
* Track caregiver-patient relationships

### Medicine Management

* Store medicine details
* Track dosage information
* Record expiry dates
* Configure intake schedules

### Prescription Management

* Create prescriptions
* Link medicines to patients
* Define treatment duration and instructions

### Smart Reminder System

* Schedule medication reminders
* Automatic reminder generation
* Track reminder status

### Notification System

* Notify users of pending medication doses
* Maintain notification history
* Improve medication adherence

---

## Technology Stack

### Backend

* Python 3.11+

### Database

* Supabase

### Scheduling

* APScheduler

### Configuration Management

* Python-dotenv

### Development Tools

* Git & GitHub

---

## Project Structure

```text
Smart_Medicine_Reminder/
│
├── .env
├── requirements.txt
├── README.md
│
└── src/
    ├── cli/
    │   ├── main.py
    │   └── scheduler.py
    │
    ├── dao/
    │   ├── patient_dao.py
    │   ├── caregiver_dao.py
    │   ├── medicine_dao.py
    │   ├── prescription_dao.py
    │   ├── reminder_dao.py
    │   └── notification_dao.py
    │
    └── services/
        ├── patient_service.py
        ├── caregiver_service.py
        ├── medicine_service.py
        ├── prescription_service.py
        ├── reminder_service.py
        └── notification_service.py
```

---

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/Tejaswimadastu/Smart_Medicine_Remainder.git
cd Smart_Medicine_Remainder
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate the environment:

**Windows**

```bash
venv\Scripts\activate
```

**Linux/macOS**

```bash
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file:

```env
SUPABASE_URL=your_supabase_url
SUPABASE_KEY=your_supabase_api_key
```

> Never commit API keys or secrets to GitHub.

---

## Database Schema

### Patients

| Column     | Description               |
| ---------- | ------------------------- |
| patient_id | Unique patient identifier |
| name       | Patient name              |
| age        | Age                       |
| gender     | Gender                    |
| contact    | Phone number              |
| email      | Email address             |
| address    | Residential address       |

### Caregivers

| Column              | Description                 |
| ------------------- | --------------------------- |
| caregiver_id        | Unique caregiver identifier |
| name                | Caregiver name              |
| contact             | Phone number                |
| email               | Email address               |
| relationship        | Relationship to patient     |
| assigned_patient_id | Linked patient              |

### Medicines

| Column       | Description                |
| ------------ | -------------------------- |
| medicine_id  | Unique medicine identifier |
| name         | Medicine name              |
| dosage       | Dosage details             |
| expiry_date  | Expiration date            |
| intake_times | Scheduled intake times     |
| description  | Additional information     |

### Prescriptions

| Column          | Description             |
| --------------- | ----------------------- |
| prescription_id | Prescription identifier |
| patient_id      | Linked patient          |
| medicine_id     | Linked medicine         |
| start_date      | Treatment start date    |
| end_date        | Treatment end date      |
| instructions    | Usage instructions      |

### Reminders

| Column          | Description             |
| --------------- | ----------------------- |
| reminder_id     | Reminder identifier     |
| prescription_id | Linked prescription     |
| reminder_time   | Scheduled reminder time |
| status          | Pending/Completed       |

### Notifications

| Column          | Description             |
| --------------- | ----------------------- |
| notification_id | Notification identifier |
| reminder_id     | Linked reminder         |
| sent_time       | Notification timestamp  |
| delivery_status | Sent/Failed             |

---

## Running the Application

Navigate to the source folder:

```bash
cd src
python -m cli.main
```

---

## Menu Options

```text
1. Add Patient
2. View Patients
3. Add Caregiver
4. View Caregivers
5. Add Medicine
6. View Medicines
7. Add Prescription
8. View Prescriptions
9. Add Reminder
10. View Reminders
11. View Notifications
12. Exit
```

---

## Workflow

```text
Add Patient
      ↓
Add Caregiver
      ↓
Add Medicine
      ↓
Create Prescription
      ↓
Schedule Reminder
      ↓
Automatic Notification
```

---

## Future Enhancements

* Web-based dashboard
* Mobile application support
* SMS notifications
* Email reminders
* WhatsApp integration
* Medication adherence analytics
* Multi-patient support
* Cloud deployment

---

## Applications

* Personal Medication Management
* Elderly Care Assistance
* Chronic Disease Monitoring
* Hospital Patient Tracking
* Healthcare Reminder Systems

---

## Author

**Tejaswi Madastu**

GitHub: https://github.com/Tejaswimadastu

---

## License

This project is licensed under the MIT License.
