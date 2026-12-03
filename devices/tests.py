from io import StringIO

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .management.commands.seed_devices import SEED_DEVICES
from .models import Device


class DeviceModelTests(TestCase):
    def create_device(self, **overrides):
        values = {
            "device_id": "RTR-001",
            "device_name": "Core Router",
            "device_type": Device.DeviceType.ROUTER,
            "ip_address": "192.0.2.1",
            "location": "Network Operations Center",
        }
        values.update(overrides)
        return Device.objects.create(**values)

    def test_status_defaults_to_online(self):
        device = self.create_device()

        self.assertEqual(device.status, Device.Status.ONLINE)

    def test_device_id_must_be_unique(self):
        self.create_device()

        with self.assertRaises(IntegrityError), transaction.atomic():
            self.create_device(device_name="Backup Router")

    def test_string_representation_includes_id_and_name(self):
        device = self.create_device()

        self.assertEqual(str(device), "RTR-001 - Core Router")


class DeviceAdminTests(TestCase):
    def test_device_is_registered_with_expected_admin_options(self):
        model_admin = admin.site._registry[Device]

        self.assertEqual(
            model_admin.list_display,
            (
                "device_id",
                "device_name",
                "device_type",
                "ip_address",
                "status",
                "location",
            ),
        )
        self.assertEqual(model_admin.search_fields, ("device_id", "device_name", "ip_address"))
        self.assertEqual(model_admin.list_filter, ("device_type", "status"))
        self.assertEqual(model_admin.ordering, ("device_id",))


