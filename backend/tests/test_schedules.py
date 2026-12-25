"""Test jadwal & tugas."""

API = "/api/v1"


def test_create_and_list_schedule(client):
    r = client.post(
        f"{API}/schedules/",
        json={
            "title": "Cuci baju",
            "description": "Rutinitas pagi",
            "item_type": "task",
            "scheduled_date": "2030-01-15",
            "scheduled_time": "08:30",
        },
    )
    assert r.status_code == 201
    item_id = r.json()["id"]

    r = client.get(f"{API}/schedules/", params={"target_date": "2030-01-15"})
    assert r.status_code == 200
    items = r.json()
    assert list(items[0].keys()) == [
        "id",
        "title",
        "description",
        "item_type",
        "scheduled_date",
        "scheduled_time",
        "status",
        "reschedule_count",
        "original_date",
    ]
    found = next(i for i in items if i["id"] == item_id)
    assert found["title"] == "Cuci baju"
    assert found["scheduled_time"] == "08:30"
    assert found["status"] == "pending"
    assert found["reschedule_count"] == 0
    assert found["original_date"] == "2030-01-15"


def test_update_status_and_invalid_status(client):
    r = client.post(f"{API}/schedules/", json={"title": "Rapat", "item_type": "event", "scheduled_date": "2030-01-16"})
    item_id = r.json()["id"]

    r = client.patch(f"{API}/schedules/{item_id}/status", json={"status": "done"})
    assert r.status_code == 200
    assert r.json()["message"] == "Status updated to done"

    r = client.patch(f"{API}/schedules/{item_id}/status", json={"status": "ngawur"})
    assert r.status_code == 400
    assert r.json()["detail"] == "Invalid status value"

    assert client.patch(f"{API}/schedules/999999/status", json={"status": "done"}).status_code == 404


def test_reschedule_schedule(client):
    r = client.post(f"{API}/schedules/", json={"title": "Bayar listrik", "item_type": "task", "scheduled_date": "2030-02-10"})
    item_id = r.json()["id"]

    r = client.post(
        f"{API}/schedules/{item_id}/reschedule",
        json={"new_date": "2030-02-11", "new_time": "10:00"},
    )
    assert r.status_code == 200
    assert r.json() == {"message": "Rescheduled successfully", "id": item_id, "reschedule_count": 1}

    items = client.get(f"{API}/schedules/", params={"target_date": "2030-02-11", "status": "rescheduled"}).json()
    found = next(i for i in items if i["id"] == item_id)
    assert found["scheduled_date"] == "2030-02-11"
    assert found["scheduled_time"] == "10:00"
    assert found["status"] == "rescheduled"
    assert found["original_date"] == "2030-02-10"

    assert client.post(f"{API}/schedules/999999/reschedule", json={"new_date": "2030-02-11"}).status_code == 404
