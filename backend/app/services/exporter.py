import json
import csv
import io
import logging
from typing import Dict, Any, Optional
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter
import docx
from docx.shared import Inches, Pt
from fpdf import FPDF

logger = logging.getLogger("scraper_ai")

def export_to_json(data: Dict[str, Any], analysis: Optional[Dict[str, Any]]) -> bytes:
    """Export page data and analysis as JSON bytes."""
    payload = {
        "scraped_data": data,
        "ai_analysis": analysis
    }
    return json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")

def export_to_csv(data: Dict[str, Any], analysis: Optional[Dict[str, Any]]) -> bytes:
    """Export main page details, contacts, and scores as a CSV byte string."""
    output = io.StringIO()
    writer = csv.writer(output, delimiter=";", quoting=csv.QUOTE_MINIMAL)
    
    # Header
    writer.writerow(["Métrique / Dimension", "Valeur"])
    writer.writerow(["URL", data.get("url")])
    writer.writerow(["Titre", data.get("title")])
    writer.writerow(["Description", data.get("description")])
    writer.writerow(["Technologies", ", ".join(data.get("techStack", []))])
    
    perf = data.get("performance", {})
    writer.writerow(["Temps de chargement (ms)", perf.get("loadTimeMs", "N/A")])
    writer.writerow(["Taille de la page (octets)", perf.get("pageSizeBytes", "N/A")])
    
    # Contacts
    writer.writerow(["Emails", ", ".join(data.get("emails", []))])
    writer.writerow(["Téléphones", ", ".join(data.get("phones", []))])
    writer.writerow(["Réseaux Sociaux", ", ".join(data.get("socials", []))])
    
    # Scores
    if analysis:
        writer.writerow([])
        writer.writerow(["Scores AI (sur 100)", "Score"])
        writer.writerow(["Score SEO", analysis.get("seoScore", "N/A")])
        writer.writerow(["Score UX", analysis.get("uxScore", "N/A")])
        writer.writerow(["Score Marketing", analysis.get("marketingScore", "N/A")])
        writer.writerow(["Score Conversion", analysis.get("conversionScore", "N/A")])
        writer.writerow(["Score Performance", analysis.get("performanceScore", "N/A")])
        writer.writerow(["Score Accessibilité", analysis.get("accessibilityScore", "N/A")])
        writer.writerow([])
        writer.writerow(["Résumé AI", analysis.get("summary", "")])
        
    return output.getvalue().encode("utf-8")

