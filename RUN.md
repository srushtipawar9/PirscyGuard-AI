# PiracyGuard AI - Running the Project

## Project Structure

```
PiracyGuard-AI-main/
├── backend/              # FastAPI backend
│   ├── app.py           # Main FastAPI application
│   ├── database.py      # SQLite database operations
│   ├── models.py        # Pydantic models
│   └── ml_service.py    # ML model inference
├── client/              # Client plugin simulation
│   └── plugin.py        # Plugin that sends usage data
├── frontend/            # Streamlit dashboard
│   └── dashboard.py    # Admin dashboard
├── model/               # Trained ML model
│   ├── piracy_model.pkl
│   ├── scaler.pkl
│   └── features.json
├── database/            # SQLite database (created automatically)
├── requirements.txt    # Python dependencies
└── RUN.md             # This file
```

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Start the Backend Server

```bash
python backend/app.py
```

The server will:
- Initialize the SQLite database
- Load the ML model
- Start at http://localhost:8000

### 3. Run the Client Plugin (Simulation)

Open a new terminal and run:

```bash
python client/plugin.py
```

This will send 5 mock usage data requests to the API and display predictions.

### 4. Launch the Admin Dashboard

Open a new terminal and run:

```bash
streamlit run frontend/dashboard.py
```

The dashboard will open at http://localhost:8501

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | API info |
| `/health` | GET | Health check |
| `/predict` | POST | Make piracy prediction |
| `/stats` | GET | Get dashboard statistics |
| `/predictions` | GET | Get prediction history |
| `/model/info` | GET | Get model information |
| `/users` | POST | Create new user |

## API Authentication

All endpoints (except `/` and `/health`) require an API token:

```
Authorization: Bearer demo-token-12345
```

## Features

### Backend (FastAPI)
- Loads `piracy_model.pkl` for ML predictions
- SQLite database for users, device logs, and predictions
- API token authentication
- CORS enabled for frontend

### Client Plugin
- Simulates software usage data collection
- Sends requests to `/predict` endpoint
- Displays prediction results

### Admin Dashboard (Streamlit)
- Total users count
- Suspicious users count
- Risk distribution pie chart
- Prediction trend chart
- Recent predictions table
- Model information

## Example Prediction Data

```json
{
  "login_count": 5,
  "session_duration": 120.0,
  "activation_count": 2,
  "device_change": 0,
  "location_change": 0,
  "debug_attempt": 0,
  "subscription_status": "active"
}
```

## Troubleshooting

### Port already in use
If port 8000 or 8501 is in use, you can change the port:
- Backend: `python backend/app.py` (edit to change port)
- Dashboard: `streamlit run frontend/dashboard.py --server.port 8502`

### Database not found
The database will be created automatically on first run.

### Model not found
Ensure `model/piracy_model.pkl` exists. If not, train a model using the ML scripts in `ai_models/`.

## Security Notes

This is a demonstration/prototype system. For production:
- Use proper secret management
- Implement HTTPS
- Add rate limiting
- Use a production database (PostgreSQL)
- Implement proper user authentication
</parameter>
</create_file>
