from fastapi import FastAPI, APIRouter, HTTPException, Depends, Query
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone
from enum import Enum
import requests

# Load environment variables
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(
    title="HRIS AI Integration - Rayfala AI",
    description="AI-powered Human Resources Information System with Ollama integration",
    version="1.0.0"
)

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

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

class SalaryGrade(str, Enum):
    GRADE_1 = "grade_1"
    GRADE_2 = "grade_2" 
    GRADE_3 = "grade_3"
    GRADE_4 = "grade_4"
    GRADE_5 = "grade_5"

# Database Models (Pydantic schemas that ignore MongoDB _id)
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

class EmployeeCreate(BaseModel):
    employee_type: EmployeeType
    full_name: str
    department: str
    position: str
    salary_grade: SalaryGrade
    email: Optional[str] = None
    phone: Optional[str] = None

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

class AttendanceCreate(BaseModel):
    employee_id: str
    date: datetime
    check_in: Optional[datetime] = None
    check_out: Optional[datetime] = None
    status: AttendanceStatus
    late_minutes: Optional[int] = 0
    notes: Optional[str] = None

class Payroll(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    employee_id: str
    period_month: str  # YYYY-MM format
    basic_salary: float
    allowances: float = 0.0
    deductions: float = 0.0
    net_salary: float
    tax_deduction: float = 0.0
    bpjs_deduction: float = 0.0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class PayrollCreate(BaseModel):
    employee_id: str
    period_month: str
    basic_salary: float
    allowances: Optional[float] = 0.0
    deductions: Optional[float] = 0.0
    tax_deduction: Optional[float] = 0.0
    bpjs_deduction: Optional[float] = 0.0

class Department(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    dept_name: str
    manager_id: Optional[str] = None
    budget: Optional[float] = 0.0
    description: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class DepartmentCreate(BaseModel):
    dept_name: str
    manager_id: Optional[str] = None
    budget: Optional[float] = 0.0
    description: Optional[str] = None

# Health check endpoint
@api_router.get("/health")
async def health_check():
    """Health check endpoint for monitoring"""
    return {
        "status": "healthy",
        "service": "HRIS AI Integration",
        "version": "1.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "features": [
            "employee_management",
            "attendance_tracking", 
            "payroll_management",
            "ai_analytics"
        ]
    }

# Root endpoint
@api_router.get("/")
async def root():
    """Root API endpoint"""
    return {
        "message": "Welcome to Rayfala AI - HRIS Integration",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/health"
    }

# Employee Management Endpoints
@api_router.post("/employees", response_model=Employee)
async def create_employee(employee_data: EmployeeCreate):
    """Create a new employee record"""
    try:
        employee = Employee(**employee_data.dict())
        
        # Insert into database
        result = await db.employees.insert_one(employee.dict())
        
        if result.inserted_id:
            return employee
        else:
            raise HTTPException(status_code=500, detail="Failed to create employee")
            
    except Exception as e:
        logging.error(f"Error creating employee: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/employees", response_model=List[Employee])
async def get_employees(skip: int = 0, limit: int = 100, department: Optional[str] = None):
    """Get list of employees with optional filtering"""
    try:
        query = {"is_active": True}
        if department:
            query["department"] = department
            
        employees_cursor = db.employees.find(query).skip(skip).limit(limit)
        employees = await employees_cursor.to_list(length=limit)
        
        return [Employee(**employee) for employee in employees]
        
    except Exception as e:
        logging.error(f"Error fetching employees: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/employees/{employee_id}", response_model=Employee)
async def get_employee(employee_id: str):
    """Get specific employee by ID"""
    try:
        employee = await db.employees.find_one({"id": employee_id})
        
        if not employee:
            raise HTTPException(status_code=404, detail="Employee not found")
            
        return Employee(**employee)
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error fetching employee {employee_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.put("/employees/{employee_id}", response_model=Employee)
async def update_employee(employee_id: str, employee_data: EmployeeCreate):
    """Update employee information"""
    try:
        # Check if employee exists
        existing_employee = await db.employees.find_one({"id": employee_id})
        if not existing_employee:
            raise HTTPException(status_code=404, detail="Employee not found")
        
        # Update employee data
        update_data = employee_data.dict()
        update_data["updated_at"] = datetime.now(timezone.utc)
        
        result = await db.employees.update_one(
            {"id": employee_id},
            {"$set": update_data}
        )
        
        if result.modified_count > 0:
            # Return updated employee
            updated_employee = await db.employees.find_one({"id": employee_id})
            return Employee(**updated_employee)
        else:
            raise HTTPException(status_code=400, detail="No changes made to employee")
            
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error updating employee {employee_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.delete("/employees/{employee_id}")
async def delete_employee(employee_id: str):
    """Soft delete employee (set is_active to False)"""
    try:
        result = await db.employees.update_one(
            {"id": employee_id},
            {"$set": {"is_active": False, "updated_at": datetime.now(timezone.utc)}}
        )
        
        if result.modified_count > 0:
            return {"message": "Employee deactivated successfully", "employee_id": employee_id}
        else:
            raise HTTPException(status_code=404, detail="Employee not found")
            
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error deleting employee {employee_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Attendance Management Endpoints
@api_router.post("/attendance", response_model=Attendance)
async def create_attendance_record(attendance_data: AttendanceCreate):
    """Create attendance record for an employee"""
    try:
        # Verify employee exists
        employee = await db.employees.find_one({"id": attendance_data.employee_id})
        if not employee:
            raise HTTPException(status_code=404, detail="Employee not found")
        
        attendance = Attendance(**attendance_data.dict())
        
        # Insert into database
        result = await db.attendance.insert_one(attendance.dict())
        
        if result.inserted_id:
            return attendance
        else:
            raise HTTPException(status_code=500, detail="Failed to create attendance record")
            
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error creating attendance record: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/attendance/{employee_id}", response_model=List[Attendance])
async def get_employee_attendance(employee_id: str, start_date: Optional[str] = None, end_date: Optional[str] = None):
    """Get attendance records for specific employee"""
    try:
        query = {"employee_id": employee_id}
        
        # Add date filtering if provided
        if start_date or end_date:
            date_query = {}
            if start_date:
                date_query["$gte"] = datetime.fromisoformat(start_date)
            if end_date:
                date_query["$lte"] = datetime.fromisoformat(end_date)
            query["date"] = date_query
        
        attendance_cursor = db.attendance.find(query).sort("date", -1)
        attendance_records = await attendance_cursor.to_list(length=1000)
        
        return [Attendance(**record) for record in attendance_records]
        
    except Exception as e:
        logging.error(f"Error fetching attendance for employee {employee_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Department Management Endpoints
@api_router.post("/departments", response_model=Department)
async def create_department(department_data: DepartmentCreate):
    """Create a new department"""
    try:
        department = Department(**department_data.dict())
        
        # Insert into database
        result = await db.departments.insert_one(department.dict())
        
        if result.inserted_id:
            return department
        else:
            raise HTTPException(status_code=500, detail="Failed to create department")
            
    except Exception as e:
        logging.error(f"Error creating department: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/departments", response_model=List[Department])
async def get_departments():
    """Get all departments"""
    try:
        departments_cursor = db.departments.find({})
        departments = await departments_cursor.to_list(length=1000)
        
        return [Department(**dept) for dept in departments]
        
    except Exception as e:
        logging.error(f"Error fetching departments: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Payroll Management Endpoints
@api_router.post("/payroll", response_model=Payroll)
async def create_payroll_record(payroll_data: PayrollCreate):
    """Create payroll record for an employee"""
    try:
        # Verify employee exists
        employee = await db.employees.find_one({"id": payroll_data.employee_id})
        if not employee:
            raise HTTPException(status_code=404, detail="Employee not found")
        
        # Calculate net salary
        total_deductions = (payroll_data.deductions or 0) + (payroll_data.tax_deduction or 0) + (payroll_data.bpjs_deduction or 0)
        net_salary = payroll_data.basic_salary + (payroll_data.allowances or 0) - total_deductions
        
        payroll_dict = payroll_data.dict()
        payroll_dict["net_salary"] = net_salary
        
        payroll = Payroll(**payroll_dict)
        
        # Insert into database
        result = await db.payroll.insert_one(payroll.dict())
        
        if result.inserted_id:
            return payroll
        else:
            raise HTTPException(status_code=500, detail="Failed to create payroll record")
            
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error creating payroll record: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/payroll/{employee_id}", response_model=List[Payroll])
async def get_employee_payroll(employee_id: str):
    """Get payroll records for specific employee"""
    try:
        payroll_cursor = db.payroll.find({"employee_id": employee_id}).sort("period_month", -1)
        payroll_records = await payroll_cursor.to_list(length=100)
        
        return [Payroll(**record) for record in payroll_records]
        
    except Exception as e:
        logging.error(f"Error fetching payroll for employee {employee_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Analytics & Dashboard Endpoints
@api_router.get("/analytics/dashboard")
async def get_dashboard_analytics():
    """Get key metrics for dashboard"""
    try:
        # Get total employee count
        total_employees = await db.employees.count_documents({"is_active": True})
        
        # Get department distribution
        pipeline = [
            {"$match": {"is_active": True}},
            {"$group": {"_id": "$department", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}}
        ]
        dept_distribution = await db.employees.aggregate(pipeline).to_list(length=None)
        
        # Get recent attendance summary (last 30 days)
        from datetime import timedelta
        thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
        
        attendance_stats = await db.attendance.aggregate([
            {"$match": {"date": {"$gte": thirty_days_ago}}},
            {"$group": {
                "_id": "$status",
                "count": {"$sum": 1}
            }}
        ]).to_list(length=None)
        
        return {
            "total_employees": total_employees,
            "department_distribution": dept_distribution,
            "attendance_summary": attendance_stats,
            "last_updated": datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        logging.error(f"Error fetching dashboard analytics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# AI Integration Endpoints (Ollama)
@api_router.get("/ai/chat")
async def ai_chat(prompt: str = Query(...)):
    """Chat with Ollama AI model"""
    try:
        ollama_url = "http://localhost:11434/api/generate"
        payload = {
            "model": "llama3.1:latest",
            "prompt": prompt,
            "stream": False
        }

        response = requests.post(ollama_url, json=payload, timeout=30)
        response.raise_for_status()

        result = response.json()
        return {
            "response": result.get("response", ""),
            "model": result.get("model", ""),
            "created_at": result.get("created_at", ""),
            "done": result.get("done", False)
        }

    except requests.exceptions.RequestException as e:
        logging.error(f"Error connecting to Ollama: {e}")
        raise HTTPException(status_code=503, detail="AI service unavailable")
    except Exception as e:
        logging.error(f"Error in AI chat: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/ai/analyze-employee")
async def analyze_employee(employee_id: str, analysis_type: str = "general"):
    """AI-powered employee analysis using Ollama"""
    try:
        # Get employee data
        employee = await db.employees.find_one({"id": employee_id})
        if not employee:
            raise HTTPException(status_code=404, detail="Employee not found")

        # Create analysis prompt based on type
        if analysis_type == "performance":
            prompt = f"Analyze the performance potential of this employee: {employee.get('full_name', '')} in {employee.get('position', '')} role at {employee.get('department', '')}. Provide insights on strengths and areas for improvement."
        elif analysis_type == "retention":
            prompt = f"Assess retention risk for employee {employee.get('full_name', '')} who has been with the company since {employee.get('hire_date', '')}. Consider department: {employee.get('department', '')}, position: {employee.get('position', '')}."
        else:
            prompt = f"Provide a general analysis of employee {employee.get('full_name', '')} working as {employee.get('position', '')} in {employee.get('department', '')} department."

        # Call Ollama
        ollama_url = "http://localhost:11434/api/generate"
        payload = {
            "model": "llama3.1:latest",
            "prompt": prompt,
            "stream": False
        }

        response = requests.post(ollama_url, json=payload, timeout=30)
        response.raise_for_status()

        result = response.json()

        # Store analysis result
        analysis_record = {
            "id": str(uuid.uuid4()),
            "employee_id": employee_id,
            "analysis_type": analysis_type,
            "prompt": prompt,
            "response": result.get("response", ""),
            "model": result.get("model", ""),
            "created_at": datetime.now(timezone.utc)
        }

        await db.ai_analysis.insert_one(analysis_record)

        return {
            "employee_id": employee_id,
            "analysis_type": analysis_type,
            "analysis": result.get("response", ""),
            "created_at": analysis_record["created_at"]
        }

    except HTTPException:
        raise
    except requests.exceptions.RequestException as e:
        logging.error(f"Error connecting to Ollama: {e}")
        raise HTTPException(status_code=503, detail="AI service unavailable")
    except Exception as e:
        logging.error(f"Error in employee analysis: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Include the router in the main app
app.include_router(api_router)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8001,
        reload=True
    )