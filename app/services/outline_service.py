from typing import List, Dict
import logging
from collections import Counter

logger = logging.getLogger(__name__)


class OutlineService:
    """
    Outline generation service
    Combines rule-based extraction with LLM enhancement
    """

    def __init__(self):
        from app.services.llm_service import LLMService
        self.llm = LLMService()
        logger.info("✅ Outline service initialized")

    def generate_outline(self, cluster_keywords: List[str], search_results: List[Dict]) -> Dict:
        """
        Generate structured outline from search results

        Args:
            cluster_keywords: Keywords in the cluster
            search_results: Top search results with headings

        Returns:
            Dict with intro, sections, conclusion
        """
        try:
            logger.info(f"📝 Generating outline for {len(search_results)} search results")

            if not search_results:
                logger.warning("No search results provided, using LLM-only generation")
                return self.llm.enhance_outline({}, cluster_keywords[0])

            # Phase 1: Extract common heading patterns
            raw_outline = self._extract_common_structure(search_results)

            # Phase 2: Enhance with LLM
            enhanced_outline = self.llm.enhance_outline(raw_outline, cluster_keywords[0])

            logger.info(f"✅ Generated outline with {len(enhanced_outline.get('sections', []))} sections")
            return enhanced_outline

        except Exception as e:
            logger.error(f"❌ Failed to generate outline: {e}")
            # Return basic outline
            return self._create_fallback_outline(cluster_keywords[0])

    def _extract_common_structure(self, search_results: List[Dict]) -> Dict:
        """
        Extract common heading patterns from search results
        Rule-based approach to find frequent topics

        Args:
            search_results: List of search results with headings

        Returns:
            Raw outline structure
        """
        all_headings = []

        # Collect all headings from all results
        for result in search_results:
            headings = result.get('headings', {})

            # Add H2 headings (most important)
            all_headings.extend(headings.get('h2', []))

            # Add H3 headings
            all_headings.extend(headings.get('h3', []))

        # Clean and normalize headings
        cleaned_headings = []
        for heading in all_headings:
            cleaned = self._clean_heading(heading)
            if cleaned and len(cleaned) > 3:  # Skip very short headings
                cleaned_headings.append(cleaned)

        # Find most common headings
        heading_counts = Counter(cleaned_headings)
        common_headings = heading_counts.most_common(15)  # Top 15 headings

        logger.debug(f"Found {len(common_headings)} common headings from {len(all_headings)} total")

        # Group into sections
        sections = []
        for heading, count in common_headings[:8]:  # Use top 8 for main sections
            sections.append({
                'heading': heading,
                'frequency': count,
                'subheadings': []
            })

        return {
            'common_headings': [h for h, c in common_headings],
            'sections': sections
        }

    def _clean_heading(self, heading: str) -> str:
        """
        Clean and normalize heading text

        Args:
            heading: Raw heading text

        Returns:
            Cleaned heading
        """
        if not heading:
            return ""

        # Remove extra whitespace
        cleaned = ' '.join(heading.split())

        # Remove common prefixes/suffixes
        prefixes_to_remove = ['Step ', 'Chapter ', '#', '•', '-', '*']
        for prefix in prefixes_to_remove:
            if cleaned.startswith(prefix):
                cleaned = cleaned[len(prefix):].strip()

        # Remove trailing punctuation except ?
        while cleaned and cleaned[-1] in '.,:;':
            cleaned = cleaned[:-1]

        # Title case
        cleaned = cleaned.title()

        return cleaned

    def _create_fallback_outline(self, topic: str) -> Dict:
        """
        Create a basic fallback outline

        Args:
            topic: Main topic

        Returns:
            Basic outline structure
        """
        return {
            'intro': f"Learn everything you need to know about {topic} with this comprehensive guide.",
            'sections': [
                {
                    'heading': f'What is {topic.title()}?',
                    'subheadings': [
                        'Definition and Overview',
                        'Key Components',
                        'Why It Matters'
                    ],
                    'key_points': []
                },
                {
                    'heading': 'Getting Started',
                    'subheadings': [
                        'Prerequisites',
                        'Step-by-Step Guide',
                        'Common Tools and Resources'
                    ],
                    'key_points': []
                },
                {
                    'heading': 'Best Practices and Tips',
                    'subheadings': [
                        'Expert Recommendations',
                        'Common Mistakes to Avoid',
                        'Pro Tips'
                    ],
                    'key_points': []
                },
                {
                    'heading': 'Advanced Techniques',
                    'subheadings': [
                        'Next-Level Strategies',
                        'Optimization Tips',
                        'Case Studies'
                    ],
                    'key_points': []
                }
            ],
            'conclusion': f"By following this guide, you'll have a solid understanding of {topic} and be ready to implement these strategies effectively."
        }

    def format_outline_for_slack(self, outline: Dict) -> str:
        """
        Format outline for Slack display

        Args:
            outline: Outline dict

        Returns:
            Formatted markdown string
        """
        output = []

        # Intro
        if outline.get('intro'):
            output.append(f"*Introduction*\n{outline['intro']}\n")

        # Sections
        for i, section in enumerate(outline.get('sections', []), 1):
            heading = section.get('heading', f'Section {i}')
            output.append(f"*{i}. {heading}*")

            subheadings = section.get('subheadings', [])
            for subheading in subheadings[:3]:  # Show first 3 subheadings
                output.append(f"  • {subheading}")

            output.append("")  # Blank line

        # Conclusion
        if outline.get('conclusion'):
            output.append(f"*Conclusion*\n{outline['conclusion']}")

        return '\n'.join(output)