def export_to_excel(data: Dict[str, Any], analysis: Optional[Dict[str, Any]]) -> bytes:
    """Export page audit detailed worksheets into an Excel Workbook."""
    wb = Workbook()
    
    # Sheet 1: Synthèse
    ws1 = wb.active
    ws1.title = "Synthèse"
    
    # Styles
    title_font = Font(name="Arial", size=14, bold=True, color="FFFFFF")
    header_font = Font(name="Arial", size=11, bold=True, color="000000")
    bold_font = Font(name="Arial", size=10, bold=True)
    normal_font = Font(name="Arial", size=10)
    
    blue_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    light_blue_fill = PatternFill(start_color="DDEBF7", end_color="DDEBF7", fill_type="solid")
    
    # Title Block
    ws1.merge_cells("A1:B1")
    ws1["A1"] = "Rapport d'Audit & Synthèse de Page"
    ws1["A1"].font = title_font
    ws1["A1"].fill = blue_fill
    ws1["A1"].alignment = Alignment(horizontal="center")
    ws1.row_dimensions[1].height = 30
    
    # Rows
    rows = [
        ("URL du site", data.get("url")),
        ("Titre de la page", data.get("title")),
        ("Description SEO", data.get("description")),
        ("Mots-clés", data.get("keywords")),
        ("Technologies", ", ".join(data.get("techStack", []))),
        ("Temps de réponse (ms)", data.get("performance", {}).get("loadTimeMs", "N/A")),
        ("Taille du document (octets)", data.get("performance", {}).get("pageSizeBytes", "N/A")),
        ("Emails trouvés", ", ".join(data.get("emails", []))),
        ("Téléphones trouvés", ", ".join(data.get("phones", []))),
        ("Réseaux Sociaux", ", ".join(data.get("socials", [])))
    ]
    
    for r_idx, (label, val) in enumerate(rows, start=3):
        ws1.cell(row=r_idx, column=1, value=label).font = bold_font
        ws1.cell(row=r_idx, column=1).fill = light_blue_fill
        ws1.cell(row=r_idx, column=2, value=val).font = normal_font
        ws1.cell(row=r_idx, column=2).alignment = Alignment(wrap_text=True)
        ws1.row_dimensions[r_idx].height = 20
        
    # Sheet 2: Scores AI
    if analysis:
        ws2 = wb.create_sheet(title="Scores & AI Report")
        ws2.merge_cells("A1:B1")
        ws2["A1"] = "Scores d'Audit AI (sur 100)"
        ws2["A1"].font = title_font
        ws2["A1"].fill = blue_fill
        ws2["A1"].alignment = Alignment(horizontal="center")
        
        scores = [
            ("Score SEO", analysis.get("seoScore")),
            ("Score UX", analysis.get("uxScore")),
            ("Score Marketing", analysis.get("marketingScore")),
            ("Score Conversion", analysis.get("conversionScore")),
            ("Score Performance", analysis.get("performanceScore")),
            ("Score Accessibilité", analysis.get("accessibilityScore")),
        ]
        
        for r_idx, (label, val) in enumerate(scores, start=3):
            ws2.cell(row=r_idx, column=1, value=label).font = bold_font
            ws2.cell(row=r_idx, column=1).fill = light_blue_fill
            ws2.cell(row=r_idx, column=2, value=val).font = bold_font
            ws2.row_dimensions[r_idx].height = 20
            
        ws2.cell(row=10, column=1, value="Résumé global de l'IA").font = bold_font
        ws2.cell(row=11, column=1, value=analysis.get("summary", "")).font = normal_font
        ws2.merge_cells("A11:D15")
        ws2.cell(row=11, column=1).alignment = Alignment(wrap_text=True, vertical="top")
        
    # Auto-fit columns
    for sheet in wb.worksheets:
        for col in sheet.columns:
            max_len = 0
            for cell in col:
                val_str = str(cell.value or '')
                if len(val_str) > max_len:
                    max_len = len(val_str)
            col_letter = get_column_letter(col[0].column)
            sheet.column_dimensions[col_letter].width = min(max(max_len + 3, 15), 50)
            
    # Save Workbook to buffer
    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()

