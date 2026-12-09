import { useEffect, useState, type FormEvent } from "react";
import {
  Activity,
  BookOpen,
  FileText,
  GraduationCap,
  RefreshCw,
  Search,
  ShieldCheck,
  Users,
  ChevronLeft,
  ChevronRight,
  LogOut,
  ClipboardCheck,
} from "lucide-react";
import api from "../services/api";
import { useAuth } from "../context/AuthContext";
import "./AdminDashboard.css";
interface DashboardSummary {
  total_students: number;
  active_students: number;
  total_documents: number;
  document_statuses: Record<string, number>;
  subject_classification_statuses: Record<string, number>;
  total_questions: number;
  total_processing_runs: number;
  review_pending: {
    visual_crops: number;
    question_visual_associations: number;
    structured_tables: number;
  };
  viewer: {
    id: number;
    role: string;
  };
}
interface ReviewCounts {
  proposed: number;
  approved: number;
  rejected: number;
  total: number;
}
interface ReviewSummary {
  visual_crops: ReviewCounts;
  question_visual_associations: ReviewCounts;
  structured_tables: ReviewCounts;
  totals: {
    proposed: number;
    approved: number;
    rejected: number;
    all: number;
  };
}
interface AdminDocument {
  id: number;
  original_filename: string;
  file_type: string | null;
  document_type: string | null;
  status: string | null;
  file_size: number | null;
  page_count: number | null;
  student_id: number;
  student_name: string;
  student_email: string;
  subject_id: number | null;
  subject_name: string | null;
  subject_classification_source: string | null;
  subject_classification_status: string | null;
  subject_confidence: number | null;
  active_processing_run_id: number | null;
  active_question_run_id: number | null;
  created_at: string | null;
}
interface DocumentsResponse {
  items: AdminDocument[];
  pagination: {
    total: number;
    offset: number;
    limit: number;
    has_more: boolean;
  };
}
const PAGE_SIZE = 10;
function formatDate(value: string | null) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? "—"
    : date.toLocaleDateString();
}
function formatBytes(value: number | null) {
  if (value === null || value === undefined) return "—";
  if (value < 1024) return `${value} B`;
  if (value < 1024 * 1024) return `${(value / 1024).toFixed(1)} KB`;
  return `${(value / (1024 * 1024)).toFixed(1)} MB`;
}
function displayStatus(value: string | null) {
  return (value || "unknown").replaceAll("_", " ");
}
function MetricCard({
  label,
  value,
  detail,
  icon,
}: {
  label: string;
  value: number;
  detail: string;
  icon: React.ReactNode;
}) {
  return (
    <article className="admin-metric-card">
      <div className="admin-metric-top">
        <span>{label}</span>
        <span className="admin-metric-icon">{icon}</span>
      </div>
      <strong>{value.toLocaleString()}</strong>
      <small>{detail}</small>
    </article>
  );
}
export default function AdminDashboard() {
  const { student, logout } = useAuth();
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [reviews, setReviews] = useState<ReviewSummary | null>(null);
  const [documents, setDocuments] = useState<AdminDocument[]>([]);
  const [totalDocuments, setTotalDocuments] = useState(0);
  const [loading, setLoading] = useState(true);
  const [documentsLoading, setDocumentsLoading] = useState(true);
  const [error, setError] = useState("");
  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [offset, setOffset] = useState(0);
  async function loadOverview() {
    setError("");
    try {
      const [summaryResponse, reviewResponse] = await Promise.all([
        api.get<DashboardSummary>("/api/admin/dashboard-summary"),
        api.get<ReviewSummary>("/api/admin/review-summary"),
      ]);
      setSummary(summaryResponse.data);
      setReviews(reviewResponse.data);
    } catch (err: unknown) {
      const message =
        err instanceof Error ? err.message : "Unable to load admin overview.";
      setError(message);
    } finally {
      setLoading(false);
    }
  }
  async function loadDocuments() {
    setDocumentsLoading(true);
    try {
      const response = await api.get<DocumentsResponse>(
        "/api/admin/documents",
        {
          params: {
            offset,
            limit: PAGE_SIZE,
            search: search || undefined,
          },
        }
      );
      setDocuments(response.data.items);
      setTotalDocuments(response.data.pagination.total);
    } catch (err: unknown) {
      const message =
        err instanceof Error ? err.message : "Unable to load documents.";
      setError(message);
    } finally {
      setDocumentsLoading(false);
    }
  }
  useEffect(() => {
    void loadOverview();
  }, []);
  useEffect(() => {
    void loadDocuments();
  }, [offset, search]);
  function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setOffset(0);
    setSearch(searchInput.trim());
  }
  function refreshDashboard() {
    void loadOverview();
    void loadDocuments();
  }
  const pendingTotal = reviews?.totals.proposed ?? 0;
  return (
    <main className="admin-page">
      <header className="admin-header">
        <div className="admin-brand">
          <span className="admin-brand-icon">
            <ShieldCheck size={23} />
          </span>
          <div>
            <strong>ICSE ExamMate</strong>
            <span>REVIEWER WORKSPACE</span>
          </div>
        </div>
        <div className="admin-header-actions">
          <div className="admin-viewer">
            <span>{student?.full_name || "Reviewer"}</span>
            <small>{student?.role || "reviewer"}</small>
          </div>
          <button
            className="admin-icon-button"
            onClick={refreshDashboard}
            title="Refresh dashboard"
            aria-label="Refresh dashboard"
          >
            <RefreshCw size={17} />
          </button>
          <button className="admin-logout" onClick={logout}>
            <LogOut size={16} />
            Sign out
          </button>
        </div>
      </header>
      <section className="admin-content">
        <div className="admin-welcome">
          <div>
            <span className="admin-eyebrow">ADMINISTRATION</span>
            <h1>Platform overview</h1>
            <p>
              Monitor students, uploaded documents and content review queues.
            </p>
          </div>
          <div className="admin-pending-indicator">
            <ClipboardCheck size={19} />
            <span>
              <strong>{pendingTotal}</strong>
              <small>Items awaiting review</small>
            </span>
          </div>
        </div>
        {error && (
          <div className="admin-error" role="alert">
            {error}
          </div>
        )}
        <section className="admin-metrics">
          {loading ? (
            <div className="admin-loading">Loading platform statistics...</div>
          ) : summary ? (
            <>
              <MetricCard
                label="Total students"
                value={summary.total_students}
                detail={`${summary.active_students} active accounts`}
                icon={<Users size={20} />}
              />
              <MetricCard
                label="Documents"
                value={summary.total_documents}
                detail="Uploaded platform documents"
                icon={<FileText size={20} />}
              />
              <MetricCard
                label="Question records"
                value={summary.total_questions}
                detail="Across processing runs"
                icon={<BookOpen size={20} />}
              />
              <MetricCard
                label="Processing runs"
                value={summary.total_processing_runs}
                detail="Document processing history"
                icon={<Activity size={20} />}
              />
            </>
          ) : (
            <div className="admin-loading">
              Platform statistics are unavailable.
            </div>
          )}
        </section>
        <section className="admin-review-section">
          <div className="admin-section-heading">
            <div>
              <span className="admin-eyebrow">QUALITY CONTROL</span>
              <h2>Review queues</h2>
            </div>
            <span className="admin-queue-total">
              {pendingTotal} pending
            </span>
          </div>
          {loading ? (
            <div className="admin-loading">Loading review queues...</div>
          ) : reviews ? (
            <div className="admin-review-grid">
              <article className="admin-review-card">
                <span className="admin-review-icon"><FileText size={20} /></span>
                <div>
                  <strong>{reviews.visual_crops.proposed}</strong>
                  <h3>Visual crops</h3>
                  <p>Proposed visual assets awaiting review</p>
                </div>
              </article>
              <article className="admin-review-card">
                <span className="admin-review-icon"><BookOpen size={20} /></span>
                <div>
                  <strong>{reviews.question_visual_associations.proposed}</strong>
                  <h3>Question associations</h3>
                  <p>Question-to-visual links awaiting review</p>
                </div>
              </article>
              <article className="admin-review-card">
                <span className="admin-review-icon"><ClipboardCheck size={20} /></span>
                <div>
                  <strong>{reviews.structured_tables.proposed}</strong>
                  <h3>Structured tables</h3>
                  <p>Extracted tables awaiting review</p>
                </div>
              </article>
            </div>
          ) : (
            <div className="admin-loading">
              Review information is unavailable.
            </div>
          )}
        </section>
        <section className="admin-documents-section">
          <div className="admin-section-heading admin-documents-heading">
            <div>
              <span className="admin-eyebrow">CONTENT MANAGEMENT</span>
              <h2>Uploaded documents</h2>
              <p>Search and inspect documents uploaded by students.</p>
            </div>
            <form className="admin-search" onSubmit={handleSearch}>
              <Search size={17} />
              <input
                value={searchInput}
                onChange={(event) => setSearchInput(event.target.value)}
                placeholder="Search file or student"
                aria-label="Search documents or students"
              />
              <button type="submit">Search</button>
            </form>
          </div>
          <div className="admin-table-wrap">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Document</th>
                  <th>Student</th>
                  <th>Subject</th>
                  <th>Status</th>
                  <th>Classification</th>
                  <th>Uploaded</th>
                </tr>
              </thead>
              <tbody>
                {documentsLoading ? (
                  <tr>
                    <td colSpan={6} className="admin-table-message">
                      Loading documents...
                    </td>
                  </tr>
                ) : documents.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="admin-table-message">
                      No documents found.
                    </td>
                  </tr>
                ) : (
                  documents.map((document) => (
                    <tr key={document.id}>
                      <td>
                        <strong className="admin-file-name">
                          {document.original_filename}
                        </strong>
                        <small>
                          {formatBytes(document.file_size)}
                          {document.page_count !== null
                            ? ` · ${document.page_count} pages`
                            : ""}
                        </small>
                      </td>
                      <td>
                        <strong>{document.student_name}</strong>
                        <small>{document.student_email}</small>
                      </td>
                      <td>{document.subject_name || "Unassigned"}</td>
                      <td>
                        <span className="admin-status">
                          {displayStatus(document.status)}
                        </span>
                      </td>
                      <td>
                        <span className="admin-status">
                          {displayStatus(
                            document.subject_classification_status
                          )}
                        </span>
                      </td>
                      <td>{formatDate(document.created_at)}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
          <div className="admin-pagination">
            <span>
              {totalDocuments === 0
                ? "No documents"
                : `Showing ${offset + 1}–${Math.min(
                    offset + documents.length,
                    totalDocuments
                  )} of ${totalDocuments}`}
            </span>
            <div>
              <button
                onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
                disabled={offset === 0 || documentsLoading}
                aria-label="Previous page"
              >
                <ChevronLeft size={17} />
              </button>
              <button
                onClick={() => setOffset(offset + PAGE_SIZE)}
                disabled={
                  offset + PAGE_SIZE >= totalDocuments || documentsLoading
                }
                aria-label="Next page"
              >
                <ChevronRight size={17} />
              </button>
            </div>
          </div>
        </section>
        <footer className="admin-footer">
          <GraduationCap size={17} />
          <span>ICSE ExamMate · Administration workspace</span>
        </footer>
      </section>
    </main>
  );
}