class DevicePageTests(TestCase):
    def create_device(self, device_id, name, device_type, ip, status, location):
        return Device.objects.create(
            device_id=device_id,
            device_name=name,
            device_type=device_type,
            ip_address=ip,
            status=status,
            location=location,
        )

    def setUp(self):
        self.create_device(
            "RTR-001",
            "Core Router",
            Device.DeviceType.ROUTER,
            "192.0.2.1",
            Device.Status.ONLINE,
            "North Campus",
        )
        self.create_device(
            "SRV-002",
            "Backup Server",
            Device.DeviceType.SERVER,
            "198.51.100.5",
            Device.Status.OFFLINE,
            "South Campus",
        )
        self.create_device(
            "SWT-003",
            "Lab Switch",
            Device.DeviceType.SWITCH,
            "203.0.113.8",
            Device.Status.ONLINE,
            "North Campus",
        )

    def test_dashboard_shows_dynamic_device_and_location_counts(self):
        response = self.client.get(reverse("devices:dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["counts"],
            {"total": 3, "online": 2, "offline": 1, "locations": 2},
        )
        self.assertContains(response, reverse("admin:devices_device_add"))

    def test_inventory_lists_device_fields_and_add_link(self):
        response = self.client.get(reverse("devices:device-list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "RTR-001")
        self.assertContains(response, "Core Router")
        self.assertContains(response, "192.0.2.1")
        self.assertContains(response, "North Campus")
        self.assertContains(response, "Created")
        self.assertContains(response, reverse("admin:devices_device_add"))

    def test_search_matches_name_id_ip_or_location(self):
        for query, expected in (
            ("Backup", "SRV-002"),
            ("RTR-001", "Core Router"),
            ("203.0.113", "Lab Switch"),
            ("South Campus", "SRV-002"),
        ):
            with self.subTest(query=query):
                response = self.client.get(reverse("devices:device-list"), {"q": query})
                self.assertContains(response, expected)
                self.assertEqual(len(response.context["devices"]), 1)

    def test_type_and_status_filters_can_be_combined(self):
        response = self.client.get(
            reverse("devices:device-list"),
            {"device_type": Device.DeviceType.ROUTER, "status": Device.Status.ONLINE},
        )

        self.assertEqual([device.device_id for device in response.context["devices"]], ["RTR-001"])
        self.assertContains(response, 'name="device_type"')
        self.assertContains(response, 'name="status"')

    def test_invalid_filter_values_are_ignored(self):
        response = self.client.get(
            reverse("devices:device-list"),
            {"device_type": "Unknown", "status": "Unknown"},
        )

        self.assertEqual(len(response.context["devices"]), 3)
        self.assertEqual(response.context["selected_device_type"], "")
        self.assertEqual(response.context["selected_status"], "")

    def test_inventory_empty_state_is_shown_when_no_devices_exist(self):
        Device.objects.all().delete()

        response = self.client.get(reverse("devices:device-list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No devices found")
        self.assertContains(response, "Your device inventory is empty")


class SeedDevicesCommandTests(TestCase):
    def run_seed_command(self):
        output = StringIO()
        call_command("seed_devices", stdout=output)
        return output.getvalue()

    def test_seed_creates_requested_distribution(self):
        output = self.run_seed_command()

        self.assertIn("created: 15", output)
        self.assertIn("already existing: 0", output)
        self.assertIn("current total devices: 15", output)
        self.assertEqual(Device.objects.count(), 15)
        self.assertEqual(Device.objects.filter(device_type=Device.DeviceType.ROUTER).count(), 5)
        self.assertEqual(Device.objects.filter(device_type=Device.DeviceType.SWITCH).count(), 5)
        self.assertEqual(Device.objects.filter(device_type=Device.DeviceType.SERVER).count(), 5)
        self.assertEqual(Device.objects.filter(status=Device.Status.ONLINE).count(), 11)
        self.assertEqual(Device.objects.filter(status=Device.Status.OFFLINE).count(), 4)
        self.assertEqual(Device.objects.values("location").distinct().count(), 5)

    def test_seed_is_idempotent(self):
        first_output = self.run_seed_command()
        second_output = self.run_seed_command()

        self.assertIn("created: 15", first_output)
        self.assertIn("created: 0", second_output)
        self.assertIn("already existing: 15", second_output)
        self.assertEqual(Device.objects.count(), 15)

    def test_seed_preserves_existing_device_with_matching_id(self):
        original = Device.objects.create(
            device_id=SEED_DEVICES[0]["device_id"],
            device_name="Learner's Custom Gateway",
            device_type=Device.DeviceType.ROUTER,
            ip_address="10.99.0.1",
            status=Device.Status.OFFLINE,
            location="Custom Lab",
        )

        output = self.run_seed_command()

        original.refresh_from_db()
        self.assertEqual(original.device_name, "Learner's Custom Gateway")
        self.assertEqual(original.ip_address, "10.99.0.1")
        self.assertEqual(original.status, Device.Status.OFFLINE)
        self.assertEqual(original.location, "Custom Lab")
        self.assertIn("created: 14", output)
        self.assertIn("already existing: 1", output)
        self.assertIn("current total devices: 15", output)


class SeededFrontendAndAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_devices", stdout=StringIO())

    def test_dashboard_and_inventory_show_seeded_data(self):
        dashboard = self.client.get(reverse("devices:dashboard"))
        inventory = self.client.get(reverse("devices:device-list"))

        self.assertEqual(
            dashboard.context["counts"],
            {"total": 15, "online": 11, "offline": 4, "locations": 5},
        )
        self.assertEqual(len(inventory.context["devices"]), 15)
        self.assertContains(inventory, "Chennai Core Gateway")

    def test_inventory_search_and_type_status_filters(self):
        search_response = self.client.get(
            reverse("devices:device-list"),
            {"q": "Mumbai"},
        )
        status_response = self.client.get(
            reverse("devices:device-list"),
            {"status": Device.Status.OFFLINE},
        )
        type_response = self.client.get(
            reverse("devices:device-list"),
            {"device_type": Device.DeviceType.SERVER},
        )
        combined_response = self.client.get(
            reverse("devices:device-list"),
            {
                "q": "Mumbai",
                "device_type": Device.DeviceType.SERVER,
                "status": Device.Status.OFFLINE,
            },
        )

        self.assertEqual(len(search_response.context["devices"]), 2)
        self.assertEqual(len(status_response.context["devices"]), 4)
        self.assertEqual(len(type_response.context["devices"]), 5)
        self.assertEqual(len(combined_response.context["devices"]), 1)
        self.assertEqual(combined_response.context["devices"][0].device_id, "SRV-MUM-002")

    def test_admin_search_filter_and_creation_link(self):
        user = get_user_model().objects.create_superuser(
            username="admin-test",
            email="admin@example.test",
            password="test-only-password",
        )
        self.client.force_login(user)

        changelist_url = reverse("admin:devices_device_changelist")
        search_response = self.client.get(changelist_url, {"q": "Chennai Core"})
        type_filter_response = self.client.get(
            changelist_url,
            {"device_type__exact": Device.DeviceType.ROUTER},
        )
        status_filter_response = self.client.get(
            changelist_url,
            {"status__exact": Device.Status.OFFLINE},
        )
        inventory_response = self.client.get(reverse("devices:device-list"))

        self.assertEqual(search_response.status_code, 200)
        self.assertContains(search_response, "Chennai Core Gateway")
        self.assertEqual(type_filter_response.status_code, 200)
        self.assertEqual(type_filter_response.context["cl"].result_count, 5)
        self.assertEqual(status_filter_response.status_code, 200)
        self.assertEqual(status_filter_response.context["cl"].result_count, 4)
        self.assertContains(inventory_response, reverse("admin:devices_device_add"))

        add_response = self.client.get(reverse("admin:devices_device_add"))
        self.assertEqual(add_response.status_code, 200)
