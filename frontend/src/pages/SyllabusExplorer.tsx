
import { useEffect, useMemo, useState } from "react";
import {
  BookOpen,
  ChevronDown,
  ChevronRight,
  FileText,
  Layers3,
  RefreshCw,
  Search,
} from "lucide-react";

import type { Subject } from "../services/subjectService";
import {
  getChapters,
  getTopics,
  type Chapter,
  type Topic,
} from "../services/syllabusService";

import "./SyllabusExplorer.css";

interface SyllabusExplorerProps {
  subjects: Subject[];
  initialSubjectName?: string;
}

export default function SyllabusExplorer({
  subjects,
  initialSubjectName,
}: SyllabusExplorerProps) {
  const [selectedSubjectId, setSelectedSubjectId] =
    useState<number | null>(null);

  const [chapters, setChapters] = useState<Chapter[]>([]);

  const [topicsByChapter, setTopicsByChapter] = useState<
    Record<number, Topic[]>
  >({});

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [reloadKey, setReloadKey] = useState(0);

  const [expandedChapters, setExpandedChapters] =
    useState<number[]>([]);

  const [expandedTopics, setExpandedTopics] =
    useState<number[]>([]);

  const [searchTerm, setSearchTerm] = useState("");

  // Select the previously selected subject or the first subject.
  useEffect(() => {
    if (subjects.length === 0) return;

    const matchingSubject = subjects.find(
      (subject) => subject.name === initialSubjectName
    );

    setSelectedSubjectId(
      matchingSubject?.id ?? subjects[0].id
    );
  }, [subjects, initialSubjectName]);

  // Load chapters and their topics using the existing API.
  useEffect(() => {
    if (selectedSubjectId === null) return;

    let cancelled = false;

    const loadSyllabus = async () => {
      try {
        setLoading(true);
        setError("");
        setChapters([]);
        setTopicsByChapter({});
        setExpandedChapters([]);
        setExpandedTopics([]);

        const chapterData = await getChapters(
          selectedSubjectId,
          2027
        );

        if (cancelled) return;

        setChapters(chapterData);

        const topicResults = await Promise.all(
          chapterData.map(async (chapter) => {
            const topics = await getTopics(chapter.id);

            return {
              chapterId: chapter.id,
              topics,
            };
          })
        );

        if (cancelled) return;

        const topicMap: Record<number, Topic[]> = {};

        topicResults.forEach((result) => {
          topicMap[result.chapterId] = result.topics;
        });

        setTopicsByChapter(topicMap);
      } catch (err) {
        console.error("Syllabus loading failed:", err);

        if (!cancelled) {
          setError(
            "Unable to load this syllabus. Please check your backend connection and try again."
          );
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    };

    loadSyllabus();

    return () => {
      cancelled = true;
    };
  }, [selectedSubjectId, reloadKey]);

  const selectedSubject = subjects.find(
    (subject) => subject.id === selectedSubjectId
  );

  const toggleChapter = (chapterId: number) => {
    setExpandedChapters((previous) =>
      previous.includes(chapterId)
        ? previous.filter((id) => id !== chapterId)
        : [...previous, chapterId]
    );
  };

  const toggleTopic = (topicId: number) => {
    setExpandedTopics((previous) =>
      previous.includes(topicId)
        ? previous.filter((id) => id !== topicId)
        : [...previous, topicId]
    );
  };

  const totalTopics = Object.values(topicsByChapter).reduce(
    (total, topics) => total + topics.length,
    0
  );

  // Search chapter titles and topic titles/descriptions.
  const filteredChapters = useMemo(() => {
    const query = searchTerm.trim().toLowerCase();

    if (!query) return chapters;

    return chapters.filter((chapter) => {
      const chapterMatches =
        chapter.title.toLowerCase().includes(query) ||
        (chapter.description ?? "").toLowerCase().includes(query);

      const topicMatches = (
        topicsByChapter[chapter.id] ?? []
      ).some(
        (topic) =>
          topic.title.toLowerCase().includes(query) ||
          (topic.description ?? "").toLowerCase().includes(query)
      );

      return chapterMatches || topicMatches;
    });
  }, [chapters, topicsByChapter, searchTerm]);

  return (
    <div className="syllabus-explorer">
      {/* Introduction */}
      <div className="syllabus-intro">
        <div>
          <div className="eyebrow">
            <BookOpen size={15} />
            ICSE CLASS X
          </div>

          <h2>Explore Your Syllabus</h2>

          <p>
            Browse the syllabus structure for the 2027 examination year.
          </p>
        </div>

        <div className="syllabus-year">
          <span>EXAM YEAR</span>
          <strong>2027</strong>
        </div>
      </div>

      {/* Subject selector */}
      <section className="syllabus-subject-section">
        <div className="syllabus-section-heading">
          <div>
            <h3>Select a subject</h3>
            <p>
              Choose a subject to explore its chapters and topics.
            </p>
          </div>
        </div>

        <div className="syllabus-subject-grid">
          {subjects.map((subject) => (
            <button
              key={subject.id}
              className={`syllabus-subject-card ${
                selectedSubjectId === subject.id ? "active" : ""
              }`}
              onClick={() => {
                setSelectedSubjectId(subject.id);
                setSearchTerm("");
              }}
            >
              <span className="syllabus-subject-code">
                {subject.code}
              </span>

              <strong>{subject.name}</strong>

              <ChevronRight size={17} />
            </button>
          ))}
        </div>
      </section>

      {/* Syllabus content */}
      <section className="syllabus-content-section">
        {selectedSubject && (
          <div className="syllabus-content-heading">
            <div>
              <span className="syllabus-label">
                SELECTED SUBJECT
              </span>

              <h3>{selectedSubject.name}</h3>
            </div>

            <span className="syllabus-status draft">
              2027 SYLLABUS
            </span>
          </div>
        )}

        {!loading && !error && chapters.length > 0 && (
          <div className="syllabus-statistics">
            <div>
              <Layers3 size={19} />
              <strong>{chapters.length}</strong>
              <span>Chapters</span>
            </div>

            <div>
              <BookOpen size={19} />
              <strong>{totalTopics}</strong>
              <span>Topics</span>
            </div>
          </div>
        )}

        {!loading && !error && chapters.length > 0 && (
          <div className="syllabus-search">
            <Search size={18} />

            <input
              type="text"
              placeholder="Search chapters or topics..."
              value={searchTerm}
              onChange={(event) =>
                setSearchTerm(event.target.value)
              }
            />

            {searchTerm && (
              <button onClick={() => setSearchTerm("")}>
                Clear
              </button>
            )}
          </div>
        )}

        {/* Loading */}
        {loading && (
          <div className="syllabus-message">
            <RefreshCw
              className="loading-icon"
              size={23}
            />
            <p>Loading chapters and topics...</p>
          </div>
        )}

        {/* Error */}
        {error && !loading && (
          <div className="syllabus-error">
            <p>{error}</p>

            <button
              onClick={() => setReloadKey((previous) => previous + 1)}
            >
              <RefreshCw size={14} />
              Retry
            </button>
          </div>
        )}

        {/* Empty syllabus */}
        {!loading && !error && chapters.length === 0 &&
          selectedSubjectId !== null && (
            <div className="syllabus-message">
              <FileText size={25} />
              <p>No chapters are currently available for this subject.</p>
            </div>
          )}

        {/* Chapter list */}
        {!loading && !error && chapters.length > 0 && (
          <div className="chapter-list">
            {filteredChapters.length === 0 ? (
              <div className="syllabus-message">
                <Search size={24} />
                <p>No matching chapters or topics found.</p>
              </div>
            ) : (
              filteredChapters.map((chapter) => {
                const chapterTopics =
                  topicsByChapter[chapter.id] ?? [];

                const chapterExpanded =
                  expandedChapters.includes(chapter.id);

                return (
                  <article
                    className="chapter-card"
                    key={chapter.id}
                  >
                    <button
                      className="chapter-header"
                      onClick={() => toggleChapter(chapter.id)}
                      aria-expanded={chapterExpanded}
                    >
                      <div className="chapter-number">
                        {String(chapter.chapter_number).padStart(2, "0")}
                      </div>

                      <div className="chapter-title">
                        <strong>{chapter.title}</strong>

                        <span>
                          {chapterTopics.length} topics
                        </span>
                      </div>

                      {chapterExpanded ? (
                        <ChevronDown size={20} />
                      ) : (
                        <ChevronRight size={20} />
                      )}
                    </button>

                    {chapterExpanded && (
                      <div className="chapter-body">
                        {chapter.description && (
                          <p className="chapter-description">
                            {chapter.description}
                          </p>
                        )}

                        {chapterTopics.length === 0 ? (
                          <div className="syllabus-message">
                            <p>
                              No topics have been added to this chapter yet.
                            </p>
                          </div>
                        ) : (
                          chapterTopics.map((topic) => {
                            const topicExpanded =
                              expandedTopics.includes(topic.id);

                            return (
                              <div
                                className="topic-item"
                                key={topic.id}
                              >
                                <button
                                  className="topic-header"
                                  onClick={() =>
                                    toggleTopic(topic.id)
                                  }
                                  aria-expanded={topicExpanded}
                                >
                                  <span className="topic-number">
                                    {chapter.chapter_number}.{topic.topic_number}
                                  </span>

                                  <span className="topic-title">
                                    {topic.title}
                                  </span>

                                  {topicExpanded ? (
                                    <ChevronDown size={17} />
                                  ) : (
                                    <ChevronRight size={17} />
                                  )}
                                </button>

                                {topicExpanded && (
                                  <div className="topic-details">
                                    {topic.description ? (
                                      <p>{topic.description}</p>
                                    ) : (
                                      <span className="no-subtopics">
                                        No additional description is available.
                                      </span>
                                    )}
                                  </div>
                                )}
                              </div>
                            );
                          })
                        )}
                      </div>
                    )}
                  </article>
                );
              })
            )}
          </div>
        )}

        <div className="syllabus-source">
          <strong>Syllabus information</strong>
          <p>Examination year: 2027</p>
          <p>
            Chapters and topics are retrieved from the ICSE ExamMate
            database.
          </p>
          <p className="verification-note">
            Database content has not yet been marked as officially verified.
          </p>
        </div>
      </section>
    </div>
  );
}
