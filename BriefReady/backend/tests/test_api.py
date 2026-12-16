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


def test_project_create_persists_and_clarifications_list():
    created = client.post("/api/projects", json={
        "name": "Clothing store",
        "request_text": "Build an e-commerce website for a clothing business.",
    })
    assert created.status_code == 200
    body = created.json()
    project_id = body["project"]["id"]
    loaded = client.get(f"/api/projects/{project_id}")
    assert loaded.status_code == 200
    clarifications = client.get(f"/api/projects/{project_id}/clarifications")
    assert clarifications.status_code == 200
    assert "questions" in clarifications.json()


def test_clarification_response_accept_and_history():
    created = client.post("/api/projects", json={
        "name": "Payment project",
        "request_text": "Create an e-commerce application.",
    }).json()
    project_id = created["project"]["id"]
    questions = client.get(f"/api/projects/{project_id}/clarifications").json()["questions"]
    assert questions
    question_id = questions[0]["id"]
    response = client.post(
        f"/api/projects/{project_id}/clarifications/{question_id}/responses",
        json={"response": "UPI, cards, and net banking.", "status": "Answered"},
    )
    assert response.status_code == 200
    accepted = client.patch(
        f"/api/projects/{project_id}/clarifications/{question_id}",
        json={"status": "Accepted", "internal_notes": "Approved for scope review"},
    )
    assert accepted.status_code == 200
    history = client.get(f"/api/projects/{project_id}/clarifications/history")
    assert history.status_code == 200
    assert history.json()["history"]


def test_reanalysis_with_accepted_response_updates_project():
    created = client.post("/api/projects", json={
        "name": "Reanalysis project",
        "request_text": "Build an e-commerce website.",
    }).json()
    project_id = created["project"]["id"]
    questions = client.get(f"/api/projects/{project_id}/clarifications").json()["questions"]
    question_id = questions[0]["id"]
    client.post(
        f"/api/projects/{project_id}/clarifications/{question_id}/responses",
        json={"response": "Accept UPI and cards.", "status": "Accepted"},
    )
    reanalysis = client.post(f"/api/projects/{project_id}/reanalyze")
    assert reanalysis.status_code == 200
    assert reanalysis.json()["project_id"] == project_id


def test_scope_validation_and_issue_resolution():
    created = client.post("/api/projects", json={
        "name": "Scope project",
        "request_text": "Build a modern website quickly.",
    }).json()
    project_id = created["project"]["id"]
    validation = client.post(f"/api/projects/{project_id}/scope/validate")
    assert validation.status_code == 200
    issues = validation.json()["issues"]
    assert issues
    issue_id = issues[0]["id"]
    resolved = client.patch(
        f"/api/projects/{project_id}/scope/issues/{issue_id}",
        json={"status": "Resolved"},
    )
    assert resolved.status_code == 200
    assert any(issue["status"] == "Resolved" for issue in resolved.json()["issues"])


def test_version_creation_history_and_comparison():
    created = client.post("/api/projects", json={
        "name": "Versioned project",
        "request_text": "Create a five-page portfolio website.",
    }).json()
    project_id = created["project"]["id"]
    first = client.post(f"/api/projects/{project_id}/versions", json={"name": "Original"})
    assert first.status_code == 200
    first_id = first.json()["version"]["id"]
    updated = client.post(
        "/api/analyse",
        json={
            "project_id": project_id,
            "request_text": "Create a seven-page portfolio website.",
        },
    )
    assert updated.status_code == 200
    second = client.post(f"/api/projects/{project_id}/versions", json={"name": "Revised"})
    assert second.status_code == 200
    second_id = second.json()["version"]["id"]
    comparison = client.post(
        f"/api/projects/{project_id}/versions/compare",
        json={"previous_version_id": first_id, "current_version_id": second_id},
    )
    assert comparison.status_code == 200
    report = comparison.json()["report"]
    assert "changes" in report
    assert "impact" in report
    history = client.get(f"/api/projects/{project_id}/versions")
    assert len(history.json()["versions"]) == 2


def test_edit_clarification_response_preserves_history():
    created = client.post("/api/projects", json={
        "name": "Response edit",
        "request_text": "Create an e-commerce website.",
    }).json()
    project_id = created["project"]["id"]
    question = client.get(f"/api/projects/{project_id}/clarifications").json()["questions"][0]
    added = client.post(
        f"/api/projects/{project_id}/clarifications/{question['id']}/responses",
        json={"response": "UPI only.", "status": "Answered"},
    ).json()
    responses = added["questions"][0]["responses"]
    response_id = responses[0]["id"]
    edited = client.patch(
        f"/api/projects/{project_id}/clarifications/responses/{response_id}",
        json={"response": "UPI and credit cards.", "status": "Accepted"},
    )
    assert edited.status_code == 200
    response = next(q for q in edited.json()["questions"] if q["id"] == question["id"])["responses"][0]
    assert response["response"] == "UPI and credit cards."
    assert response["history"]


def test_scope_resolution_survives_revalidation():
    created = client.post("/api/projects", json={
        "name": "Persistence",
        "request_text": "Build a modern website quickly.",
    }).json()
    project_id = created["project"]["id"]
    issues = client.post(f"/api/projects/{project_id}/scope/validate").json()["issues"]
    issue_id = issues[0]["id"]
    client.patch(f"/api/projects/{project_id}/scope/issues/{issue_id}", json={"status": "Resolved"})
    revalidated = client.post(f"/api/projects/{project_id}/scope/validate").json()["issues"]
    matching = next(issue for issue in revalidated if issue["id"] == issue_id)
    assert matching["status"] == "Resolved"


def test_project_current_request_persists_without_changing_original():
    created = client.post("/api/projects", json={
        "name": "Revision",
        "request_text": "Create a five-page portfolio website.",
    }).json()
    project_id = created["project"]["id"]
    revised = client.post("/api/analyse", json={
        "project_id": project_id,
        "project_name": "Updated portfolio",
        "request_text": "Create a seven-page portfolio website.",
    })
    assert revised.status_code == 200
    project = client.get(f"/api/projects/{project_id}").json()
    assert project["original_request"] == "Create a five-page portfolio website."
    assert project["current_request"] == "Create a seven-page portfolio website."
    assert project["name"] == "Updated portfolio"


def test_ai_provider_unconfigured_falls_back_to_rules(monkeypatch):
    from app.services.ai_provider import AIProvider
    monkeypatch.delenv("BRIEFREADY_AI_API_KEY", raising=False)
    monkeypatch.delenv("BRIEFREADY_AI_BASE_URL", raising=False)
    provider = AIProvider()
    assert provider.is_configured() is False
    assert provider.analyze("Build a website.") is None


def test_malformed_ai_json_is_rejected():
    from app.services.ai_provider import AIProvider
    provider = AIProvider()
    assert provider._validate_json("{not valid json") is None
    assert provider._validate_json('{"confirmed":"wrong"}') is None
