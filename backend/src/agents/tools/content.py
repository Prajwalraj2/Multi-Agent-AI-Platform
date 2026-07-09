"""
Content Tools - Tools for content creation and marketing.

WHAT:
    Tools that help agents create and optimize content:
    - Generate blog posts
    - Create social media content
    - Write email campaigns
    - Analyze SEO
    - Improve existing content

WHY:
    - Scale: Produce content efficiently
    - Quality: Consistent, optimized output
    - Speed: Fast content generation

WHAT IT DOES:
    - generate_blog_post: Create long-form articles
    - generate_social_post: Create platform-specific posts
    - generate_email: Create email campaigns
    - seo_analyze: Analyze content for SEO
    - improve_content: Enhance existing content
"""

from typing import Optional, List
import structlog
from langchain_core.tools import tool

from src.agents.tools.registry import register_tool, ToolCategory

logger = structlog.get_logger()


@tool
@register_tool(category=ToolCategory.CONTENT)
def generate_blog_post(
    topic: str,
    keywords: Optional[List[str]] = None,
    tone: str = "professional",
    word_count: int = 1000,
    include_meta: bool = True,
) -> str:
    """
    Generate a blog post on a given topic.
    
    Use this tool to create long-form content like blog posts,
    articles, or guides.
    
    Args:
        topic: The main topic or title of the blog post
        keywords: SEO keywords to include (optional)
        tone: Writing tone - "professional", "casual", "friendly", "authoritative"
        word_count: Target word count (approximate)
        include_meta: Whether to include meta description
        
    Returns:
        Structured blog post with title, content, and metadata
    """
    logger.debug("Generating blog post", topic=topic, tone=tone)
    
    keywords_str = ", ".join(keywords) if keywords else "none specified"
    
    prompt = f"""
BLOG POST GENERATION REQUEST
============================
Topic: {topic}
Target Keywords: {keywords_str}
Tone: {tone}
Target Word Count: {word_count}
Include Meta Description: {include_meta}

Please generate a blog post with the following structure:

1. TITLE
   - Engaging, keyword-optimized title
   - Include power words for engagement

2. META DESCRIPTION (if requested)
   - 150-160 characters
   - Include main keyword
   - Compelling call to action

3. INTRODUCTION
   - Hook the reader
   - State the problem/opportunity
   - Preview what they'll learn

4. BODY
   - Use H2 and H3 headings
   - Include bullet points for readability
   - Add relevant examples
   - Incorporate keywords naturally

5. CONCLUSION
   - Summarize key points
   - Clear call-to-action
   - Encourage engagement

6. SUGGESTED IMAGES
   - Alt text for each suggested image placement

The agent will generate the actual content through reasoning.
"""
    
    return prompt


@tool
@register_tool(category=ToolCategory.CONTENT)
def generate_social_post(
    topic: str,
    platform: str = "linkedin",
    post_type: str = "engagement",
    include_hashtags: bool = True,
    include_emoji: bool = True,
) -> str:
    """
    Generate a social media post for a specific platform.
    
    Use this tool to create platform-optimized social content.
    
    Args:
        topic: What the post should be about
        platform: Target platform - "linkedin", "twitter", "instagram", "facebook"
        post_type: Type - "engagement", "promotional", "educational", "announcement"
        include_hashtags: Whether to include hashtags
        include_emoji: Whether to include emojis
        
    Returns:
        Platform-optimized social media post
    """
    logger.debug("Generating social post", platform=platform, post_type=post_type)
    
    # Platform-specific guidelines
    platform_guidelines = {
        "linkedin": {
            "max_length": 3000,
            "tone": "professional",
            "features": ["Hook in first line", "Line breaks for readability", "3-5 hashtags"],
        },
        "twitter": {
            "max_length": 280,
            "tone": "concise",
            "features": ["Punchy", "Thread if needed", "2-3 hashtags"],
        },
        "instagram": {
            "max_length": 2200,
            "tone": "visual-focused",
            "features": ["Engaging caption", "CTA", "Up to 30 hashtags"],
        },
        "facebook": {
            "max_length": 500,
            "tone": "conversational",
            "features": ["Question to engage", "Shareable content", "Minimal hashtags"],
        },
    }
    
    guidelines = platform_guidelines.get(platform.lower(), platform_guidelines["linkedin"])
    
    prompt = f"""
SOCIAL MEDIA POST REQUEST
=========================
Topic: {topic}
Platform: {platform.upper()}
Post Type: {post_type}
Include Hashtags: {include_hashtags}
Include Emoji: {include_emoji}

PLATFORM GUIDELINES:
- Max Length: {guidelines['max_length']} characters
- Tone: {guidelines['tone']}
- Best Practices: {', '.join(guidelines['features'])}

POST STRUCTURE:
1. Hook (first line) - grab attention
2. Value/Story - the main content
3. CTA - what should they do?
4. Hashtags (if applicable)

{f'Generate {platform}-optimized content that drives {post_type}.'}

The agent will generate the actual post through reasoning.
"""
    
    return prompt


