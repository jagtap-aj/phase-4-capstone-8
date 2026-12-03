from django.core.management.base import BaseCommand
from django.db import transaction

from devices.models import Device


SEED_DEVICES = (
    {
        "device_id": "RTR-CHN-001",
        "device_name": "Chennai Core Gateway",
        "device_type": Device.DeviceType.ROUTER,
        "ip_address": "10.20.1.1",
        "status": Device.Status.ONLINE,
        "location": "Chennai",
    },
    {
        "device_id": "RTR-CHN-002",
        "device_name": "Chennai Edge Router",
        "device_type": Device.DeviceType.ROUTER,
        "ip_address": "10.20.1.2",
        "status": Device.Status.ONLINE,
        "location": "Chennai",
    },
    {
        "device_id": "RTR-BLR-001",
        "device_name": "Bengaluru Core Gateway",
        "device_type": Device.DeviceType.ROUTER,
        "ip_address": "10.20.2.1",
        "status": Device.Status.ONLINE,
        "location": "Bengaluru",
    },
    {
        "device_id": "RTR-HYD-001",
        "device_name": "Hyderabad Edge Router",
        "device_type": Device.DeviceType.ROUTER,
        "ip_address": "10.20.3.1",
        "status": Device.Status.OFFLINE,
        "location": "Hyderabad",
    },
    {
        "device_id": "RTR-CBE-001",
        "device_name": "Coimbatore Branch Router",
        "device_type": Device.DeviceType.ROUTER,
        "ip_address": "10.20.4.1",
        "status": Device.Status.ONLINE,
        "location": "Coimbatore",
    },
    {
        "device_id": "SWT-CHN-001",
        "device_name": "Chennai Distribution Switch",
        "device_type": Device.DeviceType.SWITCH,
        "ip_address": "10.20.1.11",
        "status": Device.Status.ONLINE,
        "location": "Chennai",
    },
    {
        "device_id": "SWT-CHN-002",
        "device_name": "Chennai Access Switch",
        "device_type": Device.DeviceType.SWITCH,
        "ip_address": "10.20.1.12",
        "status": Device.Status.ONLINE,
        "location": "Chennai",
    },
    {
        "device_id": "SWT-BLR-001",
        "device_name": "Bengaluru Distribution Switch",
        "device_type": Device.DeviceType.SWITCH,
        "ip_address": "10.20.2.11",
        "status": Device.Status.ONLINE,
        "location": "Bengaluru",
    },
    {
        "device_id": "SWT-HYD-001",
        "device_name": "Hyderabad Access Switch",
        "device_type": Device.DeviceType.SWITCH,
        "ip_address": "10.20.3.11",
        "status": Device.Status.OFFLINE,
        "location": "Hyderabad",
    },
    {
        "device_id": "SWT-CBE-001",
        "device_name": "Coimbatore Campus Switch",
        "device_type": Device.DeviceType.SWITCH,
        "ip_address": "10.20.4.11",
        "status": Device.Status.ONLINE,
        "location": "Coimbatore",
    },
    {
        "device_id": "SRV-MUM-001",
        "device_name": "Mumbai Monitoring Server",
        "device_type": Device.DeviceType.SERVER,
        "ip_address": "10.20.5.21",
        "status": Device.Status.ONLINE,
        "location": "Mumbai",
    },
    {
        "device_id": "SRV-MUM-002",
        "device_name": "Mumbai Log Archive Server",
        "device_type": Device.DeviceType.SERVER,
        "ip_address": "10.20.5.22",
        "status": Device.Status.OFFLINE,
        "location": "Mumbai",
    },
    {
        "device_id": "SRV-BLR-001",
        "device_name": "Bengaluru Application Server",
        "device_type": Device.DeviceType.SERVER,
        "ip_address": "10.20.2.21",
        "status": Device.Status.ONLINE,
        "location": "Bengaluru",
    },
    {
        "device_id": "SRV-HYD-001",
        "device_name": "Hyderabad Backup Server",
        "device_type": Device.DeviceType.SERVER,
        "ip_address": "10.20.3.21",
        "status": Device.Status.OFFLINE,
        "location": "Hyderabad",
    },
    {
        "device_id": "SRV-CBE-001",
        "device_name": "Coimbatore DNS Server",
        "device_type": Device.DeviceType.SERVER,
        "ip_address": "10.20.4.21",
        "status": Device.Status.ONLINE,
        "location": "Coimbatore",
    },
)


class Command(BaseCommand):
    help = "Create the predefined NetPulse devices that are not already present."

    def handle(self, *args, **options):
        created_count = 0
        existing_count = 0

        with transaction.atomic():
            for seed_device in SEED_DEVICES:
                device_id = seed_device["device_id"]
                defaults = {
                    key: value
                    for key, value in seed_device.items()
                    if key != "device_id"
                }
                _device, created = Device.objects.get_or_create(
                    device_id=device_id,
                    defaults=defaults,
                )
                if created:
                    created_count += 1
                else:
                    existing_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Seed devices created: {created_count}; "
                f"already existing: {existing_count}; "
                f"current total devices: {Device.objects.count()}."
            )
        )