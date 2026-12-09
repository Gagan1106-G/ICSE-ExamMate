
from logging.config import fileConfig

from alembic import context

from app.database.connection import Base, engine, settings

# Import every model so SQLAlchemy registers all tables.
from app.models.student import Student
from app.models.subject import Subject
from app.models.chapter import Chapter
from app.models.topic import Topic
from app.models.student_progress import StudentProgress
from app.models.exam_year import ExamYear
from app.models.syllabus_version import SyllabusVersion
from app.models.subtopic import Subtopic
from app.models.learning_content import LearningContent
from app.models.learning_example import LearningExample
from app.models.practice_question import PracticeQuestion
from app.models.learning_resource import LearningResource
from app.models.document import Document, DocumentPage
from app.models.document_visual_asset import DocumentVisualAsset
from app.models.document_region import DocumentRegion
from app.models.extracted_question import ExtractedQuestion
from app.models.document_processing_run import DocumentProcessingRun
from app.models.document_visual_crop import DocumentVisualCrop
from app.models.document_question_visual import DocumentQuestionVisual
from app.models.document_extracted_table import DocumentExtractedTable
from app.models.document_table_cell import DocumentTableCell
from app.models.question_topic_mapping import QuestionTopicMapping
from app.models.paper_learning_selection import PaperLearningSelection
config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)


# Alembic uses this metadata to compare models with the database.
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations without creating a database connection."""

    context.configure(
        url=settings.DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations using the existing project database engine."""

    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()


