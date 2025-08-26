"""
Core Review Logic
Orchestrates the code review process by coordinating between GitHub API, 
Gemini AI, and response formatting.
"""

import logging
from typing import Dict, Any, List, Optional
from github_client import github_client
from gemini_client import gemini_client
from utils import clean_diff, chunk_diff, extract_file_info, is_reviewable_file, format_ai_response_for_github

logger = logging.getLogger(__name__)

class CodeReviewer:
    """Main code review orchestrator"""
    
    def __init__(self):
        self.github_client = github_client
        self.gemini_client = gemini_client
    
    def review_pull_request(self, pr_data: Dict[str, Any]) -> bool:
        """
        Perform AI code review on a pull request.
        
        Args:
            pr_data: Pull request data from GitHub webhook
        
        Returns:
            bool: True if review was successful
        """
        try:
            logger.info(f"Starting AI review for PR #{pr_data['number']}")
            
            # Extract repository info
            repo_owner = pr_data['repo_owner']
            repo_name = pr_data['repo_name']
            pr_number = pr_data['number']
            head_sha = pr_data['head_sha']
            
            # Skip draft PRs
            if pr_data.get('draft', False):
                logger.info("Skipping review for draft PR")
                return True
            
            # Get PR files and validate
            files = self.github_client.get_pull_request_files(
                repo_owner, repo_name, pr_number
            )
            
            if not files:
                logger.error("Failed to get PR files")
                return False
            
            # Filter reviewable files
            reviewable_files = [f for f in files if is_reviewable_file(f.get('filename', ''))]
            
            if not reviewable_files:
                logger.info("No reviewable files found in PR")
                return True  # Not an error, just nothing to review
            
            logger.info(f"Found {len(reviewable_files)} reviewable files out of {len(files)} total files")
            
            # Extract file information for AI context
            files_info = extract_file_info(reviewable_files)
            
            # Check if PR is too large
            total_changes = sum(f.get('changes', 0) for f in reviewable_files)
            if total_changes > 1000:
                logger.warning(f"Large PR detected ({total_changes} changes), proceeding with caution")
            
            # Analyze files with AI
            review_result = self._analyze_files_with_ai(files_info)
            if not review_result:
                logger.error("AI analysis failed")
                return False
            
            # Post review comments
            success = self._post_review_comment(pr_data, review_result, files_info)
            
            if success:
                logger.info(f"Successfully completed AI review for PR #{pr_number}")
            else:
                logger.error(f"Failed to post review for PR #{pr_number}")
            
            return success
        
        except Exception as e:
            logger.error(f"Error reviewing PR: {str(e)}")
            return False
    
    def _analyze_files_with_ai(self, files_info: List[Dict[str, Any]]) -> Optional[Any]:
        """
        Analyze changed files using Gemini AI.
        
        Args:
            files_info: List of changed files from GitHub API
        
        Returns:
            Optional: AI analysis result or None if failed
        """
        try:
            # Combine all patches into one diff for analysis
            combined_diff = self._combine_file_patches(files_info)
            
            if not combined_diff.strip():
                logger.warning("No diff content to analyze")
                return None
            
            # Clean and prepare the diff
            cleaned_diff = clean_diff(combined_diff)
            
            # Handle large diffs by chunking if necessary
            if len(cleaned_diff) > 60000:  # Rough character limit
                logger.info("Large diff detected, chunking for analysis")
                return self._analyze_chunked_diff(cleaned_diff, files_info)
            else:
                # Analyze the complete diff
                return self.gemini_client.analyze_code_diff(cleaned_diff, files_info)
        
        except Exception as e:
            logger.error(f"Error in AI analysis: {str(e)}")
            return None
    
    def _combine_file_patches(self, files_info: List[Dict[str, Any]]) -> str:
        """
        Combine individual file patches into a single diff.
        
        Args:
            files_info: List of file information with patches
        
        Returns:
            str: Combined diff string
        """
        combined_patches = []
        
        for file_info in files_info:
            filename = file_info.get('filename', 'unknown')
            patch = file_info.get('patch', '')
            
            if patch.strip():
                # Add file header for context
                file_header = f"diff --git a/{filename} b/{filename}"
                combined_patches.append(f"{file_header}\n{patch}")
        
        return '\n\n'.join(combined_patches)
    
    def _analyze_chunked_diff(self, diff: str, files_info: List[Dict[str, Any]]) -> Optional[Any]:
        """
        Analyze large diffs by breaking them into chunks.
        
        Args:
            diff: The large diff to analyze
            files_info: File information for context
        
        Returns:
            Optional: Combined analysis result or None if failed
        """
        try:
            # Chunk the diff
            chunks = chunk_diff(diff, max_tokens=15000)
            
            if len(chunks) == 1:
                # Single chunk, analyze normally
                return self.gemini_client.analyze_code_diff(chunks[0], files_info)
            
            # Multiple chunks - analyze each and combine results
            logger.info(f"Analyzing {len(chunks)} chunks")
            
            all_comments = []
            all_recommendations = []
            all_positives = []
            overall_summaries = []
            
            for i, chunk in enumerate(chunks):
                logger.info(f"Analyzing chunk {i+1}/{len(chunks)}")
                
                chunk_result = self.gemini_client.analyze_code_diff(chunk, files_info)
                if chunk_result:
                    all_comments.extend(chunk_result.comments)
                    all_recommendations.extend(chunk_result.recommendations)
                    all_positives.extend(chunk_result.positive_aspects)
                    overall_summaries.append(f"Chunk {i+1}: {chunk_result.summary}")
            
            # Create combined result
            if all_comments or all_recommendations:
                from gemini_client import CodeReviewResponse
                
                combined_result = CodeReviewResponse(
                    overall_quality="Analyzed in multiple chunks due to size",
                    summary="; ".join(overall_summaries) if overall_summaries else "Large PR analyzed in chunks",
                    comments=all_comments[:20],  # Limit to avoid overwhelming
                    positive_aspects=list(set(all_positives))[:10],  # Remove duplicates and limit
                    recommendations=list(set(all_recommendations))[:15]  # Remove duplicates and limit
                )
                
                return combined_result
            
            return None
            
        except Exception as e:
            logger.error(f"Error in chunked analysis: {str(e)}")
            return None
    
    def _post_review_comment(self, pr_data: Dict[str, Any], review_result: Any, files_info: List[Dict[str, Any]]) -> bool:
        """
        Post AI review as a comment on the PR.
        
        Args:
            pr_data: Pull request data
            review_result: The AI-generated review result
            files_info: Information about the files reviewed
        
        Returns:
            bool: True if successful
        """
        try:
            # Format the review for GitHub
            formatted_comment = self.gemini_client.format_review_for_github(
                review_result, 
                {'file_count': len(files_info)}
            )
            
            # Post as a general PR review
            success = self.github_client.create_review(
                repo_owner=pr_data['repo_owner'],
                repo_name=pr_data['repo_name'],
                pr_number=pr_data['number'],
                body=formatted_comment,
                event='COMMENT'  # Just a comment, not approve/request changes
            )
            
            if success:
                logger.info("Successfully posted AI review comment")
                return True
            else:
                logger.error("Failed to post review comment")
                return False
        
        except Exception as e:
            logger.error(f"Error posting review comment: {str(e)}")
            return False
    
    def test_ai_connection(self) -> bool:
        """
        Test the AI connection and functionality.
        
        Returns:
            bool: True if AI is working correctly
        """
        try:
            return self.gemini_client.test_connection()
        except Exception as e:
            logger.error(f"AI connection test failed: {str(e)}")
            return False

# Create a global instance
code_reviewer = CodeReviewer()