import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_id() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=new_id)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(120), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    retention_days = Column(Integer, default=30, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    datasets = relationship("Dataset", back_populates="owner", cascade="all, delete-orphan")
    jobs = relationship("AnalysisJob", back_populates="user", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="user", cascade="all, delete-orphan")


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(String(36), primary_key=True, default=new_id)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    name = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_format = Column(String(20), nullable=False)
    mime_type = Column(String(120), nullable=True)
    file_hash = Column(String(64), index=True, nullable=False)
    size_bytes = Column(Integer, nullable=False)
    encoding = Column(String(40), nullable=True)
    raw_storage_key = Column(String(512), nullable=False)
    active_version_id = Column(String(36), nullable=True)
    row_count = Column(Integer, nullable=False)
    column_count = Column(Integer, nullable=False)
    schema_json = Column(JSON, nullable=False, default=list)
    default_target_column = Column(String(255), nullable=True)
    default_sensitive_column = Column(String(255), nullable=True)
    default_task_type = Column(String(40), nullable=False, default="auto")
    health_score = Column(Float, nullable=True)
    duplicate_of_dataset_id = Column(String(36), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    owner = relationship("User", back_populates="datasets")
    versions = relationship("DatasetVersion", back_populates="dataset", cascade="all, delete-orphan", order_by="DatasetVersion.version_number")
    jobs = relationship("AnalysisJob", back_populates="dataset", cascade="all, delete-orphan")
    results = relationship("AnalysisResult", back_populates="dataset", cascade="all, delete-orphan")
    optimization_runs = relationship("OptimizationRun", back_populates="dataset", cascade="all, delete-orphan")
    experiments = relationship("ModelExperiment", back_populates="dataset", cascade="all, delete-orphan")
    fairness_results = relationship("FairnessResult", back_populates="dataset", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="dataset", cascade="all, delete-orphan")


class DatasetVersion(Base):
    __tablename__ = "dataset_versions"
    __table_args__ = (UniqueConstraint("dataset_id", "version_number", name="uq_dataset_version_num"),)

    id = Column(String(36), primary_key=True, default=new_id)
    dataset_id = Column(String(36), ForeignKey("datasets.id", ondelete="CASCADE"), index=True, nullable=False)
    version_number = Column(Integer, nullable=False)
    label = Column(String(120), nullable=False)
    storage_key = Column(String(512), nullable=False)
    is_original = Column(Boolean, default=False, nullable=False)
    parent_version_id = Column(String(36), nullable=True)
    row_count = Column(Integer, nullable=False)
    column_count = Column(Integer, nullable=False)
    schema_json = Column(JSON, nullable=False, default=list)
    summary_json = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    dataset = relationship("Dataset", back_populates="versions")


class AnalysisJob(Base):
    __tablename__ = "analysis_jobs"

    id = Column(String(36), primary_key=True, default=new_id)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    dataset_id = Column(String(36), ForeignKey("datasets.id", ondelete="CASCADE"), index=True, nullable=False)
    version_id = Column(String(36), ForeignKey("dataset_versions.id", ondelete="SET NULL"), nullable=True)
    job_type = Column(String(64), nullable=False)  # profile, quality, imbalance, fairness, train_baseline, train_models, optimize, report
    status = Column(String(32), nullable=False, default="pending")  # pending, running, completed, failed
    progress = Column(Integer, nullable=False, default=0)
    stage_message = Column(String(255), nullable=True)
    config_json = Column(JSON, nullable=False, default=dict)
    result_ref_id = Column(String(36), nullable=True)
    result_json = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)
    celery_task_id = Column(String(128), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User", back_populates="jobs")
    dataset = relationship("Dataset", back_populates="jobs")


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id = Column(String(36), primary_key=True, default=new_id)
    dataset_id = Column(String(36), ForeignKey("datasets.id", ondelete="CASCADE"), index=True, nullable=False)
    version_id = Column(String(36), ForeignKey("dataset_versions.id", ondelete="SET NULL"), nullable=True)
    analysis_type = Column(String(64), index=True, nullable=False)  # profile, quality, imbalance, diagnostics
    config_json = Column(JSON, nullable=False, default=dict)
    result_json = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    dataset = relationship("Dataset", back_populates="results")


class OptimizationRun(Base):
    __tablename__ = "optimization_runs"

    id = Column(String(36), primary_key=True, default=new_id)
    dataset_id = Column(String(36), ForeignKey("datasets.id", ondelete="CASCADE"), index=True, nullable=False)
    source_version_id = Column(String(36), ForeignKey("dataset_versions.id", ondelete="SET NULL"), nullable=True)
    output_version_id = Column(String(36), ForeignKey("dataset_versions.id", ondelete="SET NULL"), nullable=True)
    status = Column(String(32), nullable=False, default="completed")
    strategy_name = Column(String(120), nullable=False, default="custom")
    config_json = Column(JSON, nullable=False, default=dict)
    before_summary_json = Column(JSON, nullable=False, default=dict)
    after_summary_json = Column(JSON, nullable=False, default=dict)
    pipeline_summary_json = Column(JSON, nullable=False, default=dict)
    warnings_json = Column(JSON, nullable=False, default=list)
    is_rolled_back = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    dataset = relationship("Dataset", back_populates="optimization_runs")
    transformations = relationship("TransformationRecord", back_populates="optimization_run", cascade="all, delete-orphan", order_by="TransformationRecord.step_order")


class TransformationRecord(Base):
    __tablename__ = "transformation_records"

    id = Column(String(36), primary_key=True, default=new_id)
    optimization_run_id = Column(String(36), ForeignKey("optimization_runs.id", ondelete="CASCADE"), index=True, nullable=False)
    step_order = Column(Integer, nullable=False)
    category = Column(String(64), nullable=False)  # missing_data, outliers, feature_processing, imbalance, deduplication
    method = Column(String(100), nullable=False)
    target_columns = Column(JSON, nullable=False, default=list)
    parameters_json = Column(JSON, nullable=False, default=dict)
    impact_json = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    optimization_run = relationship("OptimizationRun", back_populates="transformations")


class ModelExperiment(Base):
    __tablename__ = "model_experiments"

    id = Column(String(36), primary_key=True, default=new_id)
    dataset_id = Column(String(36), ForeignKey("datasets.id", ondelete="CASCADE"), index=True, nullable=False)
    version_id = Column(String(36), ForeignKey("dataset_versions.id", ondelete="SET NULL"), nullable=True)
    job_id = Column(String(36), ForeignKey("analysis_jobs.id", ondelete="SET NULL"), nullable=True)
    experiment_role = Column(String(32), nullable=False, default="baseline")  # baseline, optimized, diagnostic
    task_type = Column(String(32), nullable=False)  # classification, regression
    model_name = Column(String(100), nullable=False)
    target_column = Column(String(255), nullable=False)
    imbalance_method = Column(String(64), nullable=True)
    hyperparameters_json = Column(JSON, nullable=False, default=dict)
    pipeline_steps_json = Column(JSON, nullable=False, default=list)
    random_seed = Column(Integer, nullable=False, default=42)
    cv_folds = Column(Integer, nullable=False, default=5)
    split_info_json = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    dataset = relationship("Dataset", back_populates="experiments")
    metrics = relationship("ModelMetrics", back_populates="experiment", uselist=False, cascade="all, delete-orphan")


class ModelMetrics(Base):
    __tablename__ = "model_metrics"

    id = Column(String(36), primary_key=True, default=new_id)
    experiment_id = Column(String(36), ForeignKey("model_experiments.id", ondelete="CASCADE"), unique=True, nullable=False)
    primary_metric_name = Column(String(64), nullable=False)
    train_score = Column(Float, nullable=True)
    validation_score = Column(Float, nullable=True)
    test_score = Column(Float, nullable=True)
    cv_mean = Column(Float, nullable=True)
    cv_std = Column(Float, nullable=True)
    generalization_gap = Column(Float, nullable=True)
    diagnosis = Column(String(64), nullable=False)  # high_bias, high_variance, balanced_fit, inconclusive
    diagnosis_explanation = Column(Text, nullable=False)
    train_metrics_json = Column(JSON, nullable=False, default=dict)
    validation_metrics_json = Column(JSON, nullable=False, default=dict)
    test_metrics_json = Column(JSON, nullable=False, default=dict)
    learning_curve_json = Column(JSON, nullable=True)
    confusion_matrix_json = Column(JSON, nullable=True)
    feature_importance_json = Column(JSON, nullable=True)
    recommendations_json = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    experiment = relationship("ModelExperiment", back_populates="metrics")


class FairnessResult(Base):
    __tablename__ = "fairness_results"

    id = Column(String(36), primary_key=True, default=new_id)
    dataset_id = Column(String(36), ForeignKey("datasets.id", ondelete="CASCADE"), index=True, nullable=False)
    version_id = Column(String(36), ForeignKey("dataset_versions.id", ondelete="SET NULL"), nullable=True)
    experiment_id = Column(String(36), ForeignKey("model_experiments.id", ondelete="SET NULL"), nullable=True)
    sensitive_column = Column(String(255), nullable=False)
    target_column = Column(String(255), nullable=True)
    result_json = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    dataset = relationship("Dataset", back_populates="fairness_results")


class Report(Base):
    __tablename__ = "reports"

    id = Column(String(36), primary_key=True, default=new_id)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    dataset_id = Column(String(36), ForeignKey("datasets.id", ondelete="CASCADE"), index=True, nullable=False)
    version_id = Column(String(36), ForeignKey("dataset_versions.id", ondelete="SET NULL"), nullable=True)
    report_type = Column(String(64), nullable=False)  # profiling, quality, imbalance, fairness, diagnostics, optimization, comparison
    report_format = Column(String(16), nullable=False)  # pdf, csv, xlsx, json
    title = Column(String(255), nullable=False)
    storage_key = Column(String(512), nullable=False)
    size_bytes = Column(Integer, nullable=False)
    metadata_json = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="reports")
    dataset = relationship("Dataset", back_populates="reports")
