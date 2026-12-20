"""İlgililik filtresi testleri (mutlak + göreli eşik)."""

from dataclasses import replace

from app.services.relevance import filter_relevant
from app.services.vector_store import ChunkHit
from tests.conftest import ASTRONOMY, COOKING, make_service


def hits(*scores):
    return [ChunkHit(f"c{i}", "d", "f.txt", i, None, "metin", s) for i, s in enumerate(scores)]


def scores_of(result):
    return [h.score for h in result]


def test_relative_margin_cuts_at_score_gap():
    # Gerçek ekran görüntüsündeki skorlar: ilk ikisi ilgili, kalanlar değil
    result = filter_relevant(hits(0.846, 0.839, 0.773, 0.771, 0.768), min_score=0.0, relative_margin=0.05)
    assert scores_of(result) == [0.846, 0.839]


def test_absolute_threshold_rejects_everything_for_unrelated_query():
    # Hiçbir belgeyle ilgisi olmayan soru: skorlar birbirine yakın ama hepsi düşük
    result = filter_relevant(hits(0.781, 0.779, 0.775), min_score=0.80, relative_margin=0.05)
    assert result == []


def test_both_rules_together():
    result = filter_relevant(hits(0.90, 0.86, 0.84, 0.79), min_score=0.80, relative_margin=0.05)
    assert scores_of(result) == [0.90, 0.86]  # 0.84 göreli, 0.79 her iki kuralla elenir


def test_best_result_is_kept_when_above_min_score():
    assert scores_of(filter_relevant(hits(0.81), min_score=0.80, relative_margin=0.0)) == [0.81]


def test_empty_input():
    assert filter_relevant([], min_score=0.8, relative_margin=0.05) == []


def test_service_hides_results_and_reports_count(settings):
    strict = replace(settings, min_score=0.99, relative_margin=0.0)
    service = make_service(strict)
    service.ingest("astronomi.txt", ASTRONOMY)
    service.ingest("yemek.txt", COOKING)

    filtered = service.search("tamamen alakasız bir soru", top_k=2)
    assert filtered.results == []
    assert filtered.filtered_out == 2

    unfiltered = service.search("tamamen alakasız bir soru", top_k=2, only_relevant=False)
    assert len(unfiltered.results) == 2
    assert unfiltered.filtered_out == 0


def test_api_accepts_only_relevant_flag(client):
    client.post("/api/documents", files={"file": ("a.txt", ASTRONOMY, "text/plain")})
    body = client.post("/api/search", json={"query": "gezegen", "only_relevant": False}).json()
    assert body["only_relevant"] is False
    assert body["filtered_out"] == 0
    assert "min_score" in client.get("/api/health").json()
