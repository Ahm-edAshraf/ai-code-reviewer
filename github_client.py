import json
import time
import logging
from typing import Dict, Any, List, Optional, Tuple
import requests
import jwt
from datetime import datetime, timedelta
from config import config

logger = logging.getLogger(__name__)

class GitHubClient:
    """Client for interacting with the GitHub API"""
    
    def __init__(self):
        self.app_id = config.GITHUB_APP_ID
        self.private_key = config.GITHUB_PRIVATE_KEY
        self.base_url = config.GITHUB_API_BASE_URL
        self._installation_tokens = {}  # Cache for installation tokens
    
    def _generate_jwt(self) -> str:
        """
        Generate a JWT for GitHub App authentication.
        
        Returns:
            str: The JWT token
        """
        current_time = int(time.time())
        payload = {
            'iat': current_time,
            'exp': current_time + 600,  # 10 minutes from now
            'iss': int(self.app_id)
        }
        
        return jwt.encode(payload, self.private_key, algorithm='RS256')
    
    def _get_installation_token(self, installation_id: int) -> Optional[str]:
        """
        Get an installation access token for the GitHub App.
        
        Args:
            installation_id: The installation ID for the repository
        
        Returns:
            Optional[str]: The installation token or None if failed
        """
        # Check cache first
        cached_token = self._installation_tokens.get(installation_id)
        if cached_token and cached_token['expires_at'] > datetime.utcnow():
            return cached_token['token']
        
        # Generate new token
        jwt_token = self._generate_jwt()
        headers = {
            'Authorization': f'Bearer {jwt_token}',
            'Accept': 'application/vnd.github.v3+json'
        }
        
        url = f"{self.base_url}/app/installations/{installation_id}/access_tokens"
        
        try:
            response = requests.post(url, headers=headers, timeout=30)
            response.raise_for_status()
            
            token_data = response.json()
            token = token_data['token']
            expires_at = datetime.fromisoformat(
                token_data['expires_at'].replace('Z', '+00:00')
            ).replace(tzinfo=None)
            
            # Cache the token
            self._installation_tokens[installation_id] = {
                'token': token,
                'expires_at': expires_at - timedelta(minutes=5)  # Refresh 5 min early
            }
            
            logger.info(f"Generated new installation token for installation {installation_id}")
            return token
        
        except requests.RequestException as e:
            logger.error(f"Failed to get installation token: {str(e)}")
            return None
    
    def _get_installation_id(self, repo_owner: str, repo_name: str) -> Optional[int]:
        """
        Get the installation ID for a repository.
        
        Args:
            repo_owner: The repository owner
            repo_name: The repository name
        
        Returns:
            Optional[int]: The installation ID or None if not found
        """
        jwt_token = self._generate_jwt()
        headers = {
            'Authorization': f'Bearer {jwt_token}',
            'Accept': 'application/vnd.github.v3+json'
        }
        
        # First, get all installations for this app
        installations_url = f"{self.base_url}/app/installations"
        
        try:
            response = requests.get(installations_url, headers=headers, timeout=30)
            response.raise_for_status()
            
            installations = response.json()
            
            # Look for the installation that has access to this repository
            for installation in installations:
                install_id = installation['id']
                account = installation['account']['login']
                
                # If this installation is for the repo owner, return it
                if account.lower() == repo_owner.lower():
                    logger.info(f"Found installation {install_id} for {repo_owner}/{repo_name}")
                    return install_id
            
            logger.warning(f"No installation found for repository owner {repo_owner}")
            return None
            
        except requests.RequestException as e:
            if hasattr(e, 'response') and e.response is not None:
                if e.response.status_code == 401:
                    logger.error(f"GitHub App authentication failed. Please check your App ID and private key.")
                elif e.response.status_code == 404:
                    logger.error(f"GitHub App not found or no installations exist.")
                else:
                    logger.error(f"Failed to get installations: {str(e)}")
            else:
                logger.error(f"Failed to get installations: {str(e)}")
            return None
    
    def _make_authenticated_request(self, method: str, url: str, repo_owner: str, 
                                  repo_name: str, **kwargs) -> Optional[requests.Response]:
        """
        Make an authenticated request to the GitHub API.
        
        Args:
            method: HTTP method (GET, POST, etc.)
            url: The API endpoint URL
            repo_owner: Repository owner
            repo_name: Repository name
            **kwargs: Additional arguments for the request
        
        Returns:
            Optional[requests.Response]: The response object or None if failed
        """
        # Get installation ID and token
        installation_id = self._get_installation_id(repo_owner, repo_name)
        if not installation_id:
            return None
        
        token = self._get_installation_token(installation_id)
        if not token:
            return None
        
        # Set up headers
        headers = kwargs.pop('headers', {})
        headers.update({
            'Authorization': f'token {token}',
            'Accept': 'application/vnd.github.v3+json',
            'User-Agent': 'AI-Code-Review-Bot/1.0'
        })
        
        try:
            response = requests.request(
                method=method,
                url=url,
                headers=headers,
                timeout=30,
                **kwargs
            )
            response.raise_for_status()
            return response
        
        except requests.RequestException as e:
            logger.error(f"GitHub API request failed: {str(e)}")
            return None
    
    def get_pull_request_files(self, repo_owner: str, repo_name: str, 
                              pr_number: int) -> Optional[List[Dict[str, Any]]]:
        """
        Get the list of files changed in a pull request.
        
        Args:
            repo_owner: Repository owner
            repo_name: Repository name
            pr_number: Pull request number
        
        Returns:
            Optional[List[Dict]]: List of file objects or None if failed
        """
        url = f"{self.base_url}/repos/{repo_owner}/{repo_name}/pulls/{pr_number}/files"
        
        response = self._make_authenticated_request(
            'GET', url, repo_owner, repo_name
        )
        
        if response:
            files = response.json()
            logger.info(f"Retrieved {len(files)} files for PR #{pr_number}")
            return files
        
        return None
    
    def get_pull_request_diff(self, repo_owner: str, repo_name: str, 
                             pr_number: int) -> Optional[str]:
        """
        Get the diff for a pull request.
        
        Args:
            repo_owner: Repository owner
            repo_name: Repository name
            pr_number: Pull request number
        
        Returns:
            Optional[str]: The diff text or None if failed
        """
        url = f"{self.base_url}/repos/{repo_owner}/{repo_name}/pulls/{pr_number}"
        
        # Request diff format
        headers = {'Accept': 'application/vnd.github.v3.diff'}
        
        response = self._make_authenticated_request(
            'GET', url, repo_owner, repo_name, headers=headers
        )
        
        if response:
            diff_text = response.text
            logger.info(f"Retrieved diff for PR #{pr_number} ({len(diff_text)} characters)")
            return diff_text
        
        return None
    
    def post_review_comment(self, repo_owner: str, repo_name: str, pr_number: int,
                           body: str, commit_sha: str, path: str = None, 
                           line: int = None) -> bool:
        """
        Post a review comment on a pull request.
        
        Args:
            repo_owner: Repository owner
            repo_name: Repository name
            pr_number: Pull request number
            body: Comment body
            commit_sha: The SHA of the commit to comment on
            path: File path for line-specific comments
            line: Line number for line-specific comments
        
        Returns:
            bool: True if successful, False otherwise
        """
        url = f"{self.base_url}/repos/{repo_owner}/{repo_name}/pulls/{pr_number}/comments"
        
        data = {
            'body': body,
            'commit_id': commit_sha
        }
        
        # Add line-specific comment data if provided
        if path and line:
            data['path'] = path
            data['line'] = line
        
        response = self._make_authenticated_request(
            'POST', url, repo_owner, repo_name, json=data
        )
        
        if response:
            comment_data = response.json()
            logger.info(f"Posted review comment: {comment_data.get('id')}")
            return True
        
        return False
    
    def create_review(self, repo_owner: str, repo_name: str, pr_number: int,
                     body: str, event: str = 'COMMENT', 
                     comments: List[Dict[str, Any]] = None) -> bool:
        """
        Create a pull request review.
        
        Args:
            repo_owner: Repository owner
            repo_name: Repository name
            pr_number: Pull request number
            body: Review body/summary
            event: Review event type (COMMENT, APPROVE, REQUEST_CHANGES)
            comments: List of line-specific comments
        
        Returns:
            bool: True if successful, False otherwise
        """
        url = f"{self.base_url}/repos/{repo_owner}/{repo_name}/pulls/{pr_number}/reviews"
        
        data = {
            'body': body,
            'event': event
        }
        
        if comments:
            data['comments'] = comments
        
        response = self._make_authenticated_request(
            'POST', url, repo_owner, repo_name, json=data
        )
        
        if response:
            review_data = response.json()
            logger.info(f"Created review: {review_data.get('id')}")
            return True
        
        return False
    
    def get_pull_request(self, repo_owner: str, repo_name: str, 
                        pr_number: int) -> Optional[Dict[str, Any]]:
        """
        Get pull request details.
        
        Args:
            repo_owner: Repository owner
            repo_name: Repository name
            pr_number: Pull request number
        
        Returns:
            Optional[Dict]: PR data or None if failed
        """
        url = f"{self.base_url}/repos/{repo_owner}/{repo_name}/pulls/{pr_number}"
        
        response = self._make_authenticated_request(
            'GET', url, repo_owner, repo_name
        )
        
        if response:
            return response.json()
        
        return None
    
    def is_bot_comment(self, comment_author: str) -> bool:
        """
        Check if a comment was made by this bot.
        
        Args:
            comment_author: The username of the comment author
        
        Returns:
            bool: True if it's a bot comment
        """
        # GitHub Apps have [bot] suffix
        return comment_author.endswith('[bot]') or comment_author == 'github-actions'

# Create a global instance
github_client = GitHubClient()