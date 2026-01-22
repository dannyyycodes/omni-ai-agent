"""
OMNI Workflow Engine - n8n-style automation via natural language
"""

import os
import json
import uuid
import threading
import time
from datetime import datetime, timedelta
from croniter import croniter

try:
    from sqlalchemy import create_engine, Column, String, Text, DateTime, Boolean, Integer
    from sqlalchemy.ext.declarative import declarative_base
    from sqlalchemy.orm import sessionmaker
    HAS_SQLALCHEMY = True
    Base = declarative_base()
except ImportError:
    HAS_SQLALCHEMY = False
    Base = object

try:
    from croniter import croniter
    HAS_CRONITER = True
except ImportError:
    HAS_CRONITER = False


class Workflow(Base) if HAS_SQLALCHEMY else object:
    """Workflow model"""
    if HAS_SQLALCHEMY:
        __tablename__ = 'workflows'
        
        id = Column(String(64), primary_key=True)
        name = Column(String(200), nullable=False)
        project_id = Column(String(64), nullable=True)
        description = Column(Text, nullable=True)
        trigger = Column(String(200), nullable=True)  # Cron expression or event
        steps = Column(Text, nullable=True)  # JSON array
        enabled = Column(Boolean, default=True)
        run_count = Column(Integer, default=0)
        last_run = Column(DateTime, nullable=True)
        next_run = Column(DateTime, nullable=True)
        created_at = Column(DateTime, default=datetime.utcnow)


