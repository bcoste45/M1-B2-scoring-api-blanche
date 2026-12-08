# M1-B2 — Packager le modèle Pyrenex et l'exposer en API conteneurisée


## Schéma d'architecture Mermaid
```mermaid
---

---
flowchart LR

    
    subgraph DOCKER["Réseau Docker<br> Container pyrenex-api, port 8000"]
        API["API<br>FastAPI + predict"]
        SWAGGER["Swagger"]
    end
    SWAGGER --> |"/predict "| API
    
    subgraph VD["Volumes Docker"]
        MODELS[("models <br> "Modèle pyrenex_risk_v2 <br>joblib + json"")]
        LOGS[("logs <br> api.log")]
    end

    API --> MODELS
    API --> LOGS
    MODELS --> |"joblib.load()"| API

    API --> |"healthcheck"| API
    

    User(["Utilisateur"])

    User --> |"http://localhost:8000/docs Swagger "| SWAGGER
    User --> |" POST http://localhost:8000/predict "| API
```
---

## Structure du repo

```
M1-B2-scoring-api-<prenom>/
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI app + lifespan + routes
│   ├── schemas.py               # Pydantic schemas (LoanApplication, Prediction)
│   └── middleware.py            # LoggingMiddleware Loguru
├── tests/
│   ├── __init__.py
│   ├── conftest.py              # fixtures pytest (client + valid_payload)
│   ├── test_model_contract.py   # test 0 : valide le .joblib avant l'API
│   └── test_api.py              # tests routes /health, /info, /predict
├── models/                      
│   └── .gitkeep
│   └── pyrenex_risk_v2.joblib
│   └── pyrenex_risk_v2.json
├── logs/                        # logs rotatifs (ignorés par Git)
│   └── .gitkeep
│   └── api.log
├── ressources/                  
├── Dockerfile                   
├── .dockerignore
├── .gitignore
├── requirements.txt
└── README.md                    
```


---

Dans le README du repo, au-dessus de « Preuves » : 
un schéma Mermaid (client, API, modèle) ; 
« Démarrage » en 3 commandes maximum (docker build, docker run, curl /health) ; 
un exemple curl /predict complet ; 
« Versionning » (retrouver la version du modèle depuis /info et le tag git) ; 
« Préparation M5 » en 5 lignes. 
Pose le tag git v0.1.0-api sur le commit final.


## Démarrage

```bash

# 1. Environnement virtuel (Python 3.11)
#python -m venv .venv && source .venv/bin/activate     # Linux/macOS
 .venv\Scripts\activate                              # Windows

# 2. Dépendances
pip install -r requirements.txt
#    Option uv : `uv venv` n'embarque PAS pip, il faut donc `uv pip` :
# uv venv --python 3.11 && source .venv/bin/activate
# uv pip install -r requirements.txt

#Construction de l'image Docker
docker build -t pyrenex-risk-api:v0.1.0 .  
#Lancement
docker run -d -p 8000:8000 --name pyrenex-api pyrenex-risk-api:v0.1.0                                           
#Test health
curl -X 'GET' 'http://localhost:8000/health' -H 'accept: */*'
```

---

## Première vérification : le test de contrat

```bash
pytest tests/test_model_contract.py -v
```

```bash
collected 1 item                                                                                                        

tests/test_model_contract.py::test_model_contract PASSED                                                          [100%]

================================================== 1 passed in 5.37s ===================================================

```


---

## Exemple curl /predict
```bash 
curl -X 'POST' 'http://localhost:8000/predict' -H 'accept: */*' -H 'Content-Type: application/json' \
  -d '{
  "loan_amnt": 500,
  "term": "36 months",
  "int_rate": 50,
  "installment": 2000,
  "grade": "F",
  "emp_length": "string",
  "home_ownership": "MORTGAGE",
  "annual_inc": 10000,
  "verification_status": "Not Verified",
  "purpose": "string",
  "dti": 50,
  "delinq_2yrs": 10,
  "fico_range_low": 1000,
  "revol_util": 100
}'
```

