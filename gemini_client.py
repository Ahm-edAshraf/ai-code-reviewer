"""
Gemini AI Client for Code Review Analysis
This module handles communication with the Gemini API for code analysis.
"""

import logging
from typing import Dict, Any, List, Optional, Union
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from enum import Enum
from config import config

logger = logging.getLogger(__name__)

# Structured response models for Gemini API
class ReviewSeverity(str, Enum):
    """Severity levels for review comments"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class ReviewCategory(str, Enum):
    """Categories of review feedback"""
    BUG = "bug"
    SECURITY = "security"
    PERFORMANCE = "performance" 
    STYLE = "style"
    MAINTAINABILITY = "maintainability"
    LOGIC = "logic"
    BEST_PRACTICES = "best_practices"

class ReviewComment(BaseModel):
    """Individual review comment"""
    category: ReviewCategory
    severity: ReviewSeverity
    message: str = Field(description="The review comment message")
    suggestion: Optional[str] = Field(default=None, description="Suggested improvement")
    line_reference: Optional[str] = Field(default=None, description="Reference to specific lines")

class CodeReviewResponse(BaseModel):
    """Complete code review response"""
    overall_quality: str = Field(description="Overall assessment of code quality")
    summary: str = Field(description="Brief summary of the review")
    comments: List[ReviewComment] = Field(description="List of specific review comments")
    positive_aspects: List[str] = Field(description="Things done well in the code")
    recommendations: List[str] = Field(description="General recommendations for improvement")

class GeminiClient:
    """Client for interacting with the Gemini API"""
    
    def __init__(self):
        self.api_key = config.GEMINI_API_KEY
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY not found in configuration")
        
        try:
            # Initialize the Gemini client
            self.client = genai.Client(api_key=self.api_key)
            logger.info("Gemini client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Gemini client: {str(e)}")
            raise
    
    def analyze_code_diff(self, diff: str, files_info: List[Dict[str, Any]]) -> Optional[CodeReviewResponse]:
        """
        Analyze code diff using Gemini AI.
        
        Args:
            diff: The code diff to analyze
            files_info: Information about the files changed
        
        Returns:
            Optional[CodeReviewResponse]: AI analysis and suggestions or None if failed
        """
        try:
            # Create the analysis prompt
            prompt = self._build_review_prompt(diff, files_info)
            
            # Configure Gemini for structured output
            config_obj = types.GenerateContentConfig(
                system_instruction=self._get_system_instruction(),
                temperature=0.1,  # Low temperature for consistent, focused reviews
                response_mime_type="application/json",
                response_schema=CodeReviewResponse,
                thinking_config=types.ThinkingConfig(thinking_budget=0)  # Disable thinking for faster response
            )
            
            # Generate the review
            response = self.client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
                config=config_obj
            )
            
            if not response or not response.text:
                logger.error("Empty response from Gemini API")
                return None
            
            # Parse the structured response
            review_response = response.parsed
            logger.info(f"Generated review with {len(review_response.comments)} comments")
            
            return review_response
            
        except Exception as e:
            logger.error(f"Error analyzing code with Gemini: {str(e)}")
            return None
    
    def _build_review_prompt(self, diff: str, files_info: List[Dict[str, Any]]) -> str:
        """
        Build a comprehensive prompt for code review.
        
        Args:
            diff: The code diff to review
            files_info: Information about changed files
        
        Returns:
            str: The formatted prompt
        """
        # Extract file details
        file_summary = []
        for file in files_info:
            file_summary.append(
                f"- {file.get('filename', 'unknown')} ({file.get('language', 'unknown')}): "
                f"+{file.get('additions', 0)}/-{file.get('deletions', 0)} lines"
            )
        
        prompt = f"""Please review the following code changes and provide detailed feedback.

**Files Changed:**
{chr(10).join(file_summary)}

**Code Diff:**
```diff
{diff}
```