def export_to_markdown(data: Dict[str, Any], analysis: Optional[Dict[str, Any]]) -> bytes:
    """Generate a clean markdown document report of the website audit."""
    md = []
    md.append(f"# Rapport d'Audit Web : {data.get('title') or 'Sans Titre'}")
    md.append(f"- **URL** : [{data.get('url')}]({data.get('url')})")
    md.append(f"- **Technologies** : {', '.join(data.get('techStack', []))}")
    md.append(f"- **Taille de la page** : {data.get('performance', {}).get('pageSizeBytes', 0)} octets")
    md.append(f"- **Temps de chargement** : {data.get('performance', {}).get('loadTimeMs', 0)} ms")
    md.append("")
    
    md.append("## Métadonnées du Site")
    md.append(f"- **Description SEO** : {data.get('description') or 'Non fournie'}")
    md.append(f"- **Mots-clés** : {data.get('keywords') or 'Non fournis'}")
    md.append("")
    
    md.append("## Contacts & Réseaux Sociaux")
    md.append(f"- **Emails** : {', '.join(data.get('emails', [])) or 'Aucun trouvé'}")
    md.append(f"- **Téléphones** : {', '.join(data.get('phones', [])) or 'Aucun trouvé'}")
    md.append(f"- **Réseaux Sociaux** : {', '.join(data.get('socials', [])) or 'Aucun trouvé'}")
    md.append("")
    
    if analysis:
        md.append("## 🤖 Rapport d'Analyse AI")
        md.append(f"### Résumé analytique")
        md.append(analysis.get("summary", ""))
        md.append("")
        
        md.append("### Scores de Performance et d'Audit (sur 100)")
        md.append("| Dimension | Score |")
        md.append("|---|---|")
        md.append(f"| Référencement (SEO) | {analysis.get('seoScore')} |")
        md.append(f"| Expérience Utilisateur (UX) | {analysis.get('uxScore')} |")
        md.append(f"| Marketing / Conversion | {analysis.get('marketingScore')} |")
        md.append(f"| Score Conversion Estimé | {analysis.get('conversionScore')} |")
        md.append(f"| Performance | {analysis.get('performanceScore')} |")
        md.append(f"| Accessibilité | {analysis.get('accessibilityScore')} |")
        md.append("")
        
        # Details
        for audit_type in ["seo", "ux", "marketing"]:
            audit = analysis.get(f"{audit_type}Analysis", {})
            if audit:
                md.append(f"### Audit {audit_type.upper()}")
                md.append(f"**Score : {audit.get('score', 'N/A')}/100**")
                md.append("")
                if audit.get("forces"):
                    md.append("**Forces :**")
                    for force in audit["forces"]:
                        md.append(f"- {force}")
                if audit.get("faiblesses"):
                    md.append("**Faiblesses :**")
                    for faiblesse in audit["faiblesses"]:
                        md.append(f"- {faiblesse}")
                if audit.get("recommandations"):
                    md.append("**Recommandations :**")
                    for rec in audit["recommandations"]:
                        md.append(f"- {rec}")
                md.append("")
                
        # Entities
        entities = analysis.get("entities", {})
        if entities:
            md.append("### Entités Détectées")
            md.append(f"- **Produits/Services** : {', '.join(entities.get('products', [])) or 'Aucun'}")
            md.append(f"- **Entreprises/Marques** : {', '.join(entities.get('companies', [])) or 'Aucune'}")
            md.append(f"- **Personnes clés** : {', '.join(entities.get('people', [])) or 'Aucune'}")
            md.append("")
            
    return "\n".join(md).encode("utf-8")

