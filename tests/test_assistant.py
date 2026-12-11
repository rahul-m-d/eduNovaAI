import pytest
import app as app_module
from app import COURSE_LIBRARY, app, extract_course_entity, fee_bounds


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(app_module, "LLM_ENABLED", False)
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_basic_intent_detection(client):
    response = client.get("/api/assistant", query_string={"q": "Bangalore college"})
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["intent"] == "college"
    assert len(payload["results"]) > 0


def test_conversation_context_retention(client):
    client.get("/api/assistant?q=I want BCA colleges")
    response = client.get("/api/assistant?q=in Bangalore")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["context"]["course"] in {"BCA", "bca"}
    assert payload["context"]["location"] in {"Bangalore", "Bengaluru"}


def test_follow_up_question_uses_fee_comparison(client):
    client.get("/api/assistant?q=I want BCA colleges")
    client.get("/api/assistant?q=in Bangalore")
    response = client.get("/api/assistant?q=which is cheaper?")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["context"]["course"] in {"BCA", "bca"}
    assert payload["context"]["location"] in {"Bangalore", "Bengaluru"}
    assert payload["context"]["comparison"] == "fees"
    assert len(payload["results"]) > 0


def test_follow_up_switches_to_scholarships(client):
    client.get("/api/assistant?q=I want BCA colleges")
    client.get("/api/assistant?q=in Bangalore")
    response = client.get("/api/assistant?q=what scholarships are available?")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["intent"] == "scholarship"
    assert payload["context"]["course"] in {"BCA", "bca"}
    assert payload["context"]["location"] in {"Bangalore", "Bengaluru"}


def test_course_change_updates_context(client):
    client.get("/api/assistant?q=I want BCA colleges")
    response = client.get("/api/assistant?q=Actually I want B.Tech.")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["context"]["course"] in {"B.Tech", "Btech", "btech"}


def test_context_reset_clears_memory(client):
    client.get("/api/assistant?q=I want BCA colleges")
    client.get("/api/assistant?q=in Bangalore")
    client.post("/api/assistant/reset")
    response = client.get("/api/assistant?q=which is cheaper?")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["context"]["course"] is None or payload["context"]["course"] == ""
    assert payload["context"]["location"] is None or payload["context"]["location"] == ""


def test_ambiguous_question_without_context_requests_specifics(client):
    response = client.get("/api/assistant?q=which one is better?")
    payload = response.get_json()
    assert response.status_code == 200
    assert "Which options would you like me to compare?" in payload["answer"]


def test_greetings_and_thanks_are_natural(client):
    hi = client.get("/api/assistant?q=hi")
    thanks = client.get("/api/assistant?q=thanks")
    assert hi.status_code == 200
    assert "Hi!" in hi.get_json()["answer"]
    assert thanks.status_code == 200
    thanks_answer = thanks.get_json()["answer"].lower()
    assert "welcome" in thanks_answer or "happy to help" in thanks_answer


def test_empty_question_returns_prompt(client):
    response = client.get("/api/assistant")
    payload = response.get_json()
    assert response.status_code == 200
    assert "Please ask me" in payload["answer"]


def test_invalid_input_returns_safe_message(client):
    response = client.get("/api/assistant?q=")
    payload = response.get_json()
    assert response.status_code == 200
    assert "Please ask me" in payload["answer"]


def test_existing_api_compatibility(client):
    response = client.get("/api/assistant?q=JEE Main exam")
    payload = response.get_json()
    assert response.status_code == 200
    assert "answer" in payload
    assert "results" in payload
    assert isinstance(payload["results"], list)


def test_exam_follow_up_keeps_context(client):
    client.get("/api/assistant?q=I want BCA colleges")
    response = client.get("/api/assistant?q=what about engineering exams?")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["intent"] == "exam"
    assert payload["context"]["course"] == "Engineering"


def test_available_courses_come_from_project_data(client):
    response = client.get("/api/assistant?q=What courses are available?")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["intent"] == "course"
    assert payload["results"]
    known_courses = {item["course"] for item in COURSE_LIBRARY}
    assert {item["course"] for item in payload["results"]} <= known_courses


def test_course_answer_explains_options_with_catalog_descriptions(client):
    response = client.get("/api/assistant?q=What courses are available?")
    payload = response.get_json()
    first_course = COURSE_LIBRARY[0]
    assert first_course["description"].lower() in payload["answer"].lower()
    assert "popular undergraduate paths" not in payload["answer"].lower()


