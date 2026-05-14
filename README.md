We’ll produce a clean, professional `README.md` for your submission.  
It includes an **overview**, **how to run** (step‑by‑step), and a **technical details** section (stack, API endpoints, database schema, workflow logic).

---

# 📚 Automated Book Generation System – Trial Task

## Overview

This project is a **modular, scalable book generation system** built with FastAPI (Python), MongoDB, and DeepSeek LLM.  
It follows a human‑in‑the‑loop workflow:

1. **Outline stage** – the editor provides a title and mandatory notes; the system generates a structured outline (with a list of chapters).  
2. **Chapter stage** – each chapter is generated separately, with context from all previous chapters.  
3. **Regeneration** – both outlines and chapters can be regenerated using new editor notes.  
4. **Compilation** – all chapters are merged into a final `.txt` file, and an email notification is sent.

The entire system is **containerised** (Docker Compose) and includes an **interactive terminal client** that guides the editor through the whole process.

---

## 🚀 How to Run

### Prerequisites

- **Docker** and **Docker Compose** installed on your machine.
- A **DeepSeek API key** (sign up at [platform.deepseek.com](https://platform.deepseek.com)).
- (Optional) Gmail app password for email notifications.

### 1. Clone or download the project

Ensure the folder structure looks like this:

```
python-backend/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── api/
│   ├── core/
│   ├── middlewares/
│   ├── models/
│   ├── schemas/
│   ├── services/
│   ├── utils/
│   └── book_workflow.py          # terminal client script
├── Dockerfile
├── Dockerfile.client
├── docker-compose.yml
├── requirements.txt
└── .env
```

### 2. Set up environment variables

Create a `.env` file inside `python-backend/` (copy from `.env.example` if provided):

```env
# DeepSeek
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxx
DEEPSEEK_URL=https://api.deepseek.com
MODEL_VERSION=deepseek-chat

# MongoDB (used by backend – override inside compose)
MONGO_URI=mongodb://root:root@mongodb:27017

# SMTP for email notifications (optional)
SMTP_EMAIL=your-email@gmail.com
SMTP_PASSWORD=your_gmail_app_password
```

### 3. Start the backend and MongoDB

From the `python-backend/` directory:

```bash
docker compose up -d mongodb python-backend
```

Wait a few seconds for the backend to fully start. Check logs with:

```bash
docker compose logs -f python-backend
```

You should see `Application startup complete`.

### 4. Run the interactive client

```bash
docker compose run --rm client
```

Now follow the on‑screen menu:

- **Signup** (first user becomes admin) or **Login**.
- Enter a **book title** and **mandatory notes**.
- Review the generated outline – you can **regenerate** it with new notes if needed.
- The system will automatically extract the chapter list from the outline.
- For each chapter, you can **regenerate** it with additional notes.
- Finally, **compile** the book – the `.txt` file is saved in `../books/` (outside the container) and an email is sent to the user’s registered address.

### 5. Stop the system

```bash
docker compose down
```

---

## ⚙️ Technical Details

### Stack

| Component       | Technology                           |
|----------------|--------------------------------------|
| **Backend API** | FastAPI (Python 3.12)                |
| **Database**    | MongoDB (with PyMongo)               |
| **LLM**         | DeepSeek API (via HTTPX, async)      |
| **Auth**        | Session‑based (HttpOnly cookies)     |
| **Email**       | SMTP (Gmail) – `smtplib`             |
| **Container**   | Docker & Docker Compose              |
| **Client**      | Python terminal script (Requests, Colorama) |

### API Endpoints (prefix `/api/v1`)

| Method | Endpoint                         | Description                                  |
|--------|----------------------------------|----------------------------------------------|
| POST   | `/auth/signup`                   | Create new user (first becomes admin)        |
| POST   | `/auth/login`                    | Login, receive session cookie                |
| POST   | `/auth/logout`                   | Destroy session                              |
| POST   | `/book/outline`                  | Generate outline from title + notes          |
| GET    | `/book/outline/{node_id}`        | Retrieve an outline by its key               |
| PUT    | `/book/outline/regenerate`       | Regenerate outline with new notes            |
| POST   | `/book/chapter`                  | Generate a single chapter                    |
| PUT    | `/book/chapter/regenerate`       | Regenerate a chapter with new notes          |
| GET    | `/book/my-nodes`                 | List all user’s outline/chapter nodes        |
| POST   | `/book/compile?outline_node_id=` | Compile all chapters of an outline into `.txt`, send email |

> All protected endpoints require a valid session cookie (handled automatically by the client).

### Database Schema (MongoDB)

Collection: `book_nodes`

```json
{
  "node_id": "uuid",
  "user_id": "string",
  "type": "outline | chapter",
  "title": "string",                    // for outline
  "notes_before": "string",             // for outline
  "generated_outline": "string",
  "outline_short": "string",
  "chapters_list": ["string"],          // extracted chapter titles
  "outline_node_id": "uuid",            // for chapters
  "chapter_index": 1,                   // for chapters
  "chapter_title": "string",
  "chapter_notes": "string",
  "generated_chapter": "string",
  "chapter_short": "string",
  "status": "outline_generated | outline_regenerated | chapter_generated | chapter_regenerated",
  "created_at": "ISODate",
  "updated_at": "ISODate",
  "version": 1
}
```

Indexes: `node_id` (unique), `user_id`, `outline_node_id`, `chapter_index`.

### Workflow Logic

1. **Outline stage**  
   - Editor must provide `notes_before` (enforced by Pydantic).  
   - Outline is generated via DeepSeek.  
   - Chapter titles are parsed from the LLM response.  
   - Editor can regenerate outline with new notes (old version is overwritten, version counter increments).

2. **Chapter stage**  
   - Before generating chapter *N*, the system fetches all previous chapters (`chapter_index < N`) and uses their short summaries as context.  
   - Each chapter can be regenerated independently; new notes are passed to the LLM.  
   - Regeneration does **not** affect other chapters.

3. **Compilation**  
   - All chapters of an outline are merged in order.  
   - The final `.txt` file is offered for download.  
   - An email notification is sent (background task) to the user’s registered email.

### Security

- **Session authentication** – random UUIDs stored in MongoDB with expiry (7 days).  
- **HttpOnly cookies** prevent XSS.  
- **User isolation** – all queries include `user_id` (from middleware).  
- **Admin role** – first signup becomes admin; additional admins cannot be created through the API (only one‑time admin endpoint, but not exposed in the client).

### Why This Approach?

- **FastAPI** gives automatic OpenAPI docs, async support, and easy dependency injection.  
- **MongoDB** flexible schema handles heterogeneous nodes (outline vs chapter).  
- **PyMongo + `asyncio.to_thread`** – simple, non‑blocking DB operations.  
- **DeepSeek via HTTPX** – direct, lightweight, no extra SDK dependencies.  
- **Terminal client** – full human‑in‑the‑loop without building a UI.  
- **Docker** – one‑command setup for the evaluator.

---

## 📦 Deliverables (for submission)

- GitHub repository or ZIP containing:
  - All source code (`app/`, `Dockerfile`, `Dockerfile.client`, `docker-compose.yml`, `requirements.txt`, `.env.example`).
  - This `README.md`.
  - A sample compiled book (e.g., `sample_book.txt`).
  - Screenshots of the database structure (e.g., `mongodb_collection.png`).
- Loom video (explaining the system and showing a live run) – URL submitted separately.

---

## 🧪 Testing the System (Quick Demo)

1. Run `docker compose up -d mongodb python-backend`
2. Run `docker compose run --rm client`
3. Sign up as `admin` (email: `admin@example.com`, username: `admin`, password: `admin123`).
4. Enter title: *“The Future of AI”* and notes: *“Write for beginners, focus on practical examples”*.
5. Outline appears – choose “Proceed”.
6. Chapters will be generated one by one – accept or regenerate each.
7. Compile the book – download `books/The_Future_of_AI.txt` and receive an email.

---

## 👤 Author

**Muhammad Huzaifa** – Full Stack AI Developer  
Submission date: May 2025

---

*For any questions, please refer to the code comments*