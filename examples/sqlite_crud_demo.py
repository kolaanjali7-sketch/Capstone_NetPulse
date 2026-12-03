from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import URL, create_engine
from sqlalchemy.orm import Session

from app.db.database import Base
from app.db.models import DeviceRow


def main() -> None:
    with TemporaryDirectory() as directory:
        url = URL.create("sqlite", database=str(Path(directory) / "crud.db"))
        engine = create_engine(url)
        try:
            Base.metadata.create_all(bind=engine)
            with Session(engine) as session:
                device = DeviceRow(
                    device_id="DEMO-1", name="Demo router", device_type="router",
                    ip_address="192.168.10.1", status="online",
                )
                session.add(device)
                session.commit()
                print("Create: added DEMO-1")

                device = session.get(DeviceRow, "DEMO-1")
                if device is None:
                    raise RuntimeError("Demo device was not saved")
                print(f"Read: {device.device_id} is {device.status}")

                device.status = "offline"
                session.commit()
                print(f"Update: {device.device_id} is {device.status}")

                session.delete(device)
                session.commit()
                assert session.get(DeviceRow, "DEMO-1") is None
                print("Delete: removed DEMO-1 from the temporary database")
        finally:
            engine.dispose()


if __name__ == "__main__":
    main()
