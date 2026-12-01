# Start both backend and frontend servers
Write-Host "Starting LeadFlow AI Lead Generation..." -ForegroundColor Cyan

# Start Backend
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PSScriptRoot\backend'; python -m uvicorn app.main:app --reload --port 8000"

# Start Frontend
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PSScriptRoot\frontend'; npm run dev"

Write-Host ""
Write-Host "Servers starting..." -ForegroundColor Green
Write-Host "  Backend API:  http://localhost:8000" -ForegroundColor Yellow
Write-Host "  Frontend:     http://localhost:5173" -ForegroundColor Yellow
Write-Host "  API Docs:     http://localhost:8000/docs" -ForegroundColor Yellow
Write-Host ""
Write-Host "Open http://localhost:5173 in your browser" -ForegroundColor Green
