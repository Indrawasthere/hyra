"""
Main Server for HRIS AI Integration
Combines authentication, employee management, attendance, payroll, and AI features
"""

import os
import logging
import uuid
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Dict, Any
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, Depends
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from enum import Enum
import requests

# Import auth modules
from auth_routes import auth_router
from auth import get_current_active_user, require_role, UserRole, TokenData, UserInDB

# Load environment variables
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# MongoDB connection
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "hris_db")

client: Optional[AsyncIOMotorClient] = None
db = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan manager for database connection"""
    global client, db
    
    logger.info("Server starting up...")
    
    try:
        # Initialize database connection
        client = AsyncIOMotorClient(MONGO_URL)
        db = client[DB_NAME]
        
        # Test connection
        await client.admin.command('ping')
        logger.info(f"Connected to MongoDB: {DB_NAME}")
        
        # Create indexes if needed
        await create_indexes()
        
        yield
        
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        raise
    finally:
        logger.info("Server shutting down...")
        if client:
            client.close()
        logger.info("Database connection closed")

async def create_indexes():
    """Create necessary database indexes"""
    if db:
        # Create indexes for better performance
        await db.users.create_index("email", unique=True)
        await db.users.create_index("employee_id")
        await db.employees.create_index("id", unique=True)
        await db.employees.create_index("email")
        await db.attendance.create_index([("employee_id", 1), ("date", -1)])
        await db.payroll.create_index([("employee_id", 1), ("period_month", -1)])
        logger.info("Database indexes created")

# Database dependency
def get_database():
    """Dependency to get database connection"""
    if not db:
        raise HTTPException(
            status_code=500,
            detail="Database connection not available"
        )
    return db

# Create FastAPI app
app = FastAPI(
    title="HRIS AI Integration",
    description="AI-powered Human Resources Information System with Ollama integration",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Enums for data validation
class EmployeeType(str, Enum):
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    CONTRACT = "contract"
    INTERN = "intern"

class AttendanceStatus(str, Enum):
    PRESENT = "present"
    ABSENT = "absent"
    LATE = "late"
    PARTIAL = "partial"
    LEAVE = "leave"

class SalaryGrade(str, Enum):
    GRADE_1 = "grade_1"
    GRADE_2 = "grade_2" 
    GRADE_3 = "grade_3"
    GRADE_4 = "grade_4"
    GRADE_5 = "grade_5"

# Pydantic Models
class EmployeeCreate(BaseModel):
    employee_type: EmployeeType
    full_name: str
    department: str
    position: str
    salary_grade: SalaryGrade
    email: Optional[str] = None
    phone: Optional[str] = None

class Employee(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    employee_type: EmployeeType
    full_name: str
    department: str
    position: str
    salary_grade: SalaryGrade
    email: Optional[str] = None
    phone: Optional[str] = None
    hire_date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    is_active: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: Optional[datetime] = None

class AttendanceCreate(BaseModel):
    employee_id: str
    date: datetime
    check_in: Optional[datetime] = None
    check_out: Optional[datetime] = None
    status: AttendanceStatus
    late_minutes: Optional[int] = 0
    notes: Optional[str] = None

class Attendance(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    employee_id: str
    date: datetime
    check_in: Optional[datetime] = None
    check_out: Optional[datetime] = None
    status: AttendanceStatus
    late_minutes: Optional[int] = 0
    notes: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class PayrollCreate(BaseModel):
    employee_id: str
    period_month: str  # YYYY-MM format
    basic_salary: float = Field(gt=0)
    allowances: float = 0.0
    deductions: float = 0.0
    tax_deduction: float = 0.0
    bpjs_deduction: float = 0.0

class Payroll(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    employee_id: str
    period_month: str
    basic_salary: float
    allowances: float = 0.0
    deductions: float = 0.0
    net_salary: float
    tax_deduction: float = 0.0
    bpjs_deduction: float = 0.0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class DepartmentCreate(BaseModel):
    dept_name: str
    manager_id: Optional[str] = None
    budget: Optional[float] = 0.0
    description: Optional[str] = None

class Department(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    dept_name: str
    manager_id: Optional[str] = None
    budget: Optional[float] = 0.0
    description: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Health check endpoint
@app.get("/api/health")
async def health_check():
    """Health check endpoint for monitoring"""
    return {
        "status": "healthy",
        "service": "HRIS AI Integration",
        "version": "1.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "database": "connected" if db else "disconnected"
    }

# Root endpoint
@app.get("/")
async def root():
    """Root API endpoint"""
    return {
        "message": "Welcome to HRIS AI Integration API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/health",
        "features": [
            "Authentication",
            "Employee Management",
            "Attendance Tracking",
            "Payroll Management",
            "AI Analytics"
        ]
    }

# Employee Management Endpoints (Protected)
@app.post("/api/employees", response_model=Employee)
async def create_employee(
    employee_data: EmployeeCreate,
    db = Depends(get_database),
    current_user: UserInDB = Depends(require_role([UserRole.ADMIN, UserRole.HR]))
):
    """Create a new employee record (Admin/HR only)"""
    try:
        # Check if email already exists
        if employee_data.email:
            existing_employee = await db.employees.find_one({"email": employee_data.email})
            if existing_employee:
                raise HTTPException(
                    status_code=400,
                    detail="Employee with this email already exists"
                )
        
        # Create employee object
        employee = Employee(**employee_data.dict())
        
        # Insert into database
        result = await db.employees.insert_one(employee.dict())
        
        if result.acknowledged:
            logger.info(f"Employee created: {employee.full_name} by {current_user.email}")
            return employee
        else:
            raise HTTPException(status_code=500, detail="Failed to create employee")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating employee: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/api/employees", response_model=List[Employee])
async def get_employees(
    skip: int = 0,
    limit: int = 100,
    department: Optional[str] = None,
    active: bool = True,
    db = Depends(get_database),
    current_user: UserInDB = Depends(get_current_active_user)
):
    """Get list of employees with optional filtering"""
    try:
        query = {"is_active": active}
        if department:
            query["department"] = department
            
        employees_cursor = db.employees.find(query).skip(skip).limit(limit)
        employees = await employees_cursor.to_list(length=limit)
        
        return [Employee(**employee) for employee in employees]
        
    except Exception as e:
        logger.error(f"Error fetching employees: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/api/employees/{employee_id}", response_model=Employee)
async def get_employee(
    employee_id: str,
    db = Depends(get_database),
    current_user: UserInDB = Depends(get_current_active_user)
):
    """Get specific employee by ID"""
    try:
        employee = await db.employees.find_one({"id": employee_id})
        
        if not employee:
            raise HTTPException(status_code=404, detail="Employee not found")
            
        return Employee(**employee)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching employee {employee_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.put("/api/employees/{employee_id}", response_model=Employee)
async def update_employee(
    employee_id: str,
    employee_data: EmployeeCreate,
    db = Depends(get_database),
    current_user: UserInDB = Depends(require_role([UserRole.ADMIN, UserRole.HR]))
):
    """Update employee information (Admin/HR only)"""
    try:
        # Check if employee exists
        existing_employee = await db.employees.find_one({"id": employee_id})
        if not existing_employee:
            raise HTTPException(status_code=404, detail="Employee not found")
        
        # Check email uniqueness if email is being changed
        if employee_data.email and employee_data.email != existing_employee.get("email"):
            email_exists = await db.employees.find_one({
                "email": employee_data.email,
                "id": {"$ne": employee_id}
            })
            if email_exists:
                raise HTTPException(
                    status_code=400,
                    detail="Email already in use by another employee"
                )
        
        # Prepare update data
        update_data = employee_data.dict()
        update_data["updated_at"] = datetime.now(timezone.utc)
        
        # Perform update
        result = await db.employees.update_one(
            {"id": employee_id},
            {"$set": update_data}
        )
        
        if result.modified_count == 0:
            raise HTTPException(status_code=400, detail="No changes made")
        
        # Return updated employee
        updated_employee = await db.employees.find_one({"id": employee_id})
        logger.info(f"Employee updated: {employee_id} by {current_user.email}")
        
        return Employee(**updated_employee)
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating employee {employee_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.delete("/api/employees/{employee_id}")
async def delete_employee(
    employee_id: str,
    db = Depends(get_database),
    current_user: UserInDB = Depends(require_role([UserRole.ADMIN]))
):
    """Soft delete employee (set is_active to False) - Admin only"""
    try:
        # Prevent self-deactivation if employee is linked to user
        user = await db.users.find_one({"employee_id": employee_id})
        if user and user.get("id") == current_user.id:
            raise HTTPException(
                status_code=400,
                detail="Cannot deactivate employee linked to your own account"
            )
        
        result = await db.employees.update_one(
            {"id": employee_id},
            {
                "$set": {
                    "is_active": False,
                    "updated_at": datetime.now(timezone.utc)
                }
            }
        )
        
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="Employee not found")
        
        logger.info(f"Employee deactivated: {employee_id} by {current_user.email}")
        
        return {
            "message": "Employee deactivated successfully",
            "employee_id": employee_id
        }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting employee {employee_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

# Attendance Management Endpoints
@app.post("/api/attendance", response_model=Attendance)
async def create_attendance_record(
    attendance_data: AttendanceCreate,
    db = Depends(get_database),
    current_user: UserInDB = Depends(get_current_active_user)
):
    """Create attendance record for an employee"""
    try:
        # Verify employee exists and is active
        employee = await db.employees.find_one({
            "id": attendance_data.employee_id,
            "is_active": True
        })
        if not employee:
            raise HTTPException(status_code=404, detail="Employee not found or inactive")
        
        # Check for duplicate attendance record for the same date
        existing_attendance = await db.attendance.find_one({
            "employee_id": attendance_data.employee_id,
            "date": attendance_data.date
        })
        if existing_attendance:
            raise HTTPException(
                status_code=400,
                detail="Attendance record already exists for this date"
            )
        
        attendance = Attendance(**attendance_data.dict())
        
        # Insert into database
        result = await db.attendance.insert_one(attendance.dict())
        
        if result.acknowledged:
            logger.info(f"Attendance created for employee {attendance_data.employee_id}")
            return attendance
        else:
            raise HTTPException(status_code=500, detail="Failed to create attendance record")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating attendance record: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/api/attendance/{employee_id}", response_model=List[Attendance])
async def get_employee_attendance(
    employee_id: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db = Depends(get_database),
    current_user: UserInDB = Depends(get_current_active_user)
):
    """Get attendance records for specific employee"""
    try:
        # Build query
        query = {"employee_id": employee_id}
        
        # Add date filtering if provided
        date_filter = {}
        if start_date:
            try:
                date_filter["$gte"] = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid start_date format")
        
        if end_date:
            try:
                date_filter["$lte"] = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid end_date format")
        
        if date_filter:
            query["date"] = date_filter
        
        # Execute query
        attendance_cursor = db.attendance.find(query).sort("date", -1)
        attendance_records = await attendance_cursor.to_list(length=1000)
        
        return [Attendance(**record) for record in attendance_records]
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching attendance for employee {employee_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

# Payroll Management Endpoints
@app.post("/api/payroll", response_model=Payroll)
async def create_payroll_record(
    payroll_data: PayrollCreate,
    db = Depends(get_database),
    current_user: UserInDB = Depends(require_role([UserRole.ADMIN, UserRole.HR]))
):
    """Create payroll record for an employee (Admin/HR only)"""
    try:
        # Verify employee exists and is active
        employee = await db.employees.find_one({
            "id": payroll_data.employee_id,
            "is_active": True
        })
        if not employee:
            raise HTTPException(status_code=404, detail="Employee not found or inactive")
        
        # Check for duplicate payroll for the same period
        existing_payroll = await db.payroll.find_one({
            "employee_id": payroll_data.employee_id,
            "period_month": payroll_data.period_month
        })
        if existing_payroll:
            raise HTTPException(
                status_code=400,
                detail="Payroll record already exists for this period"
            )
        
        # Calculate net salary
        total_deductions = (
            (payroll_data.deductions or 0) + 
            (payroll_data.tax_deduction or 0) + 
            (payroll_data.bpjs_deduction or 0)
        )
        net_salary = payroll_data.basic_salary + (payroll_data.allowances or 0) - total_deductions
        
        # Create payroll object
        payroll_dict = payroll_data.dict()
        payroll_dict["net_salary"] = net_salary
        
        payroll = Payroll(**payroll_dict)
        
        # Insert into database
        result = await db.payroll.insert_one(payroll.dict())
        
        if result.acknowledged:
            logger.info(f"Payroll created for employee {payroll_data.employee_id}, period {payroll_data.period_month}")
            return payroll
        else:
            raise HTTPException(status_code=500, detail="Failed to create payroll record")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating payroll record: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/api/payroll/{employee_id}", response_model=List[Payroll])
async def get_employee_payroll(
    employee_id: str,
    db = Depends(get_database),
    current_user: UserInDB = Depends(get_current_active_user)
):
    """Get payroll records for specific employee"""
    try:
        payroll_cursor = db.payroll.find({"employee_id": employee_id}).sort("period_month", -1)
        payroll_records = await payroll_cursor.to_list(length=100)
        
        return [Payroll(**record) for record in payroll_records]
        
    except Exception as e:
        logger.error(f"Error fetching payroll for employee {employee_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

# Department Management Endpoints
@app.post("/api/departments", response_model=Department)
async def create_department(
    department_data: DepartmentCreate,
    db = Depends(get_database),
    current_user: UserInDB = Depends(require_role([UserRole.ADMIN]))
):
    """Create a new department (Admin only)"""
    try:
        # Check if department already exists
        existing_dept = await db.departments.find_one({"dept_name": department_data.dept_name})
        if existing_dept:
            raise HTTPException(
                status_code=400,
                detail="Department with this name already exists"
            )
        
        # If manager_id is provided, verify manager exists
        if department_data.manager_id:
            manager = await db.employees.find_one({
                "id": department_data.manager_id,
                "is_active": True
            })
            if not manager:
                raise HTTPException(status_code=404, detail="Manager employee not found")
        
        department = Department(**department_data.dict())
        
        # Insert into database
        result = await db.departments.insert_one(department.dict())
        
        if result.acknowledged:
            logger.info(f"Department created: {department_data.dept_name} by {current_user.email}")
            return department
        else:
            raise HTTPException(status_code=500, detail="Failed to create department")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating department: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/api/departments", response_model=List[Department])
async def get_departments(
    db = Depends(get_database),
    current_user: UserInDB = Depends(get_current_active_user)
):
    """Get all departments"""
    try:
        departments_cursor = db.departments.find({})
        departments = await departments_cursor.to_list(length=1000)
        
        return [Department(**dept) for dept in departments]
        
    except Exception as e:
        logger.error(f"Error fetching departments: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

# Analytics & Dashboard Endpoints
@app.get("/api/analytics/dashboard")
async def get_dashboard_analytics(
    db = Depends(get_database),
    current_user: UserInDB = Depends(get_current_active_user)
):
    """Get key metrics for dashboard"""
    try:
        # Get total active employees
        total_employees = await db.employees.count_documents({"is_active": True})
        
        # Get department distribution
        pipeline = [
            {"$match": {"is_active": True}},
            {"$group": {"_id": "$department", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}}
        ]
        dept_distribution = await db.employees.aggregate(pipeline).to_list(length=None)
        
        # Get recent attendance summary (last 30 days)
        thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
        
        attendance_stats = await db.attendance.aggregate([
            {"$match": {"date": {"$gte": thirty_days_ago}}},
            {"$group": {
                "_id": "$status",
                "count": {"$sum": 1}
            }}
        ]).to_list(length=None)
        
        # Get recent payroll summary
        recent_payroll = await db.payroll.aggregate([
            {"$sort": {"period_month": -1}},
            {"$limit": 5},
            {"$group": {
                "_id": "$period_month",
                "total_payroll": {"$sum": "$net_salary"},
                "employee_count": {"$sum": 1}
            }}
        ]).to_list(length=5)
        
        return {
            "total_employees": total_employees,
            "department_distribution": dept_distribution,
            "attendance_summary": attendance_stats,
            "recent_payroll": recent_payroll,
            "last_updated": datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error fetching dashboard analytics: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

# AI Integration Endpoints (Ollama)
@app.get("/api/ai/chat")
async def ai_chat(
    prompt: str = Query(..., description="The prompt to send to AI"),
    db = Depends(get_database),
    current_user: UserInDB = Depends(get_current_active_user)
):
    """Chat with Ollama AI model"""
    try:
        ollama_url = "http://localhost:11434/api/generate"
        payload = {
            "model": os.getenv("OLLAMA_MODEL", "llama3.1:latest"),
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.7,
                "top_p": 0.9
            }
        }

        response = requests.post(ollama_url, json=payload, timeout=30)
        response.raise_for_status()

        result = response.json()
        
        # Log the AI interaction
        ai_log = {
            "id": str(uuid.uuid4()),
            "user_id": current_user.id,
            "prompt": prompt,
            "response": result.get("response", ""),
            "model": result.get("model", ""),
            "created_at": datetime.now(timezone.utc)
        }
        
        await db.ai_chat_logs.insert_one(ai_log)
        
        return {
            "response": result.get("response", ""),
            "model": result.get("model", ""),
            "done": result.get("done", False)
        }

    except requests.exceptions.ConnectionError:
        logger.error("Cannot connect to Ollama service")
        raise HTTPException(
            status_code=503,
            detail="AI service is unavailable. Please ensure Ollama is running."
        )
    except requests.exceptions.Timeout:
        logger.error("Ollama request timed out")
        raise HTTPException(status_code=504, detail="AI request timeout")
    except Exception as e:
        logger.error(f"Error in AI chat: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/api/ai/analyze-employee")
async def analyze_employee(
    employee_id: str,
    analysis_type: str = "general",
    db = Depends(get_database),
    current_user: UserInDB = Depends(require_role([UserRole.ADMIN, UserRole.HR, UserRole.MANAGER]))
):
    """AI-powered employee analysis using Ollama (Admin/HR/Manager only)"""
    try:
        # Get employee data
        employee = await db.employees.find_one({"id": employee_id, "is_active": True})
        if not employee:
            raise HTTPException(status_code=404, detail="Employee not found or inactive")
        
        # Get employee's attendance records (last 90 days)
        ninety_days_ago = datetime.now(timezone.utc) - timedelta(days=90)
        attendance_records = await db.attendance.find({
            "employee_id": employee_id,
            "date": {"$gte": ninety_days_ago}
        }).to_list(length=100)
        
        # Create analysis prompt based on type
        if analysis_type == "performance":
            prompt = f"""
            Analyze the performance of employee: {employee.get('full_name')}
            Position: {employee.get('position')}
            Department: {employee.get('department')}
            Hire Date: {employee.get('hire_date')}
            Recent attendance records: {len(attendance_records)} records in last 90 days
            
            Provide insights on:
            1. Performance strengths
            2. Areas for improvement
            3. Suggested training or development
            4. Potential for promotion
            """
        elif analysis_type == "retention":
            prompt = f"""
            Assess retention risk for employee: {employee.get('full_name')}
            Role: {employee.get('position')} in {employee.get('department')}
            Tenure: Since {employee.get('hire_date')}
            Salary Grade: {employee.get('salary_grade')}
            
            Consider factors like:
            1. Market competitiveness of their role
            2. Career progression opportunities
            3. Engagement indicators
            4. Recommendations for retention strategies
            """
        else:
            prompt = f"""
            Provide a comprehensive analysis of employee: {employee.get('full_name')}
            Current Role: {employee.get('position')}
            Department: {employee.get('department')}
            Employment Type: {employee.get('employee_type')}
            Salary Grade: {employee.get('salary_grade')}
            
            Include:
            1. Role suitability assessment
            2. Departmental fit
            3. Career path suggestions
            4. Overall employee profile summary
            """
        
        # Call Ollama
        ollama_url = "http://localhost:11434/api/generate"
        payload = {
            "model": os.getenv("OLLAMA_MODEL", "llama3.1:latest"),
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.7,
                "top_p": 0.9
            }
        }

        response = requests.post(ollama_url, json=payload, timeout=60)
        response.raise_for_status()

        result = response.json()
        
        # Store analysis result
        analysis_record = {
            "id": str(uuid.uuid4()),
            "employee_id": employee_id,
            "analysis_type": analysis_type,
            "analyzed_by": current_user.id,
            "prompt": prompt,
            "response": result.get("response", ""),
            "model": result.get("model", ""),
            "created_at": datetime.now(timezone.utc)
        }

        await db.ai_analysis.insert_one(analysis_record)
        
        logger.info(f"AI analysis completed for employee {employee_id} by {current_user.email}")

        return {
            "employee_id": employee_id,
            "employee_name": employee.get('full_name'),
            "analysis_type": analysis_type,
            "analysis": result.get("response", ""),
            "created_at": analysis_record["created_at"]
        }

    except HTTPException:
        raise
    except requests.exceptions.ConnectionError:
        logger.error("Cannot connect to Ollama service")
        raise HTTPException(
            status_code=503,
            detail="AI service is unavailable. Please ensure Ollama is running."
        )
    except Exception as e:
        logger.error(f"Error in employee analysis: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

# Include authentication router
app.include_router(auth_router)

# Global validation error handler
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    logger.warning(f"Validation error: {exc.errors()}")
    return JSONResponse(
        status_code=422,
        content={
            "detail": exc.errors(),
            "message": "Validation error"
        },
    )

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    logger.error(f"HTTP error: {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )

if __name__ == "__main__":
    import uvicorn
    
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    
    logger.info(f"Starting server on {host}:{port}")
    
    uvicorn.run(
        "server:app",
        host=host,
        port=port,
        reload=os.getenv("ENVIRONMENT", "development") == "development"
    )