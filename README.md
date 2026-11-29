# 🛗 Elevator Order System

A multi-role web application that centralises elevator order processing, from the seller's configuration to production, with an AI assistant that spots near-duplicate configurations.

Built as my PFA project (2025/2026) during my internship at Electronic Innovation, Casablanca.

<!-- Add 2 or 3 screenshots here, e.g. the order form, the status tracker, the AI suggestion panel -->
<!-- ![Order form](docs/order-form.png) -->

## The problem

Elevator orders pass through sellers, pilots, production and administrators. Without one shared tool, product references get mistyped and nobody can see where an order stands.

## What it does

- **Four roles:** seller, pilot, production, administrator, each with their own view and permissions
- **Reference generation and validation:** assembles **11 parameters** into one product reference and checks it against the reference catalogue
- **Order tracking:** **8 controlled statuses**, a full change history and automatic notifications
- **Production trigger:** uploading **2 PDF documents** moves the order into production
- **AI assistant:** compares a new configuration with existing ones using deterministic matching plus Google Gemini, and shows a match rate. If the model is unavailable, the app **falls back to deterministic matching only**. In testing, it detected a 100 % match once the reference had been added.

## Tech stack

| Layer | Technology |
| --- | --- |
| Front end | React, Vite, Tailwind CSS |
| Back end | Django, Django REST Framework (6 modules) |
| Auth | JWT |
| Database | SQLite |
| AI | Google Gemini API |

## Architecture

```text
elevator-order-system/
├── ElevatorOrderSystem/             # Django REST API (6 modules)
├── ElevatorOrderSystem-frontend/    # React + Vite app
└── README.md
```

## Getting started

### Back end

```bash
cd ElevatorOrderSystem
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # Windows: copy .env.example .env, then add your own keys
python manage.py migrate
python manage.py runserver
```

### Front end

```bash
cd ElevatorOrderSystem-frontend
npm install
npm run dev
```

The API key is never committed. Without it, the app still runs and uses deterministic matching only.

## What I learned

- Designing role-based permissions and a controlled status workflow in Django REST Framework
- Making an AI feature optional, so the product keeps working when the model does not
- Validating generated data against a reference catalogue instead of trusting free text

## Author

**Salma Foulah** · Engineering student, Networks & Information Systems, EMSI
[LinkedIn](https://linkedin.com/in/salma-foulah-dev) · [Email](mailto:s.foulah7@gmail.com)
