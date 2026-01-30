"""LinkedIn post generation service using Claude API."""

import os
from anthropic import Anthropic
from typing import Optional

# Predefined tones
TONES = {
    "professional": "Professional and polished, suitable for business networking",
    "casual": "Casual and conversational, friendly and approachable",
    "thought_leadership": "Thought leadership style, positioning as an industry expert with unique insights",
    "storytelling": "Storytelling format, engaging narrative with a clear beginning, middle, and end",
    "educational": "Educational and informative, teaching something valuable",
    "inspirational": "Inspirational and motivational, uplifting and encouraging",
    "humorous": "Humorous and witty, light-hearted while still professional"
}


def get_client() -> Anthropic:
    """Get Anthropic client instance."""
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY environment variable is not set")
    return Anthropic(api_key=api_key)


def build_prompt(content: str, tone: str, custom_tone: Optional[str] = None) -> str:
    """Build the prompt for generating a LinkedIn post."""
    tone_description = custom_tone if custom_tone else TONES.get(tone, TONES["professional"])

    return f"""You are an expert LinkedIn content creator. Generate an engaging LinkedIn post based on the following content.

TONE: {tone_description}

CONTENT TO BASE THE POST ON:
{content}

GUIDELINES:
1. Keep the post under 3000 characters (LinkedIn's limit)
2. Start with a strong hook (first line should grab attention)
3. Use short paragraphs and line breaks for readability
4. Include relevant emojis sparingly (2-4 max)
5. End with a call-to-action or thought-provoking question
6. Suggest 3-5 relevant hashtags at the end
7. Make it personal and authentic
8. Focus on providing value to the reader

Generate the LinkedIn post now:"""


async def generate_post(
    content: str,
    tone: str = "professional",
    custom_tone: Optional[str] = None,
    images: Optional[list[dict]] = None
) -> dict:
    """
    Generate a LinkedIn post using Claude API.

    Args:
        content: The text content to base the post on
        tone: One of the predefined tones
        custom_tone: Optional custom tone description
        images: Optional list of image data for vision analysis

    Returns:
        dict with 'post', 'char_count', and 'success' keys
    """
    try:
        client = get_client()

        # Build message content
        messages_content = []

        # Add images if provided
        if images:
            for img in images:
                if img.get("image_data"):
                    messages_content.append({
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": img.get("media_type", "image/jpeg"),
                            "data": img["image_data"]
                        }
                    })

            # Add context about images
            if not content.strip():
                content = "The images above contain the content to analyze."
            else:
                content = f"Analyze the images above along with this text content:\n\n{content}"

        prompt = build_prompt(content, tone, custom_tone)
        messages_content.append({"type": "text", "text": prompt})

        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            messages=[
                {"role": "user", "content": messages_content}
            ]
        )

        post_content = response.content[0].text

        return {
            "post": post_content,
            "char_count": len(post_content),
            "success": True
        }

    except ValueError as e:
        return {
            "post": "",
            "char_count": 0,
            "success": False,
            "error": str(e)
        }
    except Exception as e:
        return {
            "post": "",
            "char_count": 0,
            "success": False,
            "error": f"Error generating post: {str(e)}"
        }


def get_available_tones() -> list[dict]:
    """Get list of available tones with descriptions."""
    return [
        {"id": key, "name": key.replace("_", " ").title(), "description": value}
        for key, value in TONES.items()
    ]


async def refine_post(
    current_post: str,
    feedback: str,
    original_content: Optional[str] = None
) -> dict:
    """
    Refine an existing LinkedIn post based on user feedback.

    Args:
        current_post: The current version of the post
        feedback: User's feedback on how to improve it
        original_content: Optional original source content for context

    Returns:
        dict with 'post', 'char_count', and 'success' keys
    """
    try:
        client = get_client()

        prompt = f"""You are an expert LinkedIn content creator. Refine the following LinkedIn post based on the user's feedback.

CURRENT POST:
{current_post}

USER FEEDBACK:
{feedback}
"""
        if original_content:
            prompt += f"""
ORIGINAL SOURCE CONTENT (for reference):
{original_content[:5000]}
"""

        prompt += """
GUIDELINES:
1. Keep the post under 3000 characters (LinkedIn's limit)
2. Apply the user's feedback while maintaining the post's core message
3. Maintain good formatting with short paragraphs and line breaks
4. Keep hashtags unless the user asks to remove them

Generate the refined LinkedIn post now:"""

        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        post_content = response.content[0].text

        return {
            "post": post_content,
            "char_count": len(post_content),
            "success": True
        }

    except Exception as e:
        return {
            "post": "",
            "char_count": 0,
            "success": False,
            "error": f"Error refining post: {str(e)}"
        }