def test_college_results_preserve_real_eligibility_and_explanations(client):
    response = client.get("/api/assistant?q=BCA colleges in Bengaluru")
    payload = response.get_json()
    christ = next(item for item in payload["results"] if item["name"] == "Christ University")
    assert christ["eligibility"] == "10+2 with minimum 50% marks in any stream"
    assert "structured undergraduate programs" in christ["description"].lower()
    assert "christ university" in payload["answer"].lower()


def test_location_follow_up_updates_city_and_preserves_course(client):
    client.get("/api/assistant?q=I want BCA colleges in Bangalore")
    response = client.get("/api/assistant?q=What about Mumbai?")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["context"]["intent"] == "college"
    assert payload["context"]["course"] == "BCA"
    assert payload["context"]["location"] == "Mumbai"


def test_budget_follow_up_filters_colleges_using_data_fees(client):
    client.get("/api/assistant?q=I want BCA colleges in Bangalore")
    response = client.get("/api/assistant?q=under 100000")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["context"]["budget"] == 100000
    assert payload["results"]
    assert all(fee_bounds(item["fees"])[1] <= 100000 for item in payload["results"])


def test_percentage_follow_up_is_remembered(client):
    client.get("/api/assistant?q=I want college recommendations")
    response = client.get("/api/assistant?q=I scored 85 percent")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["context"]["marks"] == 85


def test_reset_phrase_clears_context(client):
    client.get("/api/assistant?q=I want BCA colleges in Bangalore")
    reset_response = client.get("/api/assistant?q=forget that")
    response = client.get("/api/assistant?q=which is cheaper?")
    payload = response.get_json()
    assert reset_response.status_code == 200
    assert payload["context"]["course"] is None
    assert payload["context"]["location"] is None
    assert "Which options would you like me to compare?" in payload["answer"]


def test_greeting_does_not_clear_conversation_context(client):
    client.get("/api/assistant?q=I want BCA colleges in Bangalore")
    response = client.get("/api/assistant?q=Hi")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["intent"] == "greeting"
    assert payload["context"]["course"] == "BCA"
    assert payload["context"]["location"] in {"Bangalore", "Bengaluru"}


def test_post_assistant_message_is_supported(client):
    response = client.post("/api/assistant", json={"message": "I want BCA colleges"})
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["intent"] == "college"
    assert payload["context"]["course"] == "BCA"
    assert payload["results"]


def test_unknown_question_does_not_claim_specific_results(client):
    response = client.get("/api/assistant?q=Tell me something completely unrelated to education")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["results"] == []
    assert payload["intent"] in {"unknown", "general"}


@pytest.mark.parametrize("question", ["bca colleges", "BCA COLLEGES", "Bca colleges"])
def test_course_matching_is_case_insensitive(client, question):
    response = client.get("/api/assistant", query_string={"q": question})
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["intent"] == "college"
    assert payload["context"]["course"] == "BCA"


def test_course_change_keeps_existing_location(client):
    client.get("/api/assistant?q=I want BCA colleges in Bangalore")
    response = client.get("/api/assistant?q=What about MCA?")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["context"]["course"] == "MCA"
    assert payload["context"]["location"] in {"Bangalore", "Bengaluru"}


def test_location_alias_is_detected_in_natural_language(client):
    response = client.get("/api/assistant?q=I need colleges around Bengaluru")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["intent"] == "college"
    assert payload["context"]["location"] == "Bengaluru"
    assert payload["results"]


@pytest.mark.parametrize("question", [
    "colleges in Tamil Nadu",
    "colleges in Tamilnadu",
])
def test_state_query_returns_colleges_in_that_state(client, question):
    response = client.get("/api/assistant", query_string={"q": question})
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["intent"] == "college"
    assert payload["context"]["location"] == "Tamil Nadu"
    assert payload["results"]
    assert all("Tamil Nadu" in item["location"] for item in payload["results"])


def test_state_follow_up_updates_location_and_preserves_course(client):
    client.get("/api/assistant?q=BCA colleges in Bengaluru")
    response = client.get("/api/assistant?q=What about Tamil Nadu?")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["intent"] == "college"
    assert payload["context"]["course"] == "BCA"
    assert payload["context"]["location"] == "Tamil Nadu"
    assert payload["results"]
    assert all("Tamil Nadu" in item["location"] for item in payload["results"])


def test_lakh_budget_is_normalized_and_filters_full_fee_range(client):
    client.get("/api/assistant?q=I want BCA colleges in Bangalore")
    response = client.get("/api/assistant?q=under 1 lakh")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["context"]["budget"] == 100000
    assert payload["results"]
    assert all(fee_bounds(item["fees"])[1] <= 100000 for item in payload["results"])


