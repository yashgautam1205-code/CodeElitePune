import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_empty_and_whitespace_inputs():
    assert client.post("/api/analyse", json={"request_text": ""}).status_code == 422
    assert client.post("/api/analyse", json={"request_text": "   "}).status_code == 422


def test_simple_confirmed_and_unclear_request():
    response = client.post("/api/analyse", json={"request_text": "Build a modern website quickly."})
    assert response.status_code == 200
    data = response.json()
    assert data["original_text"] == "Build a modern website quickly."
    assert any("website" in item["statement"].lower() for item in data["confirmed"])
    unclear = {item["statement"].lower() for item in data["unclear"]}
    assert "modern" in unclear
    assert "quickly" in unclear
    assert any("deadline" in item["statement"].lower() for item in data["missing"])


def test_evidence_offsets_and_quote_accuracy():
    text = "Create a five-page portfolio website for a photographer."
    data = client.post("/api/analyse", json={"request_text": text}).json()
    for item in data["confirmed"] + data["unclear"]:
        quote = text[item["start_offset"]:item["end_offset"]]
        assert quote.lower() == item["source_quote"].lower()


def test_mixed_request_does_not_invent_details():
    text = "Create a five-page portfolio website for a photographer. Include a gallery and contact form. Deliver it by 30 January 2027."
    data = client.post("/api/analyse", json={"request_text": text}).json()
    statements = " ".join(item["statement"] for item in data["confirmed"]).lower()
    assert "five" in statements
    assert "gallery" in statements
    assert "contact form" in statements
    assert "30 january 2027" in statements
    assert "budget" in " ".join(item["statement"] for item in data["missing"]).lower()
    assert "hosting" in " ".join(item["statement"] for item in data["missing"]).lower()


@pytest.mark.parametrize("text", [
    "I need an e-commerce application for my clothing business.",
    "Develop a food delivery application with customer registration, restaurant listings, online payments, order tracking and an admin dashboard. Launch within three months.",
    "Create an Android application for students to track attendance and examination results. It should be simple and easy to use.",
    "Design a professional and attractive logo for my startup as soon as possible.",
    "Develop a responsive company website with Home, About, Services and Contact pages. Add a contact form. The client will provide the text and logo. Complete delivery by 15 February 2027.",
    "Make my existing application better, faster and more secure.",
])
def test_real_world_categories_and_requirements(text):
    response = client.post("/api/analyse", json={"request_text": text})
    assert response.status_code == 200
    data = response.json()
    assert data["original_text"] == text
    assert "confirmed" in data and "unclear" in data and "missing" in data
    for finding in data["confirmed"] + data["unclear"]:
        assert 0 <= finding["start_offset"] <= finding["end_offset"] <= len(text)
        assert text[finding["start_offset"]:finding["end_offset"]] == finding["source_quote"]


def test_ecommerce_does_not_confirm_payment_or_shipping():
    text = "I need an e-commerce application for my clothing business."
    data = client.post("/api/analyse", json={"request_text": text}).json()
    statements = " ".join(item["statement"].lower() for item in data["confirmed"])
    assert "e-commerce" in statements
    missing = " ".join(item["statement"].lower() for item in data["missing"])
    assert "payment" in missing
    assert "shipping" in missing
    assert "catalogue" in missing


def test_food_delivery_features_and_relative_deadline():
    text = "Develop a food delivery application with customer registration, restaurant listings, online payments, order tracking and an admin dashboard. Launch within three months."
    data = client.post("/api/analyse", json={"request_text": text}).json()
    confirmed = " ".join(item["statement"].lower() for item in data["confirmed"])
    assert "customer registration" in confirmed
    assert "restaurant listings" in confirmed
    assert "online payments" in confirmed
    assert "order tracking" in confirmed
    assert "admin dashboard" in confirmed
    timeline = " ".join(item["statement"].lower() for item in data["confirmed"] if item["category"] == "Timeline")
    assert "three months" in timeline


def test_mobile_vague_terms_and_context():
    text = "Create an Android application for students to track attendance and examination results. It should be simple and easy to use."
    data = client.post("/api/analyse", json={"request_text": text}).json()
    confirmed = " ".join(item["statement"].lower() for item in data["confirmed"])
    assert "mobile application" in confirmed
    assert "attendance" in confirmed
    assert "examination" in confirmed
    unclear = {item["statement"].lower() for item in data["unclear"]}
    assert {"simple", "easy"} <= unclear


def test_design_project_and_asap_detection():
    text = "Design a professional and attractive logo for my startup as soon as possible."
    data = client.post("/api/analyse", json={"request_text": text}).json()
    confirmed = " ".join(item["statement"].lower() for item in data["confirmed"])
    assert "logo" in confirmed
    unclear = {item["statement"].lower() for item in data["unclear"]}
    assert {"professional", "attractive", "as soon as possible"} <= unclear
    missing = " ".join(item["statement"].lower() for item in data["missing"])
    assert "deadline" in missing
    assert "brand name" in missing


def test_detailed_responsibility_and_deadline():
    text = "Develop a responsive company website with Home, About, Services and Contact pages. Add a contact form. The client will provide the text and logo. Complete delivery by 15 February 2027."
    data = client.post("/api/analyse", json={"request_text": text}).json()
    confirmed = " ".join(item["statement"].lower() for item in data["confirmed"])
    assert "named pages" in confirmed
    assert "contact form" in confirmed
    assert "client will provide" in confirmed
    assert "15 february 2027" in confirmed


def test_improvement_request_flags_all_unclear_terms():
    text = "Make my existing application better, faster and more secure."
    data = client.post("/api/analyse", json={"request_text": text}).json()
    unclear = {item["statement"].lower() for item in data["unclear"]}
    assert {"better", "faster", "secure"} <= unclear
    confirmed = " ".join(item["statement"].lower() for item in data["confirmed"])
    assert "existing application" in confirmed


def test_very_long_request():
    text = "x" * 10001
    response = client.post("/api/analyse", json={"request_text": text})
    assert response.status_code == 413


def test_invalid_payload():
    assert client.post("/api/analyse", json={}).status_code == 422
    assert client.post("/api/analyse", json={"request_text": "Website", "locale": "fr"}).status_code == 422


def test_unicode_and_punctuation_request():
    text = "Créer une plateforme – ग्राहक dashboard; include café login."
    response = client.post("/api/analyse", json={"request_text": text})
    assert response.status_code == 200
    assert response.json()["original_text"] == text
