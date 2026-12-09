
import SyllabusExplorer from "./components/SyllabusExplorer";
import {
  DocumentUploadWorkspace, TutorWorkspace, PapersAndMaterialsWorkspace,
  RevisionCentreWorkspace, PaperAnalysisWorkspace, PracticeWorkspace, ProgressWorkspace,
} from "./components/WorkspacePages";
import { useAuth } from "./context/AuthContext";
import { useLocation, useNavigate } from "react-router-dom";
import { useEffect, useState } from "react";

import {
  LayoutDashboard,
  BookOpen,
  Search,
  FileText,
  Brain,
  ClipboardCheck,
  ChartNoAxesCombined,
  FolderOpen,
  Settings,
  Bell,
  ChevronRight,
  GraduationCap,
  Atom,
  FlaskConical,
  Dna,
  Globe,
  Calculator,
  Code,
  Languages,
  Menu,
  X,
  CircleHelp,
  Sparkles,
  Clock3,
  Sun,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
} from "lucide-react";

import { getSubjects } from "./services/subjectService";
import type { Subject } from "./services/subjectService";

type Theme = "light" | "dark";

const subjectIcons: Record<
  string,
  {
    icon: React.ElementType;
    color: string;
    description: string;
  }
> = {
  MAT: {
    icon: Calculator,
    color: "blue",
    description: "Mathematical concepts and problem-solving",
  },
  PHY: {
    icon: Atom,
    color: "purple",
    description: "Scientific principles, laws and numericals",
  },
  CHE: {
    icon: FlaskConical,
    color: "orange",
    description: "Chemical concepts, reactions and equations",
  },
  BIO: {
    icon: Dna,
    color: "green",
    description: "Biological concepts and life sciences",
  },
  "ENG-L": {
    icon: Languages,
    color: "pink",
    description: "Grammar, composition and comprehension",
  },
  "ENG-LIT": {
    icon: BookOpen,
    color: "indigo",
    description: "Literature and textual interpretation",
  },
  HIS: {
    icon: Globe,
    color: "yellow",
    description: "History, civics and constitutional studies",
  },
  GEO: {
    icon: Globe,
    color: "teal",
    description: "Physical and human geography",
  },
  COMP: {
    icon: Code,
    color: "cyan",
    description: "Programming and computer applications",
  },
  KAN: {
    icon: Languages,
    color: "pink",
    description: "Kannada language, prescribed stories, poems and texts",
  },
};

const navigation = [
  { name: "Dashboard", icon: LayoutDashboard },
  { name: "Subjects", icon: BookOpen },
  { name: "AI Tutor", icon: Sparkles },
  { name: "Upload Documents", icon: FileText },
  { name: "Papers & Materials", icon: FolderOpen },
  { name: "Paper Analysis", icon: ChartNoAxesCombined },
  { name: "Revision Centre", icon: Brain },
  { name: "Test Yourself", icon: ClipboardCheck },
  { name: "My Performance", icon: ChartNoAxesCombined },
];

