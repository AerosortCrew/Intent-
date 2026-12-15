from sqlalchemy import Column, Integer, String, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import relationship

from database.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    neon_auth_id = Column(String, unique=True, index=True, nullable=True)

    workspaces = relationship("Workspace", back_populates="owner")
    app_connections = relationship("AppConnection", back_populates="user", cascade="all, delete-orphan")


class Workspace(Base):
    __tablename__ = "workspaces"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    goal = Column(Text, nullable=False)

    owner_id = Column(Integer, ForeignKey("users.id"))

    owner = relationship("User", back_populates="workspaces")
    workspace_data = Column(Text, nullable=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)
    project = relationship("Project", back_populates="workspaces")


class AppConnection(Base):
    """Per-user registry record for an application's access state.

    This table stores connection metadata only. It must never store OAuth
    access tokens, refresh tokens, API keys, or passwords.
    """
    __tablename__ = "app_connections"
    __table_args__ = (
        UniqueConstraint("user_id", "app_id", name="uq_user_app_connection"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    app_id = Column(String, nullable=False, index=True)
    status = Column(String, nullable=False, default="manual_only")
    connection_method = Column(String, nullable=False, default="manual")
    account_label = Column(String, nullable=True)

    user = relationship("User", back_populates="app_connections")


class GoogleWorkspaceConnection(Base):
    """Encrypted OAuth credentials for one user's Google Workspace account."""
    __tablename__ = "google_workspace_connections"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False, index=True)
    account_email = Column(String, nullable=True)
    encrypted_credentials = Column(Text, nullable=False)
    created_at = Column(String, nullable=False)


class WorkspaceChatMessage(Base):
    """A persistent user or Master Agent message belonging to one workspace."""
    __tablename__ = "workspace_chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    workspace_id = Column(Integer, ForeignKey("workspaces.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    role = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    app_id = Column(String, nullable=True)
    action = Column(String, nullable=True)
    result_json = Column(Text, nullable=True)
    created_at = Column(String, nullable=False)



class WorkspaceFile(Base):
    """Text-based files attached to a user's workspace."""
    __tablename__ = "workspace_files"

    id = Column(Integer, primary_key=True, index=True)
    workspace_id = Column(Integer, ForeignKey("workspaces.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    file_type = Column(String(20), nullable=False)
    content_text = Column(Text, nullable=False)
    created_at = Column(String, nullable=False)


class Project(Base):
    """A user-owned container for multiple related INTENT workspaces/chats."""
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String(120), nullable=False)
    instructions = Column(Text, nullable=True)
    created_at = Column(String, nullable=False)

    workspaces = relationship("Workspace", back_populates="project")



class ProjectMemory(Base):
    """A user-owned memory item shared across every workspace in a project."""
    __tablename__ = "project_memories"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    source_workspace_id = Column(Integer, ForeignKey("workspaces.id"), nullable=True, index=True)
    memory_type = Column(String(20), nullable=False, default="note")
    content = Column(Text, nullable=False)
    created_at = Column(String, nullable=False)
    updated_at = Column(String, nullable=False)
