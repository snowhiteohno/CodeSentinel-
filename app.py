import streamlit as st
import os
from datetime import datetime
from agent_core import CodeSentinelAgent
from github_client import GitHubClient
from pr_scorer import PRScorer
from storage import StorageManager
from config import Config
import traceback
import pandas as pd

# Page config
st.set_page_config(
    page_title="CodeSentinel - Autonomous GitHub AI Agent",
    page_icon="🤖",
    layout="wide"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        margin-bottom: 2rem;
    }
    .step-success {
        color: #28a745;
    }
    .step-error {
        color: #dc3545;
    }
    .metric-card {
        background-color: #f8f9fa;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Header
st.markdown('<div class="main-header">🤖 CodeSentinel</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Autonomous GitHub AI Agent - Code that fixes code</div>', unsafe_allow_html=True)

# Check configuration
config_issues = Config.validate_config()

if config_issues:
    st.error("Configuration Issues Detected:")
    for issue in config_issues:
        st.warning(f"⚠️ {issue}")
    
    if not Config.GEMINI_API_KEY:
        st.info("Please set your GEMINI_API_KEY in the Secrets panel.")
    if not Config.GITHUB_TOKEN:
        st.info("Please set your GITHUB_TOKEN in the Secrets panel.")
    
    st.stop()

# Initialize components
@st.cache_resource
def get_agent():
    return CodeSentinelAgent()

@st.cache_resource
def get_github_client():
    return GitHubClient()

@st.cache_resource
def get_pr_scorer():
    return PRScorer()

@st.cache_resource
def get_storage():
    return StorageManager()

# Sidebar - Mode selection
st.sidebar.title("Navigation")
mode = st.sidebar.radio(
    "Select Mode",
    ["🏠 Home", "🔧 Issue to PR", "📊 PR Ranking", "📜 Run History", "⚙️ Configuration"]
)

# HOME PAGE
if mode == "🏠 Home":
    st.markdown("## Welcome to CodeSentinel")
    
    st.markdown("""
    CodeSentinel is an autonomous AI agent that helps open-source maintainers by:
    
    ### 🔧 Issue to PR Workflow
    - Analyzes GitHub issues using AI
    - Generates code patches automatically
    - Validates changes with linting and complexity analysis
    - Creates pull requests with detailed documentation
    
    ### 📊 PR Ranking System
    - Fetches all open pull requests from a repository
    - Scores PRs based on quality metrics
    - Provides AI-powered recommendations for which PRs to merge
    - Analyzes code quality, size, recency, and description
    
    ### 🛡️ Built-in Safety
    - Repository whitelisting
    - File and line change limits
    - Code quality validation
    - Detailed audit trails
    """)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Max Files Changed", Config.MAX_FILES_CHANGED)
    with col2:
        st.metric("Max Lines Changed", Config.MAX_LINES_CHANGED)
    with col3:
        storage = get_storage()
        recent_runs = storage.get_recent_runs(100)
        st.metric("Total Runs", len(recent_runs))
    
    st.markdown("---")
    st.markdown("### 🚀 Get Started")
    st.markdown("Select **Issue to PR** to automatically fix GitHub issues, or **PR Ranking** to analyze and rank pull requests.")

# ISSUE TO PR MODE
elif mode == "🔧 Issue to PR":
    st.markdown("## Issue to PR Workflow")
    st.markdown("Paste a GitHub issue and repository URL, and watch the AI agent analyze, plan, patch, validate, and create a PR.")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        repo_url = st.text_input(
            "Repository URL",
            placeholder="https://github.com/owner/repo",
            help="Enter the GitHub repository URL"
        )
    
    with col2:
        base_branch = st.text_input(
            "Base Branch",
            value="main",
            help="The branch to create PR against"
        )
    
    issue_text = st.text_area(
        "Issue Description",
        placeholder="Describe the bug or feature request...\n\nExample:\nThe login function crashes when the username field is empty. It should show a validation error instead.",
        height=150,
        help="Paste the GitHub issue text or describe the problem"
    )
    
    # Advanced options
    with st.expander("Advanced Options"):
        max_files = st.slider("Max Files to Change", 1, 20, Config.MAX_FILES_CHANGED)
        max_lines = st.slider("Max Lines to Change", 50, 1000, Config.MAX_LINES_CHANGED)
    
    if st.button("🚀 Run Agent", type="primary", use_container_width=True):
        if not repo_url or not issue_text:
            st.error("Please provide both repository URL and issue description.")
        else:
            # Create progress containers
            status_container = st.container()
            progress_bar = st.progress(0)
            step_container = st.container()
            
            with status_container:
                st.info("🤖 CodeSentinel Agent is running...")
            
            try:
                agent = get_agent()
                
                # Run the agent
                with st.spinner("Processing..."):
                    result = agent.process_issue_to_pr(
                        repo_url=repo_url,
                        issue_text=issue_text,
                        base_branch=base_branch,
                        max_files=max_files,
                        max_lines=max_lines
                    )
                
                # Update progress
                progress_bar.progress(100)
                
                # Display results
                if result['status'] == 'completed':
                    status_container.success(f"✅ Success! Pull Request created: {result['pr_url']}")
                    
                    # Display steps
                    with step_container:
                        st.markdown("### Execution Steps")
                        for step in result.get('steps', []):
                            if step.get('success') is True:
                                st.markdown(f"✅ **{step['name'].upper()}**: {step['message']}")
                            elif step.get('success') is False:
                                st.markdown(f"❌ **{step['name'].upper()}**: {step['message']}")
                            else:
                                st.markdown(f"⏳ **{step['name'].upper()}**: {step['message']}")
                    
                    # Show diagnosis
                    if 'diagnosis' in result:
                        st.markdown("### Diagnosis")
                        diag = result['diagnosis']
                        col1, col2 = st.columns(2)
                        with col1:
                            st.write(f"**Summary:** {diag.get('summary', 'N/A')}")
                            st.write(f"**Root Cause:** {diag.get('root_cause', 'N/A')}")
                        with col2:
                            st.write(f"**Complexity:** {diag.get('complexity', 'N/A')}")
                            st.write(f"**Affected Files:** {', '.join(diag.get('affected_files', []))}")
                    
                    # Show plan
                    if 'plan' in result:
                        st.markdown("### Fix Plan")
                        plan = result['plan']
                        st.write(plan.get('approach', 'N/A'))
                        st.write(f"**Files to modify:** {', '.join(plan.get('files_to_modify', []))}")
                    
                    # Show patches
                    if 'patches' in result:
                        st.markdown("### Code Patches")
                        for i, patch in enumerate(result['patches'], 1):
                            with st.expander(f"Patch {i}: {patch['file_path']}"):
                                st.write(f"**Explanation:** {patch['explanation']}")
                                st.code(patch['modified_code'], language='python')
                    
                    # Show validation
                    if 'validation_results' in result:
                        st.markdown("### Validation Results")
                        for val in result['validation_results']:
                            mod = val['modified']
                            st.write(f"**{mod['file']}**")
                            col1, col2, col3, col4 = st.columns(4)
                            with col1:
                                st.metric("Lint Score", f"{mod['lint_score']:.1f}/10")
                            with col2:
                                st.metric("Complexity", f"{mod['complexity_score']:.1f}/10")
                            with col3:
                                st.metric("Maintainability", f"{mod['maintainability_index']:.0f}")
                            with col4:
                                st.metric("Status", "✅ Pass" if mod['passed'] else "⚠️ Review")
                    
                else:
                    status_container.error(f"❌ Agent failed: {result.get('error', 'Unknown error')}")
                    
                    if 'traceback' in result:
                        with st.expander("Error Details"):
                            st.code(result['traceback'])
                    
                    # Still show steps
                    with step_container:
                        st.markdown("### Execution Steps")
                        for step in result.get('steps', []):
                            if step.get('success') is True:
                                st.markdown(f"✅ {step['message']}")
                            elif step.get('success') is False:
                                st.markdown(f"❌ {step['message']}")
                            else:
                                st.markdown(f"⏳ {step['message']}")
            
            except Exception as e:
                progress_bar.progress(0)
                status_container.error(f"❌ Error: {str(e)}")
                st.code(traceback.format_exc())

# PR RANKING MODE
elif mode == "📊 PR Ranking":
    st.markdown("## PR Quality Ranking")
    st.markdown("Analyze and rank all open pull requests in a repository by quality metrics.")
    
    repo_url = st.text_input(
        "Repository",
        placeholder="owner/repo or https://github.com/owner/repo",
        help="Enter repository in format 'owner/repo' or full URL"
    )
    
    if st.button("🔍 Analyze PRs", type="primary", use_container_width=True):
        if not repo_url:
            st.error("Please provide a repository URL.")
        else:
            try:
                github_client = get_github_client()
                pr_scorer = get_pr_scorer()
                storage = get_storage()
                
                # Parse repo URL
                repo_full_name = github_client.parse_repo_url(repo_url)
                
                with st.spinner(f"Fetching PRs from {repo_full_name}..."):
                    # Fetch PRs
                    pr_list = github_client.get_open_pull_requests(repo_full_name)
                    
                    if not pr_list:
                        st.warning("No open pull requests found.")
                    else:
                        st.success(f"Found {len(pr_list)} open PR(s)")
                        
                        # Fetch diffs
                        st.info("Analyzing PR quality with AI...")
                        diff_contents = {}
                        for pr in pr_list[:Config.PR_FETCH_LIMIT]:
                            diff = github_client.get_pr_diff(repo_full_name, pr['number'])
                            diff_contents[pr['number']] = diff
                        
                        # Score and rank
                        ranked_prs = pr_scorer.rank_prs(pr_list[:Config.PR_FETCH_LIMIT], diff_contents)
                        
                        # Save ranking
                        ranking_data = {
                            'repo': repo_full_name,
                            'timestamp': datetime.now().isoformat(),
                            'total_prs': len(pr_list),
                            'analyzed_prs': len(ranked_prs),
                            'rankings': ranked_prs
                        }
                        storage.save_pr_ranking(repo_full_name, ranking_data)
                        
                        # Display results
                        st.markdown("### Top Recommendations")
                        top_prs = pr_scorer.get_top_recommendations(ranked_prs, Config.TOP_RECOMMENDATIONS)
                        
                        for i, pr in enumerate(top_prs, 1):
                            with st.expander(f"#{i} - PR #{pr['pr_number']}: {pr['title']} (Score: {pr['total_score']}/10)", expanded=i<=3):
                                col1, col2 = st.columns([2, 1])
                                
                                with col1:
                                    st.write(f"**Author:** {pr['author']}")
                                    st.write(f"**URL:** [{pr['url']}]({pr['url']})")
                                    
                                    # Metrics
                                    metrics = pr['metrics']
                                    col_a, col_b, col_c, col_d = st.columns(4)
                                    with col_a:
                                        st.metric("Size", f"{metrics['size']:.1f}/10")
                                    with col_b:
                                        st.metric("Recency", f"{metrics['recency']:.1f}/10")
                                    with col_c:
                                        st.metric("Description", f"{metrics['description']:.1f}/10")
                                    with col_d:
                                        st.metric("AI Quality", f"{metrics['ai_quality']:.1f}/10")
                                
                                with col2:
                                    # Recommendation badge
                                    if pr['recommendation'] == 'merge':
                                        st.success("✅ Recommended to Merge")
                                    elif pr['recommendation'] == 'review':
                                        st.warning("⚠️ Needs Review")
                                    else:
                                        st.error("❌ Needs Work")
                                
                                # AI Analysis
                                if 'ai_analysis' in pr:
                                    ai = pr['ai_analysis']
                                    st.markdown("**AI Analysis:**")
                                    if ai.get('strengths'):
                                        st.write("*Strengths:*")
                                        for strength in ai['strengths']:
                                            st.write(f"- {strength}")
                                    if ai.get('weaknesses'):
                                        st.write("*Weaknesses:*")
                                        for weakness in ai['weaknesses']:
                                            st.write(f"- {weakness}")
                        
                        # Full ranking table
                        st.markdown("### All PRs Ranked")
                        df_data = []
                        for pr in ranked_prs:
                            df_data.append({
                                'PR #': pr['pr_number'],
                                'Title': pr['title'][:50] + '...' if len(pr['title']) > 50 else pr['title'],
                                'Score': pr['total_score'],
                                'Recommendation': pr['recommendation'],
                                'Author': pr['author'],
                                'URL': pr['url']
                            })
                        
                        df = pd.DataFrame(df_data)
                        st.dataframe(df, use_container_width=True, hide_index=True)
            
            except Exception as e:
                st.error(f"Error: {str(e)}")
                st.code(traceback.format_exc())

# RUN HISTORY
elif mode == "📜 Run History":
    st.markdown("## Run History")
    st.markdown("View past agent runs and their results.")
    
    storage = get_storage()
    recent_runs = storage.get_recent_runs(20)
    
    if not recent_runs:
        st.info("No runs yet. Start by creating an Issue to PR!")
    else:
        for run in recent_runs:
            status_emoji = "✅" if run['status'] == 'completed' else "❌"
            
            with st.expander(f"{status_emoji} {run['run_id']} - {run.get('issue_summary', 'N/A')[:60]}"):
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"**Run ID:** {run['run_id']}")
                    st.write(f"**Timestamp:** {run['timestamp']}")
                    st.write(f"**Status:** {run['status']}")
                with col2:
                    st.write(f"**Repository:** {run['repo_url']}")
                    if run.get('pr_url'):
                        st.write(f"**PR:** [{run['pr_url']}]({run['pr_url']})")
                
                # Load full details
                if st.button(f"Load Details", key=f"load_{run['run_id']}"):
                    details = storage.load_run(run['run_id'])
                    if details:
                        st.json(details)

