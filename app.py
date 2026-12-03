import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import joblib
from io import BytesIO
from feature_ext_new import extract_features
from fpdf import FPDF
import tempfile
import os
import re
import requests
from urllib.parse import urlparse
from PIL import Image
import torch
import torchvision.transforms as transforms
from torchvision import models
# === SHAP & LIME Plot Generator ===
import shap
import lime.lime_tabular
# === Streamlit Config ===
st.set_page_config(page_title="Phishing Detection App", layout="centered")

# === Emoji Remover ===
def remove_emojis(text):
    emoji_pattern = re.compile(
        "[" u"\U0001F600-\U0001F64F"
        u"\U0001F300-\U0001F5FF"
        u"\U0001F680-\U0001F6FF"
        u"\U0001F1E0-\U0001F1FF" "]+", flags=re.UNICODE
    )
    return emoji_pattern.sub(r'', text)

# === PDF Report Generation ===
def generate_pdf_report(url, features, pred, conf, chart_path, session_hist):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 14)
    pdf.cell(200, 10, "Phishing URL Detection Report", ln=True, align="C")
    pdf.ln(10)

    pdf.set_font("Arial", "", 12)
    pdf.multi_cell(0, 10, remove_emojis(f"URL: {url}\nPrediction: {pred.upper()}\nConfidence: {conf:.2f}%"))

    pdf.ln(5)
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 10, "Extracted Features:", ln=True)
    pdf.set_font("Arial", "", 10)
    for col in features.columns:
        val = features[col].values[0]
        pdf.cell(0, 8, f"{col}: {val}", ln=True)

    pdf.ln(10)
    if os.path.exists(chart_path):
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 10, "Feature Value Chart:", ln=True)
        pdf.image(chart_path, x=10, w=180)
        pdf.ln(5)

    if session_hist:
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 10, "Session History:", ln=True)
        pdf.set_font("Arial", "", 10)
        for row in session_hist:
            pdf.multi_cell(0, 8, f"Type: {row['Type']}\nInput: {remove_emojis(row['Input'])}\nPrediction: {row['Prediction']}\nConfidence: {row['Confidence']}\n")
            pdf.ln(1)

    return bytes(pdf.output(dest="S"))

def generate_explanation_plots(model, feature_df, feature_order, output_dir=".", random_state=42):
    import matplotlib.pyplot as plt
    import numpy as np
    import os
    import shap

    features_df = feature_df[feature_order]
    features = features_df.values
    feature_names = list(features_df.columns)

    # === SHAP ===
    explainer_shap = shap.TreeExplainer(model)
    shap_values = explainer_shap.shap_values(features)

    class_index = 1 if isinstance(shap_values, list) and len(shap_values) > 1 else 0

    shap_value_row = shap_values[class_index][0]
    expected_value = explainer_shap.expected_value[class_index] if isinstance(explainer_shap.expected_value, (list, np.ndarray)) else explainer_shap.expected_value

    shap_explanation = shap.Explanation(
        values=shap_value_row,
        base_values=expected_value,
        data=features[0],
        feature_names=feature_names
    )

    plt.figure()
    shap.plots.waterfall(shap_explanation, show=False)
    shap_path = os.path.join(output_dir, "shap_plot.png")
    plt.tight_layout()
    plt.savefig(shap_path, bbox_inches="tight")
    plt.close()

    print("Model probabilities:", model.predict_proba(features))
    # === LIME ===
    import lime.lime_tabular

    explainer_lime = lime.lime_tabular.LimeTabularExplainer(
    training_data=np.array(features_df),
    feature_names=feature_names,
    class_names=["legitimate", "phishing"],
    mode="classification",
    discretize_continuous=False,
    random_state=random_state
    )

    lime_exp = explainer_lime.explain_instance(
        data_row=features[0],
        predict_fn=model.predict_proba,
        num_features=10,
        num_samples=5000
    )

    # Check explanation weights
    print("LIME explanation:", lime_exp.as_list())

    # Plot
    fig = lime_exp.as_pyplot_figure()
    fig.tight_layout()
    lime_path = os.path.join(output_dir, "lime_plot.png")
    fig.savefig(lime_path, bbox_inches="tight")
    plt.close(fig)

    return shap_path, lime_path

