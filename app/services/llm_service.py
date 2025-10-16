from typing import Dict, List, Optional
import logging
import time
import json
from app.config import settings

logger = logging.getLogger(__name__)


class LLMService:
    """
    LLM service using Groq API (OpenAI-compatible)
    Handles post idea generation and outline enhancement
    """

    def __init__(self):
        try:
            from groq import Groq
            self.client = Groq(api_key=settings.GROQ_API_KEY)
            self.model = settings.GROQ_MODEL
            self._request_count = 0
            self._last_reset = time.time()
            self._max_requests_per_minute = 60
            logger.info(f"✅ Groq LLM service initialized (model: {self.model})")
        except ImportError:
            logger.error("❌ groq package not installed. Install with: pip install groq")
            raise
        except Exception as e:
            logger.error(f"❌ Failed to initialize Groq client: {e}")
            raise

    def generate_post_idea(self, keywords: List[str], outline: Dict) -> Dict:
        """
        Generate ONE compelling post idea for a keyword cluster

        Args:
            keywords: List of keywords in the cluster
            outline: Generated outline structure

        Returns:
            Dict with title, description, target_audience, key_points, estimated_word_count
        """
        try:
            logger.info(f"💡 Generating post idea for keywords: {keywords[:3]}...")

            prompt = self._build_post_idea_prompt(keywords, outline)
            response = self._chat_completion(prompt, max_tokens=600)

            # Parse JSON response
            post_idea = self._parse_json_response(response, {
                'title': f"Content Strategy for {keywords[0].title()}",
                'description': f"A comprehensive guide covering {', '.join(keywords[:3])}",
                'target_audience': "General audience",
                'key_points': keywords[:5],
                'estimated_word_count': 1500
            })

            logger.info(f"✅ Generated post idea: {post_idea['title']}")
            return post_idea

        except Exception as e:
            logger.error(f"❌ Failed to generate post idea: {e}")
            # Return fallback
            return {
                'title': f"Complete Guide to {keywords[0].title()}",
                'description': f"An in-depth article exploring {', '.join(keywords[:3])} and related topics.",
                'target_audience': "Content creators and marketers",
                'key_points': keywords[:5],
                'estimated_word_count': 1500
            }

    def enhance_outline(self, raw_outline: Dict, topic: str) -> Dict:
        """
        Enhance outline structure using LLM

        Args:
            raw_outline: Raw extracted outline from search results
            topic: Main topic/keyword

        Returns:
            Enhanced outline with intro, sections, conclusion
        """
        try:
            logger.info(f"📝 Enhancing outline for topic: {topic}")

            prompt = self._build_outline_prompt(raw_outline, topic)
            response = self._chat_completion(prompt, max_tokens=1000)

            # Parse JSON response
            enhanced_outline = self._parse_json_response(response, {
                'intro': f"Introduction to {topic}",
                'sections': [
                    {
                        'heading': 'What You Need to Know',
                        'subheadings': ['Key Concepts', 'Important Factors'],
                        'key_points': []
                    }
                ],
                'conclusion': f"Summary of {topic}"
            })

            logger.info(f"✅ Enhanced outline with {len(enhanced_outline.get('sections', []))} sections")
            return enhanced_outline

        except Exception as e:
            logger.error(f"❌ Failed to enhance outline: {e}")
            # Return simple outline
            return {
                'intro': f"An overview of {topic} and its key aspects.",
                'sections': [
                    {
                        'heading': 'Understanding the Basics',
                        'subheadings': ['Core Concepts', 'Common Approaches'],
                        'key_points': []
                    },
                    {
                        'heading': 'Best Practices',
                        'subheadings': ['Tips and Strategies', 'Common Mistakes to Avoid'],
                        'key_points': []
                    }
                ],
                'conclusion': f"Key takeaways about {topic} and next steps."
            }

    def _chat_completion(self, prompt: str, max_tokens: int = 500, temperature: float = 0.7) -> str:
        """
        Make chat completion API call with rate limiting

        Args:
            prompt: User prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature (0-1)

        Returns:
            Generated text
        """
        # Check and enforce rate limit
        self._check_rate_limit()

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a content strategy expert. Always respond in valid JSON format."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                max_tokens=max_tokens,
                temperature=temperature
            )

            self._request_count += 1
            content = response.choices[0].message.content

            logger.debug(f"LLM response ({len(content)} chars)")
            return content

        except Exception as e:
            logger.error(f"❌ Groq API call failed: {e}")
            raise

    def _check_rate_limit(self):
        """
        Enforce rate limit (60 requests per minute for free tier)
        """
        current_time = time.time()
        time_elapsed = current_time - self._last_reset

        # Reset counter every 60 seconds
        if time_elapsed >= 60:
            self._request_count = 0
            self._last_reset = current_time
            logger.debug("Rate limit counter reset")
            return

        # If we've hit the limit, wait
        if self._request_count >= self._max_requests_per_minute:
            wait_time = 60 - time_elapsed
            logger.warning(f"⏳ Rate limit reached, waiting {wait_time:.1f}s...")
            time.sleep(wait_time)
            self._request_count = 0
            self._last_reset = time.time()

    def _build_post_idea_prompt(self, keywords: List[str], outline: Dict) -> str:
        """Build prompt for post idea generation"""
        keywords_str = ', '.join(keywords[:10])
        outline_str = json.dumps(outline, indent=2) if outline else "No outline available"

        return f"""Based on these keywords: {keywords_str}

Generate ONE compelling blog post idea in JSON format with this exact structure:
{{
  "title": "Engaging, SEO-friendly post title",
  "description": "2-3 sentences describing the post's value and what readers will learn",
  "target_audience": "Specific target audience (e.g., 'Small business owners', 'Digital marketers')",
  "key_points": ["Point 1", "Point 2", "Point 3", "Point 4", "Point 5"],
  "estimated_word_count": 1500
}}

Make the title catchy and actionable. The description should highlight benefits. List 5 specific key points to cover."""

    def _build_outline_prompt(self, raw_outline: Dict, topic: str) -> str:
        """Build prompt for outline enhancement"""
        raw_outline_str = json.dumps(raw_outline, indent=2) if raw_outline else "Create from scratch"

        return f"""Topic: "{topic}"

Create a comprehensive content outline in JSON format with this exact structure:
{{
  "intro": "Brief 2-3 sentence introduction that hooks the reader",
  "sections": [
    {{
      "heading": "Section 1 Heading",
      "subheadings": ["Subheading 1.1", "Subheading 1.2", "Subheading 1.3"],
      "key_points": ["Key point 1", "Key point 2"]
    }},
    {{
      "heading": "Section 2 Heading",
      "subheadings": ["Subheading 2.1", "Subheading 2.2"],
      "key_points": ["Key point 1", "Key point 2"]
    }}
  ],
  "conclusion": "1-2 sentence conclusion with call-to-action"
}}

Create 3-5 main sections with 2-4 subheadings each. Make it comprehensive and logical."""

    def _parse_json_response(self, response: str, fallback: Dict) -> Dict:
        """
        Parse JSON from LLM response, with fallback

        Args:
            response: LLM response text
            fallback: Fallback dict if parsing fails

        Returns:
            Parsed dict or fallback
        """
        try:
            # Try to find JSON in the response
            # Sometimes LLMs add extra text before/after JSON

            # Find first { and last }
            start = response.find('{')
            end = response.rfind('}')

            if start != -1 and end != -1:
                json_str = response[start:end+1]
                parsed = json.loads(json_str)
                return parsed
            else:
                logger.warning("No JSON found in LLM response")
                return fallback

        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse JSON from LLM: {e}")
            return fallback
        except Exception as e:
            logger.error(f"Unexpected error parsing LLM response: {e}")
            return fallback
