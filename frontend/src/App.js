import { AuthProvider, useAuth } from "./components/AuthContext";
import LoginPage from "./components/LoginPage";
import React, { useState, useEffect } from "react";
import { Toaster } from "./components/Toaster";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import axios from "axios";
import "@/App.css";

// Import shadcn/ui components
import { Button } from "./components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "./components/ui/card";
import { Input } from "./components/ui/input";
import { Badge } from "./components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "./components/ui/tabs";
import { 
  Users, 
  Clock, 
  DollarSign, 
  Building2, 
  UserPlus, 
  Calendar,
  BarChart3,
  Settings,
  Search,
  Filter,
  Plus,
  Brain,
  TrendingUp
} from "lucide-react";

// Import custom components
import AddEmployeeModal from "./components/AddEmployeeModal";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const AppContent = () => {
  const { user, loading, logout } = useAuth();
  const [currentView, setCurrentView] = useState("dashboard");

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-slate-900"></div>
      </div>
    );
  }

  if (!user) {
    return <LoginPage />;
  }
};

// Main Dashboard Component
const Dashboard = () => {
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchDashboardAnalytics();
  }, []);

  const fetchDashboardAnalytics = async () => {
    try {
      const response = await axios.get(`${API}/analytics/dashboard`);
      setAnalytics(response.data);
      setLoading(false);
    } catch (error) {
      console.error("Error fetching dashboard analytics:", error);
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-slate-900 mx-auto mb-4"></div>
          <p className="text-slate-600">Loading dashboard...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">HRIS Dashboard</h1>
          <p className="text-slate-600 mt-1">Dacode AI - Intelligent Human Resources Management</p>
        </div>
        <div className="flex items-center space-x-3">
          <Badge variant="outline" className="px-3 py-1">
            <Brain className="w-4 h-4 mr-2" />
            AI Powered
          </Badge>
        </div>
      </div>

      {/* Key Metrics Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <Card className="border-l-4 border-l-blue-500">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-slate-600">Total Employees</CardTitle>
            <Users className="h-5 w-5 text-blue-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-slate-900">
              {analytics?.total_employees || 0}
            </div>
            <p className="text-xs text-slate-500 mt-1">Active workforce</p>
          </CardContent>
        </Card>

        <Card className="border-l-4 border-l-green-500">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-slate-600">Departments</CardTitle>
            <Building2 className="h-5 w-5 text-green-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-slate-900">
              {analytics?.department_distribution?.length || 0}
            </div>
            <p className="text-xs text-slate-500 mt-1">Active departments</p>
          </CardContent>
        </Card>

        <Card className="border-l-4 border-l-orange-500">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-slate-600">Attendance Today</CardTitle>
            <Clock className="h-5 w-5 text-orange-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-slate-900">--</div>
            <p className="text-xs text-slate-500 mt-1">Present employees</p>
          </CardContent>
        </Card>

        <Card className="border-l-4 border-l-purple-500">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-slate-600">AI Analysis</CardTitle>
            <BarChart3 className="h-5 w-5 text-purple-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-slate-900">Ready</div>
            <p className="text-xs text-slate-500 mt-1">Available features</p>
          </CardContent>
        </Card>
      </div>

      {/* Department Distribution */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="text-slate-900">Department Distribution</CardTitle>
            <CardDescription>Employee count by department</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {analytics?.department_distribution?.map((dept, index) => (
                <div key={dept._id} className="flex items-center justify-between">
                  <div className="flex items-center space-x-3">
                    <div className={`w-3 h-3 rounded-full bg-slate-${300 + (index * 100)}`}></div>
                    <span className="font-medium text-slate-700">{dept._id}</span>
                  </div>
                  <Badge variant="secondary">{dept.count} employees</Badge>
                </div>
              )) || (
                <div className="text-center py-8 text-slate-500">
                  No department data available
                </div>
              )}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-slate-900">AI Features Available</CardTitle>
            <CardDescription>Intelligent HR capabilities powered by Dacode AI</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex items-center justify-between p-3 bg-blue-50 rounded-lg">
                <div className="flex items-center space-x-3">
                  <DollarSign className="w-5 h-5 text-blue-600" />
                  <span className="font-medium text-slate-700">Salary Recommendations</span>
                </div>
                <Badge variant="outline" className="text-green-600 border-green-600">Active</Badge>
              </div>
              
              <div className="flex items-center justify-between p-3 bg-green-50 rounded-lg">
                <div className="flex items-center space-x-3">
                  <Clock className="w-5 h-5 text-green-600" />
                  <span className="font-medium text-slate-700">Attendance Analysis</span>
                </div>
                <Badge variant="outline" className="text-green-600 border-green-600">Active</Badge>
              </div>
              
              <div className="flex items-center justify-between p-3 bg-purple-50 rounded-lg">
                <div className="flex items-center space-x-3">
                  <TrendingUp className="w-5 h-5 text-purple-600" />
                  <span className="font-medium text-slate-700">Attrition Prediction</span>
                </div>
                <Badge variant="outline" className="text-green-600 border-green-600">Active</Badge>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Quick Actions */}
      <Card>
        <CardHeader>
          <CardTitle className="text-slate-900">Quick Actions</CardTitle>
          <CardDescription>Common HR operations and management tasks</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-5 gap-4">
            <Button 
              variant="outline" 
              className="h-16 flex flex-col items-center justify-center space-y-2 hover:bg-blue-50 hover:border-blue-300"
            >
              <UserPlus className="w-6 h-6 text-blue-600" />
              <span className="text-sm font-medium">Add Employee</span>
            </Button>
            
            <Button 
              variant="outline" 
              className="h-16 flex flex-col items-center justify-center space-y-2 hover:bg-green-50 hover:border-green-300"
            >
              <Clock className="w-6 h-6 text-green-600" />
              <span className="text-sm font-medium">Mark Attendance</span>
            </Button>
            
            <Button 
              variant="outline" 
              className="h-16 flex flex-col items-center justify-center space-y-2 hover:bg-purple-50 hover:border-purple-300"
            >
              <DollarSign className="w-6 h-6 text-purple-600" />
              <span className="text-sm font-medium">Process Payroll</span>
            </Button>
            
            <Button 
              variant="outline" 
              className="h-16 flex flex-col items-center justify-center space-y-2 hover:bg-orange-50 hover:border-orange-300"
            >
              <BarChart3 className="w-6 h-6 text-orange-600" />
              <span className="text-sm font-medium">AI Analysis</span>
            </Button>
            
            <Button 
              variant="outline" 
              className="h-16 flex flex-col items-center justify-center space-y-2 hover:bg-slate-50 hover:border-slate-300"
            >
              <Settings className="w-6 h-6 text-slate-600" />
              <span className="text-sm font-medium">Settings</span>
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

// Employee Management Component
const EmployeeManagement = () => {
  const [employees, setEmployees] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState("");
  const [selectedDepartment, setSelectedDepartment] = useState("all");
  const [showAddForm, setShowAddForm] = useState(false);

  useEffect(() => {
    fetchEmployees();
  }, []);

  const fetchEmployees = async () => {
    try {
      const response = await axios.get(`${API}/employees`);
      setEmployees(response.data);
      setLoading(false);
    } catch (error) {
      console.error("Error fetching employees:", error);
      setLoading(false);
    }
  };

  const filteredEmployees = employees.filter(employee => {
    const matchesSearch = employee.full_name.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         employee.position.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesDepartment = selectedDepartment === "all" || employee.department === selectedDepartment;
    
    return matchesSearch && matchesDepartment;
  });

  const departments = [...new Set(employees.map(emp => emp.department))];

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-96">
        <div className="text-center">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-slate-900 mx-auto mb-4"></div>
          <p className="text-slate-600">Loading employees...</p>
        </div>
      </div>
    );
  }

  const handleAddEmployee = (newEmployee) => {
    setEmployees((prevEmployees) => [newEmployee, ...prevEmployees]);
  };

  return (
    <div className="space-y-6">
      <AddEmployeeModal 
        isOpen={showAddForm} 
        onClose={() => setShowAddForm(false)} 
        onAdd={handleAddEmployee} 
      />
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Employee Management</h2>
          <p className="text-slate-600 mt-1">Manage your workforce efficiently</p>
        </div>
        <Button 
          onClick={() => setShowAddForm(!showAddForm)}
          className="bg-slate-900 hover:bg-slate-800 text-white"
        >
          <Plus className="w-4 h-4 mr-2" />
          Add Employee
        </Button>
      </div>

      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-4">
        <div className="flex-1 relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-slate-400 w-4 h-4" />
          <Input
            placeholder="Search employees by name or position..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="pl-10"
          />
        </div>
        <div className="flex items-center space-x-2">
          <Filter className="w-4 h-4 text-slate-500" />
          <select
            value={selectedDepartment}
            onChange={(e) => setSelectedDepartment(e.target.value)}
            className="px-3 py-2 border border-slate-300 rounded-md bg-white text-slate-700 focus:outline-none focus:ring-2 focus:ring-slate-500 focus:border-slate-500"
          >
            <option value="all">All Departments</option>
            {departments.map(dept => (
              <option key={dept} value={dept}>{dept}</option>
            ))}
          </select>
        </div>
      </div>

      {/* Employee Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {filteredEmployees.map((employee) => (
          <Card key={employee.id} className="hover:shadow-md transition-shadow duration-200">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="text-lg text-slate-900">{employee.full_name}</CardTitle>
                  <CardDescription>{employee.position}</CardDescription>
                </div>
                <Badge 
                  variant={employee.employee_type === 'full_time' ? 'default' : 'secondary'}
                  className="text-xs"
                >
                  {employee.employee_type.replace('_', ' ').toUpperCase()}
                </Badge>
              </div>
            </CardHeader>
            <CardContent>
              <div className="space-y-2">
                <div className="flex items-center text-sm text-slate-600">
                  <Building2 className="w-4 h-4 mr-2" />
                  {employee.department}
                </div>
                <div className="flex items-center text-sm text-slate-600">
                  <Badge variant="outline" className="text-xs">
                    {employee.salary_grade.replace('_', ' ').toUpperCase()}
                  </Badge>
                </div>
                {employee.email && (
                  <div className="text-sm text-slate-500">{employee.email}</div>
                )}
              </div>
              <div className="mt-4 flex space-x-2">
                <Button variant="outline" size="sm" className="flex-1">
                  View Details
                </Button>
                <Button variant="outline" size="sm">
                  <Settings className="w-4 h-4" />
                </Button>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {filteredEmployees.length === 0 && (
        <Card>
          <CardContent className="text-center py-12">
            <Users className="w-12 h-12 text-slate-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-slate-900 mb-2">No employees found</h3>
            <p className="text-slate-500">
              {searchTerm || selectedDepartment !== "all" 
                ? "Try adjusting your search criteria" 
                : "Start by adding your first employee"
              }
            </p>
          </CardContent>
        </Card>
      )}
    </div>
  );
};

// Main App Component
function App() {
  const [currentView, setCurrentView] = useState("dashboard");
  const { user, logout, loading } = useAuth();

  if (loading) {
    return <div>Loading...</div>;
  }

  if (!user) {
    return <LoginPage />;
  }


  useEffect(() => {
    handleAPITest();
  }, []);

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Header */}
      <header className="bg-white border-b border-slate-200 px-6 py-4">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-slate-900 rounded-lg flex items-center justify-center">
                <Brain className="w-6 h-6 text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-slate-900">Dacode AI</h1>
                <p className="text-xs text-slate-500">HRIS Intelligence Platform</p>
              </div>
            </div>
          </div>
          <div className="flex items-center space-x-4">
            <Badge variant="outline" className="px-2 py-1 text-xs">
              {user.role.toUpperCase()}
            </Badge>
            <Button 
              variant="outline" 
              size="sm" 
              onClick={logout}
            >
              Logout
            </Button>
          </div>
          
          <nav className="hidden md:flex space-x-8">
            <button
              onClick={() => setCurrentView("dashboard")}
              className={`px-3 py-2 text-sm font-medium rounded-md transition-colors ${
                currentView === "dashboard" 
                  ? "bg-slate-100 text-slate-900" 
                  : "text-slate-600 hover:text-slate-900 hover:bg-slate-50"
              }`}
            >
              Dashboard
            </button>
            <button
              onClick={() => setCurrentView("employees")}
              className={`px-3 py-2 text-sm font-medium rounded-md transition-colors ${
                currentView === "employees" 
                  ? "bg-slate-100 text-slate-900" 
                  : "text-slate-600 hover:text-slate-900 hover:bg-slate-50"
              }`}
            >
              Employees
            </button>
            <button
              onClick={() => setCurrentView("attendance")}
              className="px-3 py-2 text-sm font-medium rounded-md text-slate-600 hover:text-slate-900 hover:bg-slate-50 transition-colors"
            >
              Attendance
            </button>
            <button
              onClick={() => setCurrentView("analytics")}
              className="px-3 py-2 text-sm font-medium rounded-md text-slate-600 hover:text-slate-900 hover:bg-slate-50 transition-colors"
            >
              AI Analytics
            </button>
          </nav>
          
          <div className="flex items-center space-x-4">
            <Badge variant="outline" className="px-2 py-1 text-xs">
              Online
            </Badge>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-6 py-8">
        <BrowserRouter>
          <Routes>
            <Route 
              path="/" 
              element={
                currentView === "dashboard" ? <Dashboard /> :
                currentView === "employees" ? <EmployeeManagement /> :
                <Dashboard />
              } 
            />
          </Routes>
        </BrowserRouter>
        
        {/* Mobile Navigation */}
        <div className="md:hidden fixed bottom-0 left-0 right-0 bg-white border-t border-slate-200 px-4 py-3">
          <div className="flex justify-around">
            <button
              onClick={() => setCurrentView("dashboard")}
              className={`flex flex-col items-center space-y-1 px-3 py-2 rounded-md ${
                currentView === "dashboard" ? "text-slate-900 bg-slate-100" : "text-slate-600"
              }`}
            >
              <BarChart3 className="w-5 h-5" />
              <span className="text-xs font-medium">Dashboard</span>
            </button>
            <button
              onClick={() => setCurrentView("employees")}
              className={`flex flex-col items-center space-y-1 px-3 py-2 rounded-md ${
                currentView === "employees" ? "text-slate-900 bg-slate-100" : "text-slate-600"
              }`}
            >
              <Users className="w-5 h-5" />
              <span className="text-xs font-medium">Employees</span>
            </button>
            <button className="flex flex-col items-center space-y-1 px-3 py-2 rounded-md text-slate-600">
              <Clock className="w-5 h-5" />
              <span className="text-xs font-medium">Attendance</span>
            </button>
            <button className="flex flex-col items-center space-y-1 px-3 py-2 rounded-md text-slate-600">
              <Brain className="w-5 h-5" />
              <span className="text-xs font-medium">AI</span>
            </button>
          </div>
        </div>
      </main>
      <Toaster />
    </div>
  );
}

export default App;