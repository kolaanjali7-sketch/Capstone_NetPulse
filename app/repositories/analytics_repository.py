from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session, aliased

from app.db.models import AlertRow, DeviceRow
from app.models import DeviceAnalytics


def get_device_analytics(session: Session) -> DeviceAnalytics:
    totals = session.execute(
        select(
            func.count(DeviceRow.device_id),
            func.count(case((DeviceRow.status == "online", 1))),
            func.count(case((DeviceRow.status == "offline", 1))),
        )
    ).one()
    types = session.execute(
        select(
            DeviceRow.device_type,
            func.count(DeviceRow.device_id).label("total"),
            func.count(case((DeviceRow.status == "online", 1))).label("online"),
            func.count(case((DeviceRow.status == "offline", 1))).label("offline"),
        ).group_by(DeviceRow.device_type).order_by(DeviceRow.device_type)
    ).all()
    statuses = session.execute(
        select(DeviceRow.status, func.count(DeviceRow.device_id))
        .group_by(DeviceRow.status).order_by(DeviceRow.status)
    ).all()
    count_query = (
        select(DeviceRow.device_id, DeviceRow.name, func.count(AlertRow.id).label("alert_count"))
        .select_from(DeviceRow)
        .outerjoin(AlertRow, DeviceRow.device_id == AlertRow.device_id)
        .group_by(DeviceRow.device_id, DeviceRow.name)
        .order_by(DeviceRow.device_id)
    )
    repeated_query = (
        select(DeviceRow.device_id, DeviceRow.name, func.count(AlertRow.id).label("alert_count"))
        .select_from(DeviceRow)
        .join(AlertRow, DeviceRow.device_id == AlertRow.device_id)
        .group_by(DeviceRow.device_id, DeviceRow.name)
        .having(func.count(AlertRow.id) > 1)
        .order_by(DeviceRow.device_id)
    )
    candidate = aliased(AlertRow)
    newer = aliased(AlertRow)
    has_newer = (
        select(newer.id)
        .where(
            and_(
                newer.device_id == candidate.device_id,
                or_(
                    newer.timestamp > candidate.timestamp,
                    and_(newer.timestamp == candidate.timestamp, newer.id > candidate.id),
                ),
            )
        )
        .correlate(candidate)
        .exists()
    )
    latest_id = (
        select(candidate.id)
        .where(candidate.device_id == DeviceRow.device_id, ~has_newer)
        .limit(1)
        .correlate(DeviceRow)
        .scalar_subquery()
    )
    latest = session.execute(
        select(AlertRow.id, DeviceRow.device_id, DeviceRow.name, AlertRow.message, AlertRow.timestamp)
        .select_from(DeviceRow)
        .join(AlertRow, AlertRow.id == latest_id)
        .order_by(AlertRow.timestamp.desc(), AlertRow.id.desc())
    ).all()
    return DeviceAnalytics.model_validate({
        "total_devices": totals[0],
        "online_count": totals[1],
        "offline_count": totals[2],
        "by_type": [row._asdict() for row in types],
        "by_status": dict(statuses),
        "total_alerts": session.scalar(select(func.count(AlertRow.id))),
        "alerts_per_device": [row._asdict() for row in session.execute(count_query)],
        "repeated_alert_devices": [row._asdict() for row in session.execute(repeated_query)],
        "latest_alerts": [row._asdict() for row in latest],
    })
