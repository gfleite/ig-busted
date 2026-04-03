# ig-busted

A tool that tells you which Instagram accounts you follow but who don't follow you back.

Upload your Instagram data exports and get back a clean list of non-reciprocal follows.

---

## Project structure

```
ig-busted/
├── backend/               # Python / Flask API  ← you are here
│   ├── app.py             # Flask application & route definitions
│   ├── requirements.txt   # Python dependencies
│   ├── .env.example       # Environment variable template
│   ├── services/
│   │   └── ig_parser.py   # Core parsing & comparison logic
│   └── tests/
│       └── test_ig_parser.py
└── frontend/              # React app (not yet built)
```

---

## How Instagram exports work

When you request your data from Instagram (*Settings → Your activity → Download your information*), you receive a ZIP archive. Inside it, under `connections/followers_and_following/`, you will find two JSON files:

| File | Shape | Description |
|------|-------|-------------|
| `followers_1.json` | Raw JSON array | Every account that follows you |
| `following.json` | JSON object with key `relationships_following` | Every account you follow |

Both files share the same internal schema for each entry:

```json
{
  "title": "",
  "string_list_data": [
    {
      "href": "https://www.instagram.com/someuser",
      "value": "someuser",
      "timestamp": 1700000000
    }
  ]
}
```

The `value` field inside `string_list_data` is the username. Everything else is ignored.

---

## Backend

### Design decisions

| Decision | Rationale |
|----------|-----------|
| **Flask** over FastAPI | Simpler setup; no async complexity needed for this use-case |
| **Stateless API** | Files are processed in memory; nothing is persisted on the server. The response contains all the data the frontend needs |
| **Multipart upload** | The frontend sends both files in a single `POST /api/analyze` request using `multipart/form-data` |
| **Set arithmetic** | `following − followers` is the exact operation needed. Sets eliminate duplicates and make the diff O(n) |
| **Auto-detect JSON shape** | The parser tries the given key first, then falls back to scanning dict values for a list. This makes it resilient if Instagram changes the file layout slightly |

### API

#### `GET /health`

Simple liveness check.

**Response**
```json
{ "status": "ok" }
```

---

#### `POST /api/analyze`

Accepts two Instagram JSON export files and returns the comparison result.

**Request** — `multipart/form-data`

| Field | Type | Description |
|-------|------|-------------|
| `followers` | File | Your `followers_1.json` export |
| `following` | File | Your `following.json` export |

**Success response — 200**
```json
{
  "followers_count": 312,
  "following_count": 400,
  "not_following_back_count": 88,
  "not_following_back": [
    "account_a",
    "account_b",
    "..."
  ]
}
```

`not_following_back` is always sorted alphabetically.

**Error responses**

| Status | Cause |
|--------|-------|
| 400 | One or both files are missing from the request |
| 422 | The JSON structure is not recognised / file is malformed |

Error body:
```json
{ "error": "Human-readable description" }
```

---

### Core logic (`services/ig_parser.py`)

The service layer is intentionally decoupled from Flask so it can be tested without spinning up a server.

#### `extract_usernames(file_source, key=None) → list[str]`

Reads a file-like object or path string and returns a flat list of usernames.

1. Loads the JSON.
2. **Unwraps the root**: if the root is a list, uses it directly; if it is a dict, looks for the provided `key` first, then falls back to the first value that is a list.
3. **Collects values**: iterates every item → every `string_list_data` entry → extracts `value`, strips whitespace, skips blanks.

#### `find_not_following_back(followers, following) → set[str]`

Pure set subtraction:

```python
return set(following) - set(followers)
```

Duplicates in either input are automatically collapsed before the comparison.

---

### Running locally

```bash
cd backend

# 1. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Copy environment variables
cp .env.example .env

# 4. Start the server
flask run
# → http://127.0.0.1:5000
```

### Running tests

```bash
cd backend
pytest tests/ -v
```

### Manual test with curl

```bash
curl -X POST http://localhost:5000/api/analyze \
  -F "followers=@/path/to/followers_1.json" \
  -F "following=@/path/to/following.json"
```

---

## Frontend (planned)

The React frontend will:

1. Present a two-file upload form.
2. `POST` both files to `/api/analyze`.
3. Display the returned `not_following_back` list in a searchable, sortable table.
4. Offer a one-click export to `.txt`.

---

## Roadmap

- [ ] React frontend
- [ ] Support paginated exports (`followers_1.json`, `followers_2.json`, …)
- [ ] Rate-limit the `/api/analyze` endpoint
- [ ] Docker Compose file for one-command startup
