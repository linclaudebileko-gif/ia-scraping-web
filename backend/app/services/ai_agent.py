from google import genai
from google.genai import types
import json
import logging
from typing import Dict, Any, Optional
from app.config import settings
from app.models.schemas import GeminiAnalysisSchema

logger = logging.getLogger("scraper_ai")

def get_gemini_client() -> Optional[genai.Client]:
    """Helper to initialize Gemini Client if API key is provided."""
    if not settings.GEMINI_API_KEY:
        logger.warning("GEMINI_API_KEY is not configured in settings. AI services will use mock fallbacks.")
        return None
    try:
        return genai.Client(api_key=settings.GEMINI_API_KEY)
    except Exception as e:
        logger.error(f"Error initializing Gemini client: {str(e)}")
        return None

def build_audit_prompt(data: Dict[str, Any]) -> str:
    """Build a detailed audit prompt based on scraped website data."""
    # Summarize headings for prompt context
    headings_summary = ""
    if data.get("headers"):
        for tag, texts in data["headers"].items():
            if texts:
                headings_summary += f"- {tag.upper()}: {', '.join(texts[:10])}\n"
                
    # Format lists
    lists_summary = ""
    if data.get("lists"):
        lists_summary = "\n".join([f"  * {', '.join(lst[:5])}" for lst in data["lists"][:5]])

    # Format tables
    tables_summary = ""
    if data.get("tables"):
        for i, tbl in enumerate(data["tables"][:2]):
            headers = ", ".join(tbl.get("headers", []))
            rows_count = len(tbl.get("rows", []))
            tables_summary += f"  * Tableau {i+1} : Colonnes [{headers}], {rows_count} lignes.\n"

    prompt = f"""
Vous êtes un expert en développement Full Stack, UX/UI, SEO, et Marketing Digital.
Analysez les données extraites du site web ci-dessous et générez un rapport d'audit professionnel complet et structuré en français.

INFORMATIONS DU SITE WEB :
- URL : {data.get('url')}
- Titre : {data.get('title')}
- Description : {data.get('description')}
- Mots-clés : {data.get('keywords')}
- Technologies détectées : {', '.join(data.get('techStack', []))}
- Performances : {json.dumps(data.get('performance', {}))}

STRUCTURE & CONTENU DU DOM :
Titres principaux :
{headings_summary}

Extraits de paragraphes :
{data.get('paragraphs', '')[:2000]}

AUTRES COMPOSANTS :
- Liens Internes ({len(data.get('internalLinks', []))} trouvés)
- Liens Externes ({len(data.get('externalLinks', []))} trouvés)
- Fichiers PDF ({len(data.get('pdfs', []))} trouvés)
- Emails détectés : {', '.join(data.get('emails', []))}
- Téléphones détectés : {', '.join(data.get('phones', []))}
- Réseaux Sociaux : {', '.join(data.get('socials', []))}
- FAQ trouvées ({len(data.get('faqs', []))} détectées)
- Produits trouvés ({len(data.get('products', []))} détectés)

TABLEAUX :
{tables_summary}

LISTES :
{lists_summary}

VOTRE RÔLE D'AGENT IA :
1. ANALYSE : Générez un résumé analytique, puis auditez le SEO, l'UX et la conversion/marketing avec des scores précis sur 100 et des listes claires de forces, faiblesses, et recommandations.
2. EXTRACTION : Identifiez et listez de façon structurée les entités du site (Produits/services, Entreprises/marques mentionnées, et Personnes clés).
3. NETTOYAGE & SYNTHÈSE : Détectez les doublons dans les données brutes, filtrez le bruit, et synthétisez un rapport global professionnel (cleanedDataSummary) sans répétitions.

Remplissez rigoureusement le schéma JSON requis. Vos réponses doivent être entièrement en français (sauf les noms propres ou techniques).
"""
    return prompt

