from io import StringIO

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import Device


def create_device(**overrides):
    values = {
        "device_id": "RTR-101",
        "device_name": "Core Router",
        "device_type": Device.DeviceType.ROUTER,
        "ip_address": "192.168.1.1",
        "location": "Chennai",
    }
    values.update(overrides)
    return Device.objects.create(**values)


class DeviceModelAdminTests(TestCase):
    def test_defaults_and_string(self):
        device = create_device()
        self.assertEqual(device.status, Device.Status.ONLINE)
        self.assertIsNotNone(device.created_at)
        self.assertEqual(str(device), "RTR-101 - Core Router")

    def test_unique_device_id(self):
        create_device()
        with self.assertRaises(IntegrityError), transaction.atomic():
            create_device(device_name="Other")

    def test_device_registered_in_admin(self):
        self.assertTrue(admin.site.is_registered(Device))

    def test_admin_crud_pages_and_filters(self):
        user = get_user_model().objects.create_superuser(username="test-admin")
        self.client.force_login(user)
        create_device()
        response = self.client.get(reverse("admin:devices_device_changelist"), {
            "q": "RTR-101", "status__exact": "Online", "device_type__exact": "Router",
        })
        self.assertContains(response, "Core Router")
        self.assertEqual(self.client.get(reverse("admin:devices_device_add")).status_code, 200)

    def test_admin_can_create_update_and_delete_device(self):
        user = get_user_model().objects.create_superuser(username="test-admin")
        self.client.force_login(user)
        values = {
            "device_id": "RTR-200", "device_name": "Test Router",
            "device_type": "Router", "ip_address": "10.0.0.1",
            "status": "Online", "location": "Chennai",
        }
        response = self.client.post(reverse("admin:devices_device_add"), values)
        self.assertEqual(response.status_code, 302)
        device = Device.objects.get(device_id="RTR-200")
        values["status"] = "Offline"
        response = self.client.post(reverse("admin:devices_device_change", args=[device.pk]), values)
        self.assertEqual(response.status_code, 302)
        device.refresh_from_db()
        self.assertEqual(device.status, "Offline")
        response = self.client.post(reverse("admin:devices_device_delete", args=[device.pk]), {"post": "yes"})
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Device.objects.filter(pk=device.pk).exists())


class DashboardInventoryTests(TestCase):
    def test_empty_dashboard_and_inventory(self):
        response = self.client.get(reverse("devices:dashboard"))
        self.assertEqual(response.context["totals"], {"total": 0, "online": 0, "offline": 0, "locations": 0})
        self.assertContains(self.client.get(reverse("devices:device_list")), "No devices found.")
        self.assertContains(response, reverse("admin:devices_device_add"))

    def test_dashboard_counts(self):
        create_device()
        create_device(device_id="SW-102", device_type=Device.DeviceType.SWITCH,
                      status=Device.Status.OFFLINE)
        create_device(device_id="SRV-103", device_type=Device.DeviceType.SERVER,
                      location="Mumbai")
        response = self.client.get(reverse("devices:dashboard"))
        self.assertEqual(response.context["totals"], {"total": 3, "online": 2, "offline": 1, "locations": 2})

    def test_search_and_combined_filters(self):
        create_device()
        create_device(device_id="SW-102", device_name="Floor Switch",
                      device_type=Device.DeviceType.SWITCH, status=Device.Status.OFFLINE,
                      ip_address="10.0.0.2", location="Mumbai")
        url = reverse("devices:device_list")
        for search in ("rtr-101", "core", "192.168.1.1", "chennai"):
            with self.subTest(search=search):
                response = self.client.get(url, {"search": search})
                self.assertContains(response, "RTR-101")
                self.assertNotContains(response, "SW-102")
        response = self.client.get(url, {"search": "mumbai", "device_type": "Switch", "status": "Offline"})
        self.assertContains(response, "SW-102")
        self.assertNotContains(response, "RTR-101")
        self.assertContains(response, 'value="Switch" selected', html=False)
        self.assertContains(response, 'value="Offline" selected', html=False)
        self.assertContains(self.client.get(url, {"status": "Online", "device_type": "Switch"}), "No devices found.")


class SeedDevicesTests(TestCase):
    def test_seed_counts_and_repeatability(self):
        first = StringIO()
        second = StringIO()
        call_command("seed_devices", stdout=first)
        call_command("seed_devices", stdout=second)
        self.assertIn("Created: 15; existing: 0; current total: 15", first.getvalue())
        self.assertIn("Created: 0; existing: 15; current total: 15", second.getvalue())
        self.assertEqual(Device.objects.filter(status=Device.Status.ONLINE).count(), 11)
        self.assertEqual(Device.objects.filter(status=Device.Status.OFFLINE).count(), 4)
        self.assertEqual(Device.objects.values("location").distinct().count(), 5)
        for kind in Device.DeviceType.values:
            self.assertEqual(Device.objects.filter(device_type=kind).count(), 5)
        self.assertEqual(self.client.get(reverse("devices:dashboard")).context["totals"],
                         {"total": 15, "online": 11, "offline": 4, "locations": 5})

    def test_seed_preserves_existing_device(self):
        create_device(device_name="Learner's router", location="Custom")
        output = StringIO()
        call_command("seed_devices", stdout=output)
        self.assertIn("Created: 14; existing: 1; current total: 15", output.getvalue())
        device = Device.objects.get(device_id="RTR-101")
        self.assertEqual((device.device_name, device.location), ("Learner's router", "Custom"))
