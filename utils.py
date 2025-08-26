import re
import hashlib
import hmac
import logging
from typing import List, Dict, Any, Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def verify_github_signature(payload_body: bytes, secret: str, signature_header: str) -> bool:
    """
    Verify GitHub webhook signature to ensure the request is authentic.
    
    Args:
        payload_body: The raw request body as bytes
        secret: The webhook secret configured in GitHub App
        signature_header: The X-Hub-Signature-256 header value
    
    Returns:
        bool: True if signature is valid, False otherwise
    """
    if not signature_header:
        logger.warning("No signature header provided")
        return False
    
    # Extract the signature from the header (format: sha256=<signature>)
    try:
        hash_algorithm, signature = signature_header.split('=', 1)
        if hash_algorithm != 'sha256':
            logger.warning(f"Unsupported hash algorithm: {hash_algorithm}")
            return False
    except ValueError:
        logger.warning("Invalid signature header format")
        return False
    
    # Generate expected signature
    expected_signature = hmac.new(
        secret.encode('utf-8'),
        payload_body,
        hashlib.sha256
    ).hexdigest()
    
    # Compare signatures using constant-time comparison
    return hmac.compare_digest(signature, expected_signature)

def clean_diff(diff_text: str) -> str:
    """
    Clean and prepare diff text for AI analysis.
    
    Args:
        diff_text: Raw diff text from GitHub API
    
    Returns:
        str: Cleaned diff text suitable for AI analysis
    """
    if not diff_text:
        return ""
    
    # Remove binary file markers
    diff_text = re.sub(r'Binary files? .* differ\n?', '', diff_text)
    
    # Remove excessive whitespace
    diff_text = re.sub(r'\n{3,}', '\n\n', diff_text)
    
    # Remove git metadata that's not useful for review
    lines = diff_text.split('\n')
    cleaned_lines = []
    
    for line in lines:
        # Keep diff headers, file names, and actual code changes
        if (line.startswith('@@') or 
            line.startswith('+++') or 
            line.startswith('---') or
            line.startswith('+') or 
            line.startswith('-') or
            line.startswith(' ') or
            line.startswith('diff --git')):
            cleaned_lines.append(line)
    
    return '\n'.join(cleaned_lines).strip()

def chunk_diff(diff_text: str, max_tokens: int = 15000) -> List[str]:
    """
    Chunk large diffs into smaller pieces for AI processing.
    
    Args:
        diff_text: The diff text to chunk
        max_tokens: Maximum tokens per chunk (approximate)
    
    Returns:
        List[str]: List of diff chunks
    """
    # Rough estimation: 1 token ≈ 4 characters
    max_chars = max_tokens * 4
    
    if len(diff_text) <= max_chars:
        return [diff_text]
    
    chunks = []
    lines = diff_text.split('\n')
    current_chunk = []
    current_size = 0
    
    for line in lines:
        line_size = len(line) + 1  # +1 for newline
        
        # If adding this line would exceed the limit, start a new chunk
        if current_size + line_size > max_chars and current_chunk:
            chunks.append('\n'.join(current_chunk))
            current_chunk = [line]
            current_size = line_size
        else:
            current_chunk.append(line)
            current_size += line_size
    
    # Add the last chunk if it has content
    if current_chunk:
        chunks.append('\n'.join(current_chunk))
    
    logger.info(f"Split diff into {len(chunks)} chunks")
    return chunks