# CONFIGURATION
elif mode == "⚙️ Configuration":
    st.markdown("## Configuration")
    
    config_summary = Config.get_summary()
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### API Keys")
        st.write(f"✅ Gemini API Key: {'Configured' if config_summary['has_gemini_key'] else '❌ Not Set'}")
        st.write(f"✅ GitHub Token: {'Configured' if config_summary['has_github_token'] else '❌ Not Set'}")
    
    with col2:
        st.markdown("### Safety Limits")
        st.write(f"Max Files: {config_summary['max_files']}")
        st.write(f"Max Lines: {config_summary['max_lines']}")
    
    st.markdown("### Repository Whitelist")
    if config_summary['whitelist_enabled']:
        st.write(f"{config_summary['whitelisted_repos']} repositories whitelisted")
        st.write("Only these repositories can be accessed by the agent.")
    else:
        st.info("Whitelist disabled - all repositories are accessible")
    
    st.markdown("---")
    st.markdown("### About CodeSentinel")
    st.markdown("""
    **Version:** 1.0.0  
    **Team:** Scaletron AI Collective  
    **Lead:** Utkarsh Bahuguna  
    
    CodeSentinel is an autonomous GitHub AI agent built for the Agentverse hackathon.
    It demonstrates the power of AI-assisted development by autonomously fixing issues
    and helping maintainers curate pull requests.
    """)

# Footer
st.sidebar.markdown("---")
st.sidebar.markdown("### CodeSentinel")
st.sidebar.markdown("Autonomous GitHub AI Agent")
st.sidebar.markdown("*Code that fixes code*")