function App() {
  const { student, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const [activePage, setActivePage] = useState("Dashboard");
  const [selectedSubject, setSelectedSubject] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [tutorInitialContext, setTutorInitialContext] = useState<{ prompt: string; subject: string } | null>(null);
  const [apiStatus, setApiStatus] = useState("checking");
  const [loginArrivalActive, setLoginArrivalActive] = useState(false);

  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [subjectsLoading, setSubjectsLoading] = useState(true);
  const [subjectsError, setSubjectsError] = useState("");
  const [subjectUploadSummary, setSubjectUploadSummary] = useState<Record<number, { upload_count: number; analysed_count: number; new_upload_count?: number; latest_filename?: string | null; latest_document_id?: number | null; processing_count: number; failed_count: number; latest_status: string | null }>>({});

  const [theme, setTheme] = useState<Theme>(() => {
    const savedTheme = localStorage.getItem("exammate_theme");
    return savedTheme === "dark" ? "dark" : "light";
  });

  // Apply and persist the selected appearance.
  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("exammate_theme", theme);
  }, [theme]);

  // One-shot arrival effect: the Login page owns the Letter Portal; once the
  // student is authenticated, the workspace uses Rift reveal + floral motion.
  useEffect(() => {
    if (sessionStorage.getItem("exammate-login-arrival") !== "1") return;
    sessionStorage.removeItem("exammate-login-arrival");
    setLoginArrivalActive(true);
    const timeoutId = window.setTimeout(() => setLoginArrivalActive(false), 1250);
    return () => window.clearTimeout(timeoutId);
  }, []);

  const toggleTheme = () => {
    setTheme((current) =>
      current === "light" ? "dark" : "light"
    );
  };

  // Navigate to a workspace page.
  const openPage = (pageName: string) => {
    setSelectedSubject("");
    setActivePage(pageName);
    setSidebarOpen(false);
  };

  // Open the subject-selection screen.
  const openSubjects = () => {
    setSelectedSubject("");
    setActivePage("Subjects");
    setSidebarOpen(false);
  };

  // Open a specific subject's syllabus.
  const openSubject = (subjectName: string) => {
    setSelectedSubject(subjectName);
    setActivePage("Subjects");
    setSidebarOpen(false);
  };

  const handleLogout = () => {
    logout();
    navigate("/login", { replace: true });
  };

  // Check backend health.
  useEffect(() => {
    fetch("http://127.0.0.1:8000/api/health")
      .then((response) => {
        if (!response.ok) {
          throw new Error("API unavailable");
        }

        return response.json();
      })
      .then(() => setApiStatus("connected"))
      .catch(() => setApiStatus("disconnected"));
  }, []);

  // Fetch subjects and their document-specific upload status. Refresh periodically
  // and immediately after upload/delete events so indicators do not require reload.
  const refreshSubjectUploadSummary = async () => {
    try {
      const summaryResponse = await fetch("http://127.0.0.1:8000/api/documents/subject-summary", {
        headers: { Authorization: `Bearer ${localStorage.getItem("exammate_token") || ""}` },
      });
      if (!summaryResponse.ok) throw new Error("Could not refresh subject uploads");
      const summary = await summaryResponse.json() as { subjects?: { subject_id: number; upload_count: number; new_upload_count?: number; latest_filename?: string | null; latest_document_id?: number | null; analysed_count: number; processing_count: number; failed_count: number; latest_status: string | null }[] };
      setSubjectUploadSummary(Object.fromEntries((summary.subjects || []).map((item) => [item.subject_id, item])));
    } catch { /* Preserve the last known status during a temporary network interruption. */ }
  };

  useEffect(() => {
    let active = true;
    const loadSubjects = async () => {
      try {
        setSubjectsLoading(true);
        setSubjectsError("");
        const data = await getSubjects();
        if (active) setSubjects(data);
        await refreshSubjectUploadSummary();
      } catch (error) {
        console.error("Failed to load subjects:", error);
        if (active) setSubjectsError("Unable to load subjects. Please check your backend connection.");
      } finally { if (active) setSubjectsLoading(false); }
    };
    void loadSubjects();
    const interval = window.setInterval(() => { void refreshSubjectUploadSummary(); }, 12000);
    const onDocumentsUpdated = () => { void refreshSubjectUploadSummary(); };
    const onVisibility = () => { if (document.visibilityState === "visible") void refreshSubjectUploadSummary(); };
    window.addEventListener("exammate:documents-updated", onDocumentsUpdated);
    document.addEventListener("visibilitychange", onVisibility);
    return () => {
      active = false; window.clearInterval(interval);
      window.removeEventListener("exammate:documents-updated", onDocumentsUpdated);
      document.removeEventListener("visibilitychange", onVisibility);
    };
  }, []);

  useEffect(() => {
    const state = location.state as { openTutor?: boolean; tutorInitialPrompt?: string; tutorSubject?: string } | null;
    if (!state?.openTutor) return;
    setTutorInitialContext({ prompt: state.tutorInitialPrompt || "Explain this topic step by step.", subject: state.tutorSubject || "" });
    setSelectedSubject(""); setActivePage("AI Tutor");
    navigate("/", { replace: true, state: null });
  }, [location.state, navigate]);

  const pageTitle =
    activePage === "Dashboard" ? "Dashboard" : activePage;

  // Render dashboard subject cards.
  const renderSubjects = () => {
    if (subjectsLoading) {
      return (
        <div className="empty-state">
          <div className="loading-indicator" />
          <p>Loading ICSE subjects...</p>
        </div>
      );
    }

    if (subjectsError) {
      return (
        <div className="empty-state">
          <p className="error-message">{subjectsError}</p>

          <button
            className="primary-button"
            onClick={() => window.location.reload()}
          >
            Retry
          </button>
        </div>
      );
    }

    if (subjects.length === 0) {
      return (
        <div className="empty-state">
          <p>No subjects are currently available.</p>
        </div>
      );
    }

    return (
      <div className="subjects-grid">
        {subjects.map((subject) => {
          const config = subjectIcons[subject.code];
          const Icon = config?.icon || BookOpen;
          const color = config?.color || "blue";

          const description =
            subject.description ||
            config?.description ||
            "ICSE subject";

          return (
            <button
              key={subject.id}
              className={`subject-card ${
                selectedSubject === subject.name ? "selected" : ""
              }`}
              onClick={() => openSubject(subject.name)}
            >
              <div className={`subject-icon ${color}`}>
                <Icon size={23} strokeWidth={1.8} />
              </div>

              <div className="subject-info">
                <h3>{subject.name}</h3>
                <p>{description}</p>
                {(subjectUploadSummary[subject.id]?.new_upload_count || 0) > 0 && (
                  <span className={`subject-upload-indicator ${subjectUploadSummary[subject.id]?.processing_count ? "is-processing" : subjectUploadSummary[subject.id]?.latest_status === "failed" ? "is-failed" : (subjectUploadSummary[subject.id]?.analysed_count || 0) < (subjectUploadSummary[subject.id]?.upload_count || 0) ? "is-new" : "is-ready"}`} title={subjectUploadSummary[subject.id]?.latest_filename || "Recently uploaded document"}>
                    <span className="subject-upload-indicator-dot" />
                    {subjectUploadSummary[subject.id]?.processing_count ? "New upload · processing" : subjectUploadSummary[subject.id]?.latest_status === "failed" ? "New upload · needs attention" : `New upload · ${(subjectUploadSummary[subject.id]?.latest_filename || "document").slice(0, 30)}`}
                  </span>
                )}
              </div>

              <ChevronRight
                className="subject-arrow"
                size={18}
              />
            </button>
          );
        })}
      </div>
    );
  };

  return (
    <div className={`app-shell theme-${theme}${loginArrivalActive ? " app-login-arrival" : ""}`}>
      {sidebarOpen && (
        <div
          className="mobile-overlay"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <aside
        className={`sidebar ${sidebarOpen ? "sidebar-open" : ""} ${sidebarCollapsed ? "sidebar-collapsed" : ""}`}
      >
        <div className="brand">
          <div className="brand-icon">
            <GraduationCap size={25} strokeWidth={1.8} />
          </div>

          <div className="brand-copy">
            <h2>ICSE ExamMate</h2>
            <span>LEARN · PRACTICE · EXCEL</span>
          </div>

          <button
            className="sidebar-collapse-toggle"
            onClick={() => setSidebarCollapsed((value) => !value)}
            aria-label={sidebarCollapsed ? "Expand navigation" : "Collapse navigation"}
            title={sidebarCollapsed ? "Expand navigation" : "Collapse navigation"}
          >
            {sidebarCollapsed ? <PanelLeftOpen size={17} /> : <PanelLeftClose size={17} />}
          </button>

          <button
            className="mobile-close"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close navigation"
          >
            <X size={20} />
          </button>
        </div>

        <div className="sidebar-label">WORKSPACE</div>

        <nav className="navigation">
          {navigation.map((item) => {
            const Icon = item.icon;
            const isActive = activePage === item.name;

            return (
              <button
                key={item.name}
                className={`nav-item ${
                  isActive ? "active" : ""
                }`}
                onClick={() => {
                  if (item.name === "Subjects") {
                    openSubjects();
                    return;
                  }

                  openPage(item.name);
                }}
                aria-current={isActive ? "page" : undefined}
              >
                <span className="nav-icon">
                  <Icon size={18} strokeWidth={1.9} />
                </span>

                <span className="nav-label">
                  {item.name}
                </span>

                {isActive && (
                  <span className="nav-active-dot" />
                )}
              </button>
            );
          })}
        </nav>

        <div className="sidebar-bottom">
          <div className="sidebar-divider" />

          <button
            className={`nav-item ${
              activePage === "Settings" ? "active" : ""
            }`}
            onClick={() => openPage("Settings")}
          >
            <span className="nav-icon">
              <Settings size={18} strokeWidth={1.9} />
            </span>

            <span className="nav-label">Settings</span>
          </button>

          <div className="help-card">
            <div className="help-card-top">
              <div className="help-icon">
                <CircleHelp size={18} />
              </div>

              <span>SUPPORT</span>
            </div>

            <strong>Need assistance?</strong>

            <p>
              Your preparation workspace is ready. Explore your subjects
              and learning resources.
            </p>
          </div>

          <div className="api-status">
            <span className={`status-dot ${apiStatus}`} />

            <span className="api-status-label">
              Backend{" "}
              {apiStatus === "connected"
                ? "Connected"
                : apiStatus === "checking"
                ? "Checking"
                : "Unavailable"}
            </span>

            <span className="api-status-indicator">
              {apiStatus === "connected" ? "LIVE" : ""}
            </span>
          </div>
        </div>
      </aside>

      <main className={`main-area ${sidebarCollapsed ? "main-area-sidebar-collapsed" : ""}`}>
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="menu-toggle"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open navigation"
            >
              <Menu size={22} />
            </button>

            <div className="breadcrumb">
              <span>ExamMate</span>
              <ChevronRight size={15} />
              <strong>{pageTitle}</strong>
            </div>
          </div>

          <div className="topbar-right">
            <div className="class-badge">
              <GraduationCap size={14} />
              <span>CLASS X</span>
              <span className="badge-separator">/</span>
              <span>ICSE 2027</span>
            </div>

            <button
              className="theme-toggle"
              onClick={toggleTheme}
              aria-label={`Switch to ${
                theme === "light" ? "dark" : "light"
              } mode`}
              title={`Switch to ${
                theme === "light" ? "dark" : "light"
              } mode`}
            >
              <span className="theme-toggle-icon">
                {theme === "light" ? (
                  <Moon size={17} />
                ) : (
                  <Sun size={17} />
                )}
              </span>

              <span className="theme-toggle-label">
                {theme === "light" ? "Dark mode" : "Light mode"}
              </span>
            </button>

            <button
              className="icon-button notification-button"
              aria-label="Notifications"
              title="Notifications"
            >
              <Bell size={18} />
              <span className="notification-dot" />
            </button>

            <div className="topbar-divider" />

            <div className="profile-section">
              <div className="profile-avatar">
                {(student?.full_name || "S")
                  .trim()
                  .charAt(0)
                  .toUpperCase()}
              </div>

              <div className="profile-details">
                <strong>
                  {student?.full_name || "Student"}
                </strong>

                <span>
                  {student?.email || "Student account"}
                </span>
              </div>

              <button
                className="logout-button"
                onClick={handleLogout}
                title="Logout and switch account"
              >
                Logout
              </button>
            </div>
          </div>
        </header>

        {activePage === "Dashboard" ? (
          <div className="page-content">
            <section className="welcome-section">
              <div className="welcome-content">
                <div className="eyebrow">
                  <Sparkles size={14} />
                  YOUR ACADEMIC WORKSPACE
                </div>

                <h1>Welcome to ExamMate</h1>

                <p>
                  A structured workspace for your ICSE Class X
                  examination preparation.
                </p>

                <button
                  className="welcome-action"
                  onClick={openSubjects}
                >
                  Explore your syllabus
                  <ChevronRight size={16} />
                </button>
              </div>

              <div className="welcome-visual">
                <div className="welcome-orbit orbit-one" />
                <div className="welcome-orbit orbit-two" />

                <div className="welcome-cap">
                  <GraduationCap
                    size={58}
                    strokeWidth={1.4}
                  />
                </div>

                <div className="welcome-spark spark-one">
                  <Sparkles size={17} />
                </div>

                <div className="welcome-spark spark-two">
                  <BookOpen size={17} />
                </div>
              </div>

              <div className="welcome-decoration" />
            </section>

            <section className="dashboard-section stats-section">
              <div className="section-heading stats-heading">
                <div>
                  <span className="section-kicker">
                    OVERVIEW
                  </span>

                  <h2>Preparation Overview</h2>

                  <p>
                    Your learning statistics will appear here as you use
                    ExamMate.
                  </p>
                </div>
              </div>

              <div className="stats-grid">
                {[
                  {
                    label: "Papers Analysed",
                    value: "0",
                    icon: FileText,
                    color: "blue",
                    note: "No papers analysed yet",
                  },
                  {
                    label: "Questions Practised",
                    value: "0",
                    icon: Brain,
                    color: "purple",
                    note: "No practice activity yet",
                  },
                  {
                    label: "Tests Completed",
                    value: "0",
                    icon: ClipboardCheck,
                    color: "green",
                    note: "No completed tests yet",
                  },
                  {
                    label: "Study Sessions",
                    value: "0",
                    icon: Clock3,
                    color: "orange",
                    note: "No sessions recorded yet",
                  },
                ].map((stat) => {
                  const Icon = stat.icon;

                  return (
                    <div
                      className="stat-card"
                      key={stat.label}
                    >
                      <div className={`stat-icon ${stat.color}`}>
                        <Icon size={20} strokeWidth={1.9} />
                      </div>

                      <div className="stat-content">
                        <span className="stat-label">
                          {stat.label}
                        </span>

                        <div className="stat-value-row">
                          <h3>{stat.value}</h3>

                          <span className="stat-value-caption">
                            TOTAL
                          </span>
                        </div>

                        <small>{stat.note}</small>
                      </div>
                    </div>
                  );
                })}
              </div>
            </section>

            <section className="dashboard-section subjects-section">
              <div className="section-heading">
                <div>
                  <span className="section-kicker">
                    CURRICULUM
                  </span>

                  <h2>Explore Your Subjects</h2>

                  <p>
                    Access the available subjects in the ICSE Class X
                    2027 syllabus.
                  </p>
                </div>

                <button
                  className="text-button"
                  onClick={openSubjects}
                >
                  View all subjects
                  <ChevronRight size={16} />
                </button>
              </div>

              {renderSubjects()}
            </section>

            <section className="bottom-grid">
              <div className="panel quick-access-panel">
                <div className="panel-heading">
                  <div>
                    <span className="section-kicker">
                      SHORTCUTS
                    </span>

                    <h3>Quick Access</h3>

                    <p>
                      Navigate directly to a preparation area.
                    </p>
                  </div>

                  <div className="panel-heading-icon">
                    <Sparkles size={19} />
                  </div>
                </div>

                <div className="quick-links">
                  <button
                    onClick={() => openPage("Papers & Materials")}
                  >
                    <span className="quick-link-icon blue">
                      <Search size={18} />
                    </span>

                    <span>Search previous-year papers</span>

                    <ChevronRight size={17} />
                  </button>

                  <button
                    onClick={() => openPage("Revision Centre")}
                  >
                    <span className="quick-link-icon purple">
                      <Brain size={18} />
                    </span>

                    <span>Explore important questions</span>

                    <ChevronRight size={17} />
                  </button>

                  <button
                    onClick={() => openPage("Test Yourself")}
                  >
                    <span className="quick-link-icon green">
                      <ClipboardCheck size={18} />
                    </span>

                    <span>Open practice tests</span>

                    <ChevronRight size={17} />
                  </button>
                </div>
              </div>

              <div className="panel activity-panel">
                <div className="panel-heading">
                  <div>
                    <span className="section-kicker">
                      PROGRESS
                    </span>

                    <h3>Learning Activity</h3>

                    <p>
                      Your recorded activity will be displayed here.
                    </p>
                  </div>

                  <div className="panel-heading-icon">
                    <ChartNoAxesCombined size={19} />
                  </div>
                </div>

                <div className="activity-empty">
                  <div className="activity-empty-icon">
                    <BookOpen size={27} />
                  </div>

                  <strong>Your activity starts here</strong>

                  <p>
                    Complete a learning activity to begin building your
                    preparation history.
                  </p>
                </div>
              </div>
            </section>

            <footer className="footer">
              <span>© 2026 ICSE ExamMate</span>
              <span>Academic preparation workspace</span>
            </footer>
          </div>
        ) : (
          <div className="page-content secondary-page">
            <div className="eyebrow">
              <Sparkles size={14} />
              ICSE EXAMMATE WORKSPACE
            </div>

            <h1>{pageTitle}</h1>

            {activePage === "Subjects" ? (
              <SyllabusExplorer
                subjects={subjects}
                initialSubjectName={selectedSubject}
              />
            ) : activePage === "AI Tutor" ? (
              <TutorWorkspace onOpenDocuments={() => openPage("Upload Documents")} initialPrompt={tutorInitialContext?.prompt} initialSubject={tutorInitialContext?.subject} />
            ) : activePage === "Upload Documents" ? (
              <DocumentUploadWorkspace />
            ) : activePage === "Papers & Materials" ? (
              <PapersAndMaterialsWorkspace onUpload={() => openPage("Upload Documents")} />
            ) : activePage === "Revision Centre" ? (
              <RevisionCentreWorkspace />
            ) : activePage === "Paper Analysis" ? (
              <PaperAnalysisWorkspace mode="analysis" />
            ) : activePage === "Test Yourself" ? (
              <PracticeWorkspace />
            ) : activePage === "My Performance" ? (
              <ProgressWorkspace />
            ) : (
              <div className="panel coming-soon">
                <div className="coming-soon-icon">
                  <Brain size={29} />
                </div>

                <span className="section-kicker">
                  DEVELOPMENT ROADMAP
                </span>

                <h2>{pageTitle}</h2>

                <p>
                  This module is part of the ExamMate development
                  roadmap. Its functionality will be introduced when
                  the corresponding backend and frontend services are
                  implemented.
                </p>

                <button
                  className="primary-button"
                  onClick={() => openPage("Dashboard")}
                >
                  Return to dashboard
                  <ChevronRight size={16} />
                </button>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
