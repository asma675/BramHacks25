# 🪐 BramHacks 2025 Project

A monorepo setup with Next.js frontend and FastAPI backend for our hackathon project.

## 🏗️ Project Structure

```
bramhacks25/
├── web/          # Next.js frontend
├── api/          # FastAPI backend
├── package.json  # Root scripts
└── .gitignore    # Git ignore rules
```

## ⚙️ Prerequisites

Before you start, make sure you have these installed:

| Tool   | Version | Purpose                             |
| ------ | ------- | ----------------------------------- |
| Bun    | ≥1.1    | Package manager and frontend runner |
| Python | ≥3.10   | Backend runtime                     |
| Git    | latest  | Version control                     |

## 🚀 Setup Instructions

### Frontend Setup (Next.js)

```bash
cd web
bun install
bun run dev
```

### Backend Setup (FastAPI)

```bash
cd api
python -m venv .venv
# On Windows:
.venv\Scripts\activate
# On Mac/Linux:
source .venv/bin/activate

pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8000
```

### Running Both Services

From the root directory, run these commands in separate terminals:

**Terminal 1 - Frontend:**

```bash
bun run dev:web
```

**Terminal 2 - Backend:**

```bash
bun run dev:api
```

This will start:

- Frontend: http://localhost:3000
- Backend: http://localhost:8000

## 🔗 API Endpoints

The FastAPI backend currently provides:

- `GET /health` - Health check endpoint
- `GET /hello` - Sample hello world endpoint

## 🌐 Environment Variables

Create these files as needed:

**web/.env.local**

```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

**api/.env**

```
# Add your backend environment variables here
```

## 📦 Dependencies

### Frontend (web/package.json)

- Next.js 16.0.1
- React 19.2.0
- TypeScript
- Tailwind CSS 4
- ESLint

### Backend (api/requirements.txt)

- FastAPI 0.121.0
- Uvicorn 0.38.0
- Pydantic 2.12.4

## 🧹 What's Ignored

The `.gitignore` excludes:

- Node modules and build artifacts
- Python virtual environments
- Environment files (.env)
- OS-specific files

## 💡 Development Tips

- Use two terminals for frontend and backend development
- The FastAPI backend includes CORS middleware configured for localhost:3000
- Keep pull requests focused on either web/ or api/ changes
- Don't commit environment files - only commit .env.example if needed

---