# === Legitimate URL Lookup ===
def get_legit_alternative(phishing_url):
    try:
        domain = urlparse(phishing_url).netloc
        brand_name = domain.split(".")[0]
        resp = requests.get(f"https://api.duckduckgo.com/?q={brand_name}&format=json&no_redirect=1")
        if resp.status_code == 200:
            data = resp.json()
            abstract_url = data.get("AbstractURL")
            if abstract_url and abstract_url.startswith("http"):
                return abstract_url
        return f"https://www.google.com/search?q={brand_name}"
    except:
        return "https://www.google.com"

# === Load Models ===
@st.cache_resource
def load_url_model():
    with open("rf_model.pkl", "rb") as f:
        model = joblib.load(f)
    with open("feature_order.pkl", "rb") as f:
        feature_order = joblib.load(f)
    return model, feature_order

@st.cache_resource
def load_image_model():
    model = models.mobilenet_v2(pretrained=False)
    model.classifier[1] = torch.nn.Linear(model.classifier[1].in_features, 2)
    model.load_state_dict(torch.load("mobilenetv2_phishing.pth", map_location="cpu"))
    model.eval()
    return model

rf_model, feature_order = load_url_model()
image_model = load_image_model()

# === Image Preprocessing ===
transform_image = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
])

# === Session States ===
if 'history' not in st.session_state:
    st.session_state.history = []

if 'clear_triggered' not in st.session_state:
    st.session_state.clear_triggered = False

# === UI Header ===
st.title("🛡️ Phishing Detection System")
mode = st.radio("Select input type:", ["🔗 URL", "🖼️ Screenshot"])

# === URL Input Mode ===
if mode == "🔗 URL":
    # --- Setup default state ---
    if 'url_input' not in st.session_state:
        st.session_state.url_input = ""
    if 'clear_url' not in st.session_state:
        st.session_state.clear_url = False

    # --- Refresh Button Logic ---
    def clear_url_input():
        st.session_state.url_input = ""
        st.session_state.clear_url = True

    # --- URL Input Field (always shown) ---
    url = st.text_input("Enter a URL:", key="url_input", placeholder="e.g., http://bit.ly/reset")

    # --- Buttons: Analyze + Refresh ---
    col1, col2 = st.columns([1, 1])
    with col1:
        submitted = st.button("Analyze URL")
    with col2:
        st.button("🔄 Refresh", on_click=clear_url_input)

    # Optional: logic to clear other elements on refresh
    if st.session_state.clear_url:
        # Reset the flag so it doesn't repeat
        st.session_state.clear_url = False

    if url and not st.session_state.clear_triggered:
        try:
            features_df = extract_features(url)
            prediction = rf_model.predict(features_df)[0]
            probas = rf_model.predict_proba(features_df)[0]
            confidence = probas[1]*100 if prediction == "phishing" else probas[0]*100

            st.session_state.last_url_data = {
                "url": url,
                "features": features_df,
                "prediction": prediction,
                "confidence": confidence
            }

            st.subheader("🔎 Prediction Result")
            if prediction == "phishing":
                st.error("🚨 This URL is likely a **PHISHING** link!")
                st.markdown(f"**Confidence:** {confidence:.2f}%")

                safe_url = get_legit_alternative(url)
                st.subheader("🔗 Legitimate Alternative")
                st.code(safe_url)
            else:
                st.success("✅ This URL appears to be **LEGITIMATE**.")
                st.markdown(f"**Confidence:** {confidence:.2f}%")

            # === 🤖 Recommendations
            st.subheader("🤖 Recommended Actions")
            if prediction == "phishing":
                st.markdown("- 🚫 **Do not click or share this URL**")
                st.markdown("- 🔒 **Block the domain at firewall/gateway**")
                st.markdown("- 📣 [Report to Google Safe Browsing](https://safebrowsing.google.com/safebrowsing/report_phish/)")
                st.markdown("- 🧭 Consider visiting the suggested legitimate site above")
            else:
                st.markdown("- ✅ No further action required")
                st.markdown("- 🛡️ Continue monitoring if unsure")

            st.session_state.history.append({
                "Type": "URL",
                "Input": url,
                "Prediction": prediction,
                "Confidence": f"{confidence:.2f}%"
            })

            st.subheader("🔍 Extracted Features")
            st.dataframe(features_df.T.rename(columns={0: "Value"}))

            st.subheader("📊 Feature Visualization")
            fig, ax = plt.subplots(figsize=(12, 4))
            sns.barplot(x=features_df.columns, y=features_df.iloc[0], ax=ax)
            plt.xticks(rotation=45, ha='right')
            plt.tight_layout()
            st.pyplot(fig)
            # === SHAP & LIME Visualizations ===
            st.subheader("🧠 Model Interpretability")
            shap_path, lime_path = generate_explanation_plots(rf_model, features_df, feature_order)
            st.image(shap_path, caption="SHAP Waterfall Plot", use_container_width=True)
            st.image(lime_path, caption="LIME Explanation", use_container_width=True)

            st.subheader("📋 Feature Summary")
            st.write(features_df.describe().T)

        except Exception as e:
            st.error(f"❌ Error: {e}")

