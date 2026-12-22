from datetime import date, timedelta


def test_auth_protection_and_rbac(api_client, admin_headers, analyst_headers):
    # Unauthenticated rejected
    assert api_client.get("/api/v1/clients").status_code == 401
    assert api_client.get("/api/v1/dashboard/executive").status_code == 401

    # Admin passes RBAC check, analyst blocked
    assert api_client.get("/api/v1/auth/admin/audit-check", headers=admin_headers).status_code == 200
    assert api_client.get("/api/v1/auth/admin/audit-check", headers=analyst_headers).status_code == 403


def test_client_crud_lifecycle(api_client, admin_headers):
    today = date.today()
    payload = {
        "company_name": "Delta Test Media",
        "industry": "AdTech & MarTech",
        "segment": "Enterprise",
        "status": "active",
        "country": "India",
        "employee_count": 300,
        "monthly_recurring_revenue": 12000,
        "annual_contract_value": 144000,
        "payment_status": "current",
        "avg_weekly_logins": 35,
        "feature_adoption_rate": 80,
        "engagement_score": 82,
        "onboarding_date": (today - timedelta(days=90)).isoformat(),
        "renewal_date": (today + timedelta(days=275)).isoformat(),
        "primary_contact_name": "Neha Kapoor",
        "primary_contact_email": "neha@deltatest.example.com",
    }
    create_res = api_client.post("/api/v1/clients", json=payload, headers=admin_headers)
    assert create_res.status_code == 201
    cid = create_res.json()["id"]
    assert create_res.json()["health_score"] is not None

    # List + Search
    list_res = api_client.get("/api/v1/clients?search=Delta+Test", headers=admin_headers)
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 1

    # Detail
    det_res = api_client.get(f"/api/v1/clients/{cid}", headers=admin_headers)
    assert det_res.status_code == 200
    assert len(det_res.json()["contacts"]) == 1
    assert det_res.json()["current_health"]["overall_score"] >= 70

    # Update
    upd_res = api_client.put(f"/api/v1/clients/{cid}", json={"payment_status": "overdue_60"}, headers=admin_headers)
    assert upd_res.status_code == 200
    assert upd_res.json()["payment_status"] == "overdue_60"

    # Delete
    del_res = api_client.delete(f"/api/v1/clients/{cid}", headers=admin_headers)
    assert del_res.status_code == 204
    assert api_client.get(f"/api/v1/clients/{cid}", headers=admin_headers).status_code == 404


def test_activities_feedback_tasks_and_reports(api_client, admin_headers, sample_client_row):
    cid = sample_client_row.id

    # Activity with auto follow-up task creation
    act_res = api_client.post(
        "/api/v1/activities",
        json={
            "client_id": cid,
            "activity_type": "meeting",
            "subject": "ROI Workshop",
            "summary": "Walked through attribution dashboards.",
            "create_follow_up_task": True,
            "follow_up_title": "Share workshop recording",
        },
        headers=admin_headers,
    )
    assert act_res.status_code == 201

    tasks_res = api_client.get(f"/api/v1/tasks?client_id={cid}", headers=admin_headers)
    assert tasks_res.status_code == 200
    assert any(t["title"] == "Share workshop recording" for t in tasks_res.json())
    tid = tasks_res.json()[0]["id"]

    # Complete task
    patch_task = api_client.patch(f"/api/v1/tasks/{tid}", json={"status": "completed"}, headers=admin_headers)
    assert patch_task.status_code == 200
    assert patch_task.json()["status"] == "completed"

    # Feedback with NLP processing
    fb_res = api_client.post(
        "/api/v1/feedback",
        json={
            "client_id": cid,
            "csat_score": 2,
            "nps_score": 3,
            "comment": "Very slow dashboard loading and frustrating bugs during launch.",
        },
        headers=admin_headers,
    )
    assert fb_res.status_code == 201
    assert fb_res.json()["sentiment_label"] == "negative"

    # Dashboard KPIs
    dash_res = api_client.get("/api/v1/dashboard/executive", headers=admin_headers)
    assert dash_res.status_code == 200
    assert dash_res.json()["kpis"]["total_clients"] == 1

    # CSV and PDF report exports + history persistence
    csv_res = api_client.post("/api/v1/reports/generate", json={"report_type": "client_health", "format": "csv"}, headers=admin_headers)
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "Acme MarTech Labs" in csv_res.text

    pdf_res = api_client.post("/api/v1/reports/generate", json={"report_type": "client_health", "format": "pdf"}, headers=admin_headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF")

    hist_res = api_client.get("/api/v1/reports/history", headers=admin_headers)
    assert hist_res.status_code == 200
    assert len(hist_res.json()) == 2

    # Notifications endpoint
    notif_res = api_client.get("/api/v1/notifications", headers=admin_headers)
    assert notif_res.status_code == 200
    assert "items" in notif_res.json()
