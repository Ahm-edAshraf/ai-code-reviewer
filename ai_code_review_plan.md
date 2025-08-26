# Plan: AI-Powered Code Review Assistant

## Objective
Build an AI-powered code review assistant using Python (Flask), the Gemini API (for LLM-based code analysis), and GitHub Webhooks. The assistant will:

- Automatically analyze pull requests (PRs) on GitHub
- Generate AI-powered suggestions and improvement comments
- Post the suggestions as review comments directly on the PR

---

## Tech Stack

- **Backend Framework:** Python + Flask
- **AI Integration:** Gemini API (Google's LLM)
- **Source Control:** GitHub
- **Triggers:** GitHub Webhooks (PR events)
- **Auth & Security:** GitHub App with Webhook secret + Gemini API Key
- **Deployment:** Render / Railway / Vercel Serverless (Flask-compatible)

---

## Features

### Core
- [x] Receive and validate GitHub PR webhook events
- [x] Identify modified files and code diffs
- [x] Send diffs to Gemini API for analysis
- [x] Format Gemini's response into actionable feedback
- [x] Post AI-generated comments directly to the PR

### Optional/Nice-to-Have
- [ ] Dashboard to view past PR reviews and feedback history
- [ ] Customize Gemini prompt templates per language (Python, JS, etc.)
- [ ] Highlight security risks, code smells, and performance bottlenecks
- [ ] OAuth-based login and multi-repo access management
- [ ] Auto-label PRs based on review status or sentiment

---

## Architecture Overview

1. **GitHub PR Created/Updated**
   - Webhook fires
   - Flask receives webhook payload

2. **Fetch PR Diff & Files**
   - Use GitHub API to get the diff or list of changed files
   - Clone or fetch patch data only

3. **Pass to Gemini API**
   - Prompt Gemini with diff and ask for improvement suggestions
   - Chunk large diffs if necessary

4. **Parse and Format AI Output**
   - Convert Gemini's output to GitHub PR comment format

5. **Post Review Comments**
   - Use GitHub Review API to comment on relevant lines or add a review summary

---

## Gemini Prompt Template (Example)
```
You are a senior software engineer reviewing the following code diff:
<DIFF>

Please identify any issues, suggest improvements, and summarize code quality, performance, readability, and potential bugs. Format response with clear bullet points.
```

---

## Folder Structure
```
project-root/
├── app.py                # Flask entry point
├── github_webhook.py     # Handles incoming GitHub events
├── gemini_client.py      # Handles Gemini API communication
├── reviewer.py           # Core logic: diff analysis, prompt formatting
├── github_client.py      # GitHub API interactions (comments, PRs, etc.)
├── utils.py              # Misc utils (diff cleaner, chunker, etc.)
├── config.py             # API keys, secrets
├── templates/            # Optional: dashboard HTML (if added)
└── requirements.txt
```

---

## Endpoints

- `POST /webhook` - Receives GitHub webhook payload
- `GET /health` - Healthcheck for deployment

---

## Gemini API Integration
- Authenticate using API key
- Chunk diffs > 16k tokens
- Retry on timeout or empty response

---

## GitHub App Setup
- Register GitHub App
- Set Webhook URL to `/webhook`
- Subscribe to:
  - `pull_request`
  - `pull_request_review_comment`
- Store secret & verify signature in Flask
- Use App token to authenticate when commenting

---

## Deployment
- Flask-compatible PaaS (e.g. Render, Railway)
- Set env vars: `GITHUB_APP_SECRET`, `GITHUB_APP_ID`, `GITHUB_PRIVATE_KEY`, `GEMINI_API_KEY`
- Optional: Dockerfile for containerized deployment

---

## Milestones

### Phase 1: Core Infrastructure
1. [ ] Set up Flask server with webhook endpoint
2. [ ] Register GitHub App and link to webhook route
3. [ ] Build GitHub API integration to fetch PR diffs

### Phase 2: AI Integration
4. [ ] Integrate Gemini API and craft code review prompts
5. [ ] Parse Gemini responses and format suggestions
6. [ ] Post comments to PR via GitHub API

### Phase 3: Testing & QA
7. [ ] Test PR flow on sample repositories
8. [ ] Add error handling, retries, and logging
9. [ ] Implement unit tests for core functions

### Phase 4: Extras
10. [ ] Add basic dashboard for review history
11. [ ] Implement multi-language support and config templates
12. [ ] Deploy to public endpoint and secure with secrets

---

## Testing
- Use ngrok for local testing with GitHub webhook
- Write unit tests for:
  - PR payload parsing
  - Diff chunking
  - Gemini prompt/result handling
  - Comment formatting

---

## Future Enhancements
- Multilingual support (Python, JS, Java, etc.)
- Inline suggestions
- Comment filtering/classification (style, logic, perf)
- Learning loop: allow maintainers to thumbs-up/down AI reviews

