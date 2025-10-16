"""
Notion Integration Service
Exports batch results to Notion for collaboration and documentation
"""

import logging
import json
from typing import Dict, List, Optional
from datetime import datetime
from app.config import settings
from app.services.batch_service import BatchService

logger = logging.getLogger(__name__)


class NotionService:
    """Service for exporting content strategy to Notion"""

    def __init__(self):
        """Initialize Notion client"""
        self.enabled = False
        self.client = None
        self.database_id = settings.NOTION_DATABASE_ID

        if not settings.NOTION_SECRET_TOKEN:
            logger.warning("⚠️ Notion integration disabled (no NOTION_SECRET_TOKEN)")
            return

        try:
            from notion_client import Client
            self.client = Client(auth=settings.NOTION_SECRET_TOKEN)
            self.enabled = True
            logger.info("✅ Notion client initialized successfully")
        except ImportError:
            logger.error("❌ notion-client not installed. Install with: pip install notion-client")
        except Exception as e:
            logger.error(f"❌ Failed to initialize Notion client: {e}")

    def export_batch_to_notion(self, batch_id: str, user_name: str = "User") -> Optional[str]:
        """
        Export batch results to Notion as a page

        Args:
            batch_id: Batch ID to export
            user_name: Name of user requesting export

        Returns:
            Notion page URL or None if failed
        """
        if not self.enabled:
            logger.warning("Notion integration not enabled")
            return None

        try:
            logger.info(f"📤 Exporting batch {batch_id} to Notion...")

            # Fetch batch data
            batch = BatchService.get_batch(batch_id)
            if not batch:
                logger.error(f"Batch {batch_id} not found")
                return None

            keywords = BatchService.get_keywords_by_batch(batch_id)
            clusters = BatchService.get_clusters_by_batch(batch_id)

            # Get cluster details
            cluster_details = []
            for cluster in clusters:
                details = BatchService.get_cluster_with_details(cluster['id'])
                cluster_details.append({
                    'cluster': cluster,
                    'details': details
                })

            # Create or use existing database
            if not self.database_id:
                self.database_id = self._create_database()
                if not self.database_id:
                    logger.error("Failed to create Notion database")
                    return None

            # Create parent page for batch
            page_url = self._create_batch_page(batch, keywords, cluster_details, user_name)

            if page_url:
                logger.info(f"✅ Successfully exported batch {batch_id} to Notion: {page_url}")
            else:
                logger.error(f"Failed to create Notion page for batch {batch_id}")

            return page_url

        except Exception as e:
            logger.error(f"❌ Failed to export batch to Notion: {e}", exc_info=True)
            return None

    def _create_database(self) -> Optional[str]:
        """
        Create Notion database for content strategy batches

        Returns:
            Database ID or None if failed
        """
        try:
            logger.info("Creating Notion database for Content Strategy...")

            # Note: Creating a database requires a parent page
            # For now, we'll log a message and return None
            # User should create database manually and provide NOTION_DATABASE_ID

            logger.warning(
                "⚠️ NOTION_DATABASE_ID not set. Please create a Notion database manually "
                "and add the database ID to your .env file."
            )
            return None

        except Exception as e:
            logger.error(f"Failed to create Notion database: {e}")
            return None

    def _create_batch_page(
        self,
        batch: Dict,
        keywords: List[Dict],
        cluster_details: List[Dict],
        user_name: str
    ) -> Optional[str]:
        """
        Create Notion page for batch with all details

        Args:
            batch: Batch data
            keywords: Keywords list
            cluster_details: Cluster details with outlines and post ideas
            user_name: User name

        Returns:
            Page URL or None if failed
        """
        try:
            batch_id = batch['id']
            created_at = batch.get('created_at', '')
            if created_at:
                try:
                    created_dt = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                    created_at = created_dt.strftime('%Y-%m-%d %H:%M')
                except:
                    pass

            # Build page properties - only use required title property
            # Other properties need to be created in the database first
            properties = {
                "Name": {
                    "title": [
                        {
                            "text": {
                                "content": f"Content Strategy - {batch_id[:8]}"
                            }
                        }
                    ]
                }
            }

            # Try to add optional properties if they exist in the database
            try:
                # Query database to check available properties
                db_info = self.client.databases.retrieve(database_id=self.database_id)
                db_properties = db_info.get('properties', {})

                # Add optional properties only if they exist in the database
                if "Status" in db_properties:
                    properties["Status"] = {
                        "select": {
                            "name": batch.get('status', 'unknown').title()
                        }
                    }

                if "Keywords Count" in db_properties:
                    properties["Keywords Count"] = {
                        "number": len(keywords)
                    }

                if "Clusters Count" in db_properties:
                    properties["Clusters Count"] = {
                        "number": len(cluster_details)
                    }

                if "Created" in db_properties:
                    properties["Created"] = {
                        "date": {
                            "start": batch.get('created_at', datetime.now().isoformat())
                        }
                    }
            except Exception as e:
                logger.warning(f"Could not fetch database properties: {e}. Using minimal properties.")

            # Build page content (children blocks)
            children = self._build_page_content(batch, keywords, cluster_details, user_name)

            # Create page
            response = self.client.pages.create(
                parent={"database_id": self.database_id},
                properties=properties,
                children=children
            )

            page_url = response.get('url', '')
            logger.info(f"✅ Created Notion page: {page_url}")

            return page_url

        except Exception as e:
            logger.error(f"Failed to create Notion page: {e}", exc_info=True)
            return None

    def _build_page_content(
        self,
        batch: Dict,
        keywords: List[Dict],
        cluster_details: List[Dict],
        user_name: str
    ) -> List[Dict]:
        """
        Build Notion block content for the page

        Args:
            batch: Batch data
            keywords: Keywords list
            cluster_details: Cluster details
            user_name: User name

        Returns:
            List of Notion blocks
        """
        blocks = []

        # Header
        blocks.append({
            "object": "block",
            "type": "heading_1",
            "heading_1": {
                "rich_text": [{"type": "text", "text": {"content": "Content Strategy Report"}}]
            }
        })

        # Summary section
        blocks.append({
            "object": "block",
            "type": "paragraph",
            "paragraph": {
                "rich_text": [
                    {
                        "type": "text",
                        "text": {
                            "content": f"Generated for {user_name} on {datetime.now().strftime('%Y-%m-%d %H:%M')}"
                        }
                    }
                ]
            }
        })

        blocks.append({
            "object": "block",
            "type": "divider",
            "divider": {}
        })

        # Statistics
        blocks.append({
            "object": "block",
            "type": "heading_2",
            "heading_2": {
                "rich_text": [{"type": "text", "text": {"content": "Summary"}}]
            }
        })

        blocks.append({
            "object": "block",
            "type": "bulleted_list_item",
            "bulleted_list_item": {
                "rich_text": [
                    {"type": "text", "text": {"content": f"Total Keywords: {len(keywords)}"}}
                ]
            }
        })

        blocks.append({
            "object": "block",
            "type": "bulleted_list_item",
            "bulleted_list_item": {
                "rich_text": [
                    {"type": "text", "text": {"content": f"Content Clusters: {len(cluster_details)}"}}
                ]
            }
        })

        blocks.append({
            "object": "block",
            "type": "bulleted_list_item",
            "bulleted_list_item": {
                "rich_text": [
                    {"type": "text", "text": {"content": f"Batch ID: {batch['id']}"}}
                ]
            }
        })

        # Keywords section
        blocks.append({
            "object": "block",
            "type": "heading_2",
            "heading_2": {
                "rich_text": [{"type": "text", "text": {"content": "Keywords"}}]
            }
        })

        # Add first 50 keywords
        keywords_text = ", ".join([kw['cleaned_keyword'] for kw in keywords[:50]])
        if len(keywords) > 50:
            keywords_text += f" ... (+{len(keywords) - 50} more)"

        blocks.append({
            "object": "block",
            "type": "paragraph",
            "paragraph": {
                "rich_text": [{"type": "text", "text": {"content": keywords_text}}]
            }
        })

        # Clusters section
        blocks.append({
            "object": "block",
            "type": "divider",
            "divider": {}
        })

        blocks.append({
            "object": "block",
            "type": "heading_1",
            "heading_1": {
                "rich_text": [{"type": "text", "text": {"content": "Content Clusters"}}]
            }
        })

        # Add each cluster
        for item in cluster_details[:10]:  # Limit to 10 clusters for page size
            cluster = item['cluster']
            details = item['details']

            cluster_blocks = self._build_cluster_blocks(cluster, details, keywords)
            blocks.extend(cluster_blocks)

        if len(cluster_details) > 10:
            blocks.append({
                "object": "block",
                "type": "callout",
                "callout": {
                    "rich_text": [
                        {
                            "type": "text",
                            "text": {
                                "content": f"Note: Showing first 10 of {len(cluster_details)} clusters. "
                                          f"View full report in PDF or Slack."
                            }
                        }
                    ],
                    "icon": {"emoji": "ℹ️"}
                }
            })

        return blocks

    def _build_cluster_blocks(
        self,
        cluster: Dict,
        details: Dict,
        all_keywords: List[Dict]
    ) -> List[Dict]:
        """
        Build Notion blocks for a single cluster

        Args:
            cluster: Cluster data
            details: Cluster details (outline, post idea, search results)
            all_keywords: All keywords to filter cluster keywords

        Returns:
            List of Notion blocks
        """
        blocks = []

        # Cluster header
        cluster_num = cluster['cluster_number'] + 1
        representative = cluster['representative_keyword']

        blocks.append({
            "object": "block",
            "type": "heading_2",
            "heading_2": {
                "rich_text": [
                    {"type": "text", "text": {"content": f"Cluster {cluster_num}: {representative.title()}"}}
                ]
            }
        })

        # Keywords in cluster
        cluster_keywords = [
            kw['cleaned_keyword'] for kw in all_keywords
            if kw.get('cluster_id') == cluster['cluster_number']
        ]

        keywords_preview = ", ".join(cluster_keywords[:10])
        if len(cluster_keywords) > 10:
            keywords_preview += f" ... (+{len(cluster_keywords) - 10} more)"

        blocks.append({
            "object": "block",
            "type": "paragraph",
            "paragraph": {
                "rich_text": [
                    {"type": "text", "text": {"content": f"Keywords ({len(cluster_keywords)}): "}, "annotations": {"bold": True}},
                    {"type": "text", "text": {"content": keywords_preview}}
                ]
            }
        })

        # Post Idea
        post_idea = details.get('post_idea')
        if post_idea:
            blocks.append({
                "object": "block",
                "type": "heading_3",
                "heading_3": {
                    "rich_text": [{"type": "text", "text": {"content": "Post Idea"}}]
                }
            })

            blocks.append({
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [
                        {"type": "text", "text": {"content": post_idea['title']}, "annotations": {"bold": True, "color": "green"}}
                    ]
                }
            })

            blocks.append({
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [{"type": "text", "text": {"content": post_idea['description']}}]
                }
            })

            # Key points
            if post_idea.get('key_points'):
                for point in post_idea['key_points'][:5]:
                    blocks.append({
                        "object": "block",
                        "type": "bulleted_list_item",
                        "bulleted_list_item": {
                            "rich_text": [{"type": "text", "text": {"content": point}}]
                        }
                    })

        # Search Results
        search_results = details.get('search_results', [])
        if search_results:
            blocks.append({
                "object": "block",
                "type": "heading_3",
                "heading_3": {
                    "rich_text": [{"type": "text", "text": {"content": "Top Sources"}}]
                }
            })

            for result in search_results[:5]:
                blocks.append({
                    "object": "block",
                    "type": "bulleted_list_item",
                    "bulleted_list_item": {
                        "rich_text": [
                            {
                                "type": "text",
                                "text": {"content": result['title'], "link": {"url": result['url']}}
                            }
                        ]
                    }
                })

        # Divider between clusters
        blocks.append({
            "object": "block",
            "type": "divider",
            "divider": {}
        })

        return blocks


# Singleton instance
_notion_service = None


def get_notion_service() -> NotionService:
    """Get singleton NotionService instance"""
    global _notion_service
    if _notion_service is None:
        _notion_service = NotionService()
    return _notion_service
