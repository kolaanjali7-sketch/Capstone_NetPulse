from django.core.management.base import BaseCommand
from django.db import transaction

from devices.models import Device

SEED_DEVICES = (
    ("RTR-101", "Chennai Core Router", "Router", "10.10.1.1", "Online", "Chennai"),
    ("RTR-102", "Bengaluru Edge Router", "Router", "10.10.2.1", "Online", "Bengaluru"),
    ("RTR-103", "Hyderabad Branch Router", "Router", "10.10.3.1", "Offline", "Hyderabad"),
    ("RTR-104", "Coimbatore Edge Router", "Router", "10.10.4.1", "Online", "Coimbatore"),
    ("RTR-105", "Mumbai Core Router", "Router", "10.10.5.1", "Online", "Mumbai"),
    ("SW-101", "Chennai Access Switch", "Switch", "10.10.1.2", "Online", "Chennai"),
    ("SW-102", "Bengaluru Floor Switch", "Switch", "10.10.2.2", "Offline", "Bengaluru"),
    ("SW-103", "Hyderabad Access Switch", "Switch", "10.10.3.2", "Online", "Hyderabad"),
    ("SW-104", "Coimbatore Floor Switch", "Switch", "10.10.4.2", "Online", "Coimbatore"),
    ("SW-105", "Mumbai Distribution Switch", "Switch", "10.10.5.2", "Online", "Mumbai"),
    ("SRV-101", "Chennai Application Server", "Server", "10.10.1.3", "Online", "Chennai"),
    ("SRV-102", "Bengaluru Database Server", "Server", "10.10.2.3", "Online", "Bengaluru"),
    ("SRV-103", "Hyderabad Backup Server", "Server", "10.10.3.3", "Offline", "Hyderabad"),
    ("SRV-104", "Coimbatore File Server", "Server", "10.10.4.3", "Online", "Coimbatore"),
    ("SRV-105", "Mumbai Monitoring Server", "Server", "10.10.5.3", "Offline", "Mumbai"),
)


class Command(BaseCommand):
    help = "Add 15 demo devices without changing existing device records."

    @transaction.atomic
    def handle(self, *args, **options):
        created_count = 0
        for device_id, name, device_type, ip, status, location in SEED_DEVICES:
            _, created = Device.objects.get_or_create(
                device_id=device_id,
                defaults={
                    "device_name": name,
                    "device_type": device_type,
                    "ip_address": ip,
                    "status": status,
                    "location": location,
                },
            )
            created_count += int(created)
        self.stdout.write(
            f"Created: {created_count}; existing: {len(SEED_DEVICES) - created_count}; "
            f"current total: {Device.objects.count()}"
        )
