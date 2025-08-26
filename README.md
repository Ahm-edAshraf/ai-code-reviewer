# 🤖 AI-Powered Code Review Assistant

An intelligent code review assistant that automatically analyzes pull requests using Google's Gemini AI and provides detailed, actionable feedback directly on GitHub.

## ✨ Features

- **🔍 Intelligent Code Analysis**: Uses Google Gemini AI to analyze code changes for bugs, security issues, performance problems, and style violations
- **📝 Structured Reviews**: Provides categorized feedback with severity levels (Critical, High, Medium, Low)
- **🚀 Automatic Integration**: Works seamlessly with GitHub webhooks - no manual intervention required
- **💬 Professional Comments**: Posts well-formatted review comments directly on pull requests
- **🎯 Multi-language Support**: Analyzes code in Python, JavaScript, Java, Go, and many other languages
- **⚡ Fast & Reliable**: Handles large PRs efficiently with smart diff chunking
- **🔒 Secure**: Uses GitHub App authentication with proper security practices

## 🚀 Quick Start

### Prerequisites

- Python 3.9+
- GitHub repository with admin access
- Google AI Studio API key
- ngrok (for local development)

### 1. Clone and Setup

```bash
git clone https://github.com/Ahm-edAshraf/ai-code-reviewer.git
cd ai-code-reviewer
pip install -r requirements.txt
```

### 2. Configuration

1. **Get Gemini API Key**:
   - Visit [Google AI Studio](https://aistudio.google.com/app/apikey)
   - Create an API key

2. **Create GitHub App**:
   - Go to GitHub Settings → Developer settings → GitHub Apps
   - Click "New GitHub App"
   - Fill in the details:
     - **Name**: Your app name
     - **Webhook URL**: `https://your-domain.com/webhook`
     - **Webhook Secret**: Generate a secure secret
   - **Permissions**:
     - Contents: Read
     - Issues: Write
     - Metadata: Read
     - Pull requests: Write
   - **Subscribe to events**: Pull request
   - Create the app and generate a private key

3. **Environment Variables**:
   ```bash
   cp .env.example .env
   # Edit .env with your values:
   GITHUB_APP_ID=your_app_id
   GITHUB_PRIVATE_KEY="-----BEGIN RSA PRIVATE KEY-----..."
   GITHUB_WEBHOOK_SECRET=your_webhook_secret
   GEMINI_API_KEY=your_gemini_api_key
   ```

### 3. Install GitHub App

- Go to your GitHub App settings
- Click "Install App"
- Select repositories where you want AI reviews

### 4. Run the Server

```bash
python app.py
```

For local development with GitHub webhooks:
```bash
ngrok http 5000
# Update your GitHub App webhook URL to: https://your-ngrok-url.ngrok.io/webhook
```

## 📋 How It Works

1. **Webhook Trigger**: GitHub sends a webhook when a PR is created/updated
2. **Code Analysis**: The system fetches PR files and sends them to Gemini AI
3. **Review Generation**: AI analyzes the code and generates structured feedback
4. **Comment Posting**: A professional review comment is posted directly on the PR

## 🔧 API Endpoints

- `POST /webhook` - GitHub webhook endpoint
- `GET /health` - Health check endpoint
- `GET /` - Application info

## 📊 Example Review Output

The AI generates comprehensive reviews with:

### 📋 Summary
Brief overview of the code changes and overall quality assessment.

### ✅ Positive Aspects
- Clean, readable code structure
- Good use of error handling
- Proper documentation

### 📝 Review Comments

#### Security
🔴 **CRITICAL**: Potential SQL injection vulnerability in user input handling
💡 **Suggestion**: Use parameterized queries instead of string concatenation

#### Performance  
🟡 **MEDIUM**: Inefficient loop could be optimized
💡 **Suggestion**: Consider using list comprehension for better performance

#### Style
🔵 **LOW**: Variable naming could be more descriptive
💡 **Suggestion**: Use meaningful variable names like `user_count` instead of `uc`

### 🔧 Recommendations
- Add unit tests for new functionality
- Consider adding type hints for better code documentation
- Review error handling in edge cases

## 🏗️ Architecture

```
├── app.py                 # Flask application entry point
├── github_webhook.py      # Webhook event handling
├── github_client.py       # GitHub API integration
├── gemini_client.py       # Gemini AI integration
├── reviewer.py            # Core review logic
├── utils.py              # Utility functions
├── config.py             # Configuration management
└── templates/            # HTML templates (future dashboard)
```

## 🔒 Security

- **Webhook Verification**: All GitHub webhooks are cryptographically verified
- **Secure Authentication**: Uses GitHub App JWT authentication
- **Environment Variables**: Sensitive data stored in environment variables
- **Input Validation**: All inputs are validated and sanitized

## 🚀 Deployment

### Production Deployment

1. **Environment Setup**:
   ```bash
   export GITHUB_APP_ID=your_app_id
   export GITHUB_PRIVATE_KEY="your_private_key"
   export GITHUB_WEBHOOK_SECRET=your_webhook_secret
   export GEMINI_API_KEY=your_gemini_api_key
   export DEBUG=False
   ```

2. **Using Gunicorn**:
   ```bash
   gunicorn --bind 0.0.0.0:5000 app:app
   ```

3. **Platform Deployment**:
   - **Render**: Connect GitHub repo and deploy
   - **Railway**: One-click deployment from GitHub
   - **Heroku**: Use the included Procfile
   - **Docker**: Dockerfile included for containerized deployment

### Docker Deployment

```bash
docker build -t ai-code-reviewer .
docker run -p 5000:5000 --env-file .env ai-code-reviewer
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [Google Gemini AI](https://ai.google.dev/) for powerful code analysis
- [GitHub API](https://docs.github.com/en/rest) for seamless integration
- [Flask](https://flask.palletsprojects.com/) for the web framework

## 📞 Support

If you encounter any issues or have questions:

1. Check the [Issues](https://github.com/Ahm-edAshraf/ai-code-reviewer/issues) page
2. Create a new issue with detailed information
3. Include logs and error messages for faster resolution

## 🎯 Roadmap

- [ ] Dashboard for review history and analytics
- [ ] Custom prompt templates per programming language
- [ ] Integration with more AI models (GPT-4, Claude)
- [ ] Slack/Discord notifications
- [ ] Review sentiment analysis
- [ ] Multi-repository management

---

**Made with ❤️ by [Ahmed Ashraf](https://github.com/Ahm-edAshraf)**