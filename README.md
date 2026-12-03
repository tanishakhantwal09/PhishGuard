# PhishGuard

A multi-modal phishing detection platform that checks **URLs, screenshots, SMS/text messages and audio** for signs of phishing.

## Features

- **URL scan:** a Random Forest judges a link from its structure.
- **Screenshot scan:** a MobileNetV2 image model classifies a page screenshot.
- **Text scan:** a TF-IDF + Logistic Regression model classifies SMS and other messages.
- **Audio scan:** Whisper turns speech into text, then the text model classifies it.
- **Explanations:** SHAP values for URLs and word weights for text and audio.
- **Risk levels:** LOW (below 0.50), MEDIUM (0.50 up to 0.75) and HIGH (0.75 and above).
- **Scan history and PDF reports.**

## Architecture

```text
Next.js + TypeScript frontend (port 3000)
                 |
                 | REST / JSON, file uploads
                 v
      FastAPI REST API (port 8000)
                 |
                 +----> ML services
                 |        |-- URL         -> Random Forest + SHAP
                 |        |-- Screenshot  -> MobileNetV2
                 |        |-- Text        -> TF-IDF + Logistic Regression
                 |        `-- Audio       -> Whisper -> text model
                 |
                 `----> PostgreSQL (falls back to SQLite)
```

## Tech stack

| Layer | Tools |
|---|---|
| Frontend | Next.js, React, TypeScript, Tailwind CSS |
| API | FastAPI, Pydantic, Uvicorn |
| Machine learning | scikit-learn, PyTorch / torchvision, OpenAI Whisper, SHAP |
| Database | PostgreSQL, SQLite fallback, SQLAlchemy |
| Reports | fpdf2 |
| Deployment files | Docker, Docker Compose |

## Models and metrics

| Input | Model | File | Result |
|---|---|---|---|
| URL | Random Forest, 14 features | `rf_model.pkl` | **82.5% accuracy** on 2,286 test URLs |
| Text | TF-IDF + Logistic Regression, trained on UCI SMS Spam + Mendeley SMS Phishing | `text_model.pkl` | **96.2% accuracy, 92% recall** on 368 unseen messages |
| Screenshot | MobileNetV2 | `mobilenetv2_phishing.pth` | Not yet benchmarked |
| Audio | Whisper (base) + the text model | `text_model.pkl` | No separate benchmark yet |

"Unseen" means test messages that are not in the training data, with near-copies also removed. On the full 1,274-message test set, the text model scores 97.6% accuracy and 94.2% recall.

## API endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/v1/scan/url` | Scan a URL |
| POST | `/api/v1/scan/text` | Scan a text message |
| POST | `/api/v1/scan/screenshot` | Scan an image |
| POST | `/api/v1/scan/audio` | Transcribe and scan audio |
| GET | `/api/v1/scans` | List past scans |
| POST | `/api/v1/report/pdf` | Create a PDF report |
| GET | `/health` | Check that the API is running |

Interactive API docs: `http://localhost:8000/docs`

## How to run

### Option 1: start.sh

You need Python 3, Node.js and **ffmpeg**. ffmpeg is required for audio scans.

```bash
# macOS
brew install ffmpeg

python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
./start.sh
```

`start.sh` installs the frontend packages on the first run. Open `http://localhost:3000`. Whisper downloads its "base" model the first time it loads.

### Option 2: Docker Compose

```bash
docker-compose up --build
```

The backend image installs ffmpeg and Compose starts PostgreSQL. The current models were saved with scikit-learn 1.9.1, and the Docker build has not been re-tested with them. The database password in the config is a local development default; change it before any real deployment.

### Retrain the models

```bash
.venv/bin/python Train_rf.py
.venv/bin/python train_text_model.py
```

## Engineering notes

### Training–serving skew in `has_https`

- **Problem:** in training, `has_https` was copied from a dataset field called `https_token`, which does not mean "the URL uses HTTPS". In the live app, it did mean that. Some real HTTPS sites were pushed towards "phishing".
- **Fix:** the feature was removed and the model retrained on 14 features.
- **Result:** test accuracy stayed at 82.5%. The same GitHub link now scores the same on `http://` and `https://`.

### Known limitations

- **URL false positives:** the model only sees URL structure. Digits are a strong phishing signal, so some real links are flagged, including GitHub, Stack Overflow and Gmail links used in testing.
- **Bank alerts:** the text model wrongly flagged both genuine bank alerts used in testing. The training data has very few of them.
- **Screenshot model:** accuracy has not been measured yet.

### Future work

- Add genuine bank alerts and more recent scam messages to the text data.
- Add URL signals beyond structure, such as domain age and reputation.
- Benchmark the screenshot and audio scans.
- Pin library versions and add automated tests.

## Dataset credits

- **SMS Spam Collection:** T. A. Almeida and J. M. Gómez Hidalgo, [UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/228/sms+spam+collection).
- **SMS Phishing Dataset for Machine Learning and Pattern Recognition:** S. Mishra and D. Soni (2022), [Mendeley Data, DOI 10.17632/f45bkkt8pr.1](https://doi.org/10.17632/f45bkkt8pr.1), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). For training, spam and smishing were merged into one label and exact duplicates were removed.

## Author

**Tanisha Khantwal**: [LinkedIn](https://www.linkedin.com/in/tanisha-khantwal-b5b00b376) · [GitHub](https://github.com/tanishakhantwal09)
