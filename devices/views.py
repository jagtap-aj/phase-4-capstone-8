from django.db.models import Count, Q
from django.shortcuts import render
from django.urls import reverse

from .models import Device


def dashboard(request):
    counts = Device.objects.aggregate(
        total=Count("pk"),
        online=Count("pk", filter=Q(status=Device.Status.ONLINE)),
        offline=Count("pk", filter=Q(status=Device.Status.OFFLINE)),
        locations=Count("location", distinct=True),
    )
    return render(
        request,
        "devices/dashboard.html",
        {
            "counts": counts,
            "add_device_url": reverse("admin:devices_device_add"),
        },
    )


def device_list(request):
    search = request.GET.get("q", "").strip()
    device_type = request.GET.get("device_type", "")
    status = request.GET.get("status", "")

    valid_device_types = {value for value, _label in Device.DeviceType.choices}
    valid_statuses = {value for value, _label in Device.Status.choices}
    if device_type not in valid_device_types:
        device_type = ""
    if status not in valid_statuses:
        status = ""

    devices = Device.objects.all()
    if search:
        devices = devices.filter(
            Q(device_name__icontains=search)
            | Q(device_id__icontains=search)
            | Q(ip_address__icontains=search)
            | Q(location__icontains=search)
        )
    if device_type:
        devices = devices.filter(device_type=device_type)
    if status:
        devices = devices.filter(status=status)

    return render(
        request,
        "devices/device_list.html",
        {
            "devices": devices.order_by("device_id"),
            "search": search,
            "selected_device_type": device_type,
            "selected_status": status,
            "device_types": Device.DeviceType.choices,
            "statuses": Device.Status.choices,
            "add_device_url": reverse("admin:devices_device_add"),
        },
    )
