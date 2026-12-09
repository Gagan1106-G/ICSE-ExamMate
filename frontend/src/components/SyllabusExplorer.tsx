
import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertCircle,
  Atom,
  BookOpen,
  Calculator,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Code2,
  Dna,
  FileText,
  FlaskConical,
  Globe2,
  GraduationCap,
  Languages,
  Layers3,
  Leaf,
  LoaderCircle,
  Magnet,
  Microscope,
  Search,
  Sigma,
  Sparkles,
  Triangle,
  RefreshCw,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";

import type { Subject } from "../services/subjectService";
import api from "../services/api";
import { getChapters, getTopics } from "../services/syllabusService";
import type { Chapter, Topic } from "../services/syllabusService";

import "./SyllabusExplorer.css";

interface SyllabusExplorerProps {
  subjects: Subject[];
  initialSubjectName: string;
}

type SubjectStyle = {
  icon: LucideIcon;
  color: string;
  description: string;
};

const subjectStyles: Record<string, SubjectStyle> = {
  MAT: {
    icon: Calculator,
    color: "blue",
    description: "Mathematical concepts, calculations and problem-solving",
  },
  PHY: {
    icon: Atom,
    color: "purple",
    description: "Scientific principles, laws and numerical applications",
  },
  CHE: {
    icon: FlaskConical,
    color: "orange",
    description: "Chemical reactions, equations and laboratory concepts",
  },
  BIO: {
    icon: Dna,
    color: "green",
    description: "Life sciences, biological systems and processes",
  },
  "ENG-L": {
    icon: Languages,
    color: "pink",
    description: "Grammar, composition and language skills",
  },
  "ENG-LIT": {
    icon: BookOpen,
    color: "indigo",
    description: "Literary works, interpretation and textual analysis",
  },
  HIS: {
    icon: Globe2,
    color: "yellow",
    description: "History, civics and constitutional studies",
  },
  GEO: {
    icon: Globe2,
    color: "teal",
    description: "Physical geography, maps and human environments",
  },
  COMP: {
    icon: Code2,
    color: "cyan",
    description: "Programming concepts and computer applications",
  },
  KAN: {
    icon: Languages,
    color: "rose",
    description: "Kannada language, prescribed stories, poems and texts",
  },
};

function getErrorMessage(error: unknown): string {
  if (typeof error === "object" && error !== null && "message" in error) {
    return String(error.message);
  }

  return "Something went wrong while loading the syllabus.";
}

function getTopicIcon(subjectCode: string, title: string): LucideIcon {
  const value = title.toLowerCase();

  if (
    /chemical|bond|acid|salt|reaction|periodic|element|compound|electro|covalent|mole|organic|oxidation|reduction|metallurgy/.test(
      value
    )
  ) {
    return FlaskConical;
  }

  if (
    /magnet|magnetic/.test(value)
  ) {
    return Magnet;
  }

  if (
    /atom|force|work|energy|motion|light|sound|electric|heat|current|power|pressure|refraction|reflection/.test(
      value
    )
  ) {
    return Atom;
  }

  if (
    /cell|tissue|plant|human|organ|reproduction|genetic|ecosystem|nutrition|circulation|excretion|nervous|photosynthesis/.test(
      value
    )
  ) {
    return /plant|photosynthesis|ecosystem/.test(value)
      ? Leaf
      : Microscope;
  }

  if (
    /equation|algebra|matrix|number|ratio|proportion|factor|progression|arithmetic|quadratic|polynomial|statistics|probability/.test(
      value
    )
  ) {
    return Sigma;
  }

  if (
    /geometry|triangle|circle|theorem|coordinate|mensuration|trigonometry|angle/.test(
      value
    )
  ) {
    return Triangle;
  }

  if (
    /program|java|class|object|array|loop|method|function|computer|software|data type|operator/.test(
      value
    )
  ) {
    return Code2;
  }

  if (
    /map|climate|soil|vegetation|water|river|transport|industry|resource|earth|weather/.test(
      value
    )
  ) {
    return Globe2;
  }

  if (
    /grammar|composition|essay|letter|notice|email|comprehension|language/.test(
      value
    )
  ) {
    return Languages;
  }

  if (
    /poem|poetry|drama|novel|prose|story|character|literature/.test(value)
  ) {
    return BookOpen;
  }

  if (
    /war|movement|constitution|legislature|executive|judiciary|independence|national|history|civilisation/.test(
      value
    )
  ) {
    return FileText;
  }

  const fallbackIcons: Record<string, LucideIcon> = {
    MAT: Calculator,
    PHY: Atom,
    CHE: FlaskConical,
    BIO: Dna,
    "ENG-L": Languages,
    "ENG-LIT": BookOpen,
    HIS: FileText,
    GEO: Globe2,
    COMP: Code2,
    KAN: Languages,
  };

  return fallbackIcons[subjectCode] || BookOpen;
}

