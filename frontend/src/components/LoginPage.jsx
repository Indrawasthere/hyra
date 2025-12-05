import React, { useState, useEffect } from "react";
import axios from "axios";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "../components/ui/card";
import {
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from "../components/ui/tabs";
import { useToast } from "@/hooks/use-toast";
import {
  Brain,
  Loader2,
  Lock,
  Mail,
  User,
  Shield,
  CheckCircle,
  Eye,
  EyeOff,
  Sparkles,
  Users,
  Briefcase,
  TrendingUp,
} from "lucide-react";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "../components/ui/select";
import { Separator } from "../components/ui/separator";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const LoginPage = ({ onLoginSuccess }) => {
  const { toast } = useToast();
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState("login");
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [passwordStrength, setPasswordStrength] = useState(0);
  const [formSubmitted, setFormSubmitted] = useState(false);
  const [typingIndicator, setTypingIndicator] = useState("");

  // Login form state
  const [loginData, setLoginData] = useState({
    email: "",
    password: "",
  });

  // Register form state
  const [registerData, setRegisterData] = useState({
    email: "",
    password: "",
    confirmPassword: "",
    full_name: "",
    role: "employee",
  });

  const [errors, setErrors] = useState({});

  // Typing indicators
  const typingMessages = [
    "HR Analytics AI Platform",
    "Smart Employee Management",
    "AI-Powered Insights",
    "Real-time Dashboard",
  ];

  useEffect(() => {
    let currentIndex = 0;
    let charIndex = 0;
    let isDeleting = false;
    let typingSpeed = 100;

    const typeEffect = () => {
      const currentMessage = typingMessages[currentIndex];

      if (!isDeleting && charIndex <= currentMessage.length) {
        setTypingIndicator(currentMessage.substring(0, charIndex));
        charIndex++;
        typingSpeed = 100;
      } else if (isDeleting && charIndex >= 0) {
        setTypingIndicator(currentMessage.substring(0, charIndex));
        charIndex--;
        typingSpeed = 50;
      }

      if (!isDeleting && charIndex === currentMessage.length + 1) {
        isDeleting = true;
        typingSpeed = 1500;
      } else if (isDeleting && charIndex === 0) {
        isDeleting = false;
        currentIndex = (currentIndex + 1) % typingMessages.length;
        typingSpeed = 500;
      }

      setTimeout(typeEffect, typingSpeed);
    };

    typeEffect();
  }, []);

  // Calculate password strength
  useEffect(() => {
    if (!registerData.password) {
      setPasswordStrength(0);
      return;
    }

    let strength = 0;
    if (registerData.password.length >= 8) strength += 25;
    if (/[A-Z]/.test(registerData.password)) strength += 25;
    if (/[0-9]/.test(registerData.password)) strength += 25;
    if (/[^A-Za-z0-9]/.test(registerData.password)) strength += 25;

    setPasswordStrength(strength);
  }, [registerData.password]);

  const getPasswordStrengthColor = (strength) => {
    if (strength < 50) return "bg-red-500";
    if (strength < 75) return "bg-yellow-500";
    return "bg-green-500";
  };

  const getPasswordStrengthText = (strength) => {
    if (strength === 0) return "";
    if (strength < 50) return "Weak";
    if (strength < 75) return "Medium";
    return "Strong";
  };

  // Validate login form
  const validateLogin = () => {
    const newErrors = {};

    if (!loginData.email) {
      newErrors.email = "Email is required";
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(loginData.email)) {
      newErrors.email = "Invalid email format";
    }

    if (!loginData.password) {
      newErrors.password = "Password is required";
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  // Validate register form
  const validateRegister = () => {
    const newErrors = {};

    if (!registerData.full_name.trim()) {
      newErrors.full_name = "Full name is required";
    }

    if (!registerData.email) {
      newErrors.email = "Email is required";
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(registerData.email)) {
      newErrors.email = "Invalid email format";
    }

    if (!registerData.password) {
      newErrors.password = "Password is required";
    } else if (registerData.password.length < 8) {
      newErrors.password = "Password must be at least 8 characters";
    } else if (passwordStrength < 50) {
      newErrors.password = "Password is too weak";
    }

    if (registerData.password !== registerData.confirmPassword) {
      newErrors.confirmPassword = "Passwords do not match";
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  // Handle login
  const handleLogin = async (e) => {
    e.preventDefault();
    setFormSubmitted(true);

    if (!validateLogin()) {
      return;
    }

    setLoading(true);

    try {
      const response = await axios.post(`${API}/auth/login`, {
        email: loginData.email,
        password: loginData.password,
      });

      // Store tokens
      localStorage.setItem("access_token", response.data.access_token);
      localStorage.setItem("refresh_token", response.data.refresh_token);

      // Get user info
      const userResponse = await axios.get(`${API}/auth/me`, {
        headers: {
          Authorization: `Bearer ${response.data.access_token}`,
        },
      });

      // Store user info
      localStorage.setItem("user", JSON.stringify(userResponse.data));

      toast({
        title: "🎉 Login Successful!",
        description: `Welcome back, ${userResponse.data.full_name}!`,
        duration: 3000,
      });

      // Add slight delay for better UX
      setTimeout(() => {
        if (onLoginSuccess) {
          onLoginSuccess(userResponse.data);
        }
      }, 1000);
    } catch (error) {
      console.error("Login error:", error);
      toast({
        title: "⚠️ Login Failed",
        description:
          error.response?.data?.detail || "Invalid email or password",
        variant: "destructive",
        duration: 5000,
      });
      setFormSubmitted(false);
    } finally {
      setLoading(false);
    }
  };

  // Handle register
  const handleRegister = async (e) => {
    e.preventDefault();
    setFormSubmitted(true);

    if (!validateRegister()) {
      return;
    }

    setLoading(true);

    try {
      // Register user
      const response = await axios.post(`${API}/auth/register`, {
        email: registerData.email,
        password: registerData.password,
        full_name: registerData.full_name,
        role: registerData.role,
      });

      toast({
        title: "✅ Registration Successful!",
        description: "Your account has been created. Please login.",
        duration: 4000,
      });

      // Animated transition to login tab
      setTimeout(() => {
        setActiveTab("login");
        setLoginData((prev) => ({ ...prev, email: registerData.email }));
        setFormSubmitted(false);

        // Reset register form
        setRegisterData({
          email: "",
          password: "",
          confirmPassword: "",
          full_name: "",
          role: "employee",
        });
      }, 1500);
    } catch (error) {
      console.error("Registration error:", error);
      toast({
        title: "❌ Registration Failed",
        description: error.response?.data?.detail || "Failed to create account",
        variant: "destructive",
        duration: 5000,
      });
      setFormSubmitted(false);
    } finally {
      setLoading(false);
    }
  };

  const FeatureCard = ({ icon: Icon, title, description, color }) => (
    <div className="flex items-start space-x-3 p-4 rounded-lg bg-white/5 backdrop-blur-sm border border-white/10 hover:bg-white/10 transition-all duration-300 group">
      <div
        className={`p-2 rounded-lg ${color} group-hover:scale-110 transition-transform duration-300`}
      >
        <Icon className="w-5 h-5 text-white" />
      </div>
      <div>
        <h4 className="font-semibold text-white">{title}</h4>
        <p className="text-sm text-white/70 mt-1">{description}</p>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-slate-900 to-indigo-900 flex items-center justify-center p-4 md:p-8 overflow-hidden">
      {/* Animated background particles */}
      <div className="absolute inset-0 overflow-hidden">
        <div className="absolute top-1/4 left-1/4 w-72 h-72 bg-blue-500/20 rounded-full mix-blend-multiply filter blur-3xl animate-blob"></div>
        <div className="absolute top-1/3 right-1/4 w-72 h-72 bg-purple-500/20 rounded-full mix-blend-multiply filter blur-3xl animate-blob animation-delay-2000"></div>
        <div className="absolute bottom-1/4 left-1/3 w-72 h-72 bg-indigo-500/20 rounded-full mix-blend-multiply filter blur-3xl animate-blob animation-delay-4000"></div>
      </div>

      {/* Floating particles */}
      {[...Array(15)].map((_, i) => (
        <div
          key={i}
          className="absolute w-1 h-1 bg-white/30 rounded-full"
          style={{
            left: `${Math.random() * 100}%`,
            top: `${Math.random() * 100}%`,
            animation: `float ${3 + Math.random() * 4}s infinite ease-in-out`,
            animationDelay: `${Math.random() * 5}s`,
          }}
        />
      ))}

      <div className="container mx-auto max-w-6xl flex flex-col lg:flex-row gap-8 relative z-10">
        {/* Left side - Hero/Features */}
        <div className="lg:w-1/2 flex flex-col justify-center space-y-8">
          <div className="space-y-4">
            <div className="flex items-center space-x-3">
              <div className="p-3 bg-gradient-to-r from-blue-600 to-indigo-600 rounded-xl shadow-lg">
                <Brain className="w-8 h-8 text-white" />
              </div>
              <div>
                <h1 className="text-4xl md:text-5xl font-bold text-white">
                  Dacode{" "}
                  <span className="text-transparent bg-clip-text bg-gradient-to-r from-blue-400 to-purple-400">
                    AI
                  </span>
                </h1>
                <p className="text-lg text-white/80 mt-1">
                  HR Intelligence Platform
                </p>
              </div>
            </div>

            <div className="h-12">
              <h2 className="text-2xl font-semibold text-white/90">
                <span className="text-transparent bg-clip-text bg-gradient-to-r from-blue-300 to-purple-300">
                  {typingIndicator}
                </span>
                <span className="animate-pulse">|</span>
              </h2>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <FeatureCard
              icon={Users}
              title="Employee Management"
              description="Comprehensive employee profiles and tracking"
              color="bg-blue-500"
            />
            <FeatureCard
              icon={TrendingUp}
              title="Analytics Dashboard"
              description="Real-time insights and performance metrics"
              color="bg-purple-500"
            />
            <FeatureCard
              icon={Brain}
              title="AI Insights"
              description="Predictive analytics and smart recommendations"
              color="bg-indigo-500"
            />
            <FeatureCard
              icon={Briefcase}
              title="HR Automation"
              description="Streamlined workflows and processes"
              color="bg-violet-500"
            />
          </div>

          <div className="bg-white/5 backdrop-blur-sm border border-white/10 rounded-xl p-6">
            <h3 className="text-lg font-semibold text-white mb-3">
              Why Choose Dacode AI?
            </h3>
            <ul className="space-y-2">
              {[
                "AI-powered decision making",
                "Real-time analytics dashboard",
                "Enterprise-grade security",
                "Mobile-responsive interface",
                "Lightning-fast performance",
              ].map((item, idx) => (
                <li key={idx} className="flex items-center text-white/80">
                  <CheckCircle className="w-4 h-4 text-green-400 mr-2" />
                  {item}
                </li>
              ))}
            </ul>
          </div>
        </div>

        {/* Right side - Login/Register Card */}
        <div className="lg:w-1/2 flex items-center justify-center">
          <Card className="w-full max-w-xl bg-gradient-to-b from-white/10 to-white/5 backdrop-blur-xl border-white/20 shadow-2xl">
            <CardHeader className="space-y-6 text-center pb-8">
              <div className="relative">
                <div className="absolute -inset-1 bg-gradient-to-r from-blue-600 to-purple-600 rounded-2xl blur opacity-30 group-hover:opacity-100 transition duration-1000 group-hover:duration-200"></div>
                <div className="relative bg-gradient-to-br from-slate-900 to-slate-800 w-20 h-20 rounded-2xl flex items-center justify-center mx-auto">
                  <Brain className="w-10 h-10 text-white" />
                </div>
              </div>
              <div>
                <CardTitle className="text-3xl font-bold text-white">
                  Welcome Back
                </CardTitle>
                <CardDescription className="text-white/70 text-lg mt-2">
                  Sign in to access your HR dashboard
                </CardDescription>
              </div>
            </CardHeader>

            <CardContent>
              <Tabs
                value={activeTab}
                onValueChange={setActiveTab}
                className="w-full"
              >
                <TabsList className="grid w-full grid-cols-2 mb-8 bg-white/10 p-1 rounded-xl">
                  <TabsTrigger
                    value="login"
                    className="data-[state=active]:bg-gradient-to-r data-[state=active]:from-blue-600 data-[state=active]:to-indigo-600 data-[state=active]:text-white rounded-lg transition-all duration-300"
                  >
                    <Lock className="w-4 h-4 mr-2" />
                    Login
                  </TabsTrigger>
                  <TabsTrigger
                    value="register"
                    className="data-[state=active]:bg-gradient-to-r data-[state=active]:from-purple-600 data-[state=active]:to-pink-600 data-[state=active]:text-white rounded-lg transition-all duration-300"
                  >
                    <User className="w-4 h-4 mr-2" />
                    Register
                  </TabsTrigger>
                </TabsList>

                {/* Login Form */}
                <TabsContent
                  value="login"
                  className="space-y-6 animate-in fade-in-50 duration-300"
                >
                  <form onSubmit={handleLogin} className="space-y-5">
                    <div className="space-y-3">
                      <Label htmlFor="login-email" className="text-white/90">
                        Email Address
                      </Label>
                      <div className="relative group">
                        <div className="absolute -inset-0.5 bg-gradient-to-r from-blue-500 to-cyan-500 rounded-lg blur opacity-0 group-hover:opacity-50 transition duration-300"></div>
                        <div className="relative">
                          <Mail className="absolute left-3 top-1/2 transform -translate-y-1/2 text-white/50 w-5 h-5" />
                          <Input
                            id="login-email"
                            type="email"
                            placeholder="you@company.com"
                            className="pl-12 bg-white/5 border-white/20 text-white placeholder:text-white/50 h-12 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
                            value={loginData.email}
                            onChange={(e) => {
                              setLoginData({
                                ...loginData,
                                email: e.target.value,
                              });
                              setErrors({ ...errors, email: "" });
                            }}
                            disabled={loading}
                          />
                        </div>
                      </div>
                      {errors.email && formSubmitted && (
                        <p className="text-sm text-red-400 flex items-center">
                          <span className="mr-1">⚠</span> {errors.email}
                        </p>
                      )}
                    </div>

                    <div className="space-y-3">
                      <Label htmlFor="login-password" className="text-white/90">
                        Password
                      </Label>
                      <div className="relative group">
                        <div className="absolute -inset-0.5 bg-gradient-to-r from-blue-500 to-cyan-500 rounded-lg blur opacity-0 group-hover:opacity-50 transition duration-300"></div>
                        <div className="relative">
                          <Lock className="absolute left-3 top-1/2 transform -translate-y-1/2 text-white/50 w-5 h-5" />
                          <Input
                            id="login-password"
                            type={showPassword ? "text" : "password"}
                            placeholder="••••••••"
                            className="pl-12 pr-12 bg-white/5 border-white/20 text-white placeholder:text-white/50 h-12 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
                            value={loginData.password}
                            onChange={(e) => {
                              setLoginData({
                                ...loginData,
                                password: e.target.value,
                              });
                              setErrors({ ...errors, password: "" });
                            }}
                            disabled={loading}
                          />
                          <button
                            type="button"
                            onClick={() => setShowPassword(!showPassword)}
                            className="absolute right-3 top-1/2 transform -translate-y-1/2 text-white/50 hover:text-white transition-colors"
                          >
                            {showPassword ? (
                              <EyeOff className="w-5 h-5" />
                            ) : (
                              <Eye className="w-5 h-5" />
                            )}
                          </button>
                        </div>
                      </div>
                      {errors.password && formSubmitted && (
                        <p className="text-sm text-red-400 flex items-center">
                          <span className="mr-1">⚠</span> {errors.password}
                        </p>
                      )}
                    </div>

                    <Button
                      type="submit"
                      className="w-full bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700 text-white font-semibold h-12 rounded-lg transition-all duration-300 hover:scale-[1.02] hover:shadow-xl disabled:opacity-50 disabled:cursor-not-allowed group"
                      disabled={loading}
                    >
                      {loading ? (
                        <>
                          <Loader2 className="mr-2 h-5 w-5 animate-spin" />
                          Authenticating...
                        </>
                      ) : (
                        <>
                          <Sparkles className="mr-2 h-5 w-5 group-hover:rotate-12 transition-transform" />
                          Sign In
                        </>
                      )}
                    </Button>
                  </form>
                </TabsContent>

                {/* Register Form */}
                <TabsContent
                  value="register"
                  className="space-y-6 animate-in fade-in-50 duration-300"
                >
                  <form onSubmit={handleRegister} className="space-y-5">
                    <div className="space-y-3">
                      <Label htmlFor="register-name" className="text-white/90">
                        Full Name
                      </Label>
                      <div className="relative group">
                        <div className="absolute -inset-0.5 bg-gradient-to-r from-purple-500 to-pink-500 rounded-lg blur opacity-0 group-hover:opacity-50 transition duration-300"></div>
                        <div className="relative">
                          <User className="absolute left-3 top-1/2 transform -translate-y-1/2 text-white/50 w-5 h-5" />
                          <Input
                            id="register-name"
                            placeholder="John Doe"
                            className="pl-12 bg-white/5 border-white/20 text-white placeholder:text-white/50 h-12 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-transparent transition-all"
                            value={registerData.full_name}
                            onChange={(e) => {
                              setRegisterData({
                                ...registerData,
                                full_name: e.target.value,
                              });
                              setErrors({ ...errors, full_name: "" });
                            }}
                            disabled={loading}
                          />
                        </div>
                      </div>
                      {errors.full_name && formSubmitted && (
                        <p className="text-sm text-red-400 flex items-center">
                          <span className="mr-1">⚠</span> {errors.full_name}
                        </p>
                      )}
                    </div>

                    <div className="space-y-3">
                      <Label htmlFor="register-email" className="text-white/90">
                        Email Address
                      </Label>
                      <div className="relative group">
                        <div className="absolute -inset-0.5 bg-gradient-to-r from-purple-500 to-pink-500 rounded-lg blur opacity-0 group-hover:opacity-50 transition duration-300"></div>
                        <div className="relative">
                          <Mail className="absolute left-3 top-1/2 transform -translate-y-1/2 text-white/50 w-5 h-5" />
                          <Input
                            id="register-email"
                            type="email"
                            placeholder="you@company.com"
                            className="pl-12 bg-white/5 border-white/20 text-white placeholder:text-white/50 h-12 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-transparent transition-all"
                            value={registerData.email}
                            onChange={(e) => {
                              setRegisterData({
                                ...registerData,
                                email: e.target.value,
                              });
                              setErrors({ ...errors, email: "" });
                            }}
                            disabled={loading}
                          />
                        </div>
                      </div>
                      {errors.email && formSubmitted && (
                        <p className="text-sm text-red-400 flex items-center">
                          <span className="mr-1">⚠</span> {errors.email}
                        </p>
                      )}
                    </div>

                    <div className="space-y-3">
                      <Label htmlFor="register-role" className="text-white/90">
                        Role
                      </Label>
                      <div className="relative group">
                        <div className="absolute -inset-0.5 bg-gradient-to-r from-purple-500 to-pink-500 rounded-lg blur opacity-0 group-hover:opacity-50 transition duration-300"></div>
                        <div className="relative">
                          <Shield className="absolute left-3 top-1/2 transform -translate-y-1/2 text-white/50 w-5 h-5 z-10" />
                          <Select
                            value={registerData.role}
                            onValueChange={(value) =>
                              setRegisterData({ ...registerData, role: value })
                            }
                            disabled={loading}
                          >
                            <SelectTrigger className="pl-12 bg-white/5 border-white/20 text-white h-12 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-transparent">
                              <SelectValue placeholder="Select role" />
                            </SelectTrigger>
                            <SelectContent className="bg-slate-900 border-white/20">
                              <SelectItem
                                value="employee"
                                className="focus:bg-white/10"
                              >
                                Employee
                              </SelectItem>
                              <SelectItem
                                value="manager"
                                className="focus:bg-white/10"
                              >
                                Manager
                              </SelectItem>
                              <SelectItem
                                value="hr"
                                className="focus:bg-white/10"
                              >
                                HR Professional
                              </SelectItem>
                              <SelectItem
                                value="admin"
                                className="focus:bg-white/10"
                              >
                                Administrator
                              </SelectItem>
                            </SelectContent>
                          </Select>
                        </div>
                      </div>
                    </div>

                    <div className="space-y-3">
                      <Label
                        htmlFor="register-password"
                        className="text-white/90"
                      >
                        Password
                      </Label>
                      <div className="relative group">
                        <div className="absolute -inset-0.5 bg-gradient-to-r from-purple-500 to-pink-500 rounded-lg blur opacity-0 group-hover:opacity-50 transition duration-300"></div>
                        <div className="relative">
                          <Lock className="absolute left-3 top-1/2 transform -translate-y-1/2 text-white/50 w-5 h-5" />
                          <Input
                            id="register-password"
                            type={showPassword ? "text" : "password"}
                            placeholder="Create a strong password"
                            className="pl-12 pr-12 bg-white/5 border-white/20 text-white placeholder:text-white/50 h-12 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-transparent transition-all"
                            value={registerData.password}
                            onChange={(e) => {
                              setRegisterData({
                                ...registerData,
                                password: e.target.value,
                              });
                              setErrors({ ...errors, password: "" });
                            }}
                            disabled={loading}
                          />
                          <button
                            type="button"
                            onClick={() => setShowPassword(!showPassword)}
                            className="absolute right-3 top-1/2 transform -translate-y-1/2 text-white/50 hover:text-white transition-colors"
                          >
                            {showPassword ? (
                              <EyeOff className="w-5 h-5" />
                            ) : (
                              <Eye className="w-5 h-5" />
                            )}
                          </button>
                        </div>
                      </div>

                      {registerData.password && (
                        <div className="space-y-2">
                          <div className="flex justify-between text-sm">
                            <span className="text-white/70">
                              Password Strength
                            </span>
                            <span
                              className={`font-semibold ${
                                passwordStrength < 50
                                  ? "text-red-400"
                                  : passwordStrength < 75
                                    ? "text-yellow-400"
                                    : "text-green-400"
                              }`}
                            >
                              {getPasswordStrengthText(passwordStrength)}
                            </span>
                          </div>
                          <div className="h-2 bg-white/10 rounded-full overflow-hidden">
                            <div
                              className={`h-full transition-all duration-500 ${getPasswordStrengthColor(passwordStrength)}`}
                              style={{ width: `${passwordStrength}%` }}
                            />
                          </div>
                        </div>
                      )}

                      {errors.password && formSubmitted && (
                        <p className="text-sm text-red-400 flex items-center">
                          <span className="mr-1">⚠</span> {errors.password}
                        </p>
                      )}
                    </div>

                    <div className="space-y-3">
                      <Label
                        htmlFor="register-confirm-password"
                        className="text-white/90"
                      >
                        Confirm Password
                      </Label>
                      <div className="relative group">
                        <div className="absolute -inset-0.5 bg-gradient-to-r from-purple-500 to-pink-500 rounded-lg blur opacity-0 group-hover:opacity-50 transition duration-300"></div>
                        <div className="relative">
                          <Lock className="absolute left-3 top-1/2 transform -translate-y-1/2 text-white/50 w-5 h-5" />
                          <Input
                            id="register-confirm-password"
                            type={showConfirmPassword ? "text" : "password"}
                            placeholder="Confirm your password"
                            className="pl-12 pr-12 bg-white/5 border-white/20 text-white placeholder:text-white/50 h-12 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-transparent transition-all"
                            value={registerData.confirmPassword}
                            onChange={(e) => {
                              setRegisterData({
                                ...registerData,
                                confirmPassword: e.target.value,
                              });
                              setErrors({ ...errors, confirmPassword: "" });
                            }}
                            disabled={loading}
                          />
                          <button
                            type="button"
                            onClick={() =>
                              setShowConfirmPassword(!showConfirmPassword)
                            }
                            className="absolute right-3 top-1/2 transform -translate-y-1/2 text-white/50 hover:text-white transition-colors"
                          >
                            {showConfirmPassword ? (
                              <EyeOff className="w-5 h-5" />
                            ) : (
                              <Eye className="w-5 h-5" />
                            )}
                          </button>
                        </div>
                      </div>
                      {errors.confirmPassword && formSubmitted && (
                        <p className="text-sm text-red-400 flex items-center">
                          <span className="mr-1">⚠</span>{" "}
                          {errors.confirmPassword}
                        </p>
                      )}
                    </div>

                    <Button
                      type="submit"
                      className="w-full bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700 text-white font-semibold h-12 rounded-lg transition-all duration-300 hover:scale-[1.02] hover:shadow-xl disabled:opacity-50 disabled:cursor-not-allowed group"
                      disabled={loading}
                    >
                      {loading ? (
                        <>
                          <Loader2 className="mr-2 h-5 w-5 animate-spin" />
                          Creating Account...
                        </>
                      ) : (
                        <>
                          <User className="mr-2 h-5 w-5 group-hover:rotate-12 transition-transform" />
                          Create Account
                        </>
                      )}
                    </Button>
                  </form>

                  <div className="text-center">
                    <p className="text-white/60 text-sm">
                      By registering, you agree to our{" "}
                      <a
                        href="#"
                        className="text-purple-300 hover:text-purple-200 underline transition-colors"
                      >
                        Terms of Service
                      </a>{" "}
                      and{" "}
                      <a
                        href="#"
                        className="text-purple-300 hover:text-purple-200 underline transition-colors"
                      >
                        Privacy Policy
                      </a>
                    </p>
                  </div>
                </TabsContent>
              </Tabs>
            </CardContent>

            <CardFooter className="flex flex-col space-y-4 pt-4 border-t border-white/10">
              <p className="text-white/60 text-sm text-center">
                {activeTab === "login"
                  ? "Don't have an account?"
                  : "Already have an account?"}{" "}
                <button
                  onClick={() =>
                    setActiveTab(activeTab === "login" ? "register" : "login")
                  }
                  className="text-blue-300 hover:text-blue-200 font-semibold underline transition-colors"
                >
                  {activeTab === "login" ? "Sign up" : "Sign in"}
                </button>
              </p>
              <p className="text-white/40 text-xs text-center">
                © {new Date().getFullYear()} Dacode AI. All rights reserved.
              </p>
            </CardFooter>
          </Card>
        </div>
      </div>

      <style>{`
        @keyframes blob {
          0% {
            transform: translate(0px, 0px) scale(1);
          }
          33% {
            transform: translate(30px, -50px) scale(1.1);
          }
          66% {
            transform: translate(-20px, 20px) scale(0.9);
          }
          100% {
            transform: translate(0px, 0px) scale(1);
          }
        }

        @keyframes float {
          0%, 100% {
            transform: translateY(0) rotate(0deg);
            opacity: 0.3;
          }
          50% {
            transform: translateY(-20px) rotate(180deg);
            opacity: 0.6;
          }
        }

        .animate-blob {
          animation: blob 20s infinite cubic-bezier(0.4, 0, 0.2, 1);
        }

        .animation-delay-2000 {
          animation-delay: 2s;
        }

        .animation-delay-4000 {
          animation-delay: 4s;
        }

        /* Custom scrollbar */
        ::-webkit-scrollbar {
          width: 8px;
        }

        ::-webkit-scrollbar-track {
          background: rgba(255, 255, 255, 0.1);
          border-radius: 4px;
        }

        ::-webkit-scrollbar-thumb {
          background: linear-gradient(to bottom, #3b82f6, #8b5cf6);
          border-radius: 4px;
        }

        ::-webkit-scrollbar-thumb:hover {
          background: linear-gradient(to bottom, #2563eb, #7c3aed);
        }
      `}</style>
    </div>
  );
};

export default LoginPage;
