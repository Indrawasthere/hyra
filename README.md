# HRIS AI Integration with Ollama

## 📋 Project Overview

**Rayfala AI** is an intelligent Human Resources Information System (HRIS) that leverages AI capabilities through Ollama integration to provide advanced HR analytics, salary recommendations, attendance analysis, attrition predictions, and automated CV screening.

### 🚀 Key Features

- **AI-Powered Salary Recommendations** - Market-based compensation analysis
- **Smart Attendance Analytics** - Pattern recognition and anomaly detection  
- **Attrition Risk Prediction** - Early warning system for employee retention
- **Automated CV Screening** - AI-powered resume an[text](.emergent)alysis and ranking
- **Employee Management Dashboard** - Comprehensive employee data management
- **Real-time Analytics** - Advanced reporting and insights

### 🏗️ Tech Stack

- **Backend**: FastAPI + Python
- **Database**: MongoDB 
- **Frontend**: React + Tailwind CSS + shadcn/ui
- **AI Engine**: Ollama (Local LLM)
- **Authentication**: JWT-based security

## 🛠️ Installation & Setup

### Prerequisites

- Python 3.8+ 
- Node.js 16+
- MongoDB
- Ollama

### 1. Clone & Setup Environment

```bash
# Clone the repository
git clone <your-repo-url>
cd hris-ai-integration

# Create Python virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install Python dependencies
pip install -r /app/backend/requirements.txt
```

### 2. Install & Configure Ollama

```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Pull required models
ollama pull llama3.1:latest
ollama pull codellama:latest

# Start Ollama service
ollama serve
```

### 3. Database Setup

MongoDB should be running on `mongodb://localhost:27017` (configured in `/app/backend/.env`)

### 4. Environment Configuration

Backend environment is configured in `/app/backend/.env`:
```env
MONGO_URL="mongodb://localhost:27017"
DB_NAME="hris_ai_database"
CORS_ORIGINS="*"
```

Frontend environment is configured in `/app/frontend/.env`:
```env
REACT_APP_BACKEND_URL=https://smart-payroll-1.preview.emergentagent.com
WDS_SOCKET_PORT=443
```

### 5. Install Frontend Dependencies

```bash
cd /app/frontend
yarn install
```

## 🚦 Running the Application

### Development Mode

**Start Backend Services:**
```bash
sudo supervisorctl restart all
```

**Check Service Status:**
```bash
sudo supervisorctl status
```

**View Logs:**
```bash
# Backend logs
tail -f /var/log/supervisor/backend.*.log

# Frontend logs  
tail -f /var/log/supervisor/frontend.*.log
```

### Production Mode

Services are managed by supervisor and automatically restart on system boot.

## 💻 Visual Studio Code Development Setup

### Recommended Extensions

1. **Python Extension Pack** - Python development support
2. **ES7+ React/Redux/React-Native snippets** - React development
3. **Tailwind CSS IntelliSense** - CSS framework support
4. **MongoDB for VS Code** - Database management
5. **REST Client** - API testing
6. **GitLens** - Git integration

### VS Code Configuration

Create `.vscode/settings.json`:
```json
{
    "python.defaultInterpreterPath": "./venv/bin/python",
    "python.linting.enabled": true,
    "python.linting.pylintEnabled": true,
    "editor.formatOnSave": true,
    "python.formatting.provider": "black",
    "emmet.includeLanguages": {
        "javascript": "javascriptreact"
    },
    "tailwindCSS.includeLanguages": {
        "javascript": "javascript",
        "html": "HTML"
    }
}
```

### Workspace Setup

1. **Open Terminal in VS Code** - `Ctrl+`` (backtick)
2. **Activate Virtual Environment**:
   ```bash
   source venv/bin/activate  # Linux/Mac
   # OR
   venv\Scripts\activate     # Windows
   ```
3. **Split Terminal** for backend/frontend development
4. **Use Integrated Git** for version control

### Debugging Configuration

Create `.vscode/launch.json`:
```json
{
    "version": "0.2.0",
    "configurations": [
        {
            "name": "Python: FastAPI",
            "type": "python",
            "request": "launch",
            "program": "${workspaceFolder}/app/backend/server.py",
            "console": "integratedTerminal",
            "env": {
                "PYTHONPATH": "${workspaceFolder}"
            }
        }
    ]
}
```

## 📡 API Documentation

### Base URLs
- **Backend API**: `https://smart-payroll-1.preview.emergentagent.com/api`
- **Frontend**: `https://smart-payroll-1.preview.emergentagent.com`

### Core Endpoints

#### Employee Management
```bash
# Get all employees  
GET /api/employees

# Create new employee
POST /api/employees
```