def extract_file_info(files_data: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    """
    Extract relevant file information from GitHub API response.
    
    Args:
        files_data: List of file objects from GitHub API
    
    Returns:
        List[Dict]: Simplified file information for processing
    """
    extracted_files = []
    
    for file_data in files_data:
        file_info = {
            'filename': file_data.get('filename', ''),
            'status': file_data.get('status', ''),  # added, modified, deleted
            'additions': file_data.get('additions', 0),
            'deletions': file_data.get('deletions', 0),
            'changes': file_data.get('changes', 0),
            'patch': file_data.get('patch', ''),
            'language': detect_language(file_data.get('filename', ''))
        }
        extracted_files.append(file_info)
    
    return extracted_files

def detect_language(filename: str) -> str:
    """
    Detect programming language from filename extension.
    
    Args:
        filename: The filename to analyze
    
    Returns:
        str: Detected language or 'unknown'
    """
    if not filename:
        return 'unknown'
    
    extension_map = {
        '.py': 'python',
        '.js': 'javascript',
        '.ts': 'typescript',
        '.jsx': 'javascript',
        '.tsx': 'typescript',
        '.java': 'java',
        '.go': 'go',
        '.rs': 'rust',
        '.cpp': 'cpp',
        '.c': 'c',
        '.cs': 'csharp',
        '.php': 'php',
        '.rb': 'ruby',
        '.swift': 'swift',
        '.kt': 'kotlin',
        '.scala': 'scala',
        '.sh': 'bash',
        '.sql': 'sql',
        '.html': 'html',
        '.css': 'css',
        '.scss': 'scss',
        '.less': 'less',
        '.vue': 'vue',
        '.svelte': 'svelte',
        '.yaml': 'yaml',
        '.yml': 'yaml',
        '.json': 'json',
        '.xml': 'xml',
        '.md': 'markdown',
        '.dockerfile': 'dockerfile',
        '.tf': 'terraform'
    }
    
    # Get file extension
    _, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
    ext = f'.{ext.lower()}'
    
    # Handle special cases
    if filename.lower() == 'dockerfile':
        return 'dockerfile'
    if filename.lower().startswith('docker'):
        return 'dockerfile'
    
    return extension_map.get(ext, 'unknown')

def format_ai_response_for_github(ai_response: str, file_info: Optional[Dict] = None) -> str:
    """
    Format AI response for posting as GitHub PR comment.
    
    Args:
        ai_response: Raw response from AI
        file_info: Optional file information for context
    
    Returns:
        str: Formatted comment for GitHub
    """
    if not ai_response:
        return "No feedback generated."
    
    # Add header
    comment = "## 🤖 AI Code Review\n\n"
    
    if file_info:
        comment += f"**File:** `{file_info.get('filename', 'unknown')}`\n"
        comment += f"**Language:** {file_info.get('language', 'unknown')}\n"
        comment += f"**Changes:** +{file_info.get('additions', 0)}/-{file_info.get('deletions', 0)}\n\n"
    
    # Add AI feedback
    comment += ai_response
    
    # Add footer
    comment += "\n\n---\n*This review was generated automatically by AI. Please review the suggestions carefully.*"
    
    return comment

def is_reviewable_file(filename: str) -> bool:
    """
    Check if a file should be reviewed by AI.
    
    Args:
        filename: The filename to check
    
    Returns:
        bool: True if file should be reviewed
    """
    if not filename:
        return False
    
    # Skip binary files and common non-code files
    skip_extensions = {
        '.png', '.jpg', '.jpeg', '.gif', '.svg', '.ico', '.pdf',
        '.zip', '.tar', '.gz', '.rar', '.7z',
        '.exe', '.dll', '.so', '.dylib',
        '.lock', '.log', '.tmp', '.cache',
        '.min.js', '.min.css',
        '.woff', '.woff2', '.ttf', '.eot'
    }
    
    # Skip common directories and files
    skip_patterns = [
        'node_modules/', 'vendor/', '.git/', 'dist/', 'build/',
        'coverage/', '.coverage', '__pycache__/', '.pytest_cache/',
        '.venv/', 'venv/', '.env', '.DS_Store', 'thumbs.db'
    ]
    
    filename_lower = filename.lower()
    
    # Check extensions
    for ext in skip_extensions:
        if filename_lower.endswith(ext):
            return False
    
    # Check patterns
    for pattern in skip_patterns:
        if pattern in filename_lower:
            return False
    
    return True