Réponse :
```json
{
  "prediction": 1,
  "probability": 0.6865,
  "model_version": "v2.0.0",
  "request_id": "3e849ae5-c361-469e-aabc-b94112087c20"
}
```

## Versionning

```bash
curl -X 'GET' 'http://localhost:8000/info' -H 'accept: */*'
```
Réponse :
```json
{
  "model_name": "pyrenex_risk_v2",
  "model_version": "v2.0.0",
  "created_at": "2026-12-02T07:57:26.954493+00:00",
  "sklearn_version": "1.5.1",
  "dataset_sha256": "1a7e6c440473b95e0b1e294f8d536212f0ff0e5e79e1f112654abb768b0cbf7f",
  "metrics_holdout": {
    "f1_macro": 0.6106,
    "f1_default": 0.4349,
    "roc_auc": 0.7346,
    "recall_default": 0.6491,
    "confusion_matrix": [
      [
        3423,
        1474
      ],
      [
        387,
        716
      ]
    ]
  },
  "api_version": "0.1.0"
}
```
Model_version = v2.0.0


## Preuves (à la place d'une démo)

### 1. Sortie de `pytest -v`

Local :
```text
collected 6 items                                                                                                       

tests/test_model_contract.py::test_model_contract PASSED                                                          [ 16%]
tests/test_api.py::test_health_returns_ok PASSED                                                                  [ 33%]
tests/test_api.py::test_predict_valid_payload PASSED                                                              [ 50%]
tests/test_api.py::test_predict_missing_field_returns_422 PASSED                                                  [ 66%]
tests/test_api.py::test_predict_wrong_type_field_422 PASSED                                                       [ 83%]
tests/test_api.py::test_info_ok PASSED                                                                            [100%]

================================================== 6 passed in 1.85s ===================================================

```

Container Docker :
```bash
docker run --rm -v "${PWD}/tests:/home/appuser/app/tests" pyrenex-risk-api:v0.1.0 pytest -v -p no:cacheprovider 
```

```text
collecting ... collected 6 items

tests/test_model_contract.py::test_model_contract PASSED                 [ 16%]
tests/test_api.py::test_health_returns_ok PASSED                         [ 33%]
tests/test_api.py::test_predict_valid_payload PASSED                     [ 50%]
tests/test_api.py::test_predict_missing_field_returns_422 PASSED         [ 66%]
tests/test_api.py::test_predict_wrong_type_field_422 PASSED              [ 83%]
tests/test_api.py::test_info_ok PASSED                                   [100%]

============================== 6 passed in 1.02s ===============================
```

### 2. Un `curl` sur `/predict` avec sa réponse

```bash
curl -X 'POST' \
  'http://localhost:8000/predict' \
  -H 'accept: */*' \
  -H 'Content-Type: application/json' \
  -d '{
  "loan_amnt": 500,
  "term": "36 months",
  "int_rate": 50,
  "installment": 2000,
  "grade": "F",
  "emp_length": "string",
  "home_ownership": "MORTGAGE",
  "annual_inc": 10000,
  "verification_status": "Not Verified",
  "purpose": "string",
  "dti": 50,
  "delinq_2yrs": 10,
  "fico_range_low": 1000,
  "revol_util": 100
}' 

```
Réponse:
```json
{
  "prediction": 1,
  "probability": 0.6865,
  "model_version": "v2.0.0",
  "request_id": "3e849ae5-c361-469e-aabc-b94112087c20"
}
```

### 3. Extrait de `logs/api.log` (5 à 10 lignes)