def generate_mock_analysis(data: Dict[str, Any]) -> Dict[str, Any]:
    """Generate a high-quality mock analysis when the Gemini API key is missing."""
    logger.info("Generating mock AI analysis report (No API key present).")
    
    title = data.get("title") or "Ce site web"
    techs = ", ".join(data.get("techStack", ["HTML5"]))
    
    return {
        "summary": f"Il s'agit d'un audit simulé pour le site '{title}'. Le site utilise notamment les technologies {techs}. D'un point de vue général, le site présente une structure claire avec un potentiel d'optimisation sur l'engagement utilisateur et le référencement naturel.",
        "seoScore": 75,
        "seoAnalysis": {
            "score": 75,
            "forces": [
                "Balise titre présente et configurée.",
                f"Présence de balises d'en-tête (H1-H6) structurées (H1: {title})."
            ],
            "faiblesses": [
                "Absence ou manque de précision de la meta description.",
                "Certaines images manquent de balise ALT descriptive."
            ],
            "recommandations": [
                "Optimiser la meta description pour augmenter le taux de clic.",
                "Ajouter des attributs ALT descriptifs à toutes les images importantes.",
                "Ajouter un fichier sitemap.xml s'il est manquant."
            ]
        },
        "uxScore": 80,
        "uxAnalysis": {
            "score": 80,
            "forces": [
                "Structure de navigation principale cohérente.",
                "Temps de réponse initial correct."
            ],
            "faiblesses": [
                "Le contraste de certaines polices pourrait être amélioré.",
                "Pas de fil d'Ariane pour guider l'utilisateur sur les pages profondes."
            ],
            "recommandations": [
                "Améliorer le contraste des textes secondaires pour respecter les critères d'accessibilité WCAG.",
                "Ajouter des micro-interactions visuelles sur les boutons principaux."
            ]
        },
        "marketingScore": 70,
        "marketingAnalysis": {
            "score": 70,
            "forces": [
                "Les offres principales ou le message de marque sont visibles dès l'introduction.",
                "Présence de liens de contact (réseaux sociaux, emails)."
            ],
            "faiblesses": [
                "Les boutons d'appel à l'action (CTA) ne ressortent pas assez visuellement.",
                "Pas d'avis clients ou d'éléments de réassurance (preuve sociale) mis en avant."
            ],
            "recommandations": [
                "Placer un bouton CTA clair et contrasté dans la zone au-dessus de la ligne de flottaison.",
                "Intégrer des témoignages clients ou des logos de partenaires pour renforcer la confiance."
            ]
        },
        "conversionScore": 72,
        "performanceScore": 85,
        "accessibilityScore": 78,
        "entities": {
            "products": [p.get("name", "") for p in data.get("products", []) if p.get("name")] or ["Services de consultation"],
            "companies": [data.get("title", "L'entreprise")] or ["Entreprise du site"],
            "people": ["Fondateur / Équipe de direction"]
        },
        "cleanedDataSummary": f"Rapport professionnel synthétique pour {title}. Le site a été scanné avec succès. Les doublons ont été éliminés. Les contacts détectés incluent {len(data.get('emails', []))} email(s) et {len(data.get('phones', []))} téléphone(s). L'infrastructure technique s'appuie sur {techs}."
    }

async def analyze_scraped_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """Analyze raw scraped website data using Gemini AI Agent."""
    client = get_gemini_client()
    
    if not client:
        # Fallback to mock analysis if client is not configured
        return generate_mock_analysis(data)
        
    try:
        prompt = build_audit_prompt(data)
        logger.info("Requesting structured analysis from Gemini 2.5 Flash...")
        
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=GeminiAnalysisSchema,
                temperature=0.2,
            ),
        )
        
        # Parse the structured JSON response
        result = json.loads(response.text)
        logger.info("Successfully received and parsed Gemini AI response.")
        return result
        
    except Exception as e:
        logger.error(f"Gemini API invocation failed: {str(e)}")
        # Graceful fallback to mock report to avoid complete failure
        return generate_mock_analysis(data)