export default function SyllabusExplorer({
  subjects,
  initialSubjectName,
}: SyllabusExplorerProps) {
  const navigate = useNavigate();
  const [selectedSubjectId, setSelectedSubjectId] = useState<number | null>(
    null
  );

  const [chapters, setChapters] = useState<Chapter[]>([]);
  const [topicsByChapter, setTopicsByChapter] = useState<
    Record<number, Topic[]>
  >({});

  const [expandedChapters, setExpandedChapters] = useState<Set<number>>(
    new Set()
  );

  const [loadingChapters, setLoadingChapters] = useState(false);
  const [loadingTopics, setLoadingTopics] = useState<Set<number>>(new Set());

  const [chapterError, setChapterError] = useState("");
  const [topicErrors, setTopicErrors] = useState<Record<number, string>>({});
  const [searchTerm, setSearchTerm] = useState("");
  const [subjectUploads, setSubjectUploads] = useState<Array<{ id: number; filename: string; status: string; page_count: number; question_count: number; active_question_run_id: number | null; created_at?: string; classification_source?: string | null }>>([]);
  const [subjectUploadCount, setSubjectUploadCount] = useState(0);
  const [subjectUploadBusy, setSubjectUploadBusy] = useState(false);

  const selectedSubject = subjects.find(
    (subject) => subject.id === selectedSubjectId
  );

  // Synchronise the selected subject with Dashboard navigation.
  useEffect(() => {
    if (!initialSubjectName.trim()) {
      setSelectedSubjectId(null);
      setChapters([]);
      setTopicsByChapter({});
      setExpandedChapters(new Set());
      setSearchTerm("");
      setChapterError("");
      setTopicErrors({});
      setLoadingTopics(new Set());
      return;
    }

    if (subjects.length === 0) return;

    const requestedSubject = subjects.find(
      (subject) =>
        subject.name.toLowerCase() === initialSubjectName.trim().toLowerCase()
    );

    setSelectedSubjectId(requestedSubject?.id ?? null);
  }, [initialSubjectName, subjects]);

  // Keep the selected subject's own uploaded files visible and current.
  useEffect(() => {
    if (selectedSubjectId === null) { setSubjectUploads([]); setSubjectUploadCount(0); return; }
    let active = true;
    const loadSubjectUploads = async () => {
      setSubjectUploadBusy(true);
      try {
        const response = await api.get<{ subjects?: Array<{ subject_id: number; upload_count: number; documents?: Array<{ id: number; filename: string; status: string; page_count: number; question_count: number; active_question_run_id: number | null; created_at?: string; classification_source?: string | null }> }> }>("/api/documents/subject-summary");
        const item = response.data.subjects?.find((entry) => entry.subject_id === selectedSubjectId);
        if (active) { setSubjectUploads(item?.documents || []); setSubjectUploadCount(item?.upload_count || 0); }
      } catch { if (active) { setSubjectUploads([]); setSubjectUploadCount(0); } }
      finally { if (active) setSubjectUploadBusy(false); }
    };
    void loadSubjectUploads();
    const interval = window.setInterval(() => { void loadSubjectUploads(); }, 12000);
    const onUpdate = () => { void loadSubjectUploads(); };
    window.addEventListener("exammate:documents-updated", onUpdate);
    return () => { active = false; window.clearInterval(interval); window.removeEventListener("exammate:documents-updated", onUpdate); };
  }, [selectedSubjectId]);

  // Fetch chapters whenever a subject is selected.
  useEffect(() => {
    if (selectedSubjectId === null) return;

    let cancelled = false;

    const loadChapters = async () => {
      setLoadingChapters(true);
      setChapterError("");
      setChapters([]);
      setTopicsByChapter({});
      setExpandedChapters(new Set());
      setTopicErrors({});
      setLoadingTopics(new Set());

      try {
        const data = await getChapters(selectedSubjectId, 2027);

        if (!cancelled) {
          setChapters(data);
        }
      } catch (error) {
        if (!cancelled) {
          setChapterError(getErrorMessage(error));
        }
      } finally {
        if (!cancelled) {
          setLoadingChapters(false);
        }
      }
    };

    loadChapters();

    return () => {
      cancelled = true;
    };
  }, [selectedSubjectId]);

  const loadTopics = async (chapterId: number) => {
    if (topicsByChapter[chapterId] || loadingTopics.has(chapterId)) {
      return;
    }

    setLoadingTopics((current) => new Set(current).add(chapterId));

    setTopicErrors((current) => {
      const next = { ...current };
      delete next[chapterId];
      return next;
    });

    try {
      const data = await getTopics(chapterId);

      setTopicsByChapter((current) => ({
        ...current,
        [chapterId]: data,
      }));
    } catch (error) {
      setTopicErrors((current) => ({
        ...current,
        [chapterId]: getErrorMessage(error),
      }));
    } finally {
      setLoadingTopics((current) => {
        const next = new Set(current);
        next.delete(chapterId);
        return next;
      });
    }
  };

  const toggleChapter = async (chapterId: number) => {
    const isExpanded = expandedChapters.has(chapterId);

    setExpandedChapters((current) => {
      const next = new Set(current);

      if (next.has(chapterId)) {
        next.delete(chapterId);
      } else {
        next.add(chapterId);
      }

      return next;
    });

    if (!isExpanded) {
      await loadTopics(chapterId);
    }
  };

  const filteredChapters = useMemo(() => {
    const query = searchTerm.trim().toLowerCase();

    if (!query) return chapters;

    return chapters.filter((chapter) => {
      const chapterMatches =
        chapter.title.toLowerCase().includes(query) ||
        (chapter.description || "").toLowerCase().includes(query);

      const topicMatches = (topicsByChapter[chapter.id] || []).some(
        (topic) =>
          topic.title.toLowerCase().includes(query) ||
          (topic.description || "").toLowerCase().includes(query)
      );

      return chapterMatches || topicMatches;
    });
  }, [chapters, searchTerm, topicsByChapter]);

  const totalKnownTopics = Object.values(topicsByChapter).reduce(
    (total, topics) => total + topics.length,
    0
  );

  const retryChapters = async () => {
    if (selectedSubjectId === null) return;

    setLoadingChapters(true);
    setChapterError("");

    try {
      const data = await getChapters(selectedSubjectId, 2027);
      setChapters(data);
      setTopicsByChapter({});
      setExpandedChapters(new Set());
    } catch (error) {
      setChapterError(getErrorMessage(error));
    } finally {
      setLoadingChapters(false);
    }
  };

  const goBackToSubjects = () => {
    setSelectedSubjectId(null);
    setChapters([]);
    setTopicsByChapter({});
    setExpandedChapters(new Set());
    setSearchTerm("");
    setChapterError("");
    setTopicErrors({});
  };

  // SCREEN 1: Subject selection.
  if (!selectedSubject) {
    return (
      <section className="syllabus-explorer syllabus-subject-screen">
        <div className="syllabus-hero">
          <div className="syllabus-hero-copy">
            <div className="syllabus-eyebrow">
              <Sparkles size={15} />
              ICSE CLASS X · ACADEMIC SESSION 2027
            </div>

            <h2>Explore your syllabus</h2>

            <p>
              Your academic roadmap, organised subject by subject.
              Select a subject to explore its chapters and topics.
            </p>
          </div>

          <div className="syllabus-year-card">
            <span>EXAMINATION YEAR</span>
            <strong>2027</strong>
            <small>ICSE Board</small>
          </div>
        </div>

        <div className="syllabus-section-heading">
          <div>
            <span className="syllabus-overline">YOUR CURRICULUM</span>
            <h3>Choose a subject</h3>
            <p>Select a subject to explore its chapter-wise syllabus.</p>
          </div>

          <span className="syllabus-count-pill">
            {subjects.length} subjects
          </span>
        </div>

        {subjects.length === 0 ? (
          <div className="syllabus-state">
            <BookOpen size={28} />
            <strong>No subjects available</strong>
            <p>Subjects will appear here when they are available.</p>
          </div>
        ) : (
          <div className="syllabus-subject-grid">
            {subjects.map((subject, index) => {
              const style = subjectStyles[subject.code] || {
                icon: BookOpen,
                color: "blue",
                description: "Explore the subject syllabus",
              };

              const Icon = style.icon;

              return (
                <button
                  type="button"
                  key={subject.id}
                  className={`syllabus-subject-card ${style.color}`}
                  style={{ animationDelay: `${index * 55}ms` }}
                  onClick={() => setSelectedSubjectId(subject.id)}
                  aria-label={`Explore ${subject.name} syllabus`}
                >
                  <span className="subject-card-icon">
                    <Icon size={25} strokeWidth={1.8} />
                  </span>

                  <span className="subject-card-copy">
                    <strong>{subject.name}</strong>
                    <small>{subject.code}</small>
                    <span className="subject-card-description">
                      {subject.description || style.description}
                    </span>
                  </span>

                  <span className="subject-card-action">
                    <ChevronRight size={19} />
                  </span>
                </button>
              );
            })}
          </div>
        )}

        <div className="syllabus-bottom-note">
          <GraduationCap size={18} />
          <span>
            ICSE Class X · Syllabus organised for the 2027 examination
          </span>
        </div>
      </section>
    );
  }

  // SCREEN 2: Selected subject and its chapters.
  const selectedStyle = subjectStyles[selectedSubject.code] || {
    icon: BookOpen,
    color: "blue",
    description: "Explore the subject syllabus",
  };

  const SelectedIcon = selectedStyle.icon;

  return (
    <section className="syllabus-explorer syllabus-chapter-screen">
      <button
        type="button"
        className="syllabus-back-button"
        onClick={goBackToSubjects}
      >
        <ChevronLeft size={17} />
        Back to subjects
      </button>

      <div className={`syllabus-subject-hero ${selectedStyle.color}`}>
        <div className="syllabus-subject-hero-main">
          <div className="syllabus-selected-icon">
            <SelectedIcon size={31} strokeWidth={1.7} />
          </div>

          <div>
            <div className="syllabus-eyebrow">
              <Sparkles size={14} />
              ICSE CLASS X · 2027 SYLLABUS
            </div>

            <h2>{selectedSubject.name}</h2>

            <p>
              Explore the chapters and topics included in this subject.
            </p>
          </div>
        </div>

        <div className="syllabus-year-card compact">
          <span>EXAM YEAR</span>
          <strong>2027</strong>
          <small>ICSE Board</small>
        </div>
      </div>

      <section className="syllabus-upload-panel" aria-live="polite">
        <div className="syllabus-upload-panel-heading">
          <div><span className="syllabus-overline">THIS SUBJECT'S LIBRARY</span><h3>{subjectUploadCount} file(s) uploaded to {selectedSubject.name}</h3><p>Only documents assigned or confidently identified for this subject are shown here.</p></div>
          <span className={`syllabus-upload-count ${subjectUploads.some((item) => item.status === "processing") ? "is-processing" : ""}`}>{subjectUploads.length} file(s)</span>
        </div>
        {subjectUploadBusy ? <p className="syllabus-upload-empty">Refreshing this subject's uploads…</p> : subjectUploads.length ? (
          <div className="syllabus-upload-list">
            {subjectUploads.map((file) => <article className="syllabus-upload-row" key={file.id}>
              <span className="syllabus-upload-file-icon"><FileText size={18} /></span>
              <div className="syllabus-upload-file-copy"><strong>{file.filename}</strong><small>{file.page_count} page(s) · {file.question_count} extracted question(s)</small></div>
              <span className={`syllabus-upload-status status-${file.status === "processed" ? "ready" : file.status === "failed" ? "failed" : "pending"}`}>{file.status === "processed" ? (file.active_question_run_id ? "Analysed" : "Uploaded · analyse questions") : file.status}</span>
            </article>)}
          </div>
        ) : <p className="syllabus-upload-empty">No files have been uploaded to {selectedSubject.name} yet. Upload a document and assign it to this subject to see it appear here automatically.</p>}
      </section>

      <div className="syllabus-overview-grid">
        <div className="syllabus-overview-card">
          <span className="overview-icon blue">
            <Layers3 size={20} />
          </span>
          <div>
            <strong>{loadingChapters ? "—" : chapters.length}</strong>
            <span>Chapters</span>
          </div>
        </div>

        <div className="syllabus-overview-card">
          <span className="overview-icon purple">
            <BookOpen size={20} />
          </span>
          <div>
            <strong>{totalKnownTopics}</strong>
            <span>Topics loaded</span>
          </div>
        </div>

        <div className="syllabus-overview-card">
          <span className="overview-icon green">
            <GraduationCap size={20} />
          </span>
          <div>
            <strong>2027</strong>
            <span>Exam session</span>
          </div>
        </div>
      </div>

      <div className="syllabus-chapter-toolbar">
        <div>
          <span className="syllabus-overline">SUBJECT CONTENT</span>
          <h3>Chapter outline</h3>
          <p>
            Explore each chapter and its detailed topic structure.
          </p>
        </div>

        <span className="syllabus-count-pill">
          {filteredChapters.length} chapters
        </span>
      </div>

      <label className="syllabus-search">
        <Search size={18} />
        <input
          type="search"
          value={searchTerm}
          onChange={(event) => setSearchTerm(event.target.value)}
          placeholder="Search chapters and loaded topics..."
          aria-label="Search chapters and topics"
        />

        {searchTerm && (
          <button
            type="button"
            onClick={() => setSearchTerm("")}
            aria-label="Clear search"
          >
            Clear
          </button>
        )}
      </label>

      {loadingChapters ? (
        <div className="syllabus-state">
          <LoaderCircle className="syllabus-spinner" size={28} />
          <strong>Loading {selectedSubject.name}</strong>
          <p>Retrieving the 2027 syllabus chapters.</p>
        </div>
      ) : chapterError ? (
        <div className="syllabus-error">
          <AlertCircle size={22} />
          <div>
            <strong>Unable to load chapters</strong>
            <p>{chapterError}</p>
            <button type="button" onClick={retryChapters}>
              <RefreshCw size={13} />
              Try again
            </button>
          </div>
        </div>
      ) : filteredChapters.length === 0 ? (
        <div className="syllabus-state">
          <BookOpen size={28} />
          <strong>
            {searchTerm ? "No matching chapters" : "No chapters available"}
          </strong>
          <p>
            {searchTerm
              ? "Try a different search term."
              : "There are currently no chapters available for this subject."}
          </p>
        </div>
      ) : (
        <div className="syllabus-chapter-list">
          {filteredChapters.map((chapter, index) => {
            const expanded = expandedChapters.has(chapter.id);
            const topics = topicsByChapter[chapter.id] || [];
            const loading = loadingTopics.has(chapter.id);
            const error = topicErrors[chapter.id];

            return (
              <article
                className={`syllabus-chapter-card ${
                  expanded ? "expanded" : ""
                }`}
                key={chapter.id}
                style={{ animationDelay: `${index * 45}ms` }}
              >
                <button
                  type="button"
                  className="syllabus-chapter-toggle"
                  onClick={() => toggleChapter(chapter.id)}
                  aria-expanded={expanded}
                  aria-controls={`chapter-topics-${chapter.id}`}
                >
                  <span className="syllabus-chapter-number">
                    {String(chapter.chapter_number).padStart(2, "0")}
                  </span>

                  <span className="syllabus-chapter-title">
                    <span className="chapter-overline">
                      CHAPTER {chapter.chapter_number}
                    </span>
                    <strong>{chapter.title}</strong>
                    <small>
                      {chapter.description || "Chapter syllabus"}
                    </small>
                  </span>

                  <span className="syllabus-chapter-meta">
                    {topicsByChapter[chapter.id]
                      ? `${topics.length} topics`
                      : "View topics"}
                  </span>

                  <span className="syllabus-chapter-chevron">
                    {expanded ? (
                      <ChevronDown size={20} />
                    ) : (
                      <ChevronRight size={20} />
                    )}
                  </span>
                </button>

                {expanded && (
                  <div
                    className="syllabus-topic-section"
                    id={`chapter-topics-${chapter.id}`}
                  >
                    <div className="syllabus-topic-heading">
                      <div>
                        <span className="syllabus-overline">
                          CHAPTER CONTENT
                        </span>
                        <h4>Topics covered</h4>
                      </div>

                      {topics.length > 0 && (
                        <span className="syllabus-topic-count">
                          {topics.length} topics
                        </span>
                      )}
                    </div>

                    {loading ? (
                      <div className="syllabus-topic-state">
                        <LoaderCircle
                          size={19}
                          className="syllabus-spinner"
                        />
                        Loading topics...
                      </div>
                    ) : error ? (
                      <div className="syllabus-topic-error">
                        <span>{error}</span>
                        <button
                          type="button"
                          onClick={() => loadTopics(chapter.id)}
                        >
                          Retry
                        </button>
                      </div>
                    ) : topics.length === 0 ? (
                      <div className="syllabus-topic-state">
                        No topics have been added to this chapter yet.
                      </div>
                    ) : (
                      <div className="syllabus-topic-grid">
                        {topics.map((topic) => {
                          const Icon = getTopicIcon(
                            selectedSubject.code,
                            topic.title
                          );

                          return (
                            <button
                  type="button"
                  className="syllabus-topic-card"
                  key={topic.id}
                  onClick={() =>
                    navigate(`/topics/${topic.id}/learn`, {
                      state: {
                        topicTitle: topic.title,
                        topicDescription: topic.description,
                        chapterTitle: chapter.title,
                        chapterNumber: chapter.chapter_number,
                        subjectName: selectedSubject.name,
                      },
                    })
                  }
                  aria-label={`Start learning ${topic.title}`}
                >
                              <div className="topic-card-top">
                                <span className="syllabus-topic-number">
                                  {chapter.chapter_number}.{topic.topic_number}
                                </span>

                                <span className="topic-card-icon">
                                  <Icon size={21} strokeWidth={1.8} />
                                </span>
                              </div>

                              <strong>{topic.title}</strong>

                              {topic.description ? (
                                <p>{topic.description}</p>
                              ) : (
                                <p className="topic-description-empty">
                                  Topic included in the 2027 syllabus.
                                </p>
                              )}

                              <div className="topic-card-footer">
                                <span>SYLLABUS TOPIC</span>
                                <BookOpen size={15} />
                              </div>
                            </button>
                          );
                        })}
                      </div>
                    )}
                  </div>
                )}
              </article>
            );
          })}
        </div>
      )}

      <div className="syllabus-bottom-note">
        <GraduationCap size={18} />
        <span>
          Select another subject at any time using the back button above.
        </span>
      </div>
    </section>
  );
}
