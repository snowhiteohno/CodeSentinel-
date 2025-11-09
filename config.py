import os
from typing import List, Optional


class Config:
    """Configuration and guardrails for CodeSentinel."""
    
    # API Keys
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
    GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN")
    
    # Safety Limits
    MAX_FILES_CHANGED = 10
    MAX_LINES_CHANGED = 500
    MIN_LINT_SCORE = 7.0
    MIN_COMPLEXITY_SCORE = 6.0
    MIN_MAINTAINABILITY_INDEX = 60
    
    # Repository Whitelist (empty means all repos allowed)
    # Add repos in format: "owner/repo"
    WHITELISTED_REPOS: List[str] = []
    
    # PR Ranking Settings
    PR_FETCH_LIMIT = 20  # Max PRs to fetch and analyze
    TOP_RECOMMENDATIONS = 5  # Number of top PRs to recommend
    
    # Agent Settings
    DEFAULT_BASE_BRANCH = "main"
    BRANCH_PREFIX = "codesentinel-fix-"
    
    # Storage
    RUNS_DIR = "runs"
    
    @classmethod
    def is_repo_allowed(cls, repo_full_name: str) -> bool:
        """Check if a repository is whitelisted."""
        if not cls.WHITELISTED_REPOS:
            return True  # All repos allowed if whitelist is empty
        return repo_full_name in cls.WHITELISTED_REPOS
    
    @classmethod
    def validate_config(cls) -> List[str]:
        """Validate configuration and return list of issues."""
        issues = []
        
        if not cls.GEMINI_API_KEY:
            issues.append("GEMINI_API_KEY is not set")
        
        if not cls.GITHUB_TOKEN:
            issues.append("GITHUB_TOKEN is not set")
        
        return issues
    
    @classmethod
    def get_summary(cls) -> dict:
        """Get configuration summary."""
        return {
            "has_gemini_key": bool(cls.GEMINI_API_KEY),
            "has_github_token": bool(cls.GITHUB_TOKEN),
            "max_files": cls.MAX_FILES_CHANGED,
            "max_lines": cls.MAX_LINES_CHANGED,
            "whitelist_enabled": bool(cls.WHITELISTED_REPOS),
            "whitelisted_repos": len(cls.WHITELISTED_REPOS)
        }
