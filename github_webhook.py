import json
import logging
from typing import Dict, Any, Optional, Tuple
from flask import request, jsonify
from utils import verify_github_signature
from config import config

logger = logging.getLogger(__name__)

class GitHubWebhookHandler:
    """Handles incoming GitHub webhook events"""
    
    def __init__(self):
        self.webhook_secret = config.GITHUB_WEBHOOK_SECRET
    
    def handle_webhook(self) -> Tuple[Dict[str, Any], int]:
        """
        Process incoming GitHub webhook and return response.
        
        Returns:
            Tuple[Dict, int]: Response data and HTTP status code
        """
        try:
            # Verify the request
            is_valid, error_msg = self._verify_request()
            if not is_valid:
                logger.warning(f"Invalid webhook request: {error_msg}")
                return {"error": error_msg}, 400
            
            # Parse the payload
            payload = self._parse_payload()
            if payload is None:
                return {"error": "Invalid JSON payload"}, 400
            
            # Get event type from headers
            event_type = request.headers.get('X-GitHub-Event')
            if not event_type:
                return {"error": "Missing X-GitHub-Event header"}, 400
            
            logger.info(f"Received GitHub event: {event_type}")
            
            # Process the event
            return self._process_event(event_type, payload)
        
        except Exception as e:
            logger.error(f"Error handling webhook: {str(e)}")
            return {"error": "Internal server error"}, 500
    
    def _verify_request(self) -> Tuple[bool, Optional[str]]:
        """
        Verify the authenticity of the GitHub webhook request.
        
        Returns:
            Tuple[bool, str]: (is_valid, error_message)
        """
        # Check if signature verification is enabled
        if not self.webhook_secret:
            logger.warning("No webhook secret configured - skipping signature verification")
            return True, None
        
        # Get signature from header
        signature = request.headers.get('X-Hub-Signature-256')
        if not signature:
            return False, "Missing signature header"
        
        # Verify signature
        is_valid = verify_github_signature(
            request.data, 
            self.webhook_secret, 
            signature
        )
        
        if not is_valid:
            return False, "Invalid signature"
        
        return True, None
    
    def _parse_payload(self) -> Optional[Dict[str, Any]]:
        """
        Parse the JSON payload from the request.
        
        Returns:
            Optional[Dict]: Parsed payload or None if invalid
        """
        try:
            return request.get_json(force=True)
        except Exception as e:
            logger.error(f"Error parsing JSON payload: {str(e)}")
            return None
    
    def _process_event(self, event_type: str, payload: Dict[str, Any]) -> Tuple[Dict[str, Any], int]:
        """
        Process different types of GitHub events.
        
        Args:
            event_type: The type of GitHub event
            payload: The event payload
        
        Returns:
            Tuple[Dict, int]: Response data and HTTP status code
        """
        if event_type == 'pull_request':
            return self._handle_pull_request_event(payload)
        elif event_type == 'pull_request_review_comment':
            return self._handle_pr_comment_event(payload)
        elif event_type == 'ping':
            return self._handle_ping_event(payload)
        else:
            logger.info(f"Ignoring unsupported event type: {event_type}")
            return {"message": f"Event type '{event_type}' not supported"}, 200
    
    def _handle_pull_request_event(self, payload: Dict[str, Any]) -> Tuple[Dict[str, Any], int]:
        """
        Handle pull request events (opened, synchronize, etc.).
        
        Args:
            payload: The pull request event payload
        
        Returns:
            Tuple[Dict, int]: Response data and HTTP status code
        """
        action = payload.get('action')
        
        # Only process relevant actions
        if action not in ['opened', 'synchronize', 'reopened']:
            logger.info(f"Ignoring PR action: {action}")
            return {"message": f"PR action '{action}' ignored"}, 200
        
        # Extract PR information
        pr_data = self._extract_pr_data(payload)
        if not pr_data:
            return {"error": "Failed to extract PR data"}, 400
        
        logger.info(f"Processing PR #{pr_data['number']} in {pr_data['repo_full_name']}")
        
        # Trigger AI code review
        try:
            from reviewer import code_reviewer
            
            # Perform the AI review in the background (you could also use async here)
            review_success = code_reviewer.review_pull_request(pr_data)
            
            if review_success:
                return {
                    "message": f"AI review completed for PR #{pr_data['number']}",
                    "pr_data": {
                        "number": pr_data['number'],
                        "repo": pr_data['repo_full_name'],
                        "action": action
                    }
                }, 200
            else:
                logger.warning(f"AI review failed for PR #{pr_data['number']}")
                return {
                    "message": f"AI review failed for PR #{pr_data['number']}",
                    "pr_data": {
                        "number": pr_data['number'],
                        "repo": pr_data['repo_full_name'],
                        "action": action
                    }
                }, 200  # Still return 200 to acknowledge webhook
        
        except Exception as e:
            logger.error(f"Error during AI review: {str(e)}")
            return {
                "message": f"Error processing AI review: {str(e)}",
                "pr_data": {
                    "number": pr_data['number'],
                    "repo": pr_data['repo_full_name'],
                    "action": action
                }
            }, 200  # Still return 200 to acknowledge webhook
    
    def _handle_pr_comment_event(self, payload: Dict[str, Any]) -> Tuple[Dict[str, Any], int]:
        """
        Handle pull request review comment events.
        
        Args:
            payload: The comment event payload
        
        Returns:
            Tuple[Dict, int]: Response data and HTTP status code
        """
        action = payload.get('action')
        logger.info(f"PR comment action: {action}")
        
        # For now, just acknowledge the event
        return {"message": f"PR comment event '{action}' received"}, 200
    
    def _handle_ping_event(self, payload: Dict[str, Any]) -> Tuple[Dict[str, Any], int]:
        """
        Handle GitHub ping events (webhook setup verification).
        
        Args:
            payload: The ping event payload
        
        Returns:
            Tuple[Dict, int]: Response data and HTTP status code
        """
        zen = payload.get('zen', 'No zen provided')
        hook_id = payload.get('hook', {}).get('id', 'unknown')
        
        logger.info(f"Received ping event for hook {hook_id}: {zen}")
        
        return {
            "message": "Webhook ping received successfully",
            "zen": zen,
            "hook_id": hook_id
        }, 200
    
    def _extract_pr_data(self, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Extract relevant PR information from the webhook payload.
        
        Args:
            payload: The GitHub webhook payload
        
        Returns:
            Optional[Dict]: Extracted PR data or None if extraction fails
        """
        try:
            pr = payload.get('pull_request', {})
            repo = payload.get('repository', {})
            
            # Extract basic PR information
            pr_data = {
                'number': pr.get('number'),
                'title': pr.get('title'),
                'body': pr.get('body', ''),
                'state': pr.get('state'),
                'draft': pr.get('draft', False),
                'mergeable': pr.get('mergeable'),
                'base_sha': pr.get('base', {}).get('sha'),
                'head_sha': pr.get('head', {}).get('sha'),
                'base_ref': pr.get('base', {}).get('ref'),
                'head_ref': pr.get('head', {}).get('ref'),
                'commits': pr.get('commits', 0),
                'additions': pr.get('additions', 0),
                'deletions': pr.get('deletions', 0),
                'changed_files': pr.get('changed_files', 0),
                
                # Repository information
                'repo_full_name': repo.get('full_name'),
                'repo_name': repo.get('name'),
                'repo_owner': repo.get('owner', {}).get('login'),
                'repo_private': repo.get('private', False),
                
                # URLs for API calls
                'api_url': pr.get('url'),
                'files_url': pr.get('url') + '/files' if pr.get('url') else None,
                'diff_url': pr.get('diff_url'),
                'patch_url': pr.get('patch_url'),
                
                # Author information
                'author': pr.get('user', {}).get('login'),
                'author_type': pr.get('user', {}).get('type'),
                
                # Timestamps
                'created_at': pr.get('created_at'),
                'updated_at': pr.get('updated_at')
            }
            
            # Validate required fields
            required_fields = ['number', 'repo_full_name', 'api_url', 'head_sha']
            if not all(pr_data.get(field) for field in required_fields):
                logger.error(f"Missing required PR fields: {required_fields}")
                return None
            
            return pr_data
        
        except Exception as e:
            logger.error(f"Error extracting PR data: {str(e)}")
            return None

# Create a global instance
webhook_handler = GitHubWebhookHandler()