# === Screenshot Input Mode ===
elif mode == "🖼️ Screenshot":
    img = st.file_uploader("Upload Screenshot", type=["png", "jpg", "jpeg"])
    if img is not None and not st.session_state.clear_triggered:
        image = Image.open(img).convert("RGB")
        st.image(image, caption="Uploaded Image", use_container_width=True)

        input_tensor = transform_image(image).unsqueeze(0)
        with torch.no_grad():
            output = image_model(input_tensor)
            _, pred = torch.max(output, 1)
            confidence = torch.softmax(output, dim=1)[0][pred].item() * 100
            label = "phishing" if pred.item() == 1 else "legitimate"

        st.subheader("📸 Image Prediction")
        if label == "phishing":
            st.error(f"🚨 Screenshot detected as **PHISHING** ({confidence:.2f}%)")
        else:
            st.success(f"✅ Screenshot appears **LEGITIMATE** ({confidence:.2f}%)")

        st.subheader("🤖 Recommended Actions")
        if label == "phishing":
            st.markdown("- 🚫 **Do not interact with or trust this interface**")
            st.markdown("- 🔒 **Block any associated URL/domain**")
            st.markdown("- 📣 [Report to CERT-In or internal IT security team](https://www.cert-in.org.in/)")
        else:
            st.markdown("- ✅ No visible phishing indicators")
            st.markdown("- 🛡️ Continue standard security hygiene")

        st.session_state.history.append({
            "Type": "Screenshot",
            "Input": img.name,
            "Prediction": label,
            "Confidence": f"{confidence:.2f}%"
        })

# === PDF Report Download Section (Only when URL is processed)
if 'last_url_data' in st.session_state and not st.session_state.clear_triggered:
    fig_path = os.path.join(tempfile.gettempdir(), "feature_plot.png")
    fig, ax = plt.subplots(figsize=(12, 4))
    sns.barplot(x=st.session_state.last_url_data["features"].columns,
                y=st.session_state.last_url_data["features"].iloc[0], ax=ax)
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    fig.savefig(fig_path, bbox_inches="tight")
    plt.close(fig)

    pdf_data = generate_pdf_report(
        st.session_state.last_url_data["url"],
        st.session_state.last_url_data["features"],
        st.session_state.last_url_data["prediction"],
        st.session_state.last_url_data["confidence"],
        chart_path=fig_path,
        session_hist=st.session_state.history
    )

    st.subheader("📄 Download Full PDF Report")
    st.download_button(
        label="📥 Download Report",
        data=pdf_data,
        file_name="Phishing_Report.pdf",
        mime="application/pdf"
    )

# === Session History Section ===
if st.session_state.history:
    st.subheader("📌 Session History")
    history_df = pd.DataFrame(st.session_state.history)
    st.dataframe(history_df, use_container_width=True)

    if st.button("🧹 Clear History"):
        st.session_state.history = []
        st.session_state.clear_triggered = True
        st.session_state.input_url = ""  # ✅ clear URL input
        if 'last_url_data' in st.session_state:
            del st.session_state.last_url_data
        st.rerun()
else:
    st.session_state.clear_triggered = False