@tool
@register_tool(category=ToolCategory.CONTENT)
def generate_email(
    purpose: str,
    audience: str,
    email_type: str = "marketing",
    include_subject_lines: int = 3,
) -> str:
    """
    Generate an email for marketing or communication.
    
    Use this tool to create email campaigns, newsletters,
    or transactional emails.
    
    Args:
        purpose: The goal of the email (promote product, nurture lead, etc.)
        audience: Who is receiving this email
        email_type: Type - "marketing", "newsletter", "transactional", "welcome"
        include_subject_lines: Number of subject line options to generate
        
    Returns:
        Complete email with subject lines and body
    """
    logger.debug("Generating email", email_type=email_type, purpose=purpose)
    
    prompt = f"""
EMAIL GENERATION REQUEST
========================
Purpose: {purpose}
Target Audience: {audience}
Email Type: {email_type}
Subject Line Options: {include_subject_lines}

Please generate:

1. SUBJECT LINES ({include_subject_lines} options)
   - Keep under 50 characters
   - Create curiosity or urgency
   - Avoid spam trigger words
   - A/B test friendly variations

2. PREVIEW TEXT
   - 40-130 characters
   - Complements subject line
   - Adds value, not repeats

3. EMAIL BODY
   - Personalized greeting
   - Clear, scannable content
   - One main message/CTA
   - Mobile-friendly formatting

4. CALL TO ACTION
   - Button text options
   - Clear next step
   - Creates urgency

5. P.S. LINE (optional)
   - Reinforce main message
   - Secondary CTA

EMAIL BEST PRACTICES:
- Keep sentences short
- Use "you" more than "we"
- Front-load value
- One CTA per email
- Test different versions

The agent will generate the actual email through reasoning.
"""
    
    return prompt


@tool
@register_tool(category=ToolCategory.CONTENT)
def seo_analyze(
    content: str,
    target_keyword: str,
    content_type: str = "blog",
) -> str:
    """
    Analyze content for SEO optimization.
    
    Use this tool to check if content follows SEO best practices
    and get suggestions for improvement.
    
    Args:
        content: The content to analyze
        target_keyword: The main keyword to optimize for
        content_type: Type - "blog", "landing_page", "product"
        
    Returns:
        SEO analysis with score and recommendations
    """
    logger.debug("Analyzing SEO", keyword=target_keyword, content_type=content_type)
    
    # Basic SEO checks
    content_lower = content.lower()
    keyword_lower = target_keyword.lower()
    
    checks = {
        "keyword_in_content": keyword_lower in content_lower,
        "keyword_in_first_100": keyword_lower in content_lower[:500],
        "has_headings": any(marker in content for marker in ['#', '<h1', '<h2', '##']),
        "has_lists": any(marker in content for marker in ['- ', '* ', '1.', '<li']),
        "word_count": len(content.split()),
        "keyword_density": content_lower.count(keyword_lower) / max(len(content.split()), 1) * 100,
    }
    
    # Calculate simple score
    score = 0
    recommendations = []
    
    if checks["keyword_in_content"]:
        score += 20
    else:
        recommendations.append("Include the target keyword in the content")
    
    if checks["keyword_in_first_100"]:
        score += 15
    else:
        recommendations.append("Add the target keyword in the first paragraph")
    
    if checks["has_headings"]:
        score += 15
    else:
        recommendations.append("Add headings (H2, H3) to structure the content")
    
    if checks["has_lists"]:
        score += 10
    else:
        recommendations.append("Add bullet points or numbered lists for readability")
    
    if checks["word_count"] >= 300:
        score += 20
        if checks["word_count"] >= 1000:
            score += 10
    else:
        recommendations.append(f"Content is short ({checks['word_count']} words). Aim for 300+ words")
    
    if 0.5 <= checks["keyword_density"] <= 2.5:
        score += 10
    else:
        if checks["keyword_density"] < 0.5:
            recommendations.append("Keyword density too low - use keyword more naturally")
        else:
            recommendations.append("Keyword density too high - may appear spammy")
    
    report = f"""SEO ANALYSIS REPORT
===================
Target Keyword: {target_keyword}
Content Type: {content_type}

OVERALL SCORE: {score}/100 {'✅' if score >= 70 else '⚠️' if score >= 50 else '❌'}

METRICS:
- Word Count: {checks['word_count']}
- Keyword Present: {'Yes ✅' if checks['keyword_in_content'] else 'No ❌'}
- Keyword in Intro: {'Yes ✅' if checks['keyword_in_first_100'] else 'No ❌'}
- Keyword Density: {checks['keyword_density']:.2f}%
- Has Headings: {'Yes ✅' if checks['has_headings'] else 'No ❌'}
- Has Lists: {'Yes ✅' if checks['has_lists'] else 'No ❌'}

RECOMMENDATIONS:
{chr(10).join(f'- {r}' for r in recommendations) if recommendations else '- Content is well optimized!'}

ADDITIONAL SEO TIPS:
1. Add internal and external links
2. Optimize images with alt text
3. Include meta description with keyword
4. Use keyword variations and related terms
5. Ensure mobile-friendly formatting
"""
    
    return report


