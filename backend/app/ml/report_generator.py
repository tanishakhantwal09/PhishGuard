from io import BytesIO
from fpdf import FPDF
from datetime import datetime

def safe_latin(val) -> str:
    """
    Sanitizes arbitrary strings for Helvetica FPDF rendering by encoding to latin-1
    and replacing unencodable characters with suitable ASCII equivalents or '?'.
    """
    if val is None:
        return ""
    s = str(val)
    # Common smart punctuation replacements
    s = s.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'").replace("—", "-")
    return s.encode("latin-1", "replace").decode("latin-1")

class SecurityReportPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 16)
        self.set_text_color(15, 23, 42)
        self.cell(0, 10, "PhishGuard Threat Intelligence Audit Report", align="C", new_x="LMARGIN", new_y="NEXT")
        self.set_font("Helvetica", size=9)
        self.set_text_color(100, 116, 139)
        self.cell(0, 5, f"Report Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}", align="C", new_x="LMARGIN", new_y="NEXT")
        self.ln(6)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(148, 163, 184)
        self.cell(0, 10, f"Page {self.page_no()} | PhishGuard Enterprise SOC Engine", align="C")

def generate_pdf_report(scan_data: dict) -> BytesIO:
    pdf = SecurityReportPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    # 1. Section Header: Target Summary
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 8, "1. Target Analysis Summary", border="B", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    pdf.set_font("Helvetica", size=10)
    
    # Target value
    pdf.cell(45, 7, "Input Target:", border=0)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 7, safe_latin(scan_data.get("input_value", "N/A")), new_x="LMARGIN", new_y="NEXT")
    
    # Scan Type & Model
    pdf.set_font("Helvetica", size=10)
    pdf.cell(45, 7, "Vector Modality:", border=0)
    pdf.cell(0, 7, safe_latin(scan_data.get("scan_type", "N/A")), new_x="LMARGIN", new_y="NEXT")

    pdf.cell(45, 7, "Model Architecture:", border=0)
    pdf.cell(0, 7, safe_latin(scan_data.get("model_version", "N/A")), new_x="LMARGIN", new_y="NEXT")

    # Verdict & Risk
    verdict = scan_data.get("verdict") or scan_data.get("prediction", "Unknown")
    confidence = float(scan_data.get("confidence", 0.0) or 0.0)
    phishing_prob = float(scan_data.get("phishing_probability", 0.0) or 0.0)
    risk_level = str(scan_data.get("risk_level", "UNKNOWN")).upper()

    pdf.cell(45, 7, "Classification Verdict:", border=0)
    pdf.set_font("Helvetica", "B", 10)
    if str(verdict).lower() == "phishing":
        pdf.set_text_color(220, 38, 38)
    else:
        pdf.set_text_color(22, 163, 74)
    pdf.cell(0, 7, f"{verdict} ({confidence:.2f}% Confidence)", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(15, 23, 42)

    pdf.set_font("Helvetica", size=10)
    pdf.cell(45, 7, "Risk Tier Assessment:", border=0)
    pdf.set_font("Helvetica", "B", 10)
    if risk_level == "HIGH":
        pdf.set_text_color(220, 38, 38)
    elif risk_level == "MEDIUM":
        pdf.set_text_color(217, 119, 6)
    else:
        pdf.set_text_color(22, 163, 74)
    pdf.cell(0, 7, f"{risk_level}  (Phishing Probability: {phishing_prob * 100:.2f}%)", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(15, 23, 42)

    # 2. Section Header: Behavioral Indicators
    features = scan_data.get("features") or {}
    if features:
        pdf.ln(5)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, "2. Behavioral & Lexical Telemetry", border="B", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)

        pdf.set_font("Helvetica", size=9)
        for feat_name, val in features.items():
            pdf.set_font("Helvetica", "B", 9)
            pdf.cell(85, 6, safe_latin(f"{feat_name.replace('_', ' ').capitalize()}:"), border=0)
            pdf.set_font("Helvetica", size=9)
            pdf.cell(0, 6, safe_latin(str(val)), new_x="LMARGIN", new_y="NEXT")

    # 3. Section Header: Model Attributions & Explainability
    explanation = scan_data.get("explanation") or {}
    if explanation:
        pdf.ln(5)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, "3. Explainable AI (SHAP & Feature Attributions)", border="B", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)

        pdf.set_font("Helvetica", size=9)
        # Sort by absolute attribution magnitude
        sorted_exp = sorted(
            explanation.items(),
            key=lambda x: abs(float(x[1])) if isinstance(x[1], (int, float)) else 0,
            reverse=True
        )
        for exp_key, score in sorted_exp[:15]:
            pdf.set_font("Helvetica", "B", 9)
            pdf.cell(85, 6, safe_latin(f"{exp_key.replace('_', ' ')}:"), border=0)
            pdf.set_font("Helvetica", size=9)
            score_str = f"{float(score):+.4f}" if isinstance(score, (int, float)) else str(score)
            pdf.cell(0, 6, safe_latin(score_str), new_x="LMARGIN", new_y="NEXT")

    # Output bytes
    raw_pdf = pdf.output()
    return BytesIO(raw_pdf)