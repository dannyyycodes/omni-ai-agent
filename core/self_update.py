"""
OMNI Self-Updater - Autonomous code modification and deployment
"""

import os
import re
import json
import base64
import requests
from datetime import datetime


class SelfUpdater:
    """
    Allows OMNI to modify its own code and deploy updates
    Uses GitHub API to push changes, Railway auto-deploys
    """
    
    def __init__(self, api_hub):
        self.api_hub = api_hub
        self.repo_owner = os.environ.get('GITHUB_OWNER', '')
        self.repo_name = os.environ.get('GITHUB_REPO', '')
    
    def _get_github_token(self):
        """Get GitHub token from API hub or environment"""
        token = self.api_hub.get_key('github') if self.api_hub else None
        return token or os.environ.get('GITHUB_TOKEN', '')
    
    def _github_request(self, endpoint, method='GET', data=None):
        """Make GitHub API request"""
        token = self._get_github_token()
        if not token:
            return {'error': 'GitHub token not configured'}
        
        headers = {
            'Authorization': f'token {token}',
            'Accept': 'application/vnd.github.v3+json'
        }
        
        url = f"https://api.github.com{endpoint}"
        
        try:
            if method == 'GET':
                r = requests.get(url, headers=headers, timeout=30)
            elif method == 'PUT':
                r = requests.put(url, headers=headers, json=data, timeout=30)
            elif method == 'POST':
                r = requests.post(url, headers=headers, json=data, timeout=30)
            else:
                return {'error': f'Unknown method: {method}'}
            
            if r.status_code in [200, 201]:
                return r.json()
            else:
                return {'error': f'GitHub API error {r.status_code}: {r.text[:200]}'}
        except Exception as e:
            return {'error': str(e)}
    
    def get_file(self, path):
        """Get file content from repo"""
        if not self.repo_owner or not self.repo_name:
            return {'error': 'Repository not configured'}
        
        result = self._github_request(f'/repos/{self.repo_owner}/{self.repo_name}/contents/{path}')
        
        if 'content' in result:
            result['decoded'] = base64.b64decode(result['content']).decode('utf-8')
        
        return result
    
    def update_file(self, path, new_content, commit_message):
        """Update a file in the repo"""
        if not self.repo_owner or not self.repo_name:
            return {'error': 'Repository not configured'}
        
        # Get current file SHA
        current = self.get_file(path)
        sha = current.get('sha')
        
        # Encode content
        encoded = base64.b64encode(new_content.encode('utf-8')).decode('utf-8')
        
        data = {
            'message': commit_message,
            'content': encoded
        }
        if sha:
            data['sha'] = sha
        
        return self._github_request(
            f'/repos/{self.repo_owner}/{self.repo_name}/contents/{path}',
            'PUT',
            data
        )
    
    def create_file(self, path, content, commit_message):
        """Create a new file in the repo"""
        return self.update_file(path, content, commit_message)
    
    def analyze_feature_request(self, request, model_router=None):
        """Use AI to analyze what code changes are needed"""
        if not model_router:
            return {'error': 'Model router not available'}
        
        prompt = f"""Analyze this feature request for a Python Flask application:
"{request}"

Return a JSON object with:
1. "files_to_modify": list of file paths that need changes
2. "changes": description of changes needed
3. "new_files": any new files to create
4. "complexity": "simple", "medium", or "complex"

Current codebase structure:
- app.py (main Flask app)
- core/brain.py (AI processing)
- core/memory.py (persistent memory)
- core/projects.py (project management)
- core/self_update.py (this file)
- api/hub.py (API connections)
- api/model_router.py (AI model routing)
- workflows/engine.py (workflow automation)
- web_agent/browser.py (web scraping)
- storage/files.py (file handling)

Return ONLY valid JSON."""
        
        try:
            result = model_router.complete(prompt)
            json_match = re.search(r'\{.*\}', result, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
        except:
            pass
        
        return {'error': 'Could not analyze feature request'}
    
    def generate_code_changes(self, feature_request, analysis, model_router=None):
        """Generate the actual code changes"""
        if not model_router:
            return {'error': 'Model router not available'}
        
        changes = []
        
        for file_path in analysis.get('files_to_modify', []):
            # Get current content
            current = self.get_file(file_path)
            if 'error' in current:
                continue
            
            current_content = current.get('decoded', '')
            
            prompt = f"""Modify this Python code to implement: "{feature_request}"

Current file ({file_path}):
```python
{current_content[:5000]}
```

Analysis: {analysis.get('changes', '')}

Return ONLY the complete modified Python code, no explanations.
Start directly with the code."""
            
            try:
                new_content = model_router.complete(prompt)
                # Clean up response
                new_content = re.sub(r'^```python\n?', '', new_content)
                new_content = re.sub(r'\n?```$', '', new_content)
                
                changes.append({
                    'path': file_path,
                    'content': new_content,
                    'action': 'modify'
                })
            except Exception as e:
                changes.append({
                    'path': file_path,
                    'error': str(e)
                })
        
        return changes
    
    def update(self, feature_request, model_router=None, auto_deploy=True):
        """
        Full self-update process:
        1. Analyze feature request
        2. Generate code changes
        3. Push to GitHub
        4. Railway auto-deploys
        """
        result = {
            'success': False,
            'steps': []
        }
        
        # Step 1: Analyze
        result['steps'].append({'step': 'analyze', 'status': 'running'})
        analysis = self.analyze_feature_request(feature_request, model_router)
        
        if 'error' in analysis:
            result['steps'][-1]['status'] = 'failed'
            result['steps'][-1]['error'] = analysis['error']
            return result
        
        result['steps'][-1]['status'] = 'complete'
        result['steps'][-1]['analysis'] = analysis
        
        # Step 2: Generate changes
        result['steps'].append({'step': 'generate', 'status': 'running'})
        changes = self.generate_code_changes(feature_request, analysis, model_router)
        
        if not changes:
            result['steps'][-1]['status'] = 'failed'
            result['steps'][-1]['error'] = 'No changes generated'
            return result
        
        result['steps'][-1]['status'] = 'complete'
        result['steps'][-1]['changes'] = len(changes)
        
        # Step 3: Push to GitHub
        if auto_deploy:
            result['steps'].append({'step': 'deploy', 'status': 'running'})
            
            for change in changes:
                if 'error' in change:
                    continue
                
                update_result = self.update_file(
                    change['path'],
                    change['content'],
                    f"OMNI Self-Update: {feature_request[:50]}"
                )
                
                if 'error' in update_result:
                    result['steps'][-1]['status'] = 'partial'
                    result['steps'][-1]['error'] = update_result['error']
                else:
                    result['steps'][-1]['pushed'] = result['steps'][-1].get('pushed', 0) + 1
            
            if result['steps'][-1].get('pushed', 0) > 0:
                result['steps'][-1]['status'] = 'complete'
                result['success'] = True
                result['message'] = 'Changes pushed to GitHub. Railway will auto-deploy in ~2 minutes.'
        else:
            result['changes'] = changes
            result['message'] = 'Changes generated. Review and confirm to deploy.'
        
        return result
    
    def rollback(self, commit_sha=None):
        """Rollback to a previous commit"""
        # This would require more complex Git operations
        # For now, return instructions
        return {
            'message': 'To rollback, go to your GitHub repo, find the previous commit, and revert.'
        }
