
import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import api from "../services/api";

export interface Student {
  id: number;
  full_name: string;
  email: string;
  class_name: string;
  board: string;
  role: "student" | "reviewer" | "admin";
}

interface LoginResponse {
  access_token: string;
  token_type: string;
  student: Student;
}

interface AuthContextType {
  student: Student | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<Student>;
  register: (
    fullName: string,
    email: string,
    password: string
  ) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [student, setStudent] = useState<Student | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem("exammate_token");

    if (!token) {
      setLoading(false);
      return;
    }

    api
      .get<Student>("/api/auth/me")
      .then((response) => setStudent(response.data))
      .catch(() => {
        localStorage.removeItem("exammate_token");
        setStudent(null);
      })
      .finally(() => setLoading(false));
  }, []);

  async function login(email: string, password: string): Promise<Student> {
    const response = await api.post<LoginResponse>("/api/auth/login", {
      email,
      password,
    });
    localStorage.setItem("exammate_token", response.data.access_token);
    setStudent(response.data.student);
    return response.data.student;
  }  async function register(
    fullName: string,
    email: string,
    password: string
  ) {
    await api.post("/api/auth/register", {
      full_name: fullName,
      email,
      password,
    });
  }

  function logout() {
    localStorage.removeItem("exammate_token");
    setStudent(null);
  }

  return (
    <AuthContext.Provider
      value={{ student, loading, login, register, logout }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);

  if (!context) {
    throw new Error("useAuth must be used inside AuthProvider");
  }

  return context;
}
