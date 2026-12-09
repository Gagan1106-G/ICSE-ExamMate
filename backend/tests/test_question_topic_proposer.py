import importlib
import pkgutil
import unittest

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

import app.models
from app.database.connection import Base
from app.models.chapter import Chapter
from app.models.document import Document
from app.models.document_processing_run import DocumentProcessingRun
from app.models.exam_year import ExamYear
from app.models.extracted_question import ExtractedQuestion
from app.models.question_topic_mapping import QuestionTopicMapping
from app.models.student import Student
from app.models.subject import Subject
from app.models.syllabus_version import SyllabusVersion
from app.models.topic import Topic
from app.services.question_topic_proposer import propose_topic_mappings_for_questions


class QuestionTopicProposerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for module in pkgutil.iter_modules(app.models.__path__):
            if not module.name.startswith("__"):
                importlib.import_module(f"app.models.{module.name}")
        cls.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(cls.engine)
        cls.Session = sessionmaker(bind=cls.engine, autoflush=False, autocommit=False)

    @classmethod
    def tearDownClass(cls):
        cls.engine.dispose()

    def setUp(self):
        Base.metadata.drop_all(self.engine)
        Base.metadata.create_all(self.engine)
        self.db = self.Session()
        self.student = Student(full_name="Topic Test", email="topic-test@example.com", hashed_password="not-real")
        self.subject = Subject(code="MAT", name="Mathematics", description="Mathematics", display_order=1, is_active=True)
        self.year = ExamYear(year=2027, name="ICSE 2027", is_active=True)
        self.db.add_all([self.student, self.subject, self.year])
        self.db.flush()
        self.version = SyllabusVersion(subject_id=self.subject.id, exam_year_id=self.year.id, version_number=1, version_label="2027", status="published")
        self.db.add(self.version)
        self.db.flush()
        self.chapter = Chapter(syllabus_version_id=self.version.id, chapter_number=1, title="Statistics")
        self.db.add(self.chapter)
        self.db.flush()
        self.topic = Topic(chapter_id=self.chapter.id, topic_number=1, title="Measures of Central Tendency")
        self.db.add(self.topic)
        self.db.flush()
        self.document = Document(student_id=self.student.id, original_filename="student-upload.pdf", stored_filename="student-upload.pdf", storage_path="/tmp/student-upload.pdf", file_type="pdf", document_type="question_paper", subject_id=self.subject.id, status="processed", file_size=100, page_count=1)
        self.db.add(self.document)
        self.db.flush()
        self.run = DocumentProcessingRun(document_id=self.document.id, pipeline_version="test-parser", trigger="question_extraction", status="running", config_json={})
        self.db.add(self.run)
        self.db.flush()
        self.document.active_question_run_id = self.run.id
        self.question = ExtractedQuestion(document_id=self.document.id, processing_run_id=self.run.id, page_number=1, question_number="1", parent_question_number=None, subpart=None, question_type="short_answer", marks=3, question_text="Explain the Measures of Central Tendency and calculate the mean.", confidence=0.95)
        self.db.add(self.question)
        self.db.flush()

    def tearDown(self):
        self.db.close()

    def test_exact_topic_match_creates_proposed_mapping(self):
        count = propose_topic_mappings_for_questions(self.document, [self.question], self.db)
        mappings = list(self.db.scalars(select(QuestionTopicMapping)).all())
        self.assertEqual(count, 1)
        self.assertEqual(len(mappings), 1)
        self.assertEqual(mappings[0].topic_id, self.topic.id)
        self.assertEqual(mappings[0].review_status, "proposed")
        self.assertEqual(mappings[0].classification_method, "content_inference")

    def test_unmatched_question_stays_unclassified(self):
        self.question.question_text = "Write a short note about an unrelated general concept."
        count = propose_topic_mappings_for_questions(self.document, [self.question], self.db)
        mappings = list(self.db.scalars(select(QuestionTopicMapping)).all())
        self.assertEqual(count, 0)
        self.assertEqual(mappings, [])