@tool
@register_tool(category=ToolCategory.CONTENT)
def improve_content(
    content: str,
    improvement_type: str = "engagement",
    target_audience: Optional[str] = None,
) -> str:
    """
    Suggest improvements for existing content.
    
    Use this tool to enhance content for better engagement,
    clarity, or conversion.
    
    Args:
        content: The content to improve
        improvement_type: Focus area - "engagement", "clarity", "conversion", "seo"
        target_audience: Who the content is for (optional)
        
    Returns:
        Improvement suggestions with examples
    """
    logger.debug("Improving content", improvement_type=improvement_type)
    
    # Analyze content
    word_count = len(content.split())
    sentence_count = content.count('.') + content.count('!') + content.count('?')
    avg_sentence_length = word_count / max(sentence_count, 1)
    
    suggestions = []
    
    # General improvements
    if avg_sentence_length > 20:
        suggestions.append("Shorten sentences for better readability (avg currently: {:.0f} words)".format(avg_sentence_length))
    
    if not any(q in content for q in ['?', 'you', 'your']):
        suggestions.append("Add questions or address the reader directly to increase engagement")
    
    if improvement_type == "engagement":
        suggestions.extend([
            "Add a compelling hook in the first sentence",
            "Include a story or example",
            "End with a question to encourage comments",
            "Add visual breaks (headers, bullets)",
        ])
    elif improvement_type == "clarity":
        suggestions.extend([
            "Replace jargon with simpler terms",
            "Add transition words between paragraphs",
            "Use active voice instead of passive",
            "Break long paragraphs into shorter ones",
        ])
    elif improvement_type == "conversion":
        suggestions.extend([
            "Add social proof (testimonials, stats)",
            "Make the CTA more specific and urgent",
            "Address objections proactively",
            "Highlight benefits over features",
        ])
    elif improvement_type == "seo":
        suggestions.extend([
            "Add more headings with keywords",
            "Include internal and external links",
            "Optimize meta description",
            "Add alt text to images",
        ])
    
    prompt = f"""
CONTENT IMPROVEMENT REQUEST
===========================
Improvement Focus: {improvement_type}
Target Audience: {target_audience or 'Not specified'}

CURRENT CONTENT STATS:
- Word Count: {word_count}
- Sentences: {sentence_count}
- Avg Sentence Length: {avg_sentence_length:.1f} words

INITIAL SUGGESTIONS:
{chr(10).join(f'- {s}' for s in suggestions)}

ORIGINAL CONTENT:
{content[:1000]}{'...' if len(content) > 1000 else ''}

Please provide:
1. Specific areas that need improvement
2. Rewritten examples of weak sections
3. Additional content to add
4. Elements to remove or simplify

The agent will provide detailed improvements through reasoning.
"""
    
    return prompt