class WorkflowEngine:
    """
    Executes automated workflows
    Supports cron schedules, webhooks, and event triggers
    """
    
    def __init__(self, database_url=None, api_hub=None):
        self.database_url = database_url or os.environ.get('DATABASE_URL', 'sqlite:///omni.db')
        self.api_hub = api_hub
        
        if self.database_url.startswith('postgres://'):
            self.database_url = self.database_url.replace('postgres://', 'postgresql://', 1)
        
        self._init_database()
        
        # Action handlers
        self.actions = {
            'generate_video': self._action_generate_video,
            'post_social': self._action_post_social,
            'send_email': self._action_send_email,
            'scrape_web': self._action_scrape_web,
            'ai_generate': self._action_ai_generate,
            'webhook': self._action_webhook,
            'delay': self._action_delay,
            'condition': self._action_condition,
        }
        
        # Start scheduler thread
        self.running = True
        self.scheduler_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
        self.scheduler_thread.start()
    
    def _init_database(self):
        """Initialize database"""
        if not HAS_SQLALCHEMY:
            self.workflows = []
            self.storage_file = 'omni_workflows.json'
            self._load_file_storage()
            return
        
        try:
            self.engine = create_engine(self.database_url)
            Base.metadata.create_all(self.engine)
            Session = sessionmaker(bind=self.engine)
            self.session = Session()
            self.use_db = True
        except:
            self.use_db = False
            self.workflows = []
            self.storage_file = 'omni_workflows.json'
            self._load_file_storage()
    
    def _load_file_storage(self):
        try:
            if os.path.exists(self.storage_file):
                with open(self.storage_file, 'r') as f:
                    self.workflows = json.load(f)
        except:
            self.workflows = []
    
    def _save_file_storage(self):
        try:
            with open(self.storage_file, 'w') as f:
                json.dump(self.workflows, f)
        except:
            pass
    
    def create(self, name, project_id=None, trigger='manual', steps=None, description=''):
        """Create a new workflow"""
        workflow_id = str(uuid.uuid4())[:8]
        
        # Calculate next run if cron trigger
        next_run = None
        if HAS_CRONITER and trigger and trigger != 'manual':
            try:
                cron = croniter(trigger, datetime.now())
                next_run = cron.get_next(datetime)
            except:
                pass
        
        if HAS_SQLALCHEMY and getattr(self, 'use_db', False):
            try:
                workflow = Workflow(
                    id=workflow_id,
                    name=name,
                    project_id=project_id,
                    description=description,
                    trigger=trigger,
                    steps=json.dumps(steps or []),
                    enabled=True,
                    next_run=next_run
                )
                self.session.add(workflow)
                self.session.commit()
                
                return {
                    'id': workflow_id,
                    'name': name,
                    'trigger': trigger,
                    'steps': steps or [],
                    'enabled': True
                }
            except:
                self.session.rollback()
                raise
        else:
            workflow = {
                'id': workflow_id,
                'name': name,
                'project_id': project_id,
                'description': description,
                'trigger': trigger,
                'steps': steps or [],
                'enabled': True,
                'run_count': 0,
                'next_run': next_run.isoformat() if next_run else None
            }
            self.workflows.append(workflow)
            self._save_file_storage()
            return workflow
    
    def get(self, workflow_id):
        """Get workflow by ID"""
        if HAS_SQLALCHEMY and getattr(self, 'use_db', False):
            try:
                w = self.session.query(Workflow).filter(Workflow.id == workflow_id).first()
                if w:
                    return {
                        'id': w.id,
                        'name': w.name,
                        'project_id': w.project_id,
                        'trigger': w.trigger,
                        'steps': json.loads(w.steps) if w.steps else [],
                        'enabled': w.enabled,
                        'run_count': w.run_count
                    }
            except:
                pass
            return None
        else:
            for w in self.workflows:
                if w['id'] == workflow_id:
                    return w
            return None
    
    def list_all(self, project_id=None):
        """List all workflows"""
        if HAS_SQLALCHEMY and getattr(self, 'use_db', False):
            try:
                query = self.session.query(Workflow)
                if project_id:
                    query = query.filter(Workflow.project_id == project_id)
                
                workflows = query.order_by(Workflow.created_at.desc()).all()
                return [
                    {
                        'id': w.id,
                        'name': w.name,
                        'project_id': w.project_id,
                        'trigger': w.trigger,
                        'enabled': w.enabled,
                        'run_count': w.run_count,
                        'last_run': w.last_run.isoformat() if w.last_run else None
                    }
                    for w in workflows
                ]
            except:
                return []
        else:
            if project_id:
                return [w for w in self.workflows if w.get('project_id') == project_id]
            return self.workflows
    
    def toggle(self, workflow_id):
        """Toggle workflow enabled state"""
        if HAS_SQLALCHEMY and getattr(self, 'use_db', False):
            try:
                w = self.session.query(Workflow).filter(Workflow.id == workflow_id).first()
                if w:
                    w.enabled = not w.enabled
                    self.session.commit()
                    return {'enabled': w.enabled}
            except:
                self.session.rollback()
        else:
            for w in self.workflows:
                if w['id'] == workflow_id:
                    w['enabled'] = not w.get('enabled', True)
                    self._save_file_storage()
                    return {'enabled': w['enabled']}
        
        return {'error': 'Workflow not found'}
    
    def run(self, workflow_id, context=None):
        """Run a workflow immediately"""
        workflow = self.get(workflow_id)
        if not workflow:
            return {'error': 'Workflow not found'}
        
        steps = workflow.get('steps', [])
        results = []
        ctx = context or {}
        
        for i, step in enumerate(steps):
            action = step.get('action')
            params = step.get('params', {})
            
            handler = self.actions.get(action)
            if handler:
                try:
                    result = handler(params, ctx)
                    results.append({'step': i + 1, 'action': action, 'result': result})
                    ctx.update(result.get('output', {}))
                except Exception as e:
                    results.append({'step': i + 1, 'action': action, 'error': str(e)})
                    break
            else:
                results.append({'step': i + 1, 'action': action, 'error': 'Unknown action'})
        
        # Update run count
        self._update_run_stats(workflow_id)
        
        return {
            'workflow': workflow['name'],
            'steps_completed': len(results),
            'results': results
        }
    
    def _update_run_stats(self, workflow_id):
        """Update workflow run statistics"""
        if HAS_SQLALCHEMY and getattr(self, 'use_db', False):
            try:
                w = self.session.query(Workflow).filter(Workflow.id == workflow_id).first()
                if w:
                    w.run_count = (w.run_count or 0) + 1
                    w.last_run = datetime.utcnow()
                    
                    # Calculate next run
                    if HAS_CRONITER and w.trigger and w.trigger != 'manual':
                        try:
                            cron = croniter(w.trigger, datetime.now())
                            w.next_run = cron.get_next(datetime)
                        except:
                            pass
                    
                    self.session.commit()
            except:
                self.session.rollback()
        else:
            for w in self.workflows:
                if w['id'] == workflow_id:
                    w['run_count'] = w.get('run_count', 0) + 1
                    w['last_run'] = datetime.utcnow().isoformat()
                    self._save_file_storage()
                    break
    
    def _scheduler_loop(self):
        """Background scheduler loop"""
        while self.running:
            try:
                self._check_scheduled_workflows()
            except:
                pass
            time.sleep(60)  # Check every minute
    
    def _check_scheduled_workflows(self):
        """Check and run due workflows"""
        now = datetime.utcnow()
        
        workflows = self.list_all()
        for w in workflows:
            if not w.get('enabled'):
                continue
            
            trigger = w.get('trigger')
            if not trigger or trigger == 'manual':
                continue
            
            # Check if due
            next_run = w.get('next_run')
            if next_run:
                if isinstance(next_run, str):
                    next_run = datetime.fromisoformat(next_run.replace('Z', '+00:00'))
                
                if now >= next_run:
                    print(f"Running scheduled workflow: {w['name']}")
                    self.run(w['id'])
    
    # Action Handlers
    
    def _action_generate_video(self, params, ctx):
        """Generate video via Kie.ai"""
        if not self.api_hub:
            return {'success': False, 'error': 'API hub not available'}
        
        prompt = params.get('prompt', ctx.get('prompt', 'Generate a video'))
        
        result = self.api_hub.call('kieai', '/generate', 'POST', {
            'prompt': prompt
        })
        
        return {'success': 'error' not in result, 'output': result}
    
    def _action_post_social(self, params, ctx):
        """Post to social media via Blotato"""
        if not self.api_hub:
            return {'success': False, 'error': 'API hub not available'}
        
        platforms = params.get('platforms', ['tiktok'])
        content = params.get('content', ctx.get('video_url', ''))
        
        results = {}
        for platform in platforms:
            result = self.api_hub.call('blotato', '/post', 'POST', {
                'platform': platform,
                'content': content
            })
            results[platform] = result
        
        return {'success': True, 'output': {'post_results': results}}
    
    def _action_send_email(self, params, ctx):
        """Send email via SendGrid"""
        if not self.api_hub:
            return {'success': False, 'error': 'API hub not available'}
        
        result = self.api_hub.call('sendgrid', '/mail/send', 'POST', {
            'to': params.get('to'),
            'subject': params.get('subject'),
            'body': params.get('body', ctx.get('content', ''))
        })
        
        return {'success': 'error' not in result, 'output': result}
    
    def _action_scrape_web(self, params, ctx):
        """Scrape a website"""
        import requests
        from bs4 import BeautifulSoup
        
        url = params.get('url')
        selector = params.get('selector', 'body')
        
        try:
            r = requests.get(url, timeout=30)
            soup = BeautifulSoup(r.text, 'html.parser')
            elements = soup.select(selector)
            data = [el.get_text(strip=True) for el in elements]
            return {'success': True, 'output': {'scraped_data': data}}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _action_ai_generate(self, params, ctx):
        """Generate content via AI"""
        # This would use the model router
        return {'success': True, 'output': {'generated': 'AI content placeholder'}}
    
    def _action_webhook(self, params, ctx):
        """Call a webhook"""
        import requests
        
        url = params.get('url')
        method = params.get('method', 'POST')
        data = params.get('data', ctx)
        
        try:
            if method.upper() == 'GET':
                r = requests.get(url, params=data, timeout=30)
            else:
                r = requests.post(url, json=data, timeout=30)
            
            return {'success': r.status_code < 400, 'output': {'status': r.status_code}}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _action_delay(self, params, ctx):
        """Wait for a specified duration"""
        seconds = params.get('seconds', 0)
        time.sleep(min(seconds, 300))  # Max 5 minute delay
        return {'success': True, 'output': {}}
    
    def _action_condition(self, params, ctx):
        """Conditional logic"""
        condition = params.get('condition', 'true')
        # Simple evaluation - in production, use safe eval
        return {'success': True, 'output': {'condition_met': True}}
    
    def delete(self, workflow_id):
        """Delete a workflow"""
        if HAS_SQLALCHEMY and getattr(self, 'use_db', False):
            try:
                w = self.session.query(Workflow).filter(Workflow.id == workflow_id).first()
                if w:
                    self.session.delete(w)
                    self.session.commit()
                    return True
            except:
                self.session.rollback()
            return False
        else:
            self.workflows = [w for w in self.workflows if w['id'] != workflow_id]
            self._save_file_storage()
            return True
    
    def stop(self):
        """Stop the scheduler"""
        self.running = False
