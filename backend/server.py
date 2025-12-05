"""
Main Server for HRIS AI Integration
Combines authentication, employee management, attendance, payroll, and AI features
"""

import os
import logging
import uuid
from datetime import datetime, timezone, timedelta
from typing import List, Optional
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, Depends
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from enum import Enum
import requests

# Import database module
from database import get_database, close_connection

# Import auth modules
from auth import get_current_active_user, require_role, UserRole, UserInDB

# Load environment variables
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Lifespan manager
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan manager for database connection"""
    logger.info("🚀 Server starting up...")
    
    try:
        # Get database instance
        db = get_database()
        
        # Test connection
        await db.client.admin.command('ping')
        logger.info(f"✅ Connected to MongoDB: {db.name}")
        
        # Create indexes
        await create_indexes(db)
        
        yield
        
    except Exception as e:
        logger.error(f"❌ Database connection failed: {e}")
        raise
    finally:
        logger.info("🛑 Server shutting down...")
        close_connection()
        logger.info("✅ Database connection closed")

async def create_indexes(db):
    """Create necessary database indexes"""
    try:
        await db.users.create_index("email", unique=True)
        await db.users.create_index("employee_id")
        await db.employees.create_index("id", unique=True)
        await db.employees.create_index("email")
        await db.attendance.create_index([("employee_id", 1), ("date", -1)])
        await db.payroll.create_index([("employee_id", 1), ("period_month", -1)])
        logger.info("✅ Database indexes created")
    except Exception as e:
        logger.warning(f"⚠️  Index creation warning: {e}")

# Database dependency
def get_db():
    """Dependency to get database connection"""
    return get_database()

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
    allow_origins=["*"],  # For development - restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Enums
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
    period_month: str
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

# Include auth router
from auth_routes import auth_router
app.include_router(auth_router, prefix="/api/auth")

# Health check endpoint
@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "HRIS AI Integration",
        "version": "1.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "HRIS AI Integration API",
        "version": "1.0.0",
        "docs": "/docs"
    }

# Employee endpoints
@app.post("/api/employees", response_model=Employee)
async def create_employee(
    employee_data: EmployeeCreate,
    db = Depends(get_db),
    current_user: UserInDB = Depends(require_role([UserRole.ADMIN, UserRole.HR]))
):
    """Create employee (Admin/HR only)"""
    try:
        if employee_data.email:
            existing = await db.employees.find_one({"email": employee_data.email})
            if existing:
                raise HTTPException(status_code=400, detail="Email already exists")
        
        employee = Employee(**employee_data.dict())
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
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/employees", response_model=List[Employee])
async def get_employees(
    skip: int = 0,
    limit: int = 100,
    department: Optional[str] = None,
    db = Depends(get_db),
    current_user: UserInDB = Depends(get_current_active_user)
):
    """Get employees list"""
    try:
        query = {"is_active": True}
        if department:
            query["department"] = department
            
        cursor = db.employees.find(query).skip(skip).limit(limit)
        employees = await cursor.to_list(length=limit)
        
        return [Employee(**emp) for emp in employees]
    except Exception as e:
        logger.error(f"Error fetching employees: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/employees/{employee_id}", response_model=Employee)
async def get_employee(
    employee_id: str,
    db = Depends(get_db),
    current_user: UserInDB = Depends(get_current_active_user)
):
    """Get employee by ID"""
    try:
        employee = await db.employees.find_one({"id": employee_id})
        if not employee:
            raise HTTPException(status_code=404, detail="Employee not found")
        return Employee(**employee)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching employee: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/employees/{employee_id}", response_model=Employee)
async def update_employee(
    employee_id: str,
    employee_data: EmployeeCreate,
    db = Depends(get_db),
    current_user: UserInDB = Depends(require_role([UserRole.ADMIN, UserRole.HR]))
):
    """Update employee (Admin/HR only)"""
    try:
        existing = await db.employees.find_one({"id": employee_id})
        if not existing:
            raise HTTPException(status_code=404, detail="Employee not found")
        
        update_data = employee_data.dict()
        update_data["updated_at"] = datetime.now(timezone.utc)
        
        result = await db.employees.update_one(
            {"id": employee_id},
            {"$set": update_data}
        )
        
        if result.modified_count > 0:
            updated = await db.employees.find_one({"id": employee_id})
            logger.info(f"Employee updated: {employee_id}")
            return Employee(**updated)
        else:
            raise HTTPException(status_code=400, detail="No changes made")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating employee: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/employees/{employee_id}")
async def delete_employee(
    employee_id: str,
    db = Depends(get_db),
    current_user: UserInDB = Depends(require_role([UserRole.ADMIN]))
):
    """Delete employee (Admin only)"""
    try:
        result = await db.employees.update_one(
            {"id": employee_id},
            {"$set": {"is_active": False, "updated_at": datetime.now(timezone.utc)}}
        )
        
        if result.modified_count > 0:
            return {"message": "Employee deactivated", "employee_id": employee_id}
        else:
            raise HTTPException(status_code=404, detail="Employee not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting employee: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Attendance endpoints
@app.post("/api/attendance", response_model=Attendance)
async def create_attendance(
    attendance_data: AttendanceCreate,
    db = Depends(get_db),
    current_user: UserInDB = Depends(get_current_active_user)
):
    """Create attendance record"""
    try:
        employee = await db.employees.find_one({
            "id": attendance_data.employee_id,
            "is_active": True
        })
        if not employee:
            raise HTTPException(status_code=404, detail="Employee not found")
        
        attendance = Attendance(**attendance_data.dict())
        result = await db.attendance.insert_one(attendance.dict())
        
        if result.acknowledged:
            return attendance
        else:
            raise HTTPException(status_code=500, detail="Failed to create attendance")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating attendance: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/attendance/{employee_id}", response_model=List[Attendance])
async def get_attendance(
    employee_id: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db = Depends(get_db),
    current_user: UserInDB = Depends(get_current_active_user)
):
    """Get attendance records"""
    try:
        query = {"employee_id": employee_id}
        
        date_filter = {}
        if start_date:
            date_filter["$gte"] = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
        if end_date:
            date_filter["$lte"] = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
        
        if date_filter:
            query["date"] = date_filter
        
        cursor = db.attendance.find(query).sort("date", -1)
        records = await cursor.to_list(length=1000)
        
        return [Attendance(**rec) for rec in records]
    except Exception as e:
        logger.error(f"Error fetching attendance: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Analytics endpoint
@app.get("/api/analytics/dashboard")
async def get_dashboard_analytics(
    db = Depends(get_db),
    current_user: UserInDB = Depends(get_current_active_user)
):
    """Get dashboard analytics"""
    try:
        total_employees = await db.employees.count_documents({"is_active": True})
        
        pipeline = [
            {"$match": {"is_active": True}},
            {"$group": {"_id": "$department", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}}
        ]
        dept_distribution = await db.employees.aggregate(pipeline).to_list(length=None)
        
        thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
        attendance_stats = await db.attendance.aggregate([
            {"$match": {"date": {"$gte": thirty_days_ago}}},
            {"$group": {"_id": "$status", "count": {"$sum": 1}}}
        ]).to_list(length=None)
        
        return {
            "total_employees": total_employees,
            "department_distribution": dept_distribution,
            "attendance_summary": attendance_stats,
            "last_updated": datetime.now(timezone.utc).isoformat()
        }
    except Exception as e:
        logger.error(f"Error fetching analytics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    return JSONResponse(
        status_code=422,
        content={"detail": exc.errors(), "message": "Validation error"}
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8001,
        reload=True
    )