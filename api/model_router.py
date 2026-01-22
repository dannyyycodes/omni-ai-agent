"""
OMNI Model Router - Smart AI model selection and routing
Automatically picks the best model for each task
"""

import os
import requests
from datetime import datetime


# Available models and their capabilities
MODELS = {
    'claude-3.5-sonnet': {
        'provider': 'anthropic',
        'openrouter_id': 'anthropic/claude-3.5-sonnet',
        'capabilities': ['chat', 'code', 'analysis', 'vision'],
        'context': 200000,
        'cost': 'medium',
        'speed': 'fast',
        'quality': 'excellent'
    },
    'claude-3-opus': {
        'provider': 'anthropic',
        'openrouter_id': 'anthropic/claude-3-opus',
        'capabilities': ['chat', 'code', 'analysis', 'reasoning', 'vision'],
        'context': 200000,
        'cost': 'high',
        'speed': 'medium',
        'quality': 'best'
    },
    'gpt-4-turbo': {
        'provider': 'openai',
        'openrouter_id': 'openai/gpt-4-turbo',
        'capabilities': ['chat', 'code', 'analysis', 'vision'],
        'context': 128000,
        'cost': 'high',
        'speed': 'medium',
        'quality': 'excellent'
    },
    'gpt-4o': {
        'provider': 'openai',
        'openrouter_id': 'openai/gpt-4o',
        'capabilities': ['chat', 'code', 'analysis', 'vision', 'audio'],
        'context': 128000,
        'cost': 'medium',
        'speed': 'fast',
        'quality': 'excellent'
    },
    'gpt-4o-mini': {
        'provider': 'openai',
        'openrouter_id': 'openai/gpt-4o-mini',
        'capabilities': ['chat', 'code'],
        'context': 128000,
        'cost': 'low',
        'speed': 'very_fast',
        'quality': 'good'
    },
    'gemini-pro': {
        'provider': 'google',
        'openrouter_id': 'google/gemini-pro',
        'capabilities': ['chat', 'code', 'analysis'],
        'context': 32000,
        'cost': 'low',
        'speed': 'fast',
        'quality': 'good'
    },
    'mixtral-8x7b': {
        'provider': 'mistral',
        'openrouter_id': 'mistralai/mixtral-8x7b-instruct',
        'capabilities': ['chat', 'code'],
        'context': 32000,
        'cost': 'very_low',
        'speed': 'very_fast',
        'quality': 'good'
    },
    'llama-3-70b': {
        'provider': 'meta',
        'openrouter_id': 'meta-llama/llama-3-70b-instruct',
        'capabilities': ['chat', 'code'],
        'context': 8000,
        'cost': 'low',
        'speed': 'fast',
        'quality': 'good'
    }
}


class ModelRouter:
    """Routes requests to the best available AI model"""
    
    def __init__(self, api_hub):
        self.api_hub = api_hub
        self.default_model = os.environ.get('DEFAULT_MODEL', 'claude-3.5-sonnet')
        self.fallback_model = 'gpt-4o-mini'
    
    def _get_api_key(self, provider=None):
        """Get API key for provider"""
        # OpenRouter is our primary gateway
        key = self.api_hub.get_key('openrouter') if self.api_hub else None
        if key:
            return key, 'openrouter'
        
        # Fallback to direct provider keys
        if provider == 'openai':
            key = self.api_hub.get_key('openai') if self.api_hub else None
            if key:
                return key, 'openai'
        
        if provider == 'anthropic':
            key = self.api_hub.get_key('anthropic') if self.api_hub else None
            if key:
                return key, 'anthropic'
        
        # Check environment
        for env_var, gateway in [
            ('OPENROUTER_API_KEY', 'openrouter'),
            ('OPENAI_API_KEY', 'openai'),
            ('ANTHROPIC_API_KEY', 'anthropic')
        ]:
            key = os.environ.get(env_var)
            if key:
                return key, gateway
        
        return None, None
    
    def select_model(self, task_type='chat', prefer_fast=False, prefer_cheap=False):
        """Select the best model for a task"""
        # Check what's available
        key, gateway = self._get_api_key()
        if not key:
            return None
        
        if prefer_cheap:
            return 'gpt-4o-mini'
        
        if prefer_fast:
            return 'gpt-4o-mini'
        
        if task_type == 'code':
            return 'claude-3.5-sonnet'
        
        if task_type == 'reasoning':
            return 'claude-3-opus'
        
        return self.default_model
    
    def complete(self, prompt, system=None, model=None, max_tokens=2000, temperature=0.7):
        """Make a completion request"""
        model = model or self.default_model
        model_config = MODELS.get(model, MODELS.get(self.default_model))
        
        key, gateway = self._get_api_key(model_config.get('provider'))
        
        if not key:
            return "Error: No AI API key configured. Please add OPENROUTER_API_KEY to environment variables."
        
        try:
            if gateway == 'openrouter':
                return self._complete_openrouter(prompt, system, model_config, key, max_tokens, temperature)
            elif gateway == 'openai':
                return self._complete_openai(prompt, system, model_config, key, max_tokens, temperature)
            elif gateway == 'anthropic':
                return self._complete_anthropic(prompt, system, model_config, key, max_tokens, temperature)
            else:
                return "Error: Unknown API gateway"
        except Exception as e:
            return f"Error: {str(e)}"
    
    def _complete_openrouter(self, prompt, system, model_config, key, max_tokens, temperature):
        """Complete via OpenRouter"""
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://omni.up.railway.app",
            },
            json={
                "model": model_config.get('openrouter_id', 'anthropic/claude-3.5-sonnet'),
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature
            },
            timeout=120
        )
        
        if response.status_code == 200:
            return response.json()['choices'][0]['message']['content']
        else:
            return f"API Error: {response.status_code} - {response.text[:200]}"
    
    def _complete_openai(self, prompt, system, model_config, key, max_tokens, temperature):
        """Complete via OpenAI directly"""
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        
        response = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json"
            },
            json={
                "model": "gpt-4-turbo-preview",
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature
            },
            timeout=120
        )
        
        if response.status_code == 200:
            return response.json()['choices'][0]['message']['content']
        else:
            return f"API Error: {response.status_code}"
    
    def _complete_anthropic(self, prompt, system, model_config, key, max_tokens, temperature):
        """Complete via Anthropic directly"""
        response = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": key,
                "Content-Type": "application/json",
                "anthropic-version": "2023-06-01"
            },
            json={
                "model": "claude-3-5-sonnet-20241022",
                "max_tokens": max_tokens,
                "system": system or "You are a helpful assistant.",
                "messages": [{"role": "user", "content": prompt}]
            },
            timeout=120
        )
        
        if response.status_code == 200:
            return response.json()['content'][0]['text']
        else:
            return f"API Error: {response.status_code}"
    
    def list_available(self):
        """List available models"""
        key, gateway = self._get_api_key()
        
        available = []
        for model_id, config in MODELS.items():
            available.append({
                'id': model_id,
                'provider': config['provider'],
                'capabilities': config['capabilities'],
                'quality': config['quality'],
                'speed': config['speed'],
                'cost': config['cost'],
                'available': bool(key)
            })
        
        return available
    
    def get_default(self):
        """Get current default model"""
        return {
            'model': self.default_model,
            'config': MODELS.get(self.default_model, {})
        }
    
    def set_default(self, model):
        """Set default model"""
        if model in MODELS:
            self.default_model = model
            return True
        return False
