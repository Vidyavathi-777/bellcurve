# SHSAT Center - Local Development Setup

This repository contains both the frontend and backend for the SHSAT Center application. This guide will help you set up and run both components locally.

## Project Structure

```
.
├── shsat-backend/          # FastAPI Backend
└── shsat/                  # React Frontend (Vite + TypeScript)
```

## Prerequisites

Before you begin, ensure you have the following installed on your system:

- **Python 3.8+** (for backend)
- **Node.js 18+** and **npm** (for frontend)
- **Git**
- **Supabase account** (for database)
- **Stripe account** (for payments - optional for basic development)

## Backend Setup (FastAPI)

### 1. Navigate to Backend Directory
```bash
cd shsat-backend
```

### 2. Create Virtual Environment
```bash
python -m venv venv
```

### 3. Activate Virtual Environment

**On macOS/Linux:**
```bash
source venv/bin/activate
```

**On Windows:**
```bash
venv\Scripts\activate
```

### 4. Install Dependencies
```bash
pip install -r requirements.txt
```

### 5. Environment Variables

Create a `.env` file in the `shsat-backend/` directory with the following variables:

```env
# Database
SUPABASE_URL=your_supabase_project_url
SUPABASE_SERVICE_ROLE_KEY=your_supabase_service_role_key

# Stripe (Optional for basic development)
STRIPE_SECRET_KEY=your_stripe_secret_key
STRIPE_WEBHOOK_SECRET=your_stripe_webhook_secret

# Email Service (Optional)
RESEND_API_KEY=your_resend_api_key
EMAIL_FROM=your_email@domain.com
SENDER_EMAIL=SHSAT Info <noreply@yourdomain.com>

# Environment
ENVIRONMENT=development

# PDF Storage Path (adjust to your local path)
PDF_STORAGE_PATH=/path/to/your/shsat-backend/app/storage/pdfs
```

### 6. Database Setup

1. **Create a Supabase project** at [supabase.com](https://supabase.com)
2. **Run the schema setup:**
   ```bash
   # Connect to your Supabase database and run:
   psql -h your-project-ref.supabase.co -p 5432 -d postgres -U postgres -f app/db/schema.sql
   ```
   Or use the Supabase SQL Editor to run the contents of `app/db/schema.sql`

3. **Run additional migrations:**
   ```bash
   # Run migration files in app/db/migrations/ if needed
   ```

### 7. Run Backend Server
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The backend will be available at: `http://localhost:8000`

## Frontend Setup (React + Vite)

### 1. Navigate to Frontend Directory
```bash
cd shsat
```

### 2. Install Dependencies
```bash
npm install
```

### 3. Environment Variables

Create a `.env` file in the `shsat/` directory with the following variables:

```env
# API Configuration
VITE_API_URL=http://localhost:8000

# Supabase Configuration
VITE_SUPABASE_URL=your_supabase_project_url
VITE_SUPABASE_ANON_KEY=your_supabase_anon_key
```

### 4. Run Frontend Development Server
```bash
npm run dev
```

The frontend will be available at: `http://localhost:8080`

## Quick Start (Both Services)

To run both services simultaneously, you can use two terminal windows:

### Terminal 1 (Backend):
```bash
cd shsat-backend
source venv/bin/activate  # or venv\Scripts\activate on Windows
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Terminal 2 (Frontend):
```bash
cd shsat
npm run dev
```

## Available Scripts

### Backend Scripts
- `uvicorn app.main:app --reload` - Start development server with hot reload
- `python -m pytest` - Run tests (if test files exist)

### Frontend Scripts
- `npm run dev` - Start development server
- `npm run build` - Build for production
- `npm run build:dev` - Build for development
- `npm run preview` - Preview production build
- `npm run lint` - Run ESLint

## API Documentation

Once the backend is running, you can access:
- **API Documentation (Swagger)**: `http://localhost:8000/docs`
- **Alternative API Docs (ReDoc)**: `http://localhost:8000/redoc`
- **Health Check**: `http://localhost:8000/health`

## Key Features

### Backend Features
- FastAPI with automatic API documentation
- Supabase integration for database operations
- Stripe integration for payment processing
- Email service integration with Resend
- CORS configured for frontend communication
- Comprehensive question and quiz management
- User management and authentication

### Frontend Features
- React 18 with TypeScript
- Vite for fast development and building
- Tailwind CSS for styling
- Radix UI components
- React Hook Form for form management
- React Router for navigation
- Zustand for state management
- React Query for data fetching

## Database Schema

The application uses the following main tables:
- `user_info` - User information and profiles
- `quiz_questions` - Question bank
- `quiz_attempts` - User quiz attempts and results
- Additional tables for chapters, topics, sub-topics, and specialized question types

## Troubleshooting

### Common Issues

1. **Backend won't start:**
   - Ensure all environment variables are set correctly
   - Check that Python virtual environment is activated
   - Verify all dependencies are installed

2. **Frontend can't connect to backend:**
   - Ensure `VITE_API_URL` points to the correct backend URL
   - Check that backend is running on the specified port
   - Verify CORS settings in backend

3. **Database connection issues:**
   - Verify Supabase credentials in `.env` file
   - Check network connectivity to Supabase
   - Ensure database schema is properly set up

4. **Environment variables not loading:**
   - Ensure `.env` files are in the correct directories
   - Check that variable names match exactly (case-sensitive)
   - Restart development servers after changing environment variables

### Port Conflicts
- Backend runs on port `8000` by default
- Frontend runs on port `8080` by default
- Change ports in the respective configuration files if needed

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test your changes locally
5. Submit a pull request

## Support

For questions or issues with local development setup, please:
1. Check this README for common solutions
2. Review the application logs for error messages
3. Ensure all prerequisites are properly installed
4. Verify environment variables are correctly configured

## Production Deployment

This setup is for local development only. For production deployment:
- Backend: Configure proper environment variables and deploy to your preferred platform
- Frontend: Build the application (`npm run build`) and deploy the `dist` folder
- Database: Use production Supabase instance with proper security configurations
- Environment: Set `ENVIRONMENT=production` and configure appropriate security settings 