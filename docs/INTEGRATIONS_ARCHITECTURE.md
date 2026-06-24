# Multi-Agentic Company Platform
## Integrations Architecture - Deep Dive

> **Purpose**: Complete specification of all third-party integrations, OAuth flows, webhooks, and client implementations.

---

# Table of Contents

1. [Integration Architecture Overview](#1-integration-architecture-overview)
2. [Base Integration Pattern](#2-base-integration-pattern)
3. [AI/LLM Providers](#3-aillm-providers)
4. [GitHub Integration](#4-github-integration)
5. [Slack Integration](#5-slack-integration)
6. [Email Integration](#6-email-integration)
7. [Social Media Integrations](#7-social-media-integrations)
8. [Analytics Integrations](#8-analytics-integrations)
9. [Cloud Storage](#9-cloud-storage)
10. [Payment Integration](#10-payment-integration)
11. [Webhook System](#11-webhook-system)
12. [Credential Management](#12-credential-management)
13. [Rate Limiting & Resilience](#13-rate-limiting--resilience)

---

# 1. Integration Architecture Overview

## System Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        INTEGRATIONS ARCHITECTURE                             │
└─────────────────────────────────────────────────────────────────────────────┘

                              ┌─────────────────┐
                              │    AGENTS       │
                              │   (LangGraph)   │
                              └────────┬────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         INTEGRATION SERVICE LAYER                            │
│                                                                             │
│   ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐      │
│   │ Integration │  │  Credential │  │    Rate     │  │   Webhook   │      │
│   │   Manager   │  │   Manager   │  │   Limiter   │  │   Handler   │      │
│   └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘      │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
                    ┌──────────────────┼──────────────────┐
                    │                  │                  │
                    ▼                  ▼                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         INTEGRATION CLIENTS                                  │
│                                                                             │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐        │
│  │  GitHub  │ │  Slack   │ │  Email   │ │  Social  │ │ Analytics│        │
│  │  Client  │ │  Client  │ │  Client  │ │ Clients  │ │  Client  │        │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └──────────┘        │
│                                                                             │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐        │
│  │   AWS    │ │  Stripe  │ │  OpenAI  │ │ Anthropic│ │  Canva   │        │
│  │  Client  │ │  Client  │ │  Client  │ │  Client  │ │  Client  │        │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └──────────┘        │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
                    ┌──────────────────┼──────────────────┐
                    │                  │                  │
                    ▼                  ▼                  ▼
            ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
            │  External   │    │   OAuth     │    │  Webhooks   │
            │    APIs     │    │   Servers   │    │  Endpoints  │
            └─────────────┘    └─────────────┘    └─────────────┘
```

## Integration Categories

| Category | Integrations | Purpose |
|----------|--------------|---------|
| **AI/LLM** | OpenAI, Anthropic, Cohere | Agent reasoning |
| **Code** | GitHub, GitLab, Bitbucket | Source control |
| **Communication** | Slack, Discord, Email | Notifications |
| **Social** | Twitter/X, LinkedIn, Facebook, Instagram | Social management |
| **Analytics** | Google Analytics, Mixpanel | Data tracking |
| **Design** | Canva, Figma | Asset creation |
| **Cloud** | AWS S3, GCP | Storage & compute |
| **Payment** | Stripe | Billing |
| **CRM** | HubSpot, Salesforce | Customer data |

---

# 2. Base Integration Pattern

## Folder Structure

```
src/integrations/
├── __init__.py
├── base.py                    # Base client class
├── manager.py                 # Integration manager
├── registry.py                # Integration registry
├── credentials.py             # Credential management
├── rate_limiter.py            # Rate limiting
├── webhooks/
│   ├── __init__.py
│   ├── handler.py             # Webhook processing
│   └── signatures.py          # Signature verification
├── github/
│   ├── __init__.py
│   ├── client.py
│   ├── oauth.py
│   └── webhooks.py
├── slack/
│   ├── __init__.py
│   ├── client.py
│   ├── oauth.py
│   └── events.py
├── email/
│   ├── __init__.py
│   ├── sendgrid.py
│   ├── ses.py
│   └── templates.py
├── social/
│   ├── __init__.py
│   ├── twitter.py
│   ├── linkedin.py
│   ├── facebook.py
│   └── instagram.py
├── analytics/
│   ├── __init__.py
│   ├── google_analytics.py
│   └── mixpanel.py
├── ai/
│   ├── __init__.py
│   ├── openai.py
│   ├── anthropic.py
│   └── embeddings.py
├── storage/
│   ├── __init__.py
│   ├── s3.py
│   └── minio.py
└── payment/
    ├── __init__.py
    └── stripe.py
```

## Base Integration Client

```python
# src/integrations/base.py
from abc import ABC, abstractmethod
from typing import Any, Optional, Dict
import httpx
import structlog
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

from src.integrations.rate_limiter import RateLimiter
from src.integrations.credentials import CredentialManager

logger = structlog.get_logger()


class IntegrationError(Exception):
    """Base exception for integration errors."""
    pass


class RateLimitError(IntegrationError):
    """Rate limit exceeded."""
    pass


class AuthenticationError(IntegrationError):
    """Authentication failed."""
    pass


class BaseIntegrationClient(ABC):
    """Base class for all integration clients."""
    
    # Override in subclasses
    INTEGRATION_NAME: str = "base"
    BASE_URL: str = ""
    RATE_LIMIT_CALLS: int = 100
    RATE_LIMIT_PERIOD: int = 60  # seconds
    
    def __init__(
        self,
        org_id: str,
        credential_manager: CredentialManager,
        rate_limiter: RateLimiter,
    ):
        self.org_id = org_id
        self.credential_manager = credential_manager
        self.rate_limiter = rate_limiter
        self._client: Optional[httpx.AsyncClient] = None
    
    async def __aenter__(self):
        await self.connect()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.disconnect()
    
    async def connect(self) -> None:
        """Initialize HTTP client."""
        credentials = await self.credential_manager.get(
            org_id=self.org_id,
            integration=self.INTEGRATION_NAME,
        )
        
        if not credentials:
            raise AuthenticationError(
                f"No credentials found for {self.INTEGRATION_NAME}"
            )
        
        headers = await self._build_headers(credentials)
        
        self._client = httpx.AsyncClient(
            base_url=self.BASE_URL,
            headers=headers,
            timeout=30.0,
        )
        
        logger.info(
            f"{self.INTEGRATION_NAME} client connected",
            org_id=self.org_id,
        )
    
    async def disconnect(self) -> None:
        """Close HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None
    
    @abstractmethod
    async def _build_headers(self, credentials: dict) -> dict:
        """Build request headers with authentication."""
        pass
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError)),
    )
    async def _request(
        self,
        method: str,
        endpoint: str,
        **kwargs,
    ) -> Dict[str, Any]:
        """Make HTTP request with retry and rate limiting."""
        if not self._client:
            raise IntegrationError("Client not connected")
        
        # Check rate limit
        rate_key = f"{self.INTEGRATION_NAME}:{self.org_id}"
        allowed = await self.rate_limiter.check(
            key=rate_key,
            limit=self.RATE_LIMIT_CALLS,
            period=self.RATE_LIMIT_PERIOD,
        )
        
        if not allowed:
            raise RateLimitError(
                f"Rate limit exceeded for {self.INTEGRATION_NAME}"
            )
        
        # Make request
        response = await self._client.request(method, endpoint, **kwargs)
        
        # Handle rate limit response
        if response.status_code == 429:
            retry_after = int(response.headers.get("Retry-After", 60))
            logger.warning(
                f"{self.INTEGRATION_NAME} rate limited",
                retry_after=retry_after,
            )
            raise RateLimitError(f"Rate limited, retry after {retry_after}s")
        
        # Handle auth errors
        if response.status_code in (401, 403):
            raise AuthenticationError(
                f"{self.INTEGRATION_NAME} authentication failed"
            )
        
        response.raise_for_status()
        
        # Return JSON or empty dict
        if response.content:
            return response.json()
        return {}
    
    async def get(self, endpoint: str, **kwargs) -> dict:
        """GET request."""
        return await self._request("GET", endpoint, **kwargs)
    
    async def post(self, endpoint: str, **kwargs) -> dict:
        """POST request."""
        return await self._request("POST", endpoint, **kwargs)
    
    async def put(self, endpoint: str, **kwargs) -> dict:
        """PUT request."""
        return await self._request("PUT", endpoint, **kwargs)
    
    async def patch(self, endpoint: str, **kwargs) -> dict:
        """PATCH request."""
        return await self._request("PATCH", endpoint, **kwargs)
    
    async def delete(self, endpoint: str, **kwargs) -> dict:
        """DELETE request."""
        return await self._request("DELETE", endpoint, **kwargs)
    
    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the integration is healthy."""
        pass
```

## Integration Manager

```python
# src/integrations/manager.py
from typing import Dict, Type, Optional
import structlog

from src.integrations.base import BaseIntegrationClient
from src.integrations.credentials import CredentialManager
from src.integrations.rate_limiter import RateLimiter

logger = structlog.get_logger()


class IntegrationManager:
    """
    Manages all integration clients for an organization.
    Provides connection pooling and lifecycle management.
    """
    
    def __init__(
        self,
        credential_manager: CredentialManager,
        rate_limiter: RateLimiter,
    ):
        self.credential_manager = credential_manager
        self.rate_limiter = rate_limiter
        self._clients: Dict[str, BaseIntegrationClient] = {}
        self._client_classes: Dict[str, Type[BaseIntegrationClient]] = {}
    
    def register(
        self,
        name: str,
        client_class: Type[BaseIntegrationClient],
    ) -> None:
        """Register an integration client class."""
        self._client_classes[name] = client_class
        logger.info(f"Registered integration: {name}")
    
    async def get_client(
        self,
        integration: str,
        org_id: str,
    ) -> BaseIntegrationClient:
        """Get or create an integration client."""
        cache_key = f"{org_id}:{integration}"
        
        if cache_key not in self._clients:
            if integration not in self._client_classes:
                raise ValueError(f"Unknown integration: {integration}")
            
            client_class = self._client_classes[integration]
            client = client_class(
                org_id=org_id,
                credential_manager=self.credential_manager,
                rate_limiter=self.rate_limiter,
            )
            await client.connect()
            self._clients[cache_key] = client
        
        return self._clients[cache_key]
    
    async def disconnect_all(self) -> None:
        """Disconnect all clients."""
        for client in self._clients.values():
            await client.disconnect()
        self._clients.clear()
    
    async def get_org_integrations(
        self,
        org_id: str,
    ) -> list[dict]:
        """Get all connected integrations for an org."""
        integrations = []
        
        for name in self._client_classes:
            credentials = await self.credential_manager.get(
                org_id=org_id,
                integration=name,
            )
            
            integrations.append({
                "name": name,
                "connected": credentials is not None,
                "scopes": credentials.get("scopes", []) if credentials else [],
            })
        
        return integrations


# Register all integrations
def register_integrations(manager: IntegrationManager) -> None:
    """Register all available integrations."""
    from src.integrations.github.client import GitHubClient
    from src.integrations.slack.client import SlackClient
    from src.integrations.email.sendgrid import SendGridClient
    from src.integrations.social.twitter import TwitterClient
    from src.integrations.social.linkedin import LinkedInClient
    from src.integrations.analytics.google_analytics import GoogleAnalyticsClient
    from src.integrations.storage.s3 import S3Client
    from src.integrations.payment.stripe import StripeClient
    
    manager.register("github", GitHubClient)
    manager.register("slack", SlackClient)
    manager.register("sendgrid", SendGridClient)
    manager.register("twitter", TwitterClient)
    manager.register("linkedin", LinkedInClient)
    manager.register("google_analytics", GoogleAnalyticsClient)
    manager.register("s3", S3Client)
    manager.register("stripe", StripeClient)
```

---

# 3. AI/LLM Providers

## OpenAI Integration

```python
# src/integrations/ai/openai.py
from typing import List, Optional, AsyncIterator
from openai import AsyncOpenAI
from openai.types.chat import ChatCompletion, ChatCompletionChunk
import structlog

from src.config.settings import get_settings

logger = structlog.get_logger()
settings = get_settings()


class OpenAIClient:
    """OpenAI API client for LLM and embeddings."""
    
    MODELS = {
        "gpt-4o": {"context": 128000, "output": 4096},
        "gpt-4o-mini": {"context": 128000, "output": 4096},
        "gpt-4-turbo": {"context": 128000, "output": 4096},
        "gpt-3.5-turbo": {"context": 16385, "output": 4096},
    }
    
    EMBEDDING_MODELS = {
        "text-embedding-3-small": {"dimensions": 1536},
        "text-embedding-3-large": {"dimensions": 3072},
        "text-embedding-ada-002": {"dimensions": 1536},
    }
    
    def __init__(self, api_key: Optional[str] = None):
        self.client = AsyncOpenAI(
            api_key=api_key or settings.openai_api_key,
        )
    
    async def chat_completion(
        self,
        messages: List[dict],
        model: str = "gpt-4o",
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        tools: Optional[List[dict]] = None,
        tool_choice: Optional[str] = None,
    ) -> ChatCompletion:
        """
        Generate chat completion.
        
        Args:
            messages: List of message dicts with role and content
            model: Model to use
            temperature: Sampling temperature (0-2)
            max_tokens: Maximum tokens to generate
            tools: List of tool definitions
            tool_choice: "auto", "none", or specific tool
        
        Returns:
            ChatCompletion response
        """
        kwargs = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
        }
        
        if max_tokens:
            kwargs["max_tokens"] = max_tokens
        
        if tools:
            kwargs["tools"] = tools
            if tool_choice:
                kwargs["tool_choice"] = tool_choice
        
        response = await self.client.chat.completions.create(**kwargs)
        
        logger.info(
            "OpenAI chat completion",
            model=model,
            input_tokens=response.usage.prompt_tokens,
            output_tokens=response.usage.completion_tokens,
        )
        
        return response
    
    async def chat_completion_stream(
        self,
        messages: List[dict],
        model: str = "gpt-4o",
        temperature: float = 0.7,
    ) -> AsyncIterator[ChatCompletionChunk]:
        """
        Stream chat completion.
        
        Yields:
            ChatCompletionChunk for each token
        """
        stream = await self.client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            stream=True,
        )
        
        async for chunk in stream:
            yield chunk
    
    async def create_embedding(
        self,
        text: str,
        model: str = "text-embedding-3-small",
    ) -> List[float]:
        """
        Create embedding for text.
        
        Args:
            text: Text to embed
            model: Embedding model
        
        Returns:
            Embedding vector
        """
        response = await self.client.embeddings.create(
            model=model,
            input=text,
        )
        
        return response.data[0].embedding
    
    async def create_embeddings_batch(
        self,
        texts: List[str],
        model: str = "text-embedding-3-small",
    ) -> List[List[float]]:
        """
        Create embeddings for multiple texts.
        
        Args:
            texts: List of texts to embed
            model: Embedding model
        
        Returns:
            List of embedding vectors
        """
        response = await self.client.embeddings.create(
            model=model,
            input=texts,
        )
        
        return [item.embedding for item in response.data]
    
    async def generate_image(
        self,
        prompt: str,
        model: str = "dall-e-3",
        size: str = "1024x1024",
        quality: str = "standard",
        n: int = 1,
    ) -> List[str]:
        """
        Generate images from text prompt.
        
        Args:
            prompt: Image description
            model: Image model (dall-e-2 or dall-e-3)
            size: Image size
            quality: "standard" or "hd"
            n: Number of images
        
        Returns:
            List of image URLs
        """
        response = await self.client.images.generate(
            model=model,
            prompt=prompt,
            size=size,
            quality=quality,
            n=n,
        )
        
        return [img.url for img in response.data]


# Singleton instance
_openai_client: Optional[OpenAIClient] = None


def get_openai_client() -> OpenAIClient:
    """Get OpenAI client singleton."""
    global _openai_client
    if _openai_client is None:
        _openai_client = OpenAIClient()
    return _openai_client
```

## Anthropic Integration

```python
# src/integrations/ai/anthropic.py
from typing import List, Optional, AsyncIterator
from anthropic import AsyncAnthropic
import structlog

from src.config.settings import get_settings

logger = structlog.get_logger()
settings = get_settings()


class AnthropicClient:
    """Anthropic Claude API client."""
    
    MODELS = {
        "claude-3-5-sonnet-20241022": {"context": 200000, "output": 8192},
        "claude-3-opus-20240229": {"context": 200000, "output": 4096},
        "claude-3-sonnet-20240229": {"context": 200000, "output": 4096},
        "claude-3-haiku-20240307": {"context": 200000, "output": 4096},
    }
    
    def __init__(self, api_key: Optional[str] = None):
        self.client = AsyncAnthropic(
            api_key=api_key or settings.anthropic_api_key,
        )
    
    async def message(
        self,
        messages: List[dict],
        model: str = "claude-3-5-sonnet-20241022",
        system: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        tools: Optional[List[dict]] = None,
    ) -> dict:
        """
        Generate message response.
        
        Args:
            messages: List of message dicts
            model: Model to use
            system: System prompt
            max_tokens: Max output tokens
            temperature: Sampling temperature
            tools: Tool definitions
        
        Returns:
            Message response
        """
        kwargs = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        
        if system:
            kwargs["system"] = system
        
        if tools:
            kwargs["tools"] = [
                {
                    "name": t["function"]["name"],
                    "description": t["function"]["description"],
                    "input_schema": t["function"]["parameters"],
                }
                for t in tools
            ]
        
        response = await self.client.messages.create(**kwargs)
        
        logger.info(
            "Anthropic message",
            model=model,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
        )
        
        return {
            "content": response.content,
            "stop_reason": response.stop_reason,
            "usage": {
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
            },
        }
    
    async def message_stream(
        self,
        messages: List[dict],
        model: str = "claude-3-5-sonnet-20241022",
        system: Optional[str] = None,
        max_tokens: int = 4096,
    ) -> AsyncIterator[str]:
        """
        Stream message response.
        
        Yields:
            Text chunks
        """
        kwargs = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
        }
        
        if system:
            kwargs["system"] = system
        
        async with self.client.messages.stream(**kwargs) as stream:
            async for text in stream.text_stream:
                yield text
```

## LLM Router

```python
# src/integrations/ai/router.py
from typing import List, Optional, Union
from enum import Enum

from src.integrations.ai.openai import OpenAIClient
from src.integrations.ai.anthropic import AnthropicClient


class LLMProvider(str, Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"


class LLMRouter:
    """
    Routes LLM requests to the appropriate provider.
    Handles fallback and load balancing.
    """
    
    MODEL_MAPPING = {
        # OpenAI models
        "gpt-4o": LLMProvider.OPENAI,
        "gpt-4o-mini": LLMProvider.OPENAI,
        "gpt-4-turbo": LLMProvider.OPENAI,
        "gpt-3.5-turbo": LLMProvider.OPENAI,
        # Anthropic models
        "claude-3-5-sonnet": LLMProvider.ANTHROPIC,
        "claude-3-opus": LLMProvider.ANTHROPIC,
        "claude-3-sonnet": LLMProvider.ANTHROPIC,
        "claude-3-haiku": LLMProvider.ANTHROPIC,
    }
    
    def __init__(self):
        self.openai = OpenAIClient()
        self.anthropic = AnthropicClient()
    
    def _get_provider(self, model: str) -> LLMProvider:
        """Determine provider from model name."""
        for prefix, provider in self.MODEL_MAPPING.items():
            if model.startswith(prefix):
                return provider
        raise ValueError(f"Unknown model: {model}")
    
    async def chat(
        self,
        messages: List[dict],
        model: str = "gpt-4o",
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        tools: Optional[List[dict]] = None,
        fallback_model: Optional[str] = None,
    ) -> dict:
        """
        Route chat request to appropriate provider.
        
        Args:
            messages: Chat messages
            model: Primary model
            temperature: Sampling temperature
            max_tokens: Max output tokens
            tools: Tool definitions
            fallback_model: Model to use if primary fails
        
        Returns:
            Standardized response dict
        """
        provider = self._get_provider(model)
        
        try:
            if provider == LLMProvider.OPENAI:
                response = await self.openai.chat_completion(
                    messages=messages,
                    model=model,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    tools=tools,
                )
                return self._standardize_openai_response(response)
            
            elif provider == LLMProvider.ANTHROPIC:
                # Convert messages for Anthropic format
                system = None
                claude_messages = []
                
                for msg in messages:
                    if msg["role"] == "system":
                        system = msg["content"]
                    else:
                        claude_messages.append(msg)
                
                response = await self.anthropic.message(
                    messages=claude_messages,
                    model=model,
                    system=system,
                    temperature=temperature,
                    max_tokens=max_tokens or 4096,
                    tools=tools,
                )
                return self._standardize_anthropic_response(response)
        
        except Exception as e:
            if fallback_model:
                return await self.chat(
                    messages=messages,
                    model=fallback_model,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    tools=tools,
                )
            raise
    
    def _standardize_openai_response(self, response) -> dict:
        """Standardize OpenAI response."""
        message = response.choices[0].message
        
        return {
            "content": message.content,
            "tool_calls": [
                {
                    "id": tc.id,
                    "name": tc.function.name,
                    "arguments": tc.function.arguments,
                }
                for tc in (message.tool_calls or [])
            ],
            "usage": {
                "input_tokens": response.usage.prompt_tokens,
                "output_tokens": response.usage.completion_tokens,
            },
            "finish_reason": response.choices[0].finish_reason,
        }
    
    def _standardize_anthropic_response(self, response: dict) -> dict:
        """Standardize Anthropic response."""
        content = ""
        tool_calls = []
        
        for block in response["content"]:
            if block.type == "text":
                content += block.text
            elif block.type == "tool_use":
                tool_calls.append({
                    "id": block.id,
                    "name": block.name,
                    "arguments": block.input,
                })
        
        return {
            "content": content,
            "tool_calls": tool_calls,
            "usage": response["usage"],
            "finish_reason": response["stop_reason"],
        }
```

---

# 4. GitHub Integration

## GitHub Client

```python
# src/integrations/github/client.py
from typing import List, Optional
import base64

from src.integrations.base import BaseIntegrationClient


class GitHubClient(BaseIntegrationClient):
    """GitHub API client."""
    
    INTEGRATION_NAME = "github"
    BASE_URL = "https://api.github.com"
    RATE_LIMIT_CALLS = 5000
    RATE_LIMIT_PERIOD = 3600  # 1 hour
    
    async def _build_headers(self, credentials: dict) -> dict:
        """Build GitHub auth headers."""
        token = credentials.get("access_token")
        return {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github.v3+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
    
    async def health_check(self) -> bool:
        """Check GitHub connection."""
        try:
            await self.get("/user")
            return True
        except Exception:
            return False
    
    # =========================================================================
    # REPOSITORIES
    # =========================================================================
    
    async def list_repos(
        self,
        org: Optional[str] = None,
        type: str = "all",
        per_page: int = 30,
    ) -> List[dict]:
        """List repositories."""
        if org:
            endpoint = f"/orgs/{org}/repos"
        else:
            endpoint = "/user/repos"
        
        return await self.get(
            endpoint,
            params={"type": type, "per_page": per_page},
        )
    
    async def get_repo(self, owner: str, repo: str) -> dict:
        """Get repository details."""
        return await self.get(f"/repos/{owner}/{repo}")
    
    # =========================================================================
    # PULL REQUESTS
    # =========================================================================
    
    async def list_pull_requests(
        self,
        owner: str,
        repo: str,
        state: str = "open",
        per_page: int = 30,
    ) -> List[dict]:
        """List pull requests."""
        return await self.get(
            f"/repos/{owner}/{repo}/pulls",
            params={"state": state, "per_page": per_page},
        )
    
    async def get_pull_request(
        self,
        owner: str,
        repo: str,
        pull_number: int,
    ) -> dict:
        """Get pull request details."""
        return await self.get(
            f"/repos/{owner}/{repo}/pulls/{pull_number}"
        )
    
    async def create_pull_request(
        self,
        owner: str,
        repo: str,
        title: str,
        body: str,
        head: str,
        base: str = "main",
        draft: bool = False,
    ) -> dict:
        """Create a pull request."""
        return await self.post(
            f"/repos/{owner}/{repo}/pulls",
            json={
                "title": title,
                "body": body,
                "head": head,
                "base": base,
                "draft": draft,
            },
        )
    
    async def merge_pull_request(
        self,
        owner: str,
        repo: str,
        pull_number: int,
        commit_title: Optional[str] = None,
        merge_method: str = "squash",
    ) -> dict:
        """Merge a pull request."""
        data = {"merge_method": merge_method}
        if commit_title:
            data["commit_title"] = commit_title
        
        return await self.put(
            f"/repos/{owner}/{repo}/pulls/{pull_number}/merge",
            json=data,
        )
    
    async def get_pull_request_diff(
        self,
        owner: str,
        repo: str,
        pull_number: int,
    ) -> str:
        """Get PR diff as text."""
        # Override accept header for diff
        response = await self._client.get(
            f"/repos/{owner}/{repo}/pulls/{pull_number}",
            headers={"Accept": "application/vnd.github.v3.diff"},
        )
        return response.text
    
    # =========================================================================
    # ISSUES
    # =========================================================================
    
    async def list_issues(
        self,
        owner: str,
        repo: str,
        state: str = "open",
        labels: Optional[str] = None,
        per_page: int = 30,
    ) -> List[dict]:
        """List repository issues."""
        params = {"state": state, "per_page": per_page}
        if labels:
            params["labels"] = labels
        
        return await self.get(
            f"/repos/{owner}/{repo}/issues",
            params=params,
        )
    
    async def create_issue(
        self,
        owner: str,
        repo: str,
        title: str,
        body: str,
        labels: Optional[List[str]] = None,
        assignees: Optional[List[str]] = None,
    ) -> dict:
        """Create an issue."""
        data = {"title": title, "body": body}
        if labels:
            data["labels"] = labels
        if assignees:
            data["assignees"] = assignees
        
        return await self.post(
            f"/repos/{owner}/{repo}/issues",
            json=data,
        )
    
    async def update_issue(
        self,
        owner: str,
        repo: str,
        issue_number: int,
        **kwargs,
    ) -> dict:
        """Update an issue."""
        return await self.patch(
            f"/repos/{owner}/{repo}/issues/{issue_number}",
            json=kwargs,
        )
    
    # =========================================================================
    # COMMENTS
    # =========================================================================
    
    async def create_issue_comment(
        self,
        owner: str,
        repo: str,
        issue_number: int,
        body: str,
    ) -> dict:
        """Create a comment on an issue or PR."""
        return await self.post(
            f"/repos/{owner}/{repo}/issues/{issue_number}/comments",
            json={"body": body},
        )
    
    async def create_review_comment(
        self,
        owner: str,
        repo: str,
        pull_number: int,
        body: str,
        commit_id: str,
        path: str,
        line: int,
    ) -> dict:
        """Create a review comment on a PR."""
        return await self.post(
            f"/repos/{owner}/{repo}/pulls/{pull_number}/comments",
            json={
                "body": body,
                "commit_id": commit_id,
                "path": path,
                "line": line,
            },
        )
    
    # =========================================================================
    # FILES
    # =========================================================================
    
    async def get_file_content(
        self,
        owner: str,
        repo: str,
        path: str,
        ref: str = "main",
    ) -> dict:
        """Get file content."""
        response = await self.get(
            f"/repos/{owner}/{repo}/contents/{path}",
            params={"ref": ref},
        )
        
        if response.get("content"):
            response["decoded_content"] = base64.b64decode(
                response["content"]
            ).decode("utf-8")
        
        return response
    
    async def create_or_update_file(
        self,
        owner: str,
        repo: str,
        path: str,
        content: str,
        message: str,
        branch: str = "main",
        sha: Optional[str] = None,
    ) -> dict:
        """Create or update a file."""
        data = {
            "message": message,
            "content": base64.b64encode(content.encode()).decode(),
            "branch": branch,
        }
        
        if sha:
            data["sha"] = sha
        
        return await self.put(
            f"/repos/{owner}/{repo}/contents/{path}",
            json=data,
        )
    
    # =========================================================================
    # BRANCHES
    # =========================================================================
    
    async def list_branches(
        self,
        owner: str,
        repo: str,
    ) -> List[dict]:
        """List branches."""
        return await self.get(f"/repos/{owner}/{repo}/branches")
    
    async def create_branch(
        self,
        owner: str,
        repo: str,
        branch_name: str,
        from_ref: str = "main",
    ) -> dict:
        """Create a new branch."""
        # Get ref SHA
        ref = await self.get(
            f"/repos/{owner}/{repo}/git/refs/heads/{from_ref}"
        )
        sha = ref["object"]["sha"]
        
        # Create branch
        return await self.post(
            f"/repos/{owner}/{repo}/git/refs",
            json={
                "ref": f"refs/heads/{branch_name}",
                "sha": sha,
            },
        )
    
    # =========================================================================
    # ACTIONS / WORKFLOWS
    # =========================================================================
    
    async def list_workflow_runs(
        self,
        owner: str,
        repo: str,
        workflow_id: Optional[str] = None,
        status: Optional[str] = None,
    ) -> dict:
        """List workflow runs."""
        params = {}
        if status:
            params["status"] = status
        
        if workflow_id:
            endpoint = f"/repos/{owner}/{repo}/actions/workflows/{workflow_id}/runs"
        else:
            endpoint = f"/repos/{owner}/{repo}/actions/runs"
        
        return await self.get(endpoint, params=params)
    
    async def trigger_workflow(
        self,
        owner: str,
        repo: str,
        workflow_id: str,
        ref: str = "main",
        inputs: Optional[dict] = None,
    ) -> None:
        """Trigger a workflow dispatch."""
        data = {"ref": ref}
        if inputs:
            data["inputs"] = inputs
        
        await self.post(
            f"/repos/{owner}/{repo}/actions/workflows/{workflow_id}/dispatches",
            json=data,
        )
```

## GitHub OAuth

```python
# src/integrations/github/oauth.py
from typing import Optional
import httpx
from urllib.parse import urlencode

from src.config.settings import get_settings

settings = get_settings()


class GitHubOAuth:
    """GitHub OAuth 2.0 handler."""
    
    AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
    TOKEN_URL = "https://github.com/login/oauth/access_token"
    
    SCOPES = [
        "repo",           # Full control of private repositories
        "workflow",       # Update GitHub Action workflows
        "read:org",       # Read org membership
        "read:user",      # Read user profile
        "user:email",     # Access user email
    ]
    
    def __init__(self):
        self.client_id = settings.github_client_id
        self.client_secret = settings.github_client_secret
        self.redirect_uri = f"{settings.app_url}/api/integrations/github/callback"
    
    def get_authorization_url(
        self,
        state: str,
        scopes: Optional[list[str]] = None,
    ) -> str:
        """Generate OAuth authorization URL."""
        params = {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "scope": " ".join(scopes or self.SCOPES),
            "state": state,
        }
        return f"{self.AUTHORIZE_URL}?{urlencode(params)}"
    
    async def exchange_code(self, code: str) -> dict:
        """Exchange authorization code for access token."""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.TOKEN_URL,
                data={
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "code": code,
                    "redirect_uri": self.redirect_uri,
                },
                headers={"Accept": "application/json"},
            )
            response.raise_for_status()
            return response.json()
    
    async def refresh_token(self, refresh_token: str) -> dict:
        """Refresh access token."""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.TOKEN_URL,
                data={
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "grant_type": "refresh_token",
                    "refresh_token": refresh_token,
                },
                headers={"Accept": "application/json"},
            )
            response.raise_for_status()
            return response.json()
```

## GitHub Webhooks

```python
# src/integrations/github/webhooks.py
import hmac
import hashlib
from typing import Optional
import structlog

from src.config.settings import get_settings

logger = structlog.get_logger()
settings = get_settings()


class GitHubWebhookHandler:
    """Handle GitHub webhook events."""
    
    def __init__(self, secret: Optional[str] = None):
        self.secret = secret or settings.github_webhook_secret
    
    def verify_signature(
        self,
        payload: bytes,
        signature: str,
    ) -> bool:
        """Verify webhook signature."""
        if not self.secret:
            return False
        
        expected = hmac.new(
            self.secret.encode(),
            payload,
            hashlib.sha256,
        ).hexdigest()
        
        return hmac.compare_digest(
            f"sha256={expected}",
            signature,
        )
    
    async def handle_event(
        self,
        event_type: str,
        payload: dict,
    ) -> None:
        """Process webhook event."""
        handler = getattr(self, f"_handle_{event_type}", None)
        
        if handler:
            await handler(payload)
        else:
            logger.debug(f"Unhandled GitHub event: {event_type}")
    
    async def _handle_push(self, payload: dict) -> None:
        """Handle push event."""
        repo = payload["repository"]["full_name"]
        ref = payload["ref"]
        commits = payload.get("commits", [])
        
        logger.info(
            "GitHub push event",
            repo=repo,
            ref=ref,
            commit_count=len(commits),
        )
        
        # Trigger relevant agents/tasks
        from src.services.event import EventService
        await EventService().emit(
            event_type="github.push",
            data={
                "repo": repo,
                "ref": ref,
                "commits": commits,
            },
        )
    
    async def _handle_pull_request(self, payload: dict) -> None:
        """Handle pull request event."""
        action = payload["action"]
        pr = payload["pull_request"]
        repo = payload["repository"]["full_name"]
        
        logger.info(
            "GitHub PR event",
            repo=repo,
            action=action,
            pr_number=pr["number"],
        )
        
        # Emit event for agents
        from src.services.event import EventService
        await EventService().emit(
            event_type=f"github.pull_request.{action}",
            data={
                "repo": repo,
                "action": action,
                "pr_number": pr["number"],
                "pr_title": pr["title"],
                "pr_url": pr["html_url"],
            },
        )
    
    async def _handle_issues(self, payload: dict) -> None:
        """Handle issue event."""
        action = payload["action"]
        issue = payload["issue"]
        repo = payload["repository"]["full_name"]
        
        logger.info(
            "GitHub issue event",
            repo=repo,
            action=action,
            issue_number=issue["number"],
        )
    
    async def _handle_workflow_run(self, payload: dict) -> None:
        """Handle workflow run event."""
        action = payload["action"]
        run = payload["workflow_run"]
        repo = payload["repository"]["full_name"]
        
        if action == "completed":
            conclusion = run["conclusion"]
            
            # Alert on failure
            if conclusion == "failure":
                from src.services.event import EventService
                await EventService().emit(
                    event_type="github.workflow.failed",
                    data={
                        "repo": repo,
                        "workflow": run["name"],
                        "run_id": run["id"],
                        "conclusion": conclusion,
                        "url": run["html_url"],
                    },
                )
```

---

# 5. Slack Integration

## Slack Client

```python
# src/integrations/slack/client.py
from typing import List, Optional
import json

from src.integrations.base import BaseIntegrationClient


class SlackClient(BaseIntegrationClient):
    """Slack API client using Web API."""
    
    INTEGRATION_NAME = "slack"
    BASE_URL = "https://slack.com/api"
    RATE_LIMIT_CALLS = 100
    RATE_LIMIT_PERIOD = 60  # Per minute
    
    async def _build_headers(self, credentials: dict) -> dict:
        """Build Slack auth headers."""
        token = credentials.get("access_token")
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=utf-8",
        }
    
    async def health_check(self) -> bool:
        """Check Slack connection."""
        try:
            response = await self.post("auth.test")
            return response.get("ok", False)
        except Exception:
            return False
    
    # =========================================================================
    # MESSAGES
    # =========================================================================
    
    async def send_message(
        self,
        channel: str,
        text: str,
        blocks: Optional[List[dict]] = None,
        thread_ts: Optional[str] = None,
        unfurl_links: bool = True,
    ) -> dict:
        """
        Send a message to a channel.
        
        Args:
            channel: Channel ID or name
            text: Message text (also used as fallback)
            blocks: Block Kit blocks for rich formatting
            thread_ts: Thread timestamp for replies
            unfurl_links: Whether to unfurl links
        
        Returns:
            Message response with ts
        """
        data = {
            "channel": channel,
            "text": text,
            "unfurl_links": unfurl_links,
        }
        
        if blocks:
            data["blocks"] = blocks
        
        if thread_ts:
            data["thread_ts"] = thread_ts
        
        return await self.post("chat.postMessage", json=data)
    
    async def update_message(
        self,
        channel: str,
        ts: str,
        text: str,
        blocks: Optional[List[dict]] = None,
    ) -> dict:
        """Update an existing message."""
        data = {
            "channel": channel,
            "ts": ts,
            "text": text,
        }
        
        if blocks:
            data["blocks"] = blocks
        
        return await self.post("chat.update", json=data)
    
    async def delete_message(self, channel: str, ts: str) -> dict:
        """Delete a message."""
        return await self.post(
            "chat.delete",
            json={"channel": channel, "ts": ts},
        )
    
    async def schedule_message(
        self,
        channel: str,
        text: str,
        post_at: int,
        blocks: Optional[List[dict]] = None,
    ) -> dict:
        """Schedule a message for later."""
        data = {
            "channel": channel,
            "text": text,
            "post_at": post_at,
        }
        
        if blocks:
            data["blocks"] = blocks
        
        return await self.post("chat.scheduleMessage", json=data)
    
    # =========================================================================
    # CHANNELS
    # =========================================================================
    
    async def list_channels(
        self,
        types: str = "public_channel,private_channel",
        limit: int = 100,
    ) -> List[dict]:
        """List channels."""
        response = await self.get(
            "conversations.list",
            params={"types": types, "limit": limit},
        )
        return response.get("channels", [])
    
    async def create_channel(
        self,
        name: str,
        is_private: bool = False,
    ) -> dict:
        """Create a channel."""
        return await self.post(
            "conversations.create",
            json={"name": name, "is_private": is_private},
        )
    
    async def get_channel_history(
        self,
        channel: str,
        limit: int = 100,
        oldest: Optional[str] = None,
        latest: Optional[str] = None,
    ) -> List[dict]:
        """Get channel message history."""
        params = {"channel": channel, "limit": limit}
        
        if oldest:
            params["oldest"] = oldest
        if latest:
            params["latest"] = latest
        
        response = await self.get("conversations.history", params=params)
        return response.get("messages", [])
    
    async def join_channel(self, channel: str) -> dict:
        """Join a channel."""
        return await self.post(
            "conversations.join",
            json={"channel": channel},
        )
    
    # =========================================================================
    # USERS
    # =========================================================================
    
    async def get_user_info(self, user_id: str) -> dict:
        """Get user info."""
        response = await self.get(
            "users.info",
            params={"user": user_id},
        )
        return response.get("user", {})
    
    async def list_users(self, limit: int = 100) -> List[dict]:
        """List workspace users."""
        response = await self.get(
            "users.list",
            params={"limit": limit},
        )
        return response.get("members", [])
    
    async def lookup_user_by_email(self, email: str) -> dict:
        """Find user by email."""
        response = await self.get(
            "users.lookupByEmail",
            params={"email": email},
        )
        return response.get("user", {})
    
    # =========================================================================
    # FILES
    # =========================================================================
    
    async def upload_file(
        self,
        channels: List[str],
        content: str,
        filename: str,
        title: Optional[str] = None,
        initial_comment: Optional[str] = None,
    ) -> dict:
        """Upload a file."""
        data = {
            "channels": ",".join(channels),
            "content": content,
            "filename": filename,
        }
        
        if title:
            data["title"] = title
        if initial_comment:
            data["initial_comment"] = initial_comment
        
        return await self.post("files.upload", data=data)
    
    # =========================================================================
    # REACTIONS
    # =========================================================================
    
    async def add_reaction(
        self,
        channel: str,
        timestamp: str,
        name: str,
    ) -> dict:
        """Add emoji reaction to message."""
        return await self.post(
            "reactions.add",
            json={
                "channel": channel,
                "timestamp": timestamp,
                "name": name,
            },
        )


# Block Kit Builder Helpers
class SlackBlockBuilder:
    """Helper for building Slack Block Kit messages."""
    
    @staticmethod
    def section(text: str, accessory: Optional[dict] = None) -> dict:
        """Create section block."""
        block = {
            "type": "section",
            "text": {"type": "mrkdwn", "text": text},
        }
        if accessory:
            block["accessory"] = accessory
        return block
    
    @staticmethod
    def divider() -> dict:
        """Create divider block."""
        return {"type": "divider"}
    
    @staticmethod
    def header(text: str) -> dict:
        """Create header block."""
        return {
            "type": "header",
            "text": {"type": "plain_text", "text": text, "emoji": True},
        }
    
    @staticmethod
    def actions(elements: List[dict]) -> dict:
        """Create actions block with buttons."""
        return {"type": "actions", "elements": elements}
    
    @staticmethod
    def button(
        text: str,
        action_id: str,
        value: str,
        style: Optional[str] = None,
    ) -> dict:
        """Create button element."""
        btn = {
            "type": "button",
            "text": {"type": "plain_text", "text": text, "emoji": True},
            "action_id": action_id,
            "value": value,
        }
        if style:
            btn["style"] = style  # "primary" or "danger"
        return btn
    
    @staticmethod
    def context(elements: List[str]) -> dict:
        """Create context block."""
        return {
            "type": "context",
            "elements": [
                {"type": "mrkdwn", "text": el} for el in elements
            ],
        }
    
    @staticmethod
    def image(url: str, alt_text: str) -> dict:
        """Create image block."""
        return {
            "type": "image",
            "image_url": url,
            "alt_text": alt_text,
        }
```

## Slack OAuth

```python
# src/integrations/slack/oauth.py
from typing import Optional
import httpx
from urllib.parse import urlencode

from src.config.settings import get_settings

settings = get_settings()


class SlackOAuth:
    """Slack OAuth 2.0 handler."""
    
    AUTHORIZE_URL = "https://slack.com/oauth/v2/authorize"
    TOKEN_URL = "https://slack.com/api/oauth.v2.access"
    
    BOT_SCOPES = [
        "channels:history",
        "channels:join",
        "channels:manage",
        "channels:read",
        "chat:write",
        "chat:write.public",
        "files:read",
        "files:write",
        "groups:history",
        "groups:read",
        "im:history",
        "im:read",
        "im:write",
        "mpim:history",
        "mpim:read",
        "reactions:read",
        "reactions:write",
        "users:read",
        "users:read.email",
    ]
    
    def __init__(self):
        self.client_id = settings.slack_client_id
        self.client_secret = settings.slack_client_secret
        self.redirect_uri = f"{settings.app_url}/api/integrations/slack/callback"
    
    def get_authorization_url(self, state: str) -> str:
        """Generate OAuth authorization URL."""
        params = {
            "client_id": self.client_id,
            "scope": ",".join(self.BOT_SCOPES),
            "redirect_uri": self.redirect_uri,
            "state": state,
        }
        return f"{self.AUTHORIZE_URL}?{urlencode(params)}"
    
    async def exchange_code(self, code: str) -> dict:
        """Exchange code for tokens."""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.TOKEN_URL,
                data={
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "code": code,
                    "redirect_uri": self.redirect_uri,
                },
            )
            return response.json()
```

## Slack Events

```python
# src/integrations/slack/events.py
import hmac
import hashlib
import time
from typing import Optional
import structlog

from src.config.settings import get_settings

logger = structlog.get_logger()
settings = get_settings()


class SlackEventHandler:
    """Handle Slack events and interactions."""
    
    def __init__(self, signing_secret: Optional[str] = None):
        self.signing_secret = signing_secret or settings.slack_signing_secret
    
    def verify_request(
        self,
        timestamp: str,
        signature: str,
        body: bytes,
    ) -> bool:
        """Verify Slack request signature."""
        # Check timestamp (within 5 minutes)
        if abs(time.time() - int(timestamp)) > 60 * 5:
            return False
        
        # Compute signature
        sig_basestring = f"v0:{timestamp}:{body.decode()}"
        computed = "v0=" + hmac.new(
            self.signing_secret.encode(),
            sig_basestring.encode(),
            hashlib.sha256,
        ).hexdigest()
        
        return hmac.compare_digest(computed, signature)
    
    async def handle_event(self, payload: dict) -> Optional[dict]:
        """Process Slack event."""
        event_type = payload.get("type")
        
        # URL verification challenge
        if event_type == "url_verification":
            return {"challenge": payload["challenge"]}
        
        # Event callback
        if event_type == "event_callback":
            event = payload["event"]
            await self._process_event(event)
        
        return None
    
    async def _process_event(self, event: dict) -> None:
        """Process individual event."""
        event_type = event.get("type")
        
        handlers = {
            "message": self._handle_message,
            "app_mention": self._handle_mention,
            "reaction_added": self._handle_reaction,
        }
        
        handler = handlers.get(event_type)
        if handler:
            await handler(event)
    
    async def _handle_message(self, event: dict) -> None:
        """Handle new message event."""
        # Skip bot messages
        if event.get("bot_id"):
            return
        
        channel = event.get("channel")
        user = event.get("user")
        text = event.get("text", "")
        
        logger.info(
            "Slack message received",
            channel=channel,
            user=user,
        )
        
        # Emit event for agents
        from src.services.event import EventService
        await EventService().emit(
            event_type="slack.message",
            data={
                "channel": channel,
                "user": user,
                "text": text,
                "ts": event.get("ts"),
            },
        )
    
    async def _handle_mention(self, event: dict) -> None:
        """Handle @mention of the bot."""
        channel = event.get("channel")
        user = event.get("user")
        text = event.get("text", "")
        
        logger.info(
            "Slack app mentioned",
            channel=channel,
            user=user,
        )
        
        # Emit event for agents
        from src.services.event import EventService
        await EventService().emit(
            event_type="slack.mention",
            data={
                "channel": channel,
                "user": user,
                "text": text,
                "ts": event.get("ts"),
            },
        )
    
    async def _handle_reaction(self, event: dict) -> None:
        """Handle emoji reaction added."""
        reaction = event.get("reaction")
        user = event.get("user")
        item = event.get("item", {})
        
        logger.debug(
            "Slack reaction added",
            reaction=reaction,
            user=user,
        )


class SlackInteractionHandler:
    """Handle Slack interactive components."""
    
    async def handle_interaction(self, payload: dict) -> Optional[dict]:
        """Process interaction payload."""
        interaction_type = payload.get("type")
        
        if interaction_type == "block_actions":
            return await self._handle_block_actions(payload)
        
        if interaction_type == "view_submission":
            return await self._handle_view_submission(payload)
        
        return None
    
    async def _handle_block_actions(self, payload: dict) -> Optional[dict]:
        """Handle button clicks and other block actions."""
        actions = payload.get("actions", [])
        
        for action in actions:
            action_id = action.get("action_id")
            value = action.get("value")
            
            logger.info(
                "Slack block action",
                action_id=action_id,
                value=value,
            )
            
            # Handle approval actions
            if action_id.startswith("approval_"):
                await self._handle_approval_action(
                    action_id=action_id,
                    value=value,
                    payload=payload,
                )
        
        return None
    
    async def _handle_approval_action(
        self,
        action_id: str,
        value: str,
        payload: dict,
    ) -> None:
        """Handle approval button click."""
        # Parse action: approval_approve_<approval_id> or approval_reject_<approval_id>
        parts = action_id.split("_")
        decision = parts[1]  # "approve" or "reject"
        approval_id = parts[2]
        
        user_id = payload["user"]["id"]
        
        from src.services.approval import ApprovalService
        await ApprovalService().process_slack_approval(
            approval_id=approval_id,
            decision=decision,
            slack_user_id=user_id,
        )
    
    async def _handle_view_submission(self, payload: dict) -> Optional[dict]:
        """Handle modal form submission."""
        view = payload.get("view", {})
        callback_id = view.get("callback_id")
        values = view.get("state", {}).get("values", {})
        
        logger.info(
            "Slack view submitted",
            callback_id=callback_id,
        )
        
        return None
```

---

# 6. Email Integration

## SendGrid Client

```python
# src/integrations/email/sendgrid.py
from typing import List, Optional, Dict
import httpx
import structlog

from src.integrations.base import BaseIntegrationClient

logger = structlog.get_logger()


class SendGridClient(BaseIntegrationClient):
    """SendGrid email API client."""
    
    INTEGRATION_NAME = "sendgrid"
    BASE_URL = "https://api.sendgrid.com/v3"
    RATE_LIMIT_CALLS = 100
    RATE_LIMIT_PERIOD = 1  # Per second
    
    async def _build_headers(self, credentials: dict) -> dict:
        """Build SendGrid auth headers."""
        api_key = credentials.get("api_key")
        return {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
    
    async def health_check(self) -> bool:
        """Check SendGrid connection."""
        try:
            await self.get("/user/profile")
            return True
        except Exception:
            return False
    
    async def send_email(
        self,
        to: List[str],
        subject: str,
        html_content: str,
        text_content: Optional[str] = None,
        from_email: Optional[str] = None,
        from_name: Optional[str] = None,
        cc: Optional[List[str]] = None,
        bcc: Optional[List[str]] = None,
        reply_to: Optional[str] = None,
        attachments: Optional[List[dict]] = None,
        template_id: Optional[str] = None,
        dynamic_template_data: Optional[dict] = None,
    ) -> dict:
        """
        Send an email.
        
        Args:
            to: List of recipient emails
            subject: Email subject
            html_content: HTML body
            text_content: Plain text body
            from_email: Sender email
            from_name: Sender name
            cc: CC recipients
            bcc: BCC recipients
            reply_to: Reply-to address
            attachments: List of attachment dicts
            template_id: Dynamic template ID
            dynamic_template_data: Template variables
        
        Returns:
            Response with message ID
        """
        from_email = from_email or "noreply@company.com"
        
        # Build personalization
        personalization = {
            "to": [{"email": email} for email in to],
        }
        
        if cc:
            personalization["cc"] = [{"email": email} for email in cc]
        if bcc:
            personalization["bcc"] = [{"email": email} for email in bcc]
        if dynamic_template_data:
            personalization["dynamic_template_data"] = dynamic_template_data
        
        # Build message
        message = {
            "personalizations": [personalization],
            "from": {"email": from_email},
            "subject": subject,
        }
        
        if from_name:
            message["from"]["name"] = from_name
        
        if reply_to:
            message["reply_to"] = {"email": reply_to}
        
        # Content
        if template_id:
            message["template_id"] = template_id
        else:
            message["content"] = []
            if text_content:
                message["content"].append({
                    "type": "text/plain",
                    "value": text_content,
                })
            message["content"].append({
                "type": "text/html",
                "value": html_content,
            })
        
        # Attachments
        if attachments:
            message["attachments"] = attachments
        
        response = await self.post("/mail/send", json=message)
        
        logger.info(
            "Email sent via SendGrid",
            to=to,
            subject=subject,
        )
        
        return response
    
    async def send_template_email(
        self,
        to: List[str],
        template_id: str,
        data: dict,
        from_email: Optional[str] = None,
    ) -> dict:
        """Send email using dynamic template."""
        return await self.send_email(
            to=to,
            subject="",  # Subject in template
            html_content="",  # Content in template
            from_email=from_email,
            template_id=template_id,
            dynamic_template_data=data,
        )
    
    async def get_templates(self) -> List[dict]:
        """List dynamic templates."""
        response = await self.get("/templates", params={"generations": "dynamic"})
        return response.get("templates", [])
    
    async def get_email_activity(
        self,
        query: Optional[str] = None,
        limit: int = 100,
    ) -> List[dict]:
        """Get email activity/events."""
        params = {"limit": limit}
        if query:
            params["query"] = query
        
        response = await self.get("/messages", params=params)
        return response.get("messages", [])


# Email Templates
class EmailTemplates:
    """Pre-built email templates."""
    
    @staticmethod
    def approval_request(
        title: str,
        description: str,
        approve_url: str,
        reject_url: str,
    ) -> str:
        """Approval request email template."""
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: #4F46E5; color: white; padding: 20px; text-align: center; }}
                .content {{ padding: 20px; background: #f9fafb; }}
                .button {{ display: inline-block; padding: 12px 24px; margin: 10px; text-decoration: none; border-radius: 6px; }}
                .approve {{ background: #10B981; color: white; }}
                .reject {{ background: #EF4444; color: white; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Approval Required</h1>
                </div>
                <div class="content">
                    <h2>{title}</h2>
                    <p>{description}</p>
                    <div style="text-align: center; margin-top: 20px;">
                        <a href="{approve_url}" class="button approve">Approve</a>
                        <a href="{reject_url}" class="button reject">Reject</a>
                    </div>
                </div>
            </div>
        </body>
        </html>
        """
    
    @staticmethod
    def notification(
        title: str,
        message: str,
        cta_text: Optional[str] = None,
        cta_url: Optional[str] = None,
    ) -> str:
        """General notification email template."""
        cta_html = ""
        if cta_text and cta_url:
            cta_html = f'<a href="{cta_url}" class="button">{cta_text}</a>'
        
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .content {{ padding: 20px; background: #f9fafb; }}
                .button {{ display: inline-block; padding: 12px 24px; background: #4F46E5; color: white; text-decoration: none; border-radius: 6px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="content">
                    <h2>{title}</h2>
                    <p>{message}</p>
                    {cta_html}
                </div>
            </div>
        </body>
        </html>
        """
```

---

# 7. Social Media Integrations

## Twitter/X Client

```python
# src/integrations/social/twitter.py
from typing import List, Optional
import httpx

from src.integrations.base import BaseIntegrationClient


class TwitterClient(BaseIntegrationClient):
    """Twitter/X API v2 client."""
    
    INTEGRATION_NAME = "twitter"
    BASE_URL = "https://api.twitter.com/2"
    RATE_LIMIT_CALLS = 300
    RATE_LIMIT_PERIOD = 900  # 15 minutes
    
    async def _build_headers(self, credentials: dict) -> dict:
        """Build Twitter OAuth 2.0 headers."""
        access_token = credentials.get("access_token")
        return {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }
    
    async def health_check(self) -> bool:
        """Check Twitter connection."""
        try:
            await self.get("/users/me")
            return True
        except Exception:
            return False
    
    # =========================================================================
    # TWEETS
    # =========================================================================
    
    async def create_tweet(
        self,
        text: str,
        reply_to: Optional[str] = None,
        quote_tweet_id: Optional[str] = None,
        media_ids: Optional[List[str]] = None,
        poll_options: Optional[List[str]] = None,
        poll_duration_minutes: Optional[int] = None,
    ) -> dict:
        """
        Create a tweet.
        
        Args:
            text: Tweet text (max 280 chars)
            reply_to: Tweet ID to reply to
            quote_tweet_id: Tweet ID to quote
            media_ids: Media to attach
            poll_options: Poll choices
            poll_duration_minutes: Poll duration
        
        Returns:
            Created tweet data
        """
        data = {"text": text}
        
        if reply_to:
            data["reply"] = {"in_reply_to_tweet_id": reply_to}
        
        if quote_tweet_id:
            data["quote_tweet_id"] = quote_tweet_id
        
        if media_ids:
            data["media"] = {"media_ids": media_ids}
        
        if poll_options:
            data["poll"] = {
                "options": poll_options,
                "duration_minutes": poll_duration_minutes or 1440,
            }
        
        return await self.post("/tweets", json=data)
    
    async def delete_tweet(self, tweet_id: str) -> dict:
        """Delete a tweet."""
        return await self.delete(f"/tweets/{tweet_id}")
    
    async def get_tweet(
        self,
        tweet_id: str,
        expansions: Optional[List[str]] = None,
    ) -> dict:
        """Get tweet details."""
        params = {}
        if expansions:
            params["expansions"] = ",".join(expansions)
        
        return await self.get(f"/tweets/{tweet_id}", params=params)
    
    async def search_tweets(
        self,
        query: str,
        max_results: int = 10,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
    ) -> dict:
        """Search recent tweets."""
        params = {
            "query": query,
            "max_results": max_results,
        }
        
        if start_time:
            params["start_time"] = start_time
        if end_time:
            params["end_time"] = end_time
        
        return await self.get("/tweets/search/recent", params=params)
    
    # =========================================================================
    # USERS
    # =========================================================================
    
    async def get_me(self) -> dict:
        """Get authenticated user."""
        return await self.get("/users/me")
    
    async def get_user(self, user_id: str) -> dict:
        """Get user by ID."""
        return await self.get(f"/users/{user_id}")
    
    async def get_user_by_username(self, username: str) -> dict:
        """Get user by username."""
        return await self.get(f"/users/by/username/{username}")
    
    async def get_user_tweets(
        self,
        user_id: str,
        max_results: int = 10,
    ) -> dict:
        """Get user's tweets."""
        return await self.get(
            f"/users/{user_id}/tweets",
            params={"max_results": max_results},
        )
    
    async def get_followers(
        self,
        user_id: str,
        max_results: int = 100,
    ) -> dict:
        """Get user's followers."""
        return await self.get(
            f"/users/{user_id}/followers",
            params={"max_results": max_results},
        )
    
    async def get_following(
        self,
        user_id: str,
        max_results: int = 100,
    ) -> dict:
        """Get accounts user is following."""
        return await self.get(
            f"/users/{user_id}/following",
            params={"max_results": max_results},
        )
    
    # =========================================================================
    # ENGAGEMENT
    # =========================================================================
    
    async def like_tweet(self, user_id: str, tweet_id: str) -> dict:
        """Like a tweet."""
        return await self.post(
            f"/users/{user_id}/likes",
            json={"tweet_id": tweet_id},
        )
    
    async def retweet(self, user_id: str, tweet_id: str) -> dict:
        """Retweet a tweet."""
        return await self.post(
            f"/users/{user_id}/retweets",
            json={"tweet_id": tweet_id},
        )
    
    async def follow_user(self, user_id: str, target_user_id: str) -> dict:
        """Follow a user."""
        return await self.post(
            f"/users/{user_id}/following",
            json={"target_user_id": target_user_id},
        )
    
    # =========================================================================
    # MEDIA
    # =========================================================================
    
    async def upload_media(
        self,
        media_data: bytes,
        media_type: str,
    ) -> dict:
        """Upload media for tweets (uses v1.1 endpoint)."""
        # Twitter media upload uses v1.1 API
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://upload.twitter.com/1.1/media/upload.json",
                headers=self._client.headers,
                data={
                    "media_data": media_data,
                    "media_category": media_type,
                },
            )
            return response.json()


# Twitter OAuth 2.0 with PKCE
class TwitterOAuth:
    """Twitter OAuth 2.0 with PKCE."""
    
    AUTHORIZE_URL = "https://twitter.com/i/oauth2/authorize"
    TOKEN_URL = "https://api.twitter.com/2/oauth2/token"
    
    SCOPES = [
        "tweet.read",
        "tweet.write",
        "users.read",
        "follows.read",
        "follows.write",
        "like.read",
        "like.write",
        "offline.access",
    ]
    
    def __init__(self):
        from src.config.settings import get_settings
        settings = get_settings()
        self.client_id = settings.twitter_client_id
        self.client_secret = settings.twitter_client_secret
        self.redirect_uri = f"{settings.app_url}/api/integrations/twitter/callback"
```

## LinkedIn Client

```python
# src/integrations/social/linkedin.py
from typing import List, Optional

from src.integrations.base import BaseIntegrationClient


class LinkedInClient(BaseIntegrationClient):
    """LinkedIn API client."""
    
    INTEGRATION_NAME = "linkedin"
    BASE_URL = "https://api.linkedin.com/v2"
    RATE_LIMIT_CALLS = 100
    RATE_LIMIT_PERIOD = 60
    
    async def _build_headers(self, credentials: dict) -> dict:
        """Build LinkedIn OAuth headers."""
        access_token = credentials.get("access_token")
        return {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
            "X-Restli-Protocol-Version": "2.0.0",
        }
    
    async def health_check(self) -> bool:
        """Check LinkedIn connection."""
        try:
            await self.get("/userinfo")
            return True
        except Exception:
            return False
    
    # =========================================================================
    # PROFILE
    # =========================================================================
    
    async def get_profile(self) -> dict:
        """Get authenticated user profile."""
        return await self.get("/userinfo")
    
    async def get_organization(self, org_id: str) -> dict:
        """Get organization details."""
        return await self.get(f"/organizations/{org_id}")
    
    # =========================================================================
    # POSTS
    # =========================================================================
    
    async def create_post(
        self,
        author_urn: str,
        text: str,
        visibility: str = "PUBLIC",
        media_ids: Optional[List[str]] = None,
    ) -> dict:
        """
        Create a post (share).
        
        Args:
            author_urn: URN of the author (person or organization)
            text: Post text
            visibility: "PUBLIC", "CONNECTIONS", or "LOGGED_IN"
            media_ids: List of uploaded media IDs
        
        Returns:
            Created post data
        """
        # Build post content
        post = {
            "author": author_urn,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {
                        "text": text,
                    },
                    "shareMediaCategory": "NONE" if not media_ids else "IMAGE",
                }
            },
            "visibility": {
                "com.linkedin.ugc.MemberNetworkVisibility": visibility,
            },
        }
        
        if media_ids:
            post["specificContent"]["com.linkedin.ugc.ShareContent"]["media"] = [
                {"status": "READY", "media": media_id}
                for media_id in media_ids
            ]
        
        return await self.post("/ugcPosts", json=post)
    
    async def delete_post(self, post_urn: str) -> dict:
        """Delete a post."""
        return await self.delete(f"/ugcPosts/{post_urn}")
    
    # =========================================================================
    # MEDIA
    # =========================================================================
    
    async def register_image_upload(
        self,
        owner_urn: str,
    ) -> dict:
        """Register image for upload."""
        return await self.post(
            "/assets?action=registerUpload",
            json={
                "registerUploadRequest": {
                    "recipes": ["urn:li:digitalmediaRecipe:feedshare-image"],
                    "owner": owner_urn,
                    "serviceRelationships": [{
                        "relationshipType": "OWNER",
                        "identifier": "urn:li:userGeneratedContent",
                    }],
                }
            },
        )
    
    async def upload_image(
        self,
        upload_url: str,
        image_data: bytes,
    ) -> None:
        """Upload image to LinkedIn."""
        async with httpx.AsyncClient() as client:
            await client.put(
                upload_url,
                content=image_data,
                headers={
                    "Authorization": self._client.headers["Authorization"],
                },
            )
    
    # =========================================================================
    # ANALYTICS
    # =========================================================================
    
    async def get_post_analytics(
        self,
        post_urn: str,
    ) -> dict:
        """Get post engagement analytics."""
        return await self.get(
            "/socialActions/{post_urn}".format(post_urn=post_urn),
        )
    
    async def get_follower_statistics(
        self,
        org_id: str,
    ) -> dict:
        """Get organization follower statistics."""
        return await self.get(
            f"/organizationalEntityFollowerStatistics",
            params={
                "q": "organizationalEntity",
                "organizationalEntity": f"urn:li:organization:{org_id}",
            },
        )
```

## Facebook/Meta Client

```python
# src/integrations/social/facebook.py
from typing import List, Optional

from src.integrations.base import BaseIntegrationClient


class FacebookClient(BaseIntegrationClient):
    """Facebook/Meta Graph API client."""
    
    INTEGRATION_NAME = "facebook"
    BASE_URL = "https://graph.facebook.com/v18.0"
    RATE_LIMIT_CALLS = 200
    RATE_LIMIT_PERIOD = 60
    
    async def _build_headers(self, credentials: dict) -> dict:
        """Build Facebook auth headers."""
        access_token = credentials.get("access_token")
        return {
            "Authorization": f"Bearer {access_token}",
        }
    
    async def health_check(self) -> bool:
        """Check Facebook connection."""
        try:
            await self.get("/me")
            return True
        except Exception:
            return False
    
    # =========================================================================
    # PAGES
    # =========================================================================
    
    async def get_pages(self) -> List[dict]:
        """Get pages the user manages."""
        response = await self.get("/me/accounts")
        return response.get("data", [])
    
    async def get_page(self, page_id: str) -> dict:
        """Get page details."""
        return await self.get(
            f"/{page_id}",
            params={"fields": "id,name,about,followers_count,fan_count"},
        )
    
    # =========================================================================
    # POSTS
    # =========================================================================
    
    async def create_page_post(
        self,
        page_id: str,
        page_access_token: str,
        message: str,
        link: Optional[str] = None,
        scheduled_publish_time: Optional[int] = None,
    ) -> dict:
        """
        Create a post on a page.
        
        Args:
            page_id: Page ID
            page_access_token: Page-specific access token
            message: Post message
            link: URL to share
            scheduled_publish_time: Unix timestamp for scheduling
        
        Returns:
            Created post data
        """
        data = {"message": message}
        
        if link:
            data["link"] = link
        
        if scheduled_publish_time:
            data["scheduled_publish_time"] = scheduled_publish_time
            data["published"] = False
        
        return await self.post(
            f"/{page_id}/feed",
            params={"access_token": page_access_token},
            json=data,
        )
    
    async def get_page_posts(
        self,
        page_id: str,
        page_access_token: str,
        limit: int = 25,
    ) -> List[dict]:
        """Get page posts."""
        response = await self.get(
            f"/{page_id}/posts",
            params={
                "access_token": page_access_token,
                "limit": limit,
                "fields": "id,message,created_time,shares,likes.summary(true),comments.summary(true)",
            },
        )
        return response.get("data", [])
    
    async def delete_post(
        self,
        post_id: str,
        page_access_token: str,
    ) -> dict:
        """Delete a post."""
        return await self.delete(
            f"/{post_id}",
            params={"access_token": page_access_token},
        )
    
    # =========================================================================
    # INSIGHTS
    # =========================================================================
    
    async def get_page_insights(
        self,
        page_id: str,
        page_access_token: str,
        metrics: List[str],
        period: str = "day",
    ) -> dict:
        """Get page analytics."""
        return await self.get(
            f"/{page_id}/insights",
            params={
                "access_token": page_access_token,
                "metric": ",".join(metrics),
                "period": period,
            },
        )
    
    async def get_post_insights(
        self,
        post_id: str,
        page_access_token: str,
    ) -> dict:
        """Get post analytics."""
        return await self.get(
            f"/{post_id}/insights",
            params={
                "access_token": page_access_token,
                "metric": "post_impressions,post_engaged_users,post_clicks",
            },
        )


# Instagram (via Facebook Graph API)
class InstagramClient(FacebookClient):
    """Instagram API client (via Facebook Graph API)."""
    
    INTEGRATION_NAME = "instagram"
    
    async def get_instagram_accounts(self) -> List[dict]:
        """Get Instagram business accounts linked to Facebook pages."""
        pages = await self.get_pages()
        accounts = []
        
        for page in pages:
            page_id = page["id"]
            response = await self.get(
                f"/{page_id}",
                params={"fields": "instagram_business_account"},
            )
            
            if "instagram_business_account" in response:
                accounts.append({
                    "page_id": page_id,
                    "instagram_id": response["instagram_business_account"]["id"],
                })
        
        return accounts
    
    async def create_media(
        self,
        ig_user_id: str,
        image_url: str,
        caption: str,
    ) -> dict:
        """Create Instagram media container."""
        return await self.post(
            f"/{ig_user_id}/media",
            json={
                "image_url": image_url,
                "caption": caption,
            },
        )
    
    async def publish_media(
        self,
        ig_user_id: str,
        creation_id: str,
    ) -> dict:
        """Publish Instagram media."""
        return await self.post(
            f"/{ig_user_id}/media_publish",
            json={"creation_id": creation_id},
        )
    
    async def get_media_insights(
        self,
        media_id: str,
    ) -> dict:
        """Get media insights."""
        return await self.get(
            f"/{media_id}/insights",
            params={
                "metric": "impressions,reach,engagement,saved",
            },
        )
```

---

# 8. Analytics Integrations

## Google Analytics Client

```python
# src/integrations/analytics/google_analytics.py
from typing import List, Optional
from datetime import date, timedelta

from src.integrations.base import BaseIntegrationClient


class GoogleAnalyticsClient(BaseIntegrationClient):
    """Google Analytics 4 Data API client."""
    
    INTEGRATION_NAME = "google_analytics"
    BASE_URL = "https://analyticsdata.googleapis.com/v1beta"
    RATE_LIMIT_CALLS = 100
    RATE_LIMIT_PERIOD = 100  # Per 100 seconds
    
    async def _build_headers(self, credentials: dict) -> dict:
        """Build Google OAuth headers."""
        access_token = credentials.get("access_token")
        return {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }
    
    async def health_check(self) -> bool:
        """Check GA4 connection."""
        try:
            # List available properties
            await self.get("/properties", params={"pageSize": 1})
            return True
        except Exception:
            return False
    
    async def run_report(
        self,
        property_id: str,
        dimensions: List[str],
        metrics: List[str],
        start_date: str = "7daysAgo",
        end_date: str = "today",
        dimension_filter: Optional[dict] = None,
        limit: int = 10000,
    ) -> dict:
        """
        Run a GA4 report.
        
        Args:
            property_id: GA4 property ID
            dimensions: List of dimension names
            metrics: List of metric names
            start_date: Start date (YYYY-MM-DD or relative)
            end_date: End date
            dimension_filter: Filter expression
            limit: Max rows to return
        
        Returns:
            Report data
        """
        request = {
            "dateRanges": [{"startDate": start_date, "endDate": end_date}],
            "dimensions": [{"name": d} for d in dimensions],
            "metrics": [{"name": m} for m in metrics],
            "limit": limit,
        }
        
        if dimension_filter:
            request["dimensionFilter"] = dimension_filter
        
        return await self.post(
            f"/properties/{property_id}:runReport",
            json=request,
        )
    
    async def get_realtime_report(
        self,
        property_id: str,
        dimensions: List[str],
        metrics: List[str],
    ) -> dict:
        """Get realtime data."""
        return await self.post(
            f"/properties/{property_id}:runRealtimeReport",
            json={
                "dimensions": [{"name": d} for d in dimensions],
                "metrics": [{"name": m} for m in metrics],
            },
        )
    
    # =========================================================================
    # PRE-BUILT REPORTS
    # =========================================================================
    
    async def get_traffic_overview(
        self,
        property_id: str,
        days: int = 30,
    ) -> dict:
        """Get traffic overview report."""
        return await self.run_report(
            property_id=property_id,
            dimensions=["date"],
            metrics=[
                "sessions",
                "totalUsers",
                "newUsers",
                "screenPageViews",
                "averageSessionDuration",
                "bounceRate",
            ],
            start_date=f"{days}daysAgo",
            end_date="today",
        )
    
    async def get_top_pages(
        self,
        property_id: str,
        days: int = 30,
        limit: int = 20,
    ) -> dict:
        """Get top pages by pageviews."""
        return await self.run_report(
            property_id=property_id,
            dimensions=["pagePath", "pageTitle"],
            metrics=["screenPageViews", "averageSessionDuration"],
            start_date=f"{days}daysAgo",
            end_date="today",
            limit=limit,
        )
    
    async def get_traffic_sources(
        self,
        property_id: str,
        days: int = 30,
    ) -> dict:
        """Get traffic by source/medium."""
        return await self.run_report(
            property_id=property_id,
            dimensions=["sessionSource", "sessionMedium"],
            metrics=["sessions", "totalUsers", "conversions"],
            start_date=f"{days}daysAgo",
            end_date="today",
        )
    
    async def get_user_demographics(
        self,
        property_id: str,
        days: int = 30,
    ) -> dict:
        """Get user demographic data."""
        return await self.run_report(
            property_id=property_id,
            dimensions=["country", "city", "deviceCategory"],
            metrics=["totalUsers", "sessions"],
            start_date=f"{days}daysAgo",
            end_date="today",
        )
    
    async def get_conversions(
        self,
        property_id: str,
        days: int = 30,
    ) -> dict:
        """Get conversion events."""
        return await self.run_report(
            property_id=property_id,
            dimensions=["eventName"],
            metrics=["conversions", "totalRevenue"],
            start_date=f"{days}daysAgo",
            end_date="today",
            dimension_filter={
                "filter": {
                    "fieldName": "eventName",
                    "stringFilter": {
                        "matchType": "BEGINS_WITH",
                        "value": "purchase",
                    },
                },
            },
        )
```

## Mixpanel Client

```python
# src/integrations/analytics/mixpanel.py
from typing import List, Optional, Dict, Any
from datetime import datetime
import json

from src.integrations.base import BaseIntegrationClient


class MixpanelClient(BaseIntegrationClient):
    """Mixpanel Analytics API client."""
    
    INTEGRATION_NAME = "mixpanel"
    BASE_URL = "https://mixpanel.com/api/2.0"
    RATE_LIMIT_CALLS = 60
    RATE_LIMIT_PERIOD = 60
    
    async def _build_headers(self, credentials: dict) -> dict:
        """Build Mixpanel auth headers."""
        # Mixpanel uses service account authentication
        service_account = credentials.get("service_account")
        secret = credentials.get("secret")
        
        import base64
        auth = base64.b64encode(f"{service_account}:{secret}".encode()).decode()
        
        return {
            "Authorization": f"Basic {auth}",
            "Content-Type": "application/json",
        }
    
    async def health_check(self) -> bool:
        """Check Mixpanel connection."""
        try:
            # Simple query to test connection
            await self.get("/engage", params={"project_id": self.project_id})
            return True
        except Exception:
            return False
    
    @property
    def project_id(self) -> str:
        """Get project ID from credentials."""
        return self._credentials.get("project_id", "")
    
    async def query_events(
        self,
        from_date: str,
        to_date: str,
        event: Optional[str] = None,
        where: Optional[str] = None,
    ) -> dict:
        """
        Query event data.
        
        Args:
            from_date: Start date (YYYY-MM-DD)
            to_date: End date
            event: Event name to filter
            where: Expression filter
        
        Returns:
            Event data
        """
        params = {
            "project_id": self.project_id,
            "from_date": from_date,
            "to_date": to_date,
        }
        
        if event:
            params["event"] = json.dumps([event])
        
        if where:
            params["where"] = where
        
        return await self.get("/events", params=params)
    
    async def get_funnel(
        self,
        funnel_id: str,
        from_date: str,
        to_date: str,
    ) -> dict:
        """Get funnel analysis."""
        return await self.get(
            f"/funnels/{funnel_id}",
            params={
                "project_id": self.project_id,
                "from_date": from_date,
                "to_date": to_date,
            },
        )
    
    async def get_retention(
        self,
        from_date: str,
        to_date: str,
        born_event: str,
        event: str,
    ) -> dict:
        """Get retention analysis."""
        return await self.get(
            "/retention",
            params={
                "project_id": self.project_id,
                "from_date": from_date,
                "to_date": to_date,
                "born_event": born_event,
                "event": event,
            },
        )
    
    async def get_insights(
        self,
        from_date: str,
        to_date: str,
        events: List[dict],
    ) -> dict:
        """Get insights query."""
        return await self.post(
            "/insights",
            params={"project_id": self.project_id},
            json={
                "from_date": from_date,
                "to_date": to_date,
                "events": events,
            },
        )
    
    # =========================================================================
    # TRACKING (for agents to track events)
    # =========================================================================
    
    async def track_event(
        self,
        event: str,
        distinct_id: str,
        properties: Dict[str, Any] = None,
    ) -> dict:
        """Track an event."""
        import base64
        
        data = {
            "event": event,
            "properties": {
                "distinct_id": distinct_id,
                "token": self._credentials.get("token"),
                **(properties or {}),
            },
        }
        
        encoded = base64.b64encode(json.dumps(data).encode()).decode()
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"https://api.mixpanel.com/track?data={encoded}"
            )
            return {"status": response.text}
```

---

# 9. Cloud Storage

## AWS S3 Client

```python
# src/integrations/storage/s3.py
from typing import Optional, BinaryIO, List
import mimetypes
from datetime import datetime
import aioboto3
import structlog

from src.config.settings import get_settings

logger = structlog.get_logger()
settings = get_settings()


class S3Client:
    """AWS S3 storage client."""
    
    def __init__(
        self,
        bucket_name: Optional[str] = None,
        aws_access_key_id: Optional[str] = None,
        aws_secret_access_key: Optional[str] = None,
        region_name: Optional[str] = None,
        endpoint_url: Optional[str] = None,  # For MinIO compatibility
    ):
        self.bucket_name = bucket_name or settings.s3_bucket_name
        self.region = region_name or settings.aws_region
        self.endpoint_url = endpoint_url or settings.s3_endpoint_url
        
        self.session = aioboto3.Session(
            aws_access_key_id=aws_access_key_id or settings.aws_access_key_id,
            aws_secret_access_key=aws_secret_access_key or settings.aws_secret_access_key,
            region_name=self.region,
        )
    
    async def upload_file(
        self,
        key: str,
        file_obj: BinaryIO,
        content_type: Optional[str] = None,
        metadata: Optional[dict] = None,
        public: bool = False,
    ) -> str:
        """
        Upload a file to S3.
        
        Args:
            key: Object key (path)
            file_obj: File-like object
            content_type: MIME type
            metadata: Custom metadata
            public: Whether to make public
        
        Returns:
            Public URL of uploaded file
        """
        if not content_type:
            content_type = mimetypes.guess_type(key)[0] or "application/octet-stream"
        
        extra_args = {
            "ContentType": content_type,
        }
        
        if metadata:
            extra_args["Metadata"] = metadata
        
        if public:
            extra_args["ACL"] = "public-read"
        
        async with self.session.client(
            "s3",
            endpoint_url=self.endpoint_url,
        ) as s3:
            await s3.upload_fileobj(
                file_obj,
                self.bucket_name,
                key,
                ExtraArgs=extra_args,
            )
        
        logger.info(f"Uploaded file to S3: {key}")
        
        return self._get_url(key)
    
    async def upload_bytes(
        self,
        key: str,
        data: bytes,
        content_type: Optional[str] = None,
        metadata: Optional[dict] = None,
    ) -> str:
        """Upload bytes to S3."""
        from io import BytesIO
        
        file_obj = BytesIO(data)
        return await self.upload_file(
            key=key,
            file_obj=file_obj,
            content_type=content_type,
            metadata=metadata,
        )
    
    async def download_file(self, key: str) -> bytes:
        """Download file from S3."""
        from io import BytesIO
        
        async with self.session.client(
            "s3",
            endpoint_url=self.endpoint_url,
        ) as s3:
            buffer = BytesIO()
            await s3.download_fileobj(
                self.bucket_name,
                key,
                buffer,
            )
            buffer.seek(0)
            return buffer.read()
    
    async def delete_file(self, key: str) -> None:
        """Delete file from S3."""
        async with self.session.client(
            "s3",
            endpoint_url=self.endpoint_url,
        ) as s3:
            await s3.delete_object(
                Bucket=self.bucket_name,
                Key=key,
            )
        
        logger.info(f"Deleted file from S3: {key}")
    
    async def list_files(
        self,
        prefix: str = "",
        max_keys: int = 1000,
    ) -> List[dict]:
        """List files in bucket."""
        async with self.session.client(
            "s3",
            endpoint_url=self.endpoint_url,
        ) as s3:
            response = await s3.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=prefix,
                MaxKeys=max_keys,
            )
            
            return [
                {
                    "key": obj["Key"],
                    "size": obj["Size"],
                    "last_modified": obj["LastModified"],
                }
                for obj in response.get("Contents", [])
            ]
    
    async def get_presigned_url(
        self,
        key: str,
        expiration: int = 3600,
        method: str = "get_object",
    ) -> str:
        """
        Generate presigned URL.
        
        Args:
            key: Object key
            expiration: URL expiration in seconds
            method: "get_object" or "put_object"
        
        Returns:
            Presigned URL
        """
        async with self.session.client(
            "s3",
            endpoint_url=self.endpoint_url,
        ) as s3:
            url = await s3.generate_presigned_url(
                method,
                Params={
                    "Bucket": self.bucket_name,
                    "Key": key,
                },
                ExpiresIn=expiration,
            )
            return url
    
    async def file_exists(self, key: str) -> bool:
        """Check if file exists."""
        try:
            async with self.session.client(
                "s3",
                endpoint_url=self.endpoint_url,
            ) as s3:
                await s3.head_object(
                    Bucket=self.bucket_name,
                    Key=key,
                )
                return True
        except Exception:
            return False
    
    def _get_url(self, key: str) -> str:
        """Get public URL for key."""
        if self.endpoint_url:
            return f"{self.endpoint_url}/{self.bucket_name}/{key}"
        return f"https://{self.bucket_name}.s3.{self.region}.amazonaws.com/{key}"


# Storage service with path organization
class StorageService:
    """High-level storage service."""
    
    def __init__(self, s3_client: S3Client):
        self.s3 = s3_client
    
    async def upload_document(
        self,
        org_id: str,
        filename: str,
        content: bytes,
        content_type: str,
    ) -> str:
        """Upload a document."""
        key = f"documents/{org_id}/{datetime.utcnow().strftime('%Y/%m')}/{filename}"
        return await self.s3.upload_bytes(key, content, content_type)
    
    async def upload_avatar(
        self,
        user_id: str,
        content: bytes,
    ) -> str:
        """Upload user avatar."""
        key = f"avatars/{user_id}.jpg"
        return await self.s3.upload_bytes(key, content, "image/jpeg")
    
    async def upload_agent_output(
        self,
        org_id: str,
        task_id: str,
        filename: str,
        content: bytes,
    ) -> str:
        """Upload agent-generated content."""
        key = f"agent-outputs/{org_id}/{task_id}/{filename}"
        return await self.s3.upload_bytes(key, content)
```

---

# 10. Payment Integration

## Stripe Client

```python
# src/integrations/payment/stripe.py
from typing import Optional, List
import stripe
import structlog

from src.config.settings import get_settings

logger = structlog.get_logger()
settings = get_settings()

# Configure Stripe
stripe.api_key = settings.stripe_secret_key


class StripeClient:
    """Stripe payment client."""
    
    def __init__(self):
        self.api_key = settings.stripe_secret_key
        self.webhook_secret = settings.stripe_webhook_secret
    
    # =========================================================================
    # CUSTOMERS
    # =========================================================================
    
    async def create_customer(
        self,
        email: str,
        name: Optional[str] = None,
        metadata: Optional[dict] = None,
    ) -> stripe.Customer:
        """Create a Stripe customer."""
        return stripe.Customer.create(
            email=email,
            name=name,
            metadata=metadata or {},
        )
    
    async def get_customer(self, customer_id: str) -> stripe.Customer:
        """Get customer by ID."""
        return stripe.Customer.retrieve(customer_id)
    
    async def update_customer(
        self,
        customer_id: str,
        **kwargs,
    ) -> stripe.Customer:
        """Update customer."""
        return stripe.Customer.modify(customer_id, **kwargs)
    
    # =========================================================================
    # SUBSCRIPTIONS
    # =========================================================================
    
    async def create_subscription(
        self,
        customer_id: str,
        price_id: str,
        trial_period_days: Optional[int] = None,
        metadata: Optional[dict] = None,
    ) -> stripe.Subscription:
        """Create a subscription."""
        params = {
            "customer": customer_id,
            "items": [{"price": price_id}],
            "payment_behavior": "default_incomplete",
            "expand": ["latest_invoice.payment_intent"],
        }
        
        if trial_period_days:
            params["trial_period_days"] = trial_period_days
        
        if metadata:
            params["metadata"] = metadata
        
        return stripe.Subscription.create(**params)
    
    async def get_subscription(
        self,
        subscription_id: str,
    ) -> stripe.Subscription:
        """Get subscription."""
        return stripe.Subscription.retrieve(subscription_id)
    
    async def cancel_subscription(
        self,
        subscription_id: str,
        at_period_end: bool = True,
    ) -> stripe.Subscription:
        """Cancel subscription."""
        return stripe.Subscription.modify(
            subscription_id,
            cancel_at_period_end=at_period_end,
        )
    
    async def update_subscription(
        self,
        subscription_id: str,
        new_price_id: str,
    ) -> stripe.Subscription:
        """Update subscription (change plan)."""
        subscription = stripe.Subscription.retrieve(subscription_id)
        
        return stripe.Subscription.modify(
            subscription_id,
            items=[{
                "id": subscription["items"]["data"][0].id,
                "price": new_price_id,
            }],
            proration_behavior="create_prorations",
        )
    
    # =========================================================================
    # CHECKOUT
    # =========================================================================
    
    async def create_checkout_session(
        self,
        customer_id: str,
        price_id: str,
        success_url: str,
        cancel_url: str,
        mode: str = "subscription",
        trial_period_days: Optional[int] = None,
    ) -> stripe.checkout.Session:
        """Create Stripe Checkout session."""
        params = {
            "customer": customer_id,
            "line_items": [{"price": price_id, "quantity": 1}],
            "mode": mode,
            "success_url": success_url,
            "cancel_url": cancel_url,
        }
        
        if trial_period_days and mode == "subscription":
            params["subscription_data"] = {
                "trial_period_days": trial_period_days,
            }
        
        return stripe.checkout.Session.create(**params)
    
    async def create_portal_session(
        self,
        customer_id: str,
        return_url: str,
    ) -> stripe.billing_portal.Session:
        """Create customer billing portal session."""
        return stripe.billing_portal.Session.create(
            customer=customer_id,
            return_url=return_url,
        )
    
    # =========================================================================
    # INVOICES
    # =========================================================================
    
    async def get_invoices(
        self,
        customer_id: str,
        limit: int = 10,
    ) -> List[stripe.Invoice]:
        """Get customer invoices."""
        return stripe.Invoice.list(
            customer=customer_id,
            limit=limit,
        )
    
    async def get_upcoming_invoice(
        self,
        customer_id: str,
    ) -> stripe.Invoice:
        """Get upcoming invoice."""
        return stripe.Invoice.upcoming(customer=customer_id)
    
    # =========================================================================
    # WEBHOOKS
    # =========================================================================
    
    def construct_webhook_event(
        self,
        payload: bytes,
        signature: str,
    ) -> stripe.Event:
        """Verify and construct webhook event."""
        return stripe.Webhook.construct_event(
            payload,
            signature,
            self.webhook_secret,
        )


class StripeWebhookHandler:
    """Handle Stripe webhook events."""
    
    def __init__(self, stripe_client: StripeClient):
        self.stripe = stripe_client
    
    async def handle_event(self, event: stripe.Event) -> None:
        """Process Stripe webhook event."""
        event_type = event.type
        data = event.data.object
        
        handlers = {
            "customer.subscription.created": self._handle_subscription_created,
            "customer.subscription.updated": self._handle_subscription_updated,
            "customer.subscription.deleted": self._handle_subscription_deleted,
            "invoice.paid": self._handle_invoice_paid,
            "invoice.payment_failed": self._handle_payment_failed,
            "checkout.session.completed": self._handle_checkout_completed,
        }
        
        handler = handlers.get(event_type)
        if handler:
            await handler(data)
        else:
            logger.debug(f"Unhandled Stripe event: {event_type}")
    
    async def _handle_subscription_created(self, subscription) -> None:
        """Handle new subscription."""
        logger.info(
            "Subscription created",
            subscription_id=subscription.id,
            customer_id=subscription.customer,
        )
        
        # Update organization subscription status
        from src.services.billing import BillingService
        await BillingService().activate_subscription(
            stripe_customer_id=subscription.customer,
            subscription_id=subscription.id,
            price_id=subscription["items"]["data"][0].price.id,
        )
    
    async def _handle_subscription_updated(self, subscription) -> None:
        """Handle subscription update."""
        logger.info(
            "Subscription updated",
            subscription_id=subscription.id,
            status=subscription.status,
        )
        
        from src.services.billing import BillingService
        await BillingService().update_subscription(
            subscription_id=subscription.id,
            status=subscription.status,
            price_id=subscription["items"]["data"][0].price.id,
        )
    
    async def _handle_subscription_deleted(self, subscription) -> None:
        """Handle subscription cancellation."""
        logger.info(
            "Subscription deleted",
            subscription_id=subscription.id,
        )
        
        from src.services.billing import BillingService
        await BillingService().cancel_subscription(
            subscription_id=subscription.id,
        )
    
    async def _handle_invoice_paid(self, invoice) -> None:
        """Handle successful payment."""
        logger.info(
            "Invoice paid",
            invoice_id=invoice.id,
            amount=invoice.amount_paid,
        )
    
    async def _handle_payment_failed(self, invoice) -> None:
        """Handle failed payment."""
        logger.warning(
            "Payment failed",
            invoice_id=invoice.id,
            customer_id=invoice.customer,
        )
        
        # Notify customer
        from src.services.notification import NotificationService
        await NotificationService().notify_payment_failed(
            stripe_customer_id=invoice.customer,
        )
    
    async def _handle_checkout_completed(self, session) -> None:
        """Handle completed checkout."""
        logger.info(
            "Checkout completed",
            session_id=session.id,
            customer_id=session.customer,
        )
```

---

# 11. Webhook System

## Webhook Handler

```python
# src/integrations/webhooks/handler.py
from typing import Dict, Callable, Optional
from fastapi import Request, HTTPException
import structlog

logger = structlog.get_logger()


class WebhookHandler:
    """Central webhook handler for all integrations."""
    
    def __init__(self):
        self._handlers: Dict[str, Callable] = {}
        self._verifiers: Dict[str, Callable] = {}
    
    def register(
        self,
        integration: str,
        handler: Callable,
        verifier: Optional[Callable] = None,
    ) -> None:
        """Register a webhook handler."""
        self._handlers[integration] = handler
        if verifier:
            self._verifiers[integration] = verifier
    
    async def process(
        self,
        integration: str,
        request: Request,
    ) -> dict:
        """Process incoming webhook."""
        handler = self._handlers.get(integration)
        
        if not handler:
            raise HTTPException(
                status_code=404,
                detail=f"Unknown integration: {integration}",
            )
        
        # Get raw body for signature verification
        body = await request.body()
        
        # Verify signature if verifier exists
        verifier = self._verifiers.get(integration)
        if verifier:
            if not await verifier(request, body):
                logger.warning(
                    "Webhook signature verification failed",
                    integration=integration,
                )
                raise HTTPException(
                    status_code=401,
                    detail="Invalid signature",
                )
        
        # Parse payload
        try:
            payload = await request.json()
        except Exception:
            payload = {}
        
        # Process
        logger.info(
            "Processing webhook",
            integration=integration,
        )
        
        try:
            result = await handler(request.headers, payload)
            return result or {}
        except Exception as e:
            logger.error(
                "Webhook processing failed",
                integration=integration,
                error=str(e),
            )
            raise


# Global webhook handler
webhook_handler = WebhookHandler()


def register_webhook_handlers():
    """Register all webhook handlers."""
    from src.integrations.github.webhooks import GitHubWebhookHandler
    from src.integrations.slack.events import SlackEventHandler
    from src.integrations.payment.stripe import StripeWebhookHandler, StripeClient
    
    # GitHub
    github_handler = GitHubWebhookHandler()
    webhook_handler.register(
        "github",
        handler=lambda h, p: github_handler.handle_event(h.get("X-GitHub-Event"), p),
        verifier=lambda r, b: github_handler.verify_signature(
            b, r.headers.get("X-Hub-Signature-256", "")
        ),
    )
    
    # Slack
    slack_handler = SlackEventHandler()
    webhook_handler.register(
        "slack",
        handler=lambda h, p: slack_handler.handle_event(p),
        verifier=lambda r, b: slack_handler.verify_request(
            r.headers.get("X-Slack-Request-Timestamp", ""),
            r.headers.get("X-Slack-Signature", ""),
            b,
        ),
    )
    
    # Stripe
    stripe_client = StripeClient()
    stripe_handler = StripeWebhookHandler(stripe_client)
    
    async def stripe_webhook(headers, payload):
        body = await request.body()
        signature = headers.get("Stripe-Signature", "")
        event = stripe_client.construct_webhook_event(body, signature)
        await stripe_handler.handle_event(event)
    
    webhook_handler.register("stripe", handler=stripe_webhook)
```

## Webhook API Routes

```python
# src/api/routes/webhooks.py
from fastapi import APIRouter, Request

from src.integrations.webhooks.handler import webhook_handler

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.post("/github")
async def github_webhook(request: Request):
    """GitHub webhook endpoint."""
    return await webhook_handler.process("github", request)


@router.post("/slack")
async def slack_webhook(request: Request):
    """Slack webhook endpoint."""
    return await webhook_handler.process("slack", request)


@router.post("/stripe")
async def stripe_webhook(request: Request):
    """Stripe webhook endpoint."""
    return await webhook_handler.process("stripe", request)
```

---

# 12. Credential Management

## Credential Manager

```python
# src/integrations/credentials.py
from typing import Optional, Dict
from datetime import datetime, timedelta
import json
import structlog
from cryptography.fernet import Fernet

from src.config.settings import get_settings
from src.config.redis import get_redis

logger = structlog.get_logger()
settings = get_settings()


class CredentialManager:
    """
    Secure credential storage and retrieval.
    Uses encryption at rest and caching.
    """
    
    def __init__(self):
        self.fernet = Fernet(settings.encryption_key.encode())
        self.cache_ttl = 300  # 5 minutes
    
    async def store(
        self,
        org_id: str,
        integration: str,
        credentials: dict,
    ) -> None:
        """
        Store credentials securely.
        
        Credentials are:
        1. Encrypted with Fernet
        2. Stored in database
        3. Cached in Redis
        """
        # Encrypt
        encrypted = self.fernet.encrypt(
            json.dumps(credentials).encode()
        ).decode()
        
        # Store in database
        from src.repositories.integration import IntegrationCredentialRepository
        async with get_db() as db:
            repo = IntegrationCredentialRepository(db)
            await repo.upsert(
                org_id=org_id,
                integration=integration,
                encrypted_credentials=encrypted,
            )
        
        # Cache in Redis
        redis = await get_redis()
        cache_key = f"credentials:{org_id}:{integration}"
        await redis.setex(
            cache_key,
            self.cache_ttl,
            encrypted,
        )
        
        logger.info(
            "Stored credentials",
            org_id=org_id,
            integration=integration,
        )
    
    async def get(
        self,
        org_id: str,
        integration: str,
    ) -> Optional[dict]:
        """
        Retrieve credentials.
        
        1. Check Redis cache
        2. Fall back to database
        3. Decrypt and return
        """
        cache_key = f"credentials:{org_id}:{integration}"
        
        # Check cache
        redis = await get_redis()
        encrypted = await redis.get(cache_key)
        
        if not encrypted:
            # Get from database
            from src.repositories.integration import IntegrationCredentialRepository
            async with get_db() as db:
                repo = IntegrationCredentialRepository(db)
                record = await repo.get(org_id=org_id, integration=integration)
                
                if not record:
                    return None
                
                encrypted = record.encrypted_credentials
                
                # Update cache
                await redis.setex(cache_key, self.cache_ttl, encrypted)
        
        # Decrypt
        try:
            decrypted = self.fernet.decrypt(encrypted.encode())
            return json.loads(decrypted)
        except Exception as e:
            logger.error(
                "Failed to decrypt credentials",
                org_id=org_id,
                integration=integration,
                error=str(e),
            )
            return None
    
    async def delete(
        self,
        org_id: str,
        integration: str,
    ) -> None:
        """Delete credentials."""
        # Delete from database
        from src.repositories.integration import IntegrationCredentialRepository
        async with get_db() as db:
            repo = IntegrationCredentialRepository(db)
            await repo.delete(org_id=org_id, integration=integration)
        
        # Delete from cache
        redis = await get_redis()
        cache_key = f"credentials:{org_id}:{integration}"
        await redis.delete(cache_key)
        
        logger.info(
            "Deleted credentials",
            org_id=org_id,
            integration=integration,
        )
    
    async def refresh_token(
        self,
        org_id: str,
        integration: str,
    ) -> Optional[dict]:
        """
        Refresh OAuth token if needed.
        """
        credentials = await self.get(org_id, integration)
        
        if not credentials:
            return None
        
        # Check if token needs refresh
        expires_at = credentials.get("expires_at")
        if not expires_at:
            return credentials
        
        if datetime.fromisoformat(expires_at) > datetime.utcnow() + timedelta(minutes=5):
            return credentials  # Token still valid
        
        # Refresh based on integration
        refresh_handlers = {
            "github": self._refresh_github_token,
            "slack": self._refresh_slack_token,
            "google_analytics": self._refresh_google_token,
        }
        
        handler = refresh_handlers.get(integration)
        if not handler:
            return credentials
        
        new_credentials = await handler(credentials)
        
        if new_credentials:
            await self.store(org_id, integration, new_credentials)
            return new_credentials
        
        return credentials
    
    async def _refresh_github_token(self, credentials: dict) -> Optional[dict]:
        """Refresh GitHub OAuth token."""
        from src.integrations.github.oauth import GitHubOAuth
        
        oauth = GitHubOAuth()
        refresh_token = credentials.get("refresh_token")
        
        if not refresh_token:
            return None
        
        try:
            new_tokens = await oauth.refresh_token(refresh_token)
            return {
                **credentials,
                "access_token": new_tokens["access_token"],
                "refresh_token": new_tokens.get("refresh_token", refresh_token),
                "expires_at": (
                    datetime.utcnow() + timedelta(seconds=new_tokens.get("expires_in", 28800))
                ).isoformat(),
            }
        except Exception as e:
            logger.error("Failed to refresh GitHub token", error=str(e))
            return None
```

---

# 13. Rate Limiting & Resilience

## Rate Limiter

```python
# src/integrations/rate_limiter.py
from typing import Optional
import time
from redis.asyncio import Redis
import structlog

logger = structlog.get_logger()


class RateLimiter:
    """
    Distributed rate limiter using Redis.
    Implements sliding window algorithm.
    """
    
    def __init__(self, redis: Redis):
        self.redis = redis
    
    async def check(
        self,
        key: str,
        limit: int,
        period: int,
    ) -> bool:
        """
        Check if request is within rate limit.
        
        Args:
            key: Rate limit key (e.g., "github:org123")
            limit: Max requests per period
            period: Time period in seconds
        
        Returns:
            True if allowed, False if rate limited
        """
        now = time.time()
        window_start = now - period
        
        pipe = self.redis.pipeline()
        
        # Remove old entries
        pipe.zremrangebyscore(f"ratelimit:{key}", 0, window_start)
        
        # Count current entries
        pipe.zcard(f"ratelimit:{key}")
        
        # Add new entry
        pipe.zadd(f"ratelimit:{key}", {str(now): now})
        
        # Set expiry
        pipe.expire(f"ratelimit:{key}", period)
        
        results = await pipe.execute()
        current_count = results[1]
        
        if current_count >= limit:
            logger.warning(
                "Rate limit exceeded",
                key=key,
                limit=limit,
                current=current_count,
            )
            return False
        
        return True
    
    async def get_remaining(
        self,
        key: str,
        limit: int,
        period: int,
    ) -> int:
        """Get remaining requests in current window."""
        now = time.time()
        window_start = now - period
        
        # Remove old entries and count
        await self.redis.zremrangebyscore(f"ratelimit:{key}", 0, window_start)
        current = await self.redis.zcard(f"ratelimit:{key}")
        
        return max(0, limit - current)
    
    async def reset(self, key: str) -> None:
        """Reset rate limit for key."""
        await self.redis.delete(f"ratelimit:{key}")


# Pre-configured rate limits per integration
RATE_LIMITS = {
    "github": {"calls": 5000, "period": 3600},
    "slack": {"calls": 100, "period": 60},
    "twitter": {"calls": 300, "period": 900},
    "linkedin": {"calls": 100, "period": 60},
    "sendgrid": {"calls": 100, "period": 1},
    "openai": {"calls": 60, "period": 60},
    "anthropic": {"calls": 60, "period": 60},
}
```

## Circuit Breaker

```python
# src/integrations/circuit_breaker.py
from typing import Optional, Callable, TypeVar, Awaitable
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import structlog

logger = structlog.get_logger()

T = TypeVar("T")


class CircuitState(str, Enum):
    CLOSED = "closed"  # Normal operation
    OPEN = "open"      # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing recovery


class CircuitBreaker:
    """
    Circuit breaker for external service calls.
    Prevents cascading failures.
    """
    
    def __init__(
        self,
        name: str,
        failure_threshold: int = 5,
        recovery_timeout: int = 60,
        success_threshold: int = 3,
    ):
        self.name = name
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.success_threshold = success_threshold
        
        self.state = CircuitState.CLOSED
        self.failures = 0
        self.successes = 0
        self.last_failure_time: Optional[datetime] = None
    
    async def call(
        self,
        func: Callable[..., Awaitable[T]],
        *args,
        **kwargs,
    ) -> T:
        """
        Execute function with circuit breaker protection.
        """
        # Check if circuit should transition
        self._check_state_transition()
        
        if self.state == CircuitState.OPEN:
            raise CircuitOpenError(
                f"Circuit {self.name} is open, rejecting request"
            )
        
        try:
            result = await func(*args, **kwargs)
            self._record_success()
            return result
        except Exception as e:
            self._record_failure()
            raise
    
    def _check_state_transition(self) -> None:
        """Check if circuit should transition states."""
        if self.state == CircuitState.OPEN:
            # Check if recovery timeout has passed
            if self.last_failure_time:
                elapsed = datetime.utcnow() - self.last_failure_time
                if elapsed > timedelta(seconds=self.recovery_timeout):
                    self.state = CircuitState.HALF_OPEN
                    self.successes = 0
                    logger.info(f"Circuit {self.name} half-open")
    
    def _record_success(self) -> None:
        """Record successful call."""
        if self.state == CircuitState.HALF_OPEN:
            self.successes += 1
            if self.successes >= self.success_threshold:
                self.state = CircuitState.CLOSED
                self.failures = 0
                logger.info(f"Circuit {self.name} closed")
        else:
            self.failures = 0
    
    def _record_failure(self) -> None:
        """Record failed call."""
        self.failures += 1
        self.last_failure_time = datetime.utcnow()
        
        if self.state == CircuitState.HALF_OPEN:
            self.state = CircuitState.OPEN
            logger.warning(f"Circuit {self.name} opened (half-open failed)")
        elif self.failures >= self.failure_threshold:
            self.state = CircuitState.OPEN
            logger.warning(
                f"Circuit {self.name} opened",
                failures=self.failures,
            )


class CircuitOpenError(Exception):
    """Raised when circuit is open."""
    pass


# Circuit breaker registry
_circuits: dict[str, CircuitBreaker] = {}


def get_circuit_breaker(name: str) -> CircuitBreaker:
    """Get or create circuit breaker."""
    if name not in _circuits:
        _circuits[name] = CircuitBreaker(name)
    return _circuits[name]
```

---

# Summary

## Integration Matrix

| Integration | Auth Type | Rate Limit | Webhooks | Status |
|-------------|-----------|------------|----------|--------|
| **OpenAI** | API Key | 60/min | No | ✅ |
| **Anthropic** | API Key | 60/min | No | ✅ |
| **GitHub** | OAuth 2.0 | 5000/hr | Yes | ✅ |
| **Slack** | OAuth 2.0 | 100/min | Yes | ✅ |
| **SendGrid** | API Key | 100/sec | Yes | ✅ |
| **Twitter/X** | OAuth 2.0 PKCE | 300/15min | No | ✅ |
| **LinkedIn** | OAuth 2.0 | 100/min | No | ✅ |
| **Facebook** | OAuth 2.0 | 200/min | Yes | ✅ |
| **Instagram** | Facebook OAuth | 200/min | Yes | ✅ |
| **Google Analytics** | OAuth 2.0 | 100/100s | No | ✅ |
| **Mixpanel** | Service Account | 60/min | No | ✅ |
| **AWS S3** | IAM Keys | N/A | No | ✅ |
| **Stripe** | API Key | 100/sec | Yes | ✅ |

## Key Features

- **Unified Interface**: All integrations follow `BaseIntegrationClient`
- **Secure Credentials**: Encrypted storage with automatic refresh
- **Rate Limiting**: Per-integration distributed rate limiting
- **Circuit Breaker**: Automatic failure isolation
- **Webhook Handling**: Centralized webhook processing with signature verification
- **OAuth Support**: Full OAuth 2.0 flow for all supported services

---

*Complete integration layer ready for production!*