**Review Instructions:**
1. Analyze the code for bugs, security issues, performance problems, and style issues
2. Focus on logic errors, potential runtime issues, and code maintainability  
3. Provide specific, actionable feedback with clear explanations
4. Highlight both problems and positive aspects of the code
5. Consider the programming language best practices and conventions
6. Be constructive and educational in your feedback

Please provide a comprehensive review with structured comments."""

        return prompt
    
    def _get_system_instruction(self) -> str:
        """Get the system instruction for Gemini to act as a code reviewer."""
        return """You are a senior software engineer and expert code reviewer with deep expertise across multiple programming languages and frameworks. 

Your role is to:
- Identify bugs, security vulnerabilities, and performance issues
- Ensure code follows best practices and conventions
- Provide constructive, educational feedback
- Highlight both strengths and areas for improvement
- Focus on maintainability, readability, and robustness

Be thorough but concise. Prioritize critical issues while also noting style and best practice improvements. Your feedback should help developers learn and improve their code quality."""
    
    def test_connection(self) -> bool:
        """
        Test the Gemini API connection.
        
        Returns:
            bool: True if connection is successful
        """
        try:
            response = self.client.models.generate_content(
                model="gemini-2.5-flash",
                contents="Hello, please respond with 'Connection successful'"
            )
            
            if response and response.text:
                logger.info("Gemini API connection test successful")
                return True
            else:
                logger.error("Gemini API connection test failed - no response")
                return False
                
        except Exception as e:
            logger.error(f"Gemini API connection test failed: {str(e)}")
            return False
    
    def format_review_for_github(self, review: CodeReviewResponse, file_info: Optional[Dict] = None) -> str:
        """
        Format AI review response for posting as GitHub PR comment.
        
        Args:
            review: The structured review response from Gemini
            file_info: Optional file information for context
        
        Returns:
            str: Formatted comment for GitHub
        """
        if not review:
            return "## 🤖 AI Code Review\n\nNo review feedback generated."
        
        # Build the formatted comment
        comment_parts = ["## 🤖 AI Code Review"]
        
        # Add file context if provided
        if file_info:
            comment_parts.append(
                f"**Files Reviewed:** {len(file_info)} file(s)\n"
            )
        
        # Overall assessment
        comment_parts.extend([
            f"### 📋 Summary",
            review.summary,
            "",
            f"**Overall Quality:** {review.overall_quality}",
            ""
        ])
        
        # Positive aspects
        if review.positive_aspects:
            comment_parts.extend([
                "### ✅ Positive Aspects",
                *[f"- {aspect}" for aspect in review.positive_aspects],
                ""
            ])
        
        # Review comments by category
        if review.comments:
            comment_parts.append("### 📝 Review Comments")
            
            # Group comments by category
            by_category = {}
            for comment in review.comments:
                category = comment.category.value.replace('_', ' ').title()
                if category not in by_category:
                    by_category[category] = []
                by_category[category].append(comment)
            
            for category, comments in by_category.items():
                comment_parts.append(f"#### {category}")
                
                for comment in comments:
                    severity_emoji = {
                        'critical': '🔴',
                        'high': '🟠', 
                        'medium': '🟡',
                        'low': '🔵'
                    }.get(comment.severity.value, '📝')
                    
                    comment_text = f"{severity_emoji} **{comment.severity.value.upper()}**: {comment.message}"
                    
                    if comment.suggestion:
                        comment_text += f"\n   💡 **Suggestion:** {comment.suggestion}"
                    
                    if comment.line_reference:
                        comment_text += f"\n   📍 **Reference:** {comment.line_reference}"
                    
                    comment_parts.append(comment_text)
                
                comment_parts.append("")
        
        # Recommendations
        if review.recommendations:
            comment_parts.extend([
                "### 🔧 Recommendations",
                *[f"- {rec}" for rec in review.recommendations],
                ""
            ])
        
        # Footer
        comment_parts.extend([
            "---",
            "*This review was generated automatically by AI. Please review the suggestions carefully and use your judgment.*"
        ])
        
        return "\n".join(comment_parts)

# Create a global instance
gemini_client = GeminiClient()