def export_to_docx(data: Dict[str, Any], analysis: Optional[Dict[str, Any]]) -> bytes:
    """Export page details and AI reports into a formatted Microsoft Word document."""
    doc = docx.Document()
    
    # Heading Styles
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Arial'
    font.size = Pt(11)
    
    # Cover title
    title = doc.add_heading("Rapport d'Audit de Site Web Professionnel", level=0)
    title.alignment = 1 # Center
    
    doc.add_paragraph(f"URL ciblée : {data.get('url')}")
    doc.add_paragraph(f"Titre détecté : {data.get('title') or 'N/A'}")
    doc.add_paragraph(f"Date de génération : {time.strftime('%d/%m/%Y %H:%M:%S')}")
    
    doc.add_heading("1. Fiche technique & Scraping des données", level=1)
    
    table = doc.add_table(rows=6, cols=2)
    table.style = 'Light Shading Accent 1'
    
    records = [
        ("Description SEO", data.get("description") or "N/A"),
        ("Mots-clés", data.get("keywords") or "N/A"),
        ("Technologies", ", ".join(data.get("techStack", []))),
        ("Performance chargement", f"{data.get('performance', {}).get('loadTimeMs', 'N/A')} ms"),
        ("Contacts détectés", f"Emails: {', '.join(data.get('emails', [])) or 'Aucun'}"),
        ("Réseaux Sociaux", ", ".join(data.get("socials", [])) or "Aucun")
    ]
    
    for idx, (label, val) in enumerate(records):
        row = table.rows[idx]
        row.cells[0].text = label
        row.cells[1].text = val
        row.cells[0].paragraphs[0].runs[0].font.bold = True
        
    doc.add_paragraph() # Spacing
    
    if analysis:
        doc.add_heading("2. Audit et Diagnostics de l'IA Agent", level=1)
        doc.add_paragraph(analysis.get("summary", ""))
        
        doc.add_heading("Scores de Synthèse (sur 100)", level=2)
        score_table = doc.add_table(rows=6, cols=2)
        score_table.style = 'Table Grid'
        
        scores = [
            ("Score SEO", str(analysis.get("seoScore", 0))),
            ("Score UX", str(analysis.get("uxScore", 0))),
            ("Score Marketing / Conversion", str(analysis.get("marketingScore", 0))),
            ("Score de Performance Estimé", str(analysis.get("performanceScore", 0))),
            ("Score d'Accessibilité Estimé", str(analysis.get("accessibilityScore", 0))),
            ("Score de Conversion Final", str(analysis.get("conversionScore", 0)))
        ]
        
        for idx, (label, val) in enumerate(scores):
            row = score_table.rows[idx]
            row.cells[0].text = label
            row.cells[1].text = val
            row.cells[0].paragraphs[0].runs[0].font.bold = True
            
        doc.add_paragraph() # Spacing
        
        for audit_type in ["seo", "ux", "marketing"]:
            audit = analysis.get(f"{audit_type}Analysis", {})
            if audit:
                doc.add_heading(f"Analyse {audit_type.upper()}", level=2)
                
                doc.add_paragraph().add_run("Points forts :").bold = True
                for force in audit.get("forces", []):
                    doc.add_paragraph(f"✔ {force}", style='List Bullet')
                    
                doc.add_paragraph().add_run("Points faibles :").bold = True
                for faiblesse in audit.get("faiblesses", []):
                    doc.add_paragraph(f"✘ {faiblesse}", style='List Bullet')
                    
                doc.add_paragraph().add_run("Recommandations d'action :").bold = True
                for rec in audit.get("recommandations", []):
                    doc.add_paragraph(f"💡 {rec}", style='List Bullet')
                    
        # Entities
        entities = analysis.get("entities", {})
        if entities:
            doc.add_heading("3. Entités clés extraites", level=1)
            p = doc.add_paragraph()
            p.add_run("Produits & Services : ").bold = True
            p.add_run(", ".join(entities.get("products", [])) or "Aucun détecté")
            
            p2 = doc.add_paragraph()
            p2.add_run("Marques & Entreprises : ").bold = True
            p2.add_run(", ".join(entities.get("companies", [])) or "Aucune détectée")
            
            p3 = doc.add_paragraph()
            p3.add_run("Personnes clés : ").bold = True
            p3.add_run(", ".join(entities.get("people", [])) or "Aucune détectée")
            
    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


class PDFGenerator(FPDF):
    """Custom FPDF generator supporting basic layout styling."""
    def header(self):
        self.set_fill_color(31, 78, 120)
        self.rect(0, 0, 210, 15, 'F')
        self.set_y(2)
        self.set_font('helvetica', 'B', 12)
        self.set_text_color(255, 255, 255)
        self.cell(0, 10, "AUDIT DE SITE WEB - GENERATEUR SAAS RAPPORT", align='C')
        self.ln(12)

    def footer(self):
        self.set_y(-15)
        self.set_font('helvetica', 'I', 8)
        self.set_text_color(128, 128, 128)
        self.cell(0, 10, f"Page {self.page_no()}/{{nb}}", align='C')

def export_to_pdf(data: Dict[str, Any], analysis: Optional[Dict[str, Any]]) -> bytes:
    """Generate a clean PDF document summary card using FPDF2."""
    pdf = PDFGenerator()
    pdf.alias_nb_pages()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_text_color(0, 0, 0)
    
    # 1. Tech Summary
    pdf.set_font("helvetica", "B", 14)
    pdf.set_text_color(31, 78, 120)
    pdf.cell(0, 10, "1. Synthese Technique", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("helvetica", "", 10)
    pdf.set_text_color(0, 0, 0)
    
    pdf.cell(0, 6, f"URL : {data.get('url')}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, f"Titre : {data.get('title', 'N/A')[:60]}...", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, f"Technologies : {', '.join(data.get('techStack', []))}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, f"Vitesse de chargement : {data.get('performance', {}).get('loadTimeMs', 0)} ms", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, f"Taille du document : {data.get('performance', {}).get('pageSizeBytes', 0)} octets", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, f"Contacts : Emails: {', '.join(data.get('emails', [])) or 'Aucun'} | Socials: {len(data.get('socials', []))}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)
    
    # 2. AI Audit and scores
    if analysis:
        pdf.set_font("helvetica", "B", 14)
        pdf.set_text_color(31, 78, 120)
        pdf.cell(0, 10, "2. Diagnostic AI & Evaluation", new_x="LMARGIN", new_y="NEXT")
        
        pdf.set_font("helvetica", "B", 10)
        pdf.set_text_color(0, 0, 0)
        pdf.cell(90, 8, "Indicateurs d'Audit", border=1)
        pdf.cell(40, 8, "Score (sur 100)", border=1, align='C', new_x="LMARGIN", new_y="NEXT")
        
        pdf.set_font("helvetica", "", 10)
        pdf.cell(90, 7, "Referencement SEO", border=1)
        pdf.cell(40, 7, str(analysis.get("seoScore", 0)), border=1, align='C', new_x="LMARGIN", new_y="NEXT")
        pdf.cell(90, 7, "Experience Utilisateur (UX)", border=1)
        pdf.cell(40, 7, str(analysis.get("uxScore", 0)), border=1, align='C', new_x="LMARGIN", new_y="NEXT")
        pdf.cell(90, 7, "Conversion & Marketing", border=1)
        pdf.cell(40, 7, str(analysis.get("marketingScore", 0)), border=1, align='C', new_x="LMARGIN", new_y="NEXT")
        pdf.cell(90, 7, "Performance brute", border=1)
        pdf.cell(40, 7, str(analysis.get("performanceScore", 0)), border=1, align='C', new_x="LMARGIN", new_y="NEXT")
        pdf.cell(90, 7, "Accessibilite WCAG", border=1)
        pdf.cell(40, 7, str(analysis.get("accessibilityScore", 0)), border=1, align='C', new_x="LMARGIN", new_y="NEXT")
        pdf.ln(5)
        
        # Summary paragraph
        pdf.set_font("helvetica", "B", 11)
        pdf.cell(0, 8, "Resume general de l'IA Agent :", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("helvetica", "", 10)
        # multi_cell to handle text wrapping
        pdf.multi_cell(0, 5, analysis.get("summary", ""))
        pdf.ln(5)
        
        # SEO Details
        seo = analysis.get("seoAnalysis", {})
        if seo:
            pdf.set_font("helvetica", "B", 11)
            pdf.set_text_color(31, 78, 120)
            pdf.cell(0, 8, "Focus Referencement Naturel (SEO)", new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("helvetica", "I", 9)
            pdf.set_text_color(0, 0, 0)
            
            recs = seo.get("recommandations", [])
            if recs:
                pdf.set_font("helvetica", "B", 10)
                pdf.cell(0, 6, "Recommandations SEO prioritaires :", new_x="LMARGIN", new_y="NEXT")
                pdf.set_font("helvetica", "", 9)
                for r in recs[:3]:
                    pdf.cell(0, 5, f"- {r}", new_x="LMARGIN", new_y="NEXT")
            pdf.ln(4)
            
        # UX Details
        ux = analysis.get("uxAnalysis", {})
        if ux:
            pdf.set_font("helvetica", "B", 11)
            pdf.set_text_color(31, 78, 120)
            pdf.cell(0, 8, "Focus Ergonomie et Experience Utilisateur (UX)", new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("helvetica", "", 9)
            pdf.set_text_color(0, 0, 0)
            
            recs = ux.get("recommandations", [])
            if recs:
                pdf.set_font("helvetica", "B", 10)
                pdf.cell(0, 6, "Recommandations UX prioritaires :", new_x="LMARGIN", new_y="NEXT")
                pdf.set_font("helvetica", "", 9)
                for r in recs[:3]:
                    pdf.cell(0, 5, f"- {r}", new_x="LMARGIN", new_y="NEXT")
                    
    # Return raw PDF string as bytes
    # FPDF2 output() with no parameters returns bytes
    return pdf.output()
