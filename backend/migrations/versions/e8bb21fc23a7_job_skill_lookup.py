"""Backfill exact skill aliases for existing curated jobs and board snapshots."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY

revision = "e8bb21fc23a7"
down_revision = "72bc4a109ef1"
branch_labels = depends_on = None
# Snapshot of the matching rules at this revision.
aliases = {"postgres":"postgresql", "rest api":"rest apis", "nodejs":"node.js",
           "large language models":"llm", "llms":"llm", "retrieval augmented generation":"rag"}


def upgrade():
    op.add_column("jobs", sa.Column("normalized_skills", ARRAY(sa.Text), nullable=False, server_default="{}"))
    db = op.get_bind()
    last_id = 0
    while True:
        rows = db.execute(sa.text("SELECT id, skills FROM jobs WHERE id > :id ORDER BY id LIMIT 250"),
                          {"id": last_id}).all()
        if not rows:
            break
        updates = []
        for job_id, skills in rows:
            keys = {" ".join(s.casefold().split()) for s in (skills or []) if isinstance(s, str)}
            updates.append({"id": job_id, "skills": sorted({aliases.get(k, k) for k in keys})})
        db.execute(sa.text("UPDATE jobs SET normalized_skills=CAST(:skills AS text[]) WHERE id=:id"), updates)
        last_id = rows[-1].id
    op.create_index("ix_jobs_skill_lookup", "jobs", ["normalized_skills"], postgresql_using="gin")


def downgrade():
    op.drop_index("ix_jobs_skill_lookup", table_name="jobs")
    op.drop_column("jobs", "normalized_skills")
