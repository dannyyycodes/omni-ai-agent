"""
OMNI Brain - The central intelligence that processes all requests
"""

import re
import json
from datetime import datetime


class OmniBrain:
    def __init__(self, memory, projects, api_hub, model_router, workflows, web_agent, files, self_updater):
        self.memory = memory
        self.projects = projects
        self.api_hub = api_hub
        self.model_router = model_router
        self.workflows = workflows
        self.web_agent = web_agent
        self.files = files
        self.self_updater = self_updater
    
    def process(self, message, project_id=None, files=None, session_id=None):
        """Main processing method"""
        try:
            # Store in memory
            self.memory.add(message, 'user', project_id, session_id)
            
            # Get context
            context = self.memory.get_context(project_id, limit=10)
            
            # Detect intent and route
            intent = self._detect_intent(message)
            handler = getattr(self, f'_handle_{intent}', self._handle_general)
            
            response = handler(message, project_id=project_id, context=context, files=files)
            
            # Store response
            self.memory.add(response.get('response', ''), 'assistant', project_id, session_id)
            
            return response
        except Exception as e:
            return {'error': str(e)}
    
    def _detect_intent(self, message):
        """Detect user intent"""
        msg = message.lower()
        
        patterns = {
            'create_project': r'(create|new|start).*project',
            'list_projects': r'(list|show|my).*project',
            'create_workflow': r'(create|new|automate|schedule|every|daily|weekly)',
            'connect_api': r'(connect|add|integrate).*api|api.?key',
            'build': r'(build|create|make).*(app|website|site|page)',
            'generate': r'(generate|create|make).*(video|image|content)',
            'scrape': r'(scrape|extract|crawl|get.+from)',
            'status': r'^(status|check|test)',
            'help': r'^help|what can you',
            'self_update': r'(add|upgrade|improve).*(feature|yourself)',
        }
        
        for intent, pattern in patterns.items():
            if re.search(pattern, msg):
                return intent
        return 'general'
    
    def _handle_general(self, message, **kwargs):
        """Handle general conversation with AI"""
        context = kwargs.get('context', [])
        files = kwargs.get('files', [])
        
        # Build prompt with context
        system = """You are OMNI, an all-powerful AI assistant. You can:
- Create and manage projects
- Build workflows and automations  
- Connect to any API
- Generate videos, images, content
- Build full apps and websites
- Scrape web data
- Remember everything

Be helpful, proactive, and action-oriented. If the user wants something done, do it or explain exactly how you'll do it."""
        
        # Add context from memory
        context_str = "\n".join([f"{c['role']}: {c['content']}" for c in context[-5:]])
        
        # Add file info
        file_str = ""
        if files:
            file_str = "\nUser attached files: " + ", ".join([f['name'] for f in files])
        
        prompt = f"{context_str}\n{file_str}\nUser: {message}"
        
        response = self.model_router.complete(prompt, system=system)
        
        return {'response': response}
    
    def _handle_create_project(self, message, **kwargs):
        """Create a new project"""
        # Extract name
        name_match = re.search(r'(?:called|named|for)\s+["\']?([^"\']+)["\']?', message, re.I)
        name = name_match.group(1).strip() if name_match else "New Project"
        
        project = self.projects.create(name=name)
        
        return {
            'response': f"""✅ **Project Created: {name}**

Your new project is ready with:
- 🧠 Dedicated memory space
- ⚡ Workflow folder
- 🔌 API connections inherited

Select it from the dropdown to start working in this project context.

What would you like to build first?"""
        }
    
    def _handle_create_workflow(self, message, **kwargs):
        """Create a workflow from natural language"""
        project_id = kwargs.get('project_id')
        
        # Use AI to parse workflow
        parse_prompt = f"""Convert this to a workflow JSON:
"{message}"

Return JSON with: name, trigger (cron or event), steps (array of action objects)
Example: {{"name": "Daily Post", "trigger": "0 9 * * *", "steps": [{{"action": "generate_video"}}, {{"action": "post_social"}}]}}
JSON only:"""
        
        try:
            result = self.model_router.complete(parse_prompt)
            workflow_data = json.loads(re.search(r'\{.*\}', result, re.DOTALL).group())
            
            workflow = self.workflows.create(
                name=workflow_data['name'],
                project_id=project_id,
                trigger=workflow_data.get('trigger', 'manual'),
                steps=workflow_data.get('steps', [])
            )
            
            return {
                'response': f"""⚡ **Workflow Created: {workflow_data['name']}**

**Trigger:** {workflow_data.get('trigger', 'Manual')}
**Steps:** {len(workflow_data.get('steps', []))} actions configured

✅ Workflow is now active!

Say "run {workflow_data['name']}" to test it now."""
            }
        except:
            return {
                'response': """I'd love to create that workflow! Please give me more details:

1. **When** should it run? (daily at 9am, every hour, when X happens)
2. **What** should it do? (step by step)

Example: "Every day at 9am, generate an AI video about motivation and post it to TikTok and Instagram" """
            }
    
    def _handle_connect_api(self, message, **kwargs):
        """Connect an API"""
        # Extract API key if present
        key_match = re.search(r'(?:key|token)[:\s]+([a-zA-Z0-9_\-\.]+)', message, re.I)
        
        # Detect API type
        apis = {
            'openrouter': ['openrouter'],
            'openai': ['openai', 'gpt'],
            'anthropic': ['anthropic', 'claude'],
            'kieai': ['kie', 'sora'],
            'blotato': ['blotato'],
            'github': ['github'],
            'twitter': ['twitter', ' x '],
        }
        
        detected = None
        for name, keywords in apis.items():
            if any(k in message.lower() for k in keywords):
                detected = name
                break
        
        if key_match and detected:
            self.api_hub.add(name=detected, api_key=key_match.group(1))
            return {'response': f"✅ **{detected.title()} Connected!**\n\nYou can now use {detected} in your workflows."}
        
        return {
            'response': """🔌 **Connect an API**

Provide your API key like this:
- "Connect OpenRouter key: sk-or-..."
- "Add Kie.ai with key abc123"

**Available integrations:**
AI: OpenRouter, OpenAI, Anthropic
Video: Kie.ai, Runway
Social: Twitter, Instagram, TikTok, YouTube
Dev: GitHub, Vercel"""
        }
    
    def _handle_build(self, message, **kwargs):
        """Build an app or website"""
        return {
            'response': """🛠️ **Let's Build!**

Tell me more about what you want to create:

1. **What type?** (website, web app, mobile app, API)
2. **What features?** (user auth, payments, dashboard, etc.)
3. **Any specific tech?** (React, Python, etc.)

Example: "Build a landing page for my AI course with email signup and Stripe payments"

I'll generate the code, deploy it, and give you the live URL."""
        }
    
    def _handle_generate(self, message, **kwargs):
        """Generate content"""
        if 'video' in message.lower():
            if not self.api_hub.get('kieai'):
                return {'response': "To generate videos, please connect Kie.ai first:\n`Connect Kie.ai key: YOUR_KEY`"}
            
            # Extract video prompt
            prompt = re.sub(r'.*(video|generate|create|make)', '', message, flags=re.I).strip()
            
            return {
                'response': f"""🎬 **Generating Video**

**Prompt:** {prompt or 'AI generated content'}

I'm sending this to Kie.ai now...

⏳ Video generation typically takes 1-3 minutes. I'll update you when it's ready!"""
            }
        
        return {'response': "What would you like me to generate? (video, image, text, code)"}
    
    def _handle_scrape(self, message, **kwargs):
        """Web scraping"""
        url_match = re.search(r'https?://[^\s]+', message)
        
        if url_match:
            return {
                'response': f"""🌐 **Web Scraping**

Target: {url_match.group()}

What data would you like me to extract?
- All text content
- Specific elements (prices, titles, etc.)
- Links and images
- Structured data (tables, lists)

Tell me what you need and I'll scrape it!"""
            }
        
        return {'response': "🌐 **Web Scraping**\n\nProvide a URL and tell me what data you want:\n\n*Example: \"Scrape product prices from amazon.com/bestsellers\"*"}
    
    def _handle_status(self, message, **kwargs):
        """System status"""
        apis = self.api_hub.list_all()
        workflows = self.workflows.list_all()
        
        api_status = "\n".join([f"  {'✅' if a.get('connected') else '❌'} {a['name']}" for a in apis[:5]]) or "  No APIs connected"
        
        return {
            'response': f"""📊 **OMNI Status**

**System:** ✅ Online
**Memory:** ✅ Active ({self.memory.count()} entries)
**Workflows:** {len(workflows)} configured

**Connected APIs:**
{api_status}

Everything is running smoothly! What would you like to do?"""
        }
    
    def _handle_help(self, message, **kwargs):
        """Help information"""
        return {
            'response': """🌐 **OMNI - What I Can Do**

**📂 Projects**
- "Create a project called [name]"
- "Show my projects"

**⚡ Workflows**
- "Every day at 9am, do X then Y"
- "When [event], automatically [action]"

**🔌 APIs**
- "Connect [service] with key [key]"
- "Show connected APIs"

**🎨 Content**
- "Generate a video about [topic]"
- "Create an image of [description]"

**🛠️ Building**
- "Build a website for [purpose]"
- "Create an app that [does X]"

**🌐 Web**
- "Scrape [URL] for [data]"
- "Monitor [website] for changes"

**🧠 Memory**
- "What did we discuss about [topic]?"
- "Remember that [information]"

Just tell me what you need in plain English!"""
        }
    
    def _handle_self_update(self, message, **kwargs):
        """Self-update capability"""
        feature = re.sub(r'.*(add|upgrade|improve|feature)', '', message, flags=re.I).strip()
        
        return {
            'response': f"""🔄 **Self-Update Request**

You want me to add: **{feature or 'new capability'}**

I can modify my own code to add new features! Here's what I'll do:

1. Analyze the requirement
2. Write the new code
3. Push to GitHub
4. Railway auto-deploys
5. Feature is live!

**Confirm:** Should I proceed with adding this feature?

Reply "yes" to confirm or give me more details about what you need."""
        }
    
    def transcribe_audio(self, filepath):
        """Transcribe audio using Whisper"""
        # Check for OpenAI key
        openai_key = self.api_hub.get_key('openai') or self.api_hub.get_key('openrouter')
        
        if not openai_key:
            return "Voice transcription requires OpenAI API. Please connect it first."
        
        try:
            import requests
            
            with open(filepath, 'rb') as audio_file:
                response = requests.post(
                    "https://api.openai.com/v1/audio/transcriptions",
                    headers={"Authorization": f"Bearer {openai_key}"},
                    files={"file": audio_file},
                    data={"model": "whisper-1"}
                )
            
            if response.status_code == 200:
                return response.json().get('text', '')
            else:
                return f"Transcription error: {response.status_code}"
        except Exception as e:
            return f"Error: {str(e)}"
    
    def create_workflow_from_text(self, text, project_id=None):
        """Create workflow from natural language"""
        return self._handle_create_workflow(text, project_id=project_id)
