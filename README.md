# 🔍 Fake News Detector

A production-quality fake news detection system that analyzes **writing patterns and
linguistic style** to flag potentially misleading articles. Built with TF-IDF +
Logistic Regression (scikit-learn), FastAPI, and React/Vite/Tailwind CSS.

> ⚠️ **This is a linguistic pattern classifier, not a fact-checker.** See [Limitations](#limitations).

---

## Project Structure

```
FAKE NEWS DETECTOR/
├── backend/
│   ├── app/
│   │   ├── config.py          # Settings (env vars / .env)
│   │   ├── database.py        # SQLite via SQLAlchemy
│   │   ├── main.py            # FastAPI entry point
│   │   ├── models.py          # Pydantic request/response models
│   │   ├── predictor.py       # Model loading + prediction + interpretability
│   │   └── routes/
│   │       ├── predict.py     # POST /predict
│   │       ├── metrics.py     # GET /model/metrics
│   │       └── feedback.py    # POST /feedback
│   ├── scripts/
│   │   ├── ingest.py          # Data cleaning pipeline
│   │   └── train.py           # Training + evaluation + artifact saving
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── api.js
│   │   └── components/
│   │       ├── ArticleInput.jsx
│   │       ├── ResultCard.jsx
│   │       └── FeedbackButtons.jsx
│   ├── index.html
│   ├── package.json
│   ├── tailwind.config.js
│   └── vite.config.js
├── data/                      # Place Fake.csv + True.csv here
├── models/                    # Saved model artifacts (auto-created)
├── tests/
│   ├── conftest.py
│   ├── test_cleaning.py
│   ├── test_predictions.py
│   └── test_api.py
└── README.md
```

---

## Setup

### Prerequisites

- Python 3.11+
- Node.js 18+
- The Kaggle dataset files: `Fake.csv` and `True.csv`
  (Clément Bisaillon — [Fake and Real News Dataset](https://www.kaggle.com/datasets/clmentbisaillon/fake-and-real-news-dataset))

### 1. Download the Dataset

Place `Fake.csv` and `True.csv` inside the `data/` directory:

```
FAKE NEWS DETECTOR/
└── data/
    ├── Fake.csv
    └── True.csv
```

### 2. Install Backend Dependencies

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure Environment

```bash
cp .env.example .env
# Edit .env if you need non-default paths
```

### 4. Train the Model

```bash
# From inside backend/
python scripts/train.py
```

This will:
- Clean the dataset (strip HTML, URLs, whitespace)
- Report class balance
- Run 80/20 stratified split (seed=42)
- Train TF-IDF + Logistic Regression
- Print accuracy, precision, recall, F1, and confusion matrix
- Save `models/tfidf_vectorizer.joblib`, `models/logreg_model.joblib`, `models/metrics.json`

### 5. Start the Backend

```bash
# From inside backend/ (with .venv active)
uvicorn app.main:app --reload --port 8000
```

API docs available at: http://localhost:8000/docs

### 6. Install Frontend Dependencies

```bash
cd frontend
npm install
```

### 7. Start the Frontend

```bash
# From inside frontend/
npm run dev
```

Open: http://localhost:5173

---

## Running Tests

```bash
# From project root (with backend venv active)
cd tests
pytest -v
```

Or from the project root:

```bash
python -m pytest tests/ -v
```

---

## API Endpoints

### `POST /predict`

Classify an article and get interpretability.

```json
// Request
{ "title": "headline text", "text": "article body..." }

// Response
{
  "label": "FAKE",
  "confidence": 0.923,
  "confidence_pct": "92%",
  "display_text": "Likely misleading (92% confidence) based on writing patterns",
  "top_features": [
    { "word": "breaking", "weight": 0.0412 },
    { "word": "deep state", "weight": 0.0387 }
  ],
  "word_count": 147,
  "language": "en",
  "warning": null,
  "article_id": 42
}
```

### `GET /model/metrics`

Returns training evaluation metrics.

```json
{
  "accuracy": 0.9871,
  "precision": 0.9872,
  "recall": 0.9871,
  "f1": 0.9871,
  "confusion_matrix": [[4680, 52], [46, 4712]],
  "train_size": 37490,
  "test_size": 9373,
  "model_type": "TF-IDF + Logistic Regression"
}
```

### `POST /feedback`

Submit a correction for future retraining.

```json
// Request
{ "article_id": 42, "is_correct": false, "comment": "This is satire, not fake news" }

// Response
{ "feedback_id": 7, "message": "Thank you for your feedback!" }
```

---

## Edge Case Handling

| Case | Behavior |
|------|----------|
| Empty input | 400 Bad Request with clear message |
| < 20 words | Warning returned, confidence capped at 60% |
| > 10,000 words | Silently truncated to 10,000 words |
| Non-English text | Language detected, warning attached to result |
| Model files missing | 503 with "run training script first" message |

---

## Limitations

> This section is **non-negotiable** transparency about what this system cannot do.

1. **Not a fact-checker.** This model classifies writing *style and patterns*, not
   factual accuracy. An article can be factually true but written in a tabloid style
   (triggering a "fake" prediction), or factually false but written in dry newswire
   prose (triggering a "real" prediction).

2. **Training data bias.** The model was trained on a specific dataset
   (Bisaillon Kaggle dataset, ~2015–2018). It may not generalize well to newer
   writing styles, different news domains, or articles from non-US sources.

3. **Can be fooled.** A skilled writer who deliberately mimics neutral, attribution-
   heavy prose can produce fabricated content that the model classifies as real.
   Conversely, opinion journalism and satire written in an exaggerated style may be
   misclassified as fake.

4. **Language limitation.** The model was trained on English text only.
   Non-English inputs will receive a warning and unreliable results.

5. **No temporal awareness.** The model has no concept of current events. A
   genuinely newsworthy but unusual-sounding story may be penalized for its
   unconventional style.

6. **Not for high-stakes decisions.** Do not use this tool to make editorial,
   legal, or moderation decisions without independent human verification of sources.

---

## Model Details

| Component | Choice | Rationale |
|-----------|--------|-----------|
| Vectorizer | TF-IDF (unigrams + bigrams, max 100k features) | Captures phrase patterns; sublinear TF prevents very common words from dominating |
| Classifier | Logistic Regression (L2, C=1.0) | Interpretable coefficients enable feature attribution; well-regularized for high-dimensional sparse features |
| Split | 80/20 stratified, seed=42 | Reproducible; preserves class balance |
| Interpretability | LR coefficient × TF-IDF value | Shows which words in the *actual document* drove the prediction |

---

## Tech Stack

| Layer | Technology |
|-------|------------|
| Backend API | Python 3.11 + FastAPI |
| ML | scikit-learn (TF-IDF + Logistic Regression) |
| Database | SQLite via SQLAlchemy |
| Frontend | React 18 + Vite 5 + Tailwind CSS 3 |
| Validation | Pydantic v2 |
| Model persistence | joblib |
| Tests | pytest |