def test_scholarship_follow_up_retains_course_and_returns_matches(client):
    client.get("/api/assistant?q=I want BCA colleges")
    response = client.get("/api/assistant?q=Are there scholarships?")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["intent"] == "scholarship"
    assert payload["context"]["course"] == "BCA"
    assert payload["results"]
    assert any("computer applications" in item["name"].lower() for item in payload["results"])


def test_marks_follow_up_is_kept_during_scholarship_search(client):
    client.get("/api/assistant?q=I want scholarships")
    client.get("/api/assistant?q=for BCA")
    response = client.get("/api/assistant?q=I scored 80 percent")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["intent"] == "scholarship"
    assert payload["context"]["course"] == "BCA"
    assert payload["context"]["marks"] == 80
    assert any("computer applications" in item["name"].lower() for item in payload["results"])


def test_more_returns_unseen_scholarships(client):
    first = client.get("/api/assistant?q=I want scholarships").get_json()
    second = client.get("/api/assistant?q=any other options?").get_json()
    first_names = {item["name"] for item in first["results"]}
    second_names = {item["name"] for item in second["results"]}
    assert second["intent"] == "scholarship"
    assert second_names
    assert first_names.isdisjoint(second_names)


def test_ordinal_follow_up_selects_previous_result(client):
    first = client.get("/api/assistant?q=BCA colleges in Bangalore").get_json()
    response = client.get("/api/assistant?q=What about the second one?")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["results"] == [first["results"][1]]


def test_fee_parser_respects_ranges_and_units():
    fee_range = "Approx. ₹80,000 - ₹1.2 Lakh per year (Demo)"
    assert fee_bounds(fee_range) == (80000, 120000)
    assert fee_bounds("₹1.5 - ₹2.2 Lakh per year") == (150000, 220000)


@pytest.mark.parametrize(
    ("question", "expected_course"),
    [("What about B.Sc IT?", "B.Sc IT"), ("I want B.E CSE", "B.E CSE")],
)
def test_specific_course_labels_are_not_shortened(question, expected_course):
    assert extract_course_entity(question) == expected_course


def test_exam_follow_up_keeps_course_and_avoids_unsupported_difficulty_claims(client):
    client.get("/api/assistant?q=I am interested in BCA")
    first_response = client.get("/api/assistant?q=What exams should I take?")
    first_payload = first_response.get_json()
    assert first_payload["intent"] == "exam"
    assert first_payload["context"]["course"] == "BCA"
    assert first_payload["results"]

    response = client.get("/api/assistant?q=Which one is easier?")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["context"]["comparison"] == "difficulty"
    assert "verified rankings" in payload["answer"]
    assert "difficulty" in payload["answer"]


def test_ranking_disclaimer_does_not_leak_into_following_college_query(client):
    client.get("/api/assistant?q=BCA colleges in Bangalore")
    comparison = client.get("/api/assistant?q=Which college is best?").get_json()
    assert comparison["context"]["comparison"] == "best"
    assert "verified rankings" in comparison["answer"]

    response = client.get("/api/assistant?q=Show colleges in Bangalore")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["context"]["comparison"] is None
    assert payload["results"]
    assert "verified rankings" not in payload["answer"]


def test_unrelated_long_question_does_not_inherit_old_intent(client):
    client.get("/api/assistant?q=BCA colleges in Bangalore")
    response = client.get("/api/assistant?q=Tell me something completely unrelated to education")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["intent"] == "unknown"
    assert payload["results"] == []


def test_complete_conversation_flow_clears_stale_comparison(client):
    client.get("/api/assistant?q=Hi")
    client.get("/api/assistant?q=I want BCA colleges")
    client.get("/api/assistant?q=in Bangalore")
    budget_response = client.get("/api/assistant?q=under 1 lakh").get_json()
    assert budget_response["context"]["budget"] == 100000

    comparison_response = client.get("/api/assistant?q=which is cheaper?").get_json()
    assert comparison_response["context"]["comparison"] == "fees"

    scholarship_response = client.get("/api/assistant?q=what about scholarships?").get_json()
    assert scholarship_response["intent"] == "scholarship"
    assert scholarship_response["context"]["course"] == "BCA"
    assert scholarship_response["context"]["comparison"] is None

    exam_response = client.get("/api/assistant?q=what exams should I take?").get_json()
    assert exam_response["intent"] == "exam"
    assert exam_response["context"]["course"] == "BCA"
    assert exam_response["context"]["comparison"] is None
