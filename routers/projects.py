from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, PositiveInt, StringConstraints
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from models.user_model import Project, User, get_db
from utils.jwt_handler import get_current_user

router = APIRouter(prefix="/projects", tags=["Projects"])
Database = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


class ProjectInput(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    member_ids: list[PositiveInt] = Field(default_factory=list, max_length=100)


class ProjectResponse(BaseModel):
    id: int
    name: str
    owner_id: int
    member_ids: list[int]


def describe(project: Project) -> ProjectResponse:
    return ProjectResponse(
        id=project.id, name=project.name, owner_id=project.owner_id,
        member_ids=sorted(member.id for member in project.members),
    )


def visible_projects(user: User):
    return select(Project).where(
        (Project.owner_id == user.id) | Project.members.any(User.id == user.id)
    ).options(selectinload(Project.members))


def owned_project(project_id: int, user: CurrentUser, db: Database) -> Project:
    project = db.scalar(select(Project).filter_by(id=project_id, owner_id=user.id))
    if project is None:
        raise HTTPException(404, "Project not found")
    return project


OwnedProject = Annotated[Project, Depends(owned_project)]


def save(project: Project, payload: ProjectInput, db: Session) -> ProjectResponse:
    ids = set(payload.member_ids)
    if project.owner_id in ids:
        raise HTTPException(422, "Owner already has access")
    members = db.scalars(select(User).where(User.id.in_(ids), User.is_active.is_(True))).all()
    if len(members) != len(ids):
        raise HTTPException(422, "Unknown or inactive member")
    project.name = payload.name
    project.members = list(members)
    db.add(project)
    db.commit()
    return describe(project)


@router.post("", status_code=201)
def create_project(payload: ProjectInput, user: CurrentUser, db: Database) -> ProjectResponse:
    return save(Project(owner_id=user.id), payload, db)


@router.get("")
def list_projects(user: CurrentUser, db: Database, skip: int = Query(0, ge=0),
                  limit: int = Query(50, ge=1, le=100)) -> list[ProjectResponse]:
    query = visible_projects(user).order_by(Project.id).offset(skip).limit(limit)
    return [describe(project) for project in db.scalars(query)]


@router.get("/{project_id}")
def read_project(project_id: int, user: CurrentUser, db: Database) -> ProjectResponse:
    project = db.scalar(visible_projects(user).where(Project.id == project_id))
    if project is None:
        raise HTTPException(404, "Project not found")
    return describe(project)


@router.put("/{project_id}")
def replace_project(payload: ProjectInput, project: OwnedProject, db: Database) -> ProjectResponse:
    return save(project, payload, db)


@router.delete("/{project_id}", status_code=204)
def delete_project(project: OwnedProject, db: Database):
    db.delete(project)
    db.commit()
