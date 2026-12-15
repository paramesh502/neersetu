"""End-to-end: HTTP request -> 6-agent LangGraph pipeline -> SQLite ledger."""


def test_health(client):
    assert client.get("/health").json() == {"status": "healthy"}


def test_seeded_farmers(client):
    farmers = client.get("/farmers/").json()
    assert [f["farmer_id"] for f in farmers] == [f"F00{i}" for i in range(1, 7)]


def test_demo_scenario_swaps_with_nearest_upstream_farmer(client):
    before = client.get("/credits/").json()
    res = client.post("/emergency/process", json={
        "farmer_id": "F006",
        "raw_message": "My sugarcane is drying. I need 3 hours of water today urgently.",
    })
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "accepted"
    assert body["fwos_score"] == 68.5
    assert body["yielding_farmer_name"] == "Eknath Jadhav"      # Plot-5, nearest upstream
    assert body["hours_yielded"] == 3.0
    assert body["compensation_hours"] == 3.32                    # 3 x (0.72 / 0.65)
    assert body["credit_id"].startswith("CR-")
    assert [s["agent"] for s in body["agent_steps"]] == [
        "Intake Agent", "Flow & Fairness Agent", "Negotiation Agent",
        "Consent Agent", "Ledger Agent", "Dispatcher Agent",
    ]
    assert "Swap APPROVED" in body["sms_notification"]
    assert len(body["sms_notification"]) <= 160
    assert "SWAPPED" in body["print_schedule"]

    after = client.get("/credits/").json()
    assert len(after) == len(before) + 1
    assert after[0]["credit_id"] == body["credit_id"]


def test_no_upstream_farmer_is_not_reported_as_a_swap(client):
    # F001 is at the head of the canal: nobody upstream can yield.
    before = len(client.get("/credits/").json())
    body = client.post("/emergency/process", json={
        "farmer_id": "F001", "raw_message": "Wheat needs water urgently, 2 hours",
    }).json()
    assert body["status"] == "rejected"
    assert body["credit_id"] is None
    assert body["error"]
    assert "APPROVED" not in body["sms_notification"]
    assert "Confirmed" not in body["chat_notification"]
    assert "approved" not in body["print_schedule"].lower()
    assert len(client.get("/credits/").json()) == before
    stored = client.get(f"/emergency/{body['emergency_request_id']}").json()
    assert stored["status"] == "rejected"


def test_unknown_farmer_404(client):
    res = client.post("/emergency/process", json={"farmer_id": "F999", "raw_message": "help"})
    assert res.status_code == 404


def test_message_length_is_bounded(client):
    for msg in ["", "x" * 1001]:
        res = client.post("/emergency/process", json={"farmer_id": "F006", "raw_message": msg})
        assert res.status_code == 422


def test_redeeming_a_credit_twice_fails(client):
    credit = client.get("/credits/").json()[0]["credit_id"]
    assert client.patch(f"/credits/{credit}/redeem").status_code == 200
    assert client.patch(f"/credits/{credit}/redeem").status_code == 400