```bash
tail -n 8 logs/api.log 
```
```
{"text": "2026-12-08 14:08:53.812 | INFO     | app.main:lifespan:65 - Model released\n", "record": {"elapsed": {"repr": "0:00:02.570953", "seconds": 2.570953}, "exception": null, "extra": {}, "file": {"name": "main.py", "path": "C:\\Users\\bcoste\\Documents\\Formations\\IA_Simplon\\M1\\M1-B2-scoring-api-blanche\\app\\main.py"}, "function": "lifespan", "level": {"icon": "ℹ️", "name": "INFO", "no": 20}, "line": 65, "message": "Model released", "module": "main", "name": "app.main", "process": {"id": 30216, "name": "MainProcess"}, "thread": {"id": 37220, "name": "Thread-35 (run_blocking_portal)"}, "time": {"repr": "2026-12-08 14:08:53.812419+01:00", "timestamp": 1796735333.812419}}}
{"text": "2026-12-08 14:28:12.847 | INFO     | app.main:lifespan:58 - Model loaded: pyrenex_risk_v2 v2.0.0\n", "record": {"elapsed": {"repr": "0:00:01.789849", "seconds": 1.789849}, "exception": null, "extra": {"name": "pyrenex_risk_v2", "version": "v2.0.0"}, "file": {"name": "main.py", "path": "C:\\Users\\bcoste\\Documents\\Formations\\IA_Simplon\\M1\\M1-B2-scoring-api-blanche\\app\\main.py"}, "function": "lifespan", "level": {"icon": "ℹ️", "name": "INFO", "no": 20}, "line": 58, "message": "Model loaded: pyrenex_risk_v2 v2.0.0", "module": "main", "name": "app.main", "process": {"id": 19704, "name": "MainProcess"}, "thread": {"id": 18408, "name": "Thread-35 (run_blocking_portal)"}, "time": {"repr": "2026-12-08 14:28:12.847463+01:00", "timestamp": 1796736492.847463}}}
{"text": "2026-12-08 14:28:12.850 | INFO     | app.middleware:dispatch:39 - GET /health 200 0.5ms\n", "record": {"elapsed": {"repr": "0:00:01.792848", "seconds": 1.792848}, "exception": null, "extra": {"request_id": "79d7e050-1b2e-42b8-85de-69767c0497e6", "method": "GET", "path": "/health", "status": 200, "latency_ms": 0.5}, "file": {"name": "middleware.py", "path": "C:\\Users\\bcoste\\Documents\\Formations\\IA_Simplon\\M1\\M1-B2-scoring-api-blanche\\app\\middleware.py"}, "function": "dispatch", "level": {"icon": "ℹ️", "name": "INFO", "no": 20}, "line": 39, "message": "GET /health 200 0.5ms", "module": "middleware", "name": "app.middleware", "process": {"id": 19704, "name": "MainProcess"}, "thread": {"id": 18408, "name": "Thread-35 (run_blocking_portal)"}, "time": {"repr": "2026-12-08 14:28:12.850462+01:00", "timestamp": 1796736492.850462}}}
{"text": "2026-12-08 14:28:12.912 | INFO     | app.middleware:dispatch:39 - POST /predict 200 57.98ms\n", "record": {"elapsed": {"repr": "0:00:01.854572", "seconds": 1.854572}, "exception": null, "extra": {"request_id": "59cfe0f5-29db-492e-a6a4-e528c2b723bf", "method": "POST", "path": "/predict", "status": 200, "latency_ms": 57.98}, "file": {"name": "middleware.py", "path": "C:\\Users\\bcoste\\Documents\\Formations\\IA_Simplon\\M1\\M1-B2-scoring-api-blanche\\app\\middleware.py"}, "function": "dispatch", "level": {"icon": "ℹ️", "name": "INFO", "no": 20}, "line": 39, "message": "POST /predict 200 57.98ms", "module": "middleware", "name": "app.middleware", "process": {"id": 19704, "name": "MainProcess"}, "thread": {"id": 18408, "name": "Thread-35 (run_blocking_portal)"}, "time": {"repr": "2026-12-08 14:28:12.912186+01:00", "timestamp": 1796736492.912186}}}
{"text": "2026-12-08 14:28:12.919 | WARNING  | app.middleware:dispatch:39 - POST /predict 422 1.09ms\n", "record": {"elapsed": {"repr": "0:00:01.861393", "seconds": 1.861393}, "exception": null, "extra": {"request_id": "adc154b5-8e67-406b-b33b-3402e7bb9681", "method": "POST", "path": "/predict", "status": 422, "latency_ms": 1.09}, "file": {"name": "middleware.py", "path": "C:\\Users\\bcoste\\Documents\\Formations\\IA_Simplon\\M1\\M1-B2-scoring-api-blanche\\app\\middleware.py"}, "function": "dispatch", "level": {"icon": "⚠️", "name": "WARNING", "no": 30}, "line": 39, "message": "POST /predict 422 1.09ms", "module": "middleware", "name": "app.middleware", "process": {"id": 19704, "name": "MainProcess"}, "thread": {"id": 18408, "name": "Thread-35 (run_blocking_portal)"}, "time": {"repr": "2026-12-08 14:28:12.919007+01:00", "timestamp": 1796736492.919007}}}
{"text": "2026-12-08 14:28:12.923 | WARNING  | app.middleware:dispatch:39 - POST /predict 422 0.71ms\n", "record": {"elapsed": {"repr": "0:00:01.866176", "seconds": 1.866176}, "exception": null, "extra": {"request_id": "79dda3b3-5eae-4bbd-aa74-6b116dd76cb7", "method": "POST", "path": "/predict", "status": 422, "latency_ms": 0.71}, "file": {"name": "middleware.py", "path": "C:\\Users\\bcoste\\Documents\\Formations\\IA_Simplon\\M1\\M1-B2-scoring-api-blanche\\app\\middleware.py"}, "function": "dispatch", "level": {"icon": "⚠️", "name": "WARNING", "no": 30}, "line": 39, "message": "POST /predict 422 0.71ms", "module": "middleware", "name": "app.middleware", "process": {"id": 19704, "name": "MainProcess"}, "thread": {"id": 18408, "name": "Thread-35 (run_blocking_portal)"}, "time": {"repr": "2026-12-08 14:28:12.923790+01:00", "timestamp": 1796736492.92379}}}
{"text": "2026-12-08 14:28:12.928 | INFO     | app.middleware:dispatch:39 - GET /info 200 0.64ms\n", "record": {"elapsed": {"repr": "0:00:01.870446", "seconds": 1.870446}, "exception": null, "extra": {"request_id": "8244305a-e425-4704-8118-8ae3a7e5ac6e", "method": "GET", "path": "/info", "status": 200, "latency_ms": 0.64}, "file": {"name": "middleware.py", "path": "C:\\Users\\bcoste\\Documents\\Formations\\IA_Simplon\\M1\\M1-B2-scoring-api-blanche\\app\\middleware.py"}, "function": "dispatch", "level": {"icon": "ℹ️", "name": "INFO", "no": 20}, "line": 39, "message": "GET /info 200 0.64ms", "module": "middleware", "name": "app.middleware", "process": {"id": 19704, "name": "MainProcess"}, "thread": {"id": 18408, "name": "Thread-35 (run_blocking_portal)"}, "time": {"repr": "2026-12-08 14:28:12.928060+01:00", "timestamp": 1796736492.92806}}}
{"text": "2026-12-08 14:28:12.932 | INFO     | app.main:lifespan:65 - Model released\n", "record": {"elapsed": {"repr": "0:00:01.874757", "seconds": 1.874757}, "exception": null, "extra": {}, "file": {"name": "main.py", "path": "C:\\Users\\bcoste\\Documents\\Formations\\IA_Simplon\\M1\\M1-B2-scoring-api-blanche\\app\\main.py"}, "function": "lifespan", "level": {"icon": "ℹ️", "name": "INFO", "no": 20}, "line": 65, "message": "Model released", "module": "main", "name": "app.main", "process": {"id": 19704, "name": "MainProcess"}, "thread": {"id": 18408, "name": "Thread-35 (run_blocking_portal)"}, "time": {"repr": "2026-12-08 14:28:12.932371+01:00", "timestamp": 1796736492.932371}}}
```

---

