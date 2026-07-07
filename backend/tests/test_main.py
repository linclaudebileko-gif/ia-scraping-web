from fastapi.testclient import TestClient
import json
import pytest
from app.main import app
from app.services.exporter import export_to_json, export_to_csv, export_to_markdown

client = TestClient(app)

def test_read_root():
    """Verify that the root API endpoint is online."""
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "online"
    assert "docs_url" in response.json()

def test_mock_scraped_data_exporters():
    """Verify that the exporter services generate non-empty content for all main formats."""
    mock_data = {
        "url": "https://example.com",
        "title": "Example Domain",
        "description": "This is an example domain description.",
        "keywords": "example, domain",
        "techStack": ["HTML5"],
        "emails": ["info@example.com"],
        "phones": ["+1-555-0199"],
        "socials": ["https://facebook.com/example"],
        "performance": {"loadTimeMs": 250, "pageSizeBytes": 1250}
    }
    
    mock_analysis = {
        "summary": "Résumé de test de l'IA agent.",
        "seoScore": 90,
        "seoAnalysis": {"score": 90, "forces": ["Forces SEO"], "faiblesses": ["Faiblesses SEO"], "recommandations": ["Recs SEO"]},
        "uxScore": 85,
        "uxAnalysis": {"score": 85, "forces": ["Forces UX"], "faiblesses": ["Faiblesses UX"], "recommandations": ["Recs UX"]},
        "marketingScore": 80,
        "marketingAnalysis": {"score": 80, "forces": ["Forces Marketing"], "faiblesses": ["Faiblesses Marketing"], "recommandations": ["Recs Marketing"]},
        "conversionScore": 82,
        "performanceScore": 95,
        "accessibilityScore": 88,
        "entities": {"products": ["Product A"], "companies": ["Example Inc."], "people": ["Jane Doe"]},
        "cleanedData": {"cleanedSummary": "Résumé nettoyé."}
    }
    
    # Test JSON export
    json_bytes = export_to_json(mock_data, mock_analysis)
    assert len(json_bytes) > 0
    parsed = json.loads(json_bytes.decode("utf-8"))
    assert parsed["scraped_data"]["url"] == "https://example.com"
    assert parsed["ai_analysis"]["seoScore"] == 90
    
    # Test CSV export
    csv_bytes = export_to_csv(mock_data, mock_analysis)
    assert len(csv_bytes) > 0
    csv_text = csv_bytes.decode("utf-8")
    assert "https://example.com" in csv_text
    assert "info@example.com" in csv_text
    
    # Test MD export
    md_bytes = export_to_markdown(mock_data, mock_analysis)
    assert len(md_bytes) > 0
    md_text = md_bytes.decode("utf-8")
    assert "# Rapport d'Audit Web : Example Domain" in md_text
    assert "Référencement (SEO)" in md_text

