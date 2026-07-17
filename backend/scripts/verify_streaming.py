import json

import httpx


BASE_URL = "http://127.0.0.1:8001"
TESTS = [
    (
        "What should I do if damaged goods are found during receiving?",
        "document_rag",
        {"route", "retrieval", "message", "citations", "done"},
    ),
    (
        "Show low-stock items in WH-01.",
        "low_stock",
        {"route", "data", "message", "done"},
    ),
    (
        "Which low-stock items need reorder and what is the reorder point rule?",
        "hybrid",
        {"route", "data", "retrieval", "message", "citations", "done"},
    ),
]


def read_events(response: httpx.Response) -> list[tuple[str, dict]]:
    events: list[tuple[str, dict]] = []
    event_name = "message"
    data_lines: list[str] = []
    for line in response.iter_lines():
        if not line:
            if data_lines:
                events.append((event_name, json.loads("\n".join(data_lines))))
            event_name = "message"
            data_lines = []
        elif line.startswith("event:"):
            event_name = line.split(":", 1)[1].strip()
        elif line.startswith("data:"):
            data_lines.append(line.split(":", 1)[1].strip())
    if data_lines:
        events.append((event_name, json.loads("\n".join(data_lines))))
    return events


def main() -> None:
    with httpx.Client(base_url=BASE_URL, timeout=120.0) as client:
        login = client.post(
            "/auth/login",
            json={"email": "admin@example.com", "password": "Admin@123"},
        )
        login.raise_for_status()
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        for question, expected_route, required_events in TESTS:
            print(f"\nQuestion: {question}")
            with client.stream(
                "POST",
                "/chat/stream",
                headers=headers,
                json={"question": question, "top_k": 3, "limit": 10},
            ) as response:
                response.raise_for_status()
                assert response.headers.get("content-type", "").startswith("text/event-stream")
                events = read_events(response)

            names = [name for name, _ in events]
            route_payload = next(payload for name, payload in events if name == "route")
            done_payload = next(payload for name, payload in events if name == "done")
            assert route_payload["route_used"] == expected_route
            assert required_events.issubset(set(names)), f"Missing events: {required_events - set(names)}"
            assert done_payload["status"] == "completed"
            assert "error" not in names
            assert any(payload.get("content") for name, payload in events if name == "message")
            if expected_route == "document_rag":
                assert next(payload for name, payload in events if name == "citations")["citations"]
            elif expected_route == "low_stock":
                assert next(payload for name, payload in events if name == "data")["data"]
            elif expected_route == "hybrid":
                assert next(payload for name, payload in events if name == "data")["data"]
                assert next(payload for name, payload in events if name == "citations")["citations"]

            print(f"Route: {expected_route}")
            print(f"Events: {names}")
            print("Verification: PASS")

    print("\nAll streaming checks passed.")


if __name__ == "__main__":
    main()
