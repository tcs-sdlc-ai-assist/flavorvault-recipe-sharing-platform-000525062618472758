# FlavorVault — Backend API

A FastAPI backend for the FlavorVault recipe management application.

## Prerequisites

- Python 3.10 or later

## Setup

1. **Create and activate a virtual environment:**

   ```bash
   python -m venv .venv
   # Linux / macOS
   source .venv/bin/activate
   # Windows
   .venv\Scripts\activate
   ```

2. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables:**

   ```bash
   cp .env.example .env
   ```

   Edit `.env` and set `SECRET_KEY` to a strong random value for production use.

4. **Run the development server:**

   ```bash
   uvicorn app.main:app --reload
   ```

   The API will be available at `http://127.0.0.1:8000`.

## Demo / Seed Account

On first startup (when `SEED_ON_STARTUP=true` in `.env`), the database is seeded with a default admin account:

| Email              | Password   |
|--------------------|------------|
| admin@example.com  | admin123   |

> **Warning:** Change or disable the seed account before deploying to production.

## API Documentation

Once the server is running, interactive API docs are available at:

- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **ReDoc:** `http://127.0.0.1:8000/redoc`

## License

This project is **private and proprietary**. All rights reserved.