#### AI-Powered Features
```bash
# Salary recommendation
POST /api/ai/salary-recommend

# Attendance analysis  
POST /api/ai/attendance-analyze

# Attrition prediction
POST /api/ai/attrition-predict

# CV screening
POST /api/ai/cv-screen
```

### Authentication
All API requests require JWT authentication:
```bash
Authorization: Bearer <your-jwt-token>
```

## 🗄️ Database Schema

### Core Collections

1. **employees** - Employee profiles and data
2. **attendance** - Daily attendance records  
3. **payroll** - Salary and compensation data
4. **departments** - Organizational structure
5. **ai_analysis_results** - AI analysis history

### Mapping to Generic Schema

The system uses a flexible schema that maps HRIS entities to generic types:
- `_class` → Employee categories/types
- `_type` → Data classification (salary, attendance, etc.)  
- `_object` → Individual employee records
- `_value` → Specific data points and metrics

## 🧪 Testing

### Backend Testing
```bash
cd /app/backend
pytest tests/ -v
```

### Frontend Testing  
```bash
cd /app/frontend
npm test
```

### API Testing with curl
```bash
# Test health endpoint
curl -X GET https://smart-payroll-1.preview.emergentagent.com/api/health

# Test employee creation
curl -X POST https://smart-payroll-1.preview.emergentagent.com/api/employees \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>" \
  -d '{"name":"John Doe","department":"Engineering","position":"Developer"}'
```

## 🔒 Security

### Authentication & Authorization
- JWT-based authentication
- Role-based access control (RBAC)
- Session management and token refresh

### Data Protection  
- Input validation and sanitization
- SQL injection prevention
- XSS protection
- Prompt injection safeguards

### AI Security
- Model output validation
- Prompt sanitization  
- Rate limiting on AI endpoints
- Audit logging for AI operations

## 🎨 UI/UX Guidelines

### Design System
- **Typography**: Inter (primary), Poppins (headers)
- **Color Scheme**: Professional Gray Theme
  - Primary: `#111827` (gray-900)
  - Secondary: `#374151` (gray-700)
  - Background: `#f9fafb` (gray-50)  
  - Accent: Modern professional colors
- **Components**: shadcn/ui library

### Component Usage
```javascript
// Use shadcn components from /app/frontend/src/components/ui/
import { Button } from "./components/ui/button"
import { Card } from "./components/ui/card"
import { Input } from "./components/ui/input"
```

## 🔧 Troubleshooting

### Common Issues

**1. Ollama Connection Failed**
```bash
# Check Ollama service
ollama list
ollama serve

# Verify models are installed
ollama pull llama3.1:latest
```

**2. Database Connection Issues**
```bash
# Check MongoDB status
sudo systemctl status mongod

# Restart MongoDB
sudo systemctl restart mongod
```

**3. Frontend Build Errors**
```bash
# Clear cache and reinstall
rm -rf node_modules package-lock.json
npm install
```

**4. Backend Import Errors**
```bash
# Ensure virtual environment is active
source venv/bin/activate

# Reinstall requirements
pip install -r requirements.txt
```

### Log Locations
- Backend: `/var/log/supervisor/backend.*.log`
- Frontend: `/var/log/supervisor/frontend.*.log`  
- AI Analysis: `/app/logs/ai_analysis.log`
- Audit: `/app/logs/audit.log`

## 📈 Performance Optimization

### Backend Optimization
- Database indexing for employee queries
- Connection pooling for MongoDB
- Caching for AI analysis results
- Async processing for long-running operations

### Frontend Optimization  
- Code splitting and lazy loading
- Component memoization
- Optimized bundle sizes
- CDN for static assets

### AI Performance
- Model caching and warm-up
- Batch processing for multiple analyses
- Response streaming for large results
- Load balancing for multiple Ollama instances

## 🚀 Deployment

The application is deployed using supervisor for process management:

```bash
# Restart all services
sudo supervisorctl restart all

# Check service status
sudo supervisorctl status

# Individual service control
sudo supervisorctl restart backend
sudo supervisorctl restart frontend
```

## 📝 Contributing

### Development Workflow
1. Create feature branch from main
2. Implement changes with tests
3. Run linting and testing
4. Submit pull request
5. Code review and merge

### Code Style
- **Python**: Black formatter, PEP 8 compliance
- **JavaScript**: Prettier, ESLint rules
- **Git**: Conventional commit messages

## 📞 Support

For technical support and questions:
- Check troubleshooting section first
- Review application logs
- Consult API documentation  
- Contact development team

## 📜 License

This project is licensed under the MIT License. See LICENSE file for details.