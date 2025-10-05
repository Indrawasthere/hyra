import React, { useState } from "react";

export default function AddEmployeeModal({ isOpen, onClose, onAdd }) {
  const [employeeData, setEmployeeData] = useState({
    employee_type: "full_time",
    full_name: "",
    department: "",
    position: "",
    salary_grade: "grade_1",
    email: "",
    phone: "",
  });

  if (!isOpen) return null;

  const handleChange = (e) => {
    const { name, value } = e.target;
    setEmployeeData((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const response = await fetch(`${process.env.REACT_APP_BACKEND_URL}/api/employees`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(employeeData),
      });
      if (!response.ok) {
        throw new Error("Failed to add employee");
      }
      const newEmployee = await response.json();
      onAdd(newEmployee);
      onClose();
    } catch (error) {
      alert(error.message);
    }
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex justify-center items-center z-50">
      <div className="bg-white rounded-lg p-6 w-96">
        <h2 className="text-xl font-semibold mb-4">Add Employee</h2>
        <form onSubmit={handleSubmit} className="space-y-3">
          <div>
            <label className="block mb-1">Full Name</label>
            <input
              type="text"
              name="full_name"
              value={employeeData.full_name}
              onChange={handleChange}
              required
              className="w-full border rounded px-2 py-1"
            />
          </div>
          <div>
            <label className="block mb-1">Employee Type</label>
            <select
              name="employee_type"
              value={employeeData.employee_type}
              onChange={handleChange}
              className="w-full border rounded px-2 py-1"
            >
              <option value="full_time">Full Time</option>
              <option value="part_time">Part Time</option>
              <option value="contract">Contract</option>
              <option value="intern">Intern</option>
            </select>
          </div>
          <div>
            <label className="block mb-1">Department</label>
            <input
              type="text"
              name="department"
              value={employeeData.department}
              onChange={handleChange}
              required
              className="w-full border rounded px-2 py-1"
            />
          </div>
          <div>
            <label className="block mb-1">Position</label>
            <input
              type="text"
              name="position"
              value={employeeData.position}
              onChange={handleChange}
              required
              className="w-full border rounded px-2 py-1"
            />
          </div>
          <div>
            <label className="block mb-1">Salary Grade</label>
            <select
              name="salary_grade"
              value={employeeData.salary_grade}
              onChange={handleChange}
              className="w-full border rounded px-2 py-1"
            >
              <option value="grade_1">Grade 1</option>
              <option value="grade_2">Grade 2</option>
              <option value="grade_3">Grade 3</option>
              <option value="grade_4">Grade 4</option>
              <option value="grade_5">Grade 5</option>
            </select>
          </div>
          <div>
            <label className="block mb-1">Email</label>
            <input
              type="email"
              name="email"
              value={employeeData.email}
              onChange={handleChange}
              className="w-full border rounded px-2 py-1"
            />
          </div>
          <div>
            <label className="block mb-1">Phone</label>
            <input
              type="tel"
              name="phone"
              value={employeeData.phone}
              onChange={handleChange}
              className="w-full border rounded px-2 py-1"
            />
          </div>
          <div className="flex justify-end space-x-2 mt-4">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 rounded bg-gray-300 hover:bg-gray-400"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-2 rounded bg-blue-600 text-white hover:bg-blue-700"
            >
              Add
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
