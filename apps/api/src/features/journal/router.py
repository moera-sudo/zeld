# SPDX-License-Identifier: AGPL-3.0-or-later
from datetime import UTC, date, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.dependencies import require_accountant
from src.exceptions import UnauthorizedError, error_responses
from src.features.auth.exceptions import AccountantOnlyError
from src.features.auth.service import CurrentAuth
from src.features.journal import service as journal_service
from src.features.journal.exceptions import InvalidJournalFilterError
from src.features.journal.export import build_journal_workbook
from src.features.journal.schemas import JournalPage
from src.features.team.exceptions import EmployeeNotFoundError
from src.utils.xlsx import XLSX_MEDIA_TYPE

router = APIRouter(prefix="/journal", tags=["Journal"])
access_errors = (UnauthorizedError, AccountantOnlyError)


def _validate_dates(date_from: date | None, date_to: date | None) -> None:
    if date_from is not None and date_to is not None and date_from > date_to:
        raise InvalidJournalFilterError


@router.get(
    "",
    response_model=JournalPage,
    summary="List company journal entries",
    description="Accountant only. Filters by date and employee; newest entries come first.",
    responses=error_responses(*access_errors, EmployeeNotFoundError, InvalidJournalFilterError),
)
async def list_journal(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    employee_id: UUID | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
) -> JournalPage:
    _validate_dates(date_from, date_to)
    entries, total = await journal_service.list_entries(
        db,
        auth.company.id,
        date_from=date_from,
        date_to=date_to,
        employee_id=employee_id,
        page=page,
        page_size=page_size,
    )
    return JournalPage(items=entries, total=total, page=page, page_size=page_size)


@router.get(
    "/export.xlsx",
    summary="Export company journal as an Excel workbook",
    description=(
        "Accountant only. Takes the same date and employee filters as the list endpoint. "
        "The workbook has a styled header with filters, readable actions, names of the people "
        "involved and times in the company timezone; technical ids are kept in the last columns."
    ),
    response_class=Response,
    responses={
        200: {"content": {XLSX_MEDIA_TYPE: {}}, "description": "The journal workbook"},
        **error_responses(*access_errors, EmployeeNotFoundError, InvalidJournalFilterError),
    },
)
async def export_journal_xlsx(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    employee_id: UUID | None = Query(default=None),
    auth: CurrentAuth = Depends(require_accountant),
    db: AsyncSession = Depends(get_db),
) -> Response:
    _validate_dates(date_from, date_to)
    if employee_id is not None:
        await journal_service.validate_employee(db, auth.company.id, employee_id)
    content = await build_journal_workbook(
        db, auth.company, date_from=date_from, date_to=date_to, employee_id=employee_id
    )
    file_name = f"zeld-journal-{datetime.now(UTC).date().isoformat()}.xlsx"
    return Response(
        content=content,
        media_type=XLSX_MEDIA_TYPE,
        headers={"Content-Disposition": f'attachment; filename="{file_name}"'},
    )
