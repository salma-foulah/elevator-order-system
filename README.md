# 🛗 Elevator Order System

A multi-user web application that takes an elevator order from product configuration to production, with automatic reference generation, status tracking and an AI assistant that compares a new configuration with products the company already knows.

Final-year project (PFA 2025/2026, EMSI), built during an internship at **Electronic Innovation**, Casablanca (14 June to 31 August 2026).

<p align="center">
  <img src="docs/seller-new-order.jpg" alt="Seller screen: new order with 11 configuration parameters" width="900">
</p>

<table>
  <tr>
    <td><img src="docs/ai-analysis.jpg" alt="AI analysis: classification, similar products with match rate, recommendation"></td>
    <td><img src="docs/login.jpg" alt="Login screen"></td>
  </tr>
  <tr>
    <td align="center"><sub>AI analysis of a configuration</sub></td>
    <td align="center"><sub>Login</sub></td>
  </tr>
</table>

## The problem

Orders were handled through Excel files and a business tool (Odoo). A seller turned the client's needs into a configuration, built a product reference by hand from option codes, and someone checked whether that reference already existed. Information was scattered, a wrong option meant a wrong reference, and nobody could see at a glance who had created an order, whether its reference was verified, or whether production had started.

## What it does

The order follows one path, and each person only sees their own part of it:

**Seller** configures the product → **reference is generated and checked** → **Pilot** reviews and uploads 2 PDFs → order is **ready for production** → **Production** starts and finishes it.

- **Configuration:** the seller picks one option for each of **11 parameters**. The system joins their codes in a fixed order to build the product reference, so nothing is typed by hand.
- **Reference check:** the reference is looked up in the product catalogue and the order is marked as existing or not found.
- **Status workflow:** **8 statuses** with controlled transitions. Starting production on an order that is not ready is rejected, and every change is saved with who made it, when and an optional note.
- **Documents:** the pilot uploads 2 PDFs. The system checks the order, the document number, the PDF format and the user's role. When both are present the order becomes ready for production and the production team is notified.
- **Notifications:** pilots are notified of new orders, production when documents are complete. Users can mark them as read.
- **Access control:** JWT authentication and role-based permissions. A seller can only run the AI analysis on their own orders.

```mermaid
stateDiagram-v2
    [*] --> DRAFT
    DRAFT --> SUBMITTED: submit
    DRAFT --> CANCELLED
    SUBMITTED --> PILOT_REVIEW: pilot takes over
    SUBMITTED --> CANCELLED
    PILOT_REVIEW --> WAITING_FOR_DOCUMENTS: review done
    WAITING_FOR_DOCUMENTS --> READY_FOR_PRODUCTION: PDF 1 + PDF 2 uploaded
    READY_FOR_PRODUCTION --> IN_PRODUCTION: start production
    IN_PRODUCTION --> COMPLETED: finish production
    COMPLETED --> [*]
    CANCELLED --> [*]
```

## The AI assistant

Available on a created order, to the seller who submitted it and to the pilot who handles it. It works in two stages, and the order of the stages is deliberate:

1. **Deterministic comparison.** The backend decodes every known reference with the same option codes the configurator uses, compares it position by position with the order's configuration, and computes a **match rate** and the list of parameters that differ.
2. **Language model comment.** Only that computed result is sent to Google Gemini, with explicit instructions to comment on it and never invent data. Gemini returns a classification, an attention level, a short summary and a recommendation, and the result is saved with the order.

**The AI never decides anything, and the app never depends on it.** If the key is missing, the network fails or the response is invalid, the user still gets the deterministic result (reference, status, similar products) with a message that the summary could not be generated.

**How it was tested:** on the same order, before and after adding a matching reference to the catalogue (a clearly marked demo entry).

| | Classification | Attention | Similar products |
| --- | --- | --- | --- |
| Before | Significantly different | High | None found |
| After | Similar existing product | Low | 100 % match |

## Design decisions

- **Odoo is not integrated on purpose.** The app prepares, checks and tracks orders but never writes to the company's business tool. When a reference does not exist, it tells the pilot, who does the step in Odoo by hand. This keeps the existing system safe and the scope small, and leaves room to integrate later.
- **Own database.** The app does not depend on the company's tools at run time.
- **Configuration snapshot.** Each order stores the options chosen at creation, so its history stays correct even if the catalogue changes later.
- **Status history in its own table**, instead of only overwriting the current status.
- **AI as an independent, non-blocking module** that degrades gracefully.

## Tech stack

| Layer | Technology |
| --- | --- |
| Front end | React, Vite, React Router, Tailwind CSS, Axios, Lucide icons |
| Back end | Python, Django, Django REST Framework |
| Auth | JWT (access and refresh tokens) |
| Database | SQLite (development) |
| AI | Google Gemini through the `google-genai` SDK |
| Design | UML diagrams made with PlantUML |

## Architecture

```text
React + Vite  ──HTTP/JSON──►  Django REST Framework  ──►  SQLite
 (browser)                    │
                              └──HTTPS──►  Gemini API (only when an analysis is requested)
```

The back end has **6 Django modules**, one per functional domain:

| Module | Responsibility |
| --- | --- |
| `accounts` | Users, roles, JWT login |
| `configurator` | Configuration fields and options, reference generation |
| `catalog` | Known references (master data) and the similarity engine |
| `orders` | Orders, status workflow, history, documents, AI analysis |
| `notifications` | Notifications per user |
| `production` | Production follow-up |

```text
elevator-order-system/
├── ElevatorOrderSystem/             # Django REST API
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
python manage.py createsuperuser
python manage.py runserver
```

Then open `http://127.0.0.1:8000/admin/` to create users for each role and enter the reference data. Administrators manage accounts and the catalogue through the Django admin.

### Front end

```bash
cd ElevatorOrderSystem-frontend
npm install
npm run dev
```

The Gemini API key is never committed. Without it the app still runs and the AI analysis falls back to the deterministic result.

### About the demo data

The company's real configuration codes were not available during development, so the 11 parameters use **temporary codes (T01 to T11)**. They exist to validate the generation and lookup logic and are not the company's real codes.

## Testing

The main scenarios were verified manually, through the API and the interface, on data actually stored by the app:

- Reference generation from the 11 codes, and the `NOT_FOUND` result before a matching catalogue entry exists
- A full order lifecycle: submission, pilot review, both documents, automatic move to ready for production, start and finish of production, with a consistent history at each step
- The AI analysis before and after adding a matching reference
- Notifications for pilots (new order) and production (documents complete)

**There is no automated test suite yet.**

## Current limitations and next steps

- The catalogue is filled by hand through the Django admin. Importing it automatically from the company's Excel files is not built yet.
- The `ProductionTask` model, meant for detailed production planning, is not used yet. The workflow relies on the order status only.
- Three apps planned in the project structure (`core`, `customers`, `dashboard`) are not developed.
- Automated tests are the next thing I would add, starting with reference generation and status transitions.

## What I learned

- Turning a manual, Excel-based process into explicit roles, steps and controlled status transitions
- Keeping an AI feature optional and bounded: computing the facts in code and using the language model only to explain them
- Working without final business data, and being explicit about what is placeholder data

## Author

**Salma Foulah** · Engineering student, Networks & Information Systems, EMSI
[LinkedIn](https://linkedin.com/in/salma-foulah-dev) · [Email](mailto:s.foulah7@gmail.com)
