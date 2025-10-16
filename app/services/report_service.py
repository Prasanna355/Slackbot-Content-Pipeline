"""
PDF Report Generation Service
Generates comprehensive PDF reports using ReportLab (Windows-compatible)
"""

import os
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer,
    PageBreak, KeepTogether
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY

from app.config import settings
from app.services.batch_service import BatchService

logger = logging.getLogger(__name__)


class ReportService:
    """Service for generating PDF reports from batch data"""

    def __init__(self):
        # Setup reports directory
        self.reports_dir = Path(settings.PDF_REPORTS_DIR)
        self.reports_dir.mkdir(exist_ok=True)

        # Setup styles
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()

        logger.info(f"Report service initialized. Reports dir: {self.reports_dir}")

    def _setup_custom_styles(self):
        """Setup custom paragraph styles"""
        # Title style
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Title'],
            fontSize=24,
            textColor=colors.HexColor('#2c3e50'),
            spaceAfter=30,
            alignment=TA_CENTER
        ))

        # Heading styles
        self.styles.add(ParagraphStyle(
            name='CustomHeading1',
            parent=self.styles['Heading1'],
            fontSize=18,
            textColor=colors.HexColor('#2c3e50'),
            spaceAfter=12,
            spaceBefore=12,
            borderColor=colors.HexColor('#3498db'),
            borderWidth=2,
            borderPadding=6
        ))

        self.styles.add(ParagraphStyle(
            name='CustomHeading2',
            parent=self.styles['Heading2'],
            fontSize=14,
            textColor=colors.HexColor('#34495e'),
            spaceAfter=10,
            spaceBefore=10
        ))

        # Body styles
        self.styles.add(ParagraphStyle(
            name='ClusterHeader',
            fontSize=14,
            textColor=colors.white,
            backColor=colors.HexColor('#3498db'),
            spaceAfter=10,
            spaceBefore=10,
            borderPadding=10
        ))

        self.styles.add(ParagraphStyle(
            name='PostIdeaTitle',
            fontSize=12,
            textColor=colors.HexColor('#27ae60'),
            fontName='Helvetica-Bold',
            spaceAfter=6
        ))

    def generate_batch_report(self, batch_id: str, user_name: str = "User") -> Optional[str]:
        """
        Generate comprehensive PDF report for a batch

        Args:
            batch_id: Batch ID to generate report for
            user_name: Name of user who requested the report

        Returns:
            Path to generated PDF file, or None if failed
        """
        try:
            logger.info(f"Generating PDF report for batch {batch_id}")

            # Fetch all data
            report_data = self.get_report_data(batch_id)
            if not report_data:
                logger.error(f"No data found for batch {batch_id}")
                return None

            # Format data
            formatted_data = self._format_report_data(report_data, user_name)

            # Generate PDF
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            pdf_filename = f"report_{batch_id[:8]}_{timestamp}.pdf"
            pdf_path = self.reports_dir / pdf_filename

            # Create PDF
            doc = SimpleDocTemplate(
                str(pdf_path),
                pagesize=letter,
                rightMargin=72,
                leftMargin=72,
                topMargin=72,
                bottomMargin=72
            )

            # Build content
            story = []
            self._build_cover_page(story, formatted_data)
            self._build_executive_summary(story, formatted_data)
            self._build_keywords_section(story, formatted_data)
            self._build_clusters_section(story, formatted_data)

            # Build PDF
            doc.build(story)

            logger.info(f"PDF report generated successfully: {pdf_path}")
            return str(pdf_path)

        except Exception as e:
            logger.error(f"Failed to generate report for batch {batch_id}: {e}", exc_info=True)
            return None

    def _build_cover_page(self, story, data):
        """Build cover page"""
        story.append(Spacer(1, 2*inch))

        # Title
        title = Paragraph("Content Strategy Report", self.styles['CustomTitle'])
        story.append(title)
        story.append(Spacer(1, 0.3*inch))

        # Subtitle
        subtitle = Paragraph("Keyword Clustering & Content Ideas", self.styles['Heading2'])
        story.append(subtitle)
        story.append(Spacer(1, 1*inch))

        # Metadata
        meta_data = [
            ['Batch ID:', data['batch_id']],
            ['Generated For:', data['user_name']],
            ['Report Date:', data['generated_at']],
            ['Batch Created:', data['batch_created_at']],
            ['Status:', data['batch_status']],
        ]

        meta_table = Table(meta_data, colWidths=[2*inch, 4*inch])
        meta_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ]))

        story.append(meta_table)
        story.append(PageBreak())

    def _build_executive_summary(self, story, data):
        """Build executive summary"""
        story.append(Paragraph("Executive Summary", self.styles['CustomHeading1']))
        story.append(Spacer(1, 0.2*inch))

        summary_text = (
            f"This report contains a comprehensive content strategy based on "
            f"{data['total_keywords']} keywords, organized into {data['total_clusters']} "
            f"semantic clusters. Each cluster includes AI-generated post ideas, content outlines, "
            f"and research from top-ranking web content."
        )
        story.append(Paragraph(summary_text, self.styles['Normal']))
        story.append(Spacer(1, 0.3*inch))

        # Statistics table
        stats_data = [
            ['Total Keywords Processed', str(data['total_keywords'])],
            ['Content Clusters Created', str(data['total_clusters'])],
            ['Duplicates Removed', str(data['duplicates_removed'])],
            ['Unique Topics', str(data['total_clusters'])],
        ]

        stats_table = Table(stats_data, colWidths=[3*inch, 2*inch])
        stats_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#ecf0f1')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#2c3e50')),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 12),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#bdc3c7')),
        ]))

        story.append(stats_table)
        story.append(PageBreak())

    def _build_keywords_section(self, story, data):
        """Build keywords analysis section"""
        story.append(Paragraph("Keywords Analysis", self.styles['CustomHeading1']))
        story.append(Spacer(1, 0.2*inch))

        # Raw keywords
        story.append(Paragraph("Raw Keywords (First 100)", self.styles['CustomHeading2']))
        story.append(Spacer(1, 0.1*inch))

        raw_kw_data = [[str(i+1), kw] for i, kw in enumerate(data['raw_keywords'][:100])]
        if raw_kw_data:
            raw_kw_table = Table(raw_kw_data, colWidths=[0.5*inch, 5.5*inch])
            raw_kw_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), colors.white),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
                ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('ROWBACKGROUNDS', (0, 0), (-1, -1), [colors.white, colors.HexColor('#f8f9fa')]),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#ecf0f1')),
            ]))
            story.append(raw_kw_table)

        story.append(PageBreak())

    def _build_clusters_section(self, story, data):
        """Build clusters section"""
        story.append(Paragraph("Content Clusters & Strategies", self.styles['CustomHeading1']))
        story.append(Spacer(1, 0.2*inch))

        for cluster in data['clusters']:
            self._build_cluster_detail(story, cluster)
            story.append(PageBreak())

    def _build_cluster_detail(self, story, cluster):
        """Build detail for single cluster"""
        # Cluster header
        header_text = f"Cluster {cluster['number']}: {cluster['representative']}"
        header = Paragraph(header_text, self.styles['ClusterHeader'])
        story.append(header)
        story.append(Spacer(1, 0.1*inch))

        # Keywords count
        count_text = f"<i>{cluster['keywords_count']} keywords in this cluster</i>"
        story.append(Paragraph(count_text, self.styles['Normal']))
        story.append(Spacer(1, 0.15*inch))

        # Keywords list
        if cluster.get('keywords'):
            story.append(Paragraph("<b>Keywords in This Cluster:</b>", self.styles['Normal']))
            story.append(Spacer(1, 0.1*inch))

            keywords_text = ", ".join(cluster['keywords'][:30])
            if len(cluster['keywords']) > 30:
                keywords_text += f" ... (+{len(cluster['keywords']) - 30} more)"

            story.append(Paragraph(keywords_text, self.styles['Normal']))
            story.append(Spacer(1, 0.2*inch))

        # Post Idea
        if cluster.get('post_idea'):
            self._build_post_idea(story, cluster['post_idea'])

        # Outline
        if cluster.get('outline'):
            self._build_outline(story, cluster['outline'])

        # Search Results
        if cluster.get('search_results'):
            self._build_search_results(story, cluster['search_results'])

    def _build_post_idea(self, story, post_idea):
        """Build post idea section"""
        story.append(Paragraph("<b>Post Idea</b>", self.styles['CustomHeading2']))
        story.append(Spacer(1, 0.1*inch))

        # Title
        title_text = f"<b>{post_idea['title']}</b>"
        story.append(Paragraph(title_text, self.styles['PostIdeaTitle']))

        # Description
        story.append(Paragraph(post_idea['description'], self.styles['Normal']))
        story.append(Spacer(1, 0.1*inch))

        # Meta info
        meta_text = (
            f"<b>Target Audience:</b> {post_idea.get('target_audience', 'General audience')} | "
            f"<b>Estimated Length:</b> ~{post_idea.get('estimated_word_count', 1500)} words"
        )
        story.append(Paragraph(meta_text, self.styles['Normal']))
        story.append(Spacer(1, 0.1*inch))

        # Key points
        if post_idea.get('key_points'):
            story.append(Paragraph("<b>Key Points to Cover:</b>", self.styles['Normal']))
            for point in post_idea['key_points']:
                bullet_text = f"• {point}"
                story.append(Paragraph(bullet_text, self.styles['Normal']))

        story.append(Spacer(1, 0.2*inch))

    def _build_outline(self, story, outline):
        """Build content outline section"""
        story.append(Paragraph("<b>Content Outline</b>", self.styles['CustomHeading2']))
        story.append(Spacer(1, 0.1*inch))

        # Introduction
        if outline.get('intro'):
            intro_text = f"<i><b>Introduction:</b> {outline['intro']}</i>"
            story.append(Paragraph(intro_text, self.styles['Normal']))
            story.append(Spacer(1, 0.1*inch))

        # Sections
        if outline.get('sections'):
            story.append(Paragraph("<b>Sections:</b>", self.styles['Normal']))
            for i, section in enumerate(outline['sections'], 1):
                section_text = f"<b>{i}. {section['heading']}</b>"
                story.append(Paragraph(section_text, self.styles['Normal']))

                if section.get('subheadings'):
                    for sub in section['subheadings']:
                        sub_text = f"&nbsp;&nbsp;&nbsp;&nbsp;• {sub}"
                        story.append(Paragraph(sub_text, self.styles['Normal']))

                story.append(Spacer(1, 0.05*inch))

        # Conclusion
        if outline.get('conclusion'):
            conclusion_text = f"<i><b>Conclusion:</b> {outline['conclusion']}</i>"
            story.append(Paragraph(conclusion_text, self.styles['Normal']))

        story.append(Spacer(1, 0.2*inch))

    def _build_search_results(self, story, results):
        """Build search results section"""
        story.append(Paragraph("<b>Top-Ranking Content References</b>", self.styles['CustomHeading2']))
        story.append(Spacer(1, 0.1*inch))

        for i, result in enumerate(results[:5], 1):
            result_text = f"<b>{i}. {result['title']}</b><br/><font size=8>{result['url']}</font>"
            story.append(Paragraph(result_text, self.styles['Normal']))
            story.append(Spacer(1, 0.08*inch))

    def get_report_data(self, batch_id: str) -> Optional[Dict]:
        """Fetch all data needed for report generation"""
        try:
            batch = BatchService.get_batch(batch_id)
            if not batch:
                return None

            keywords = BatchService.get_keywords_by_batch(batch_id)
            clusters = BatchService.get_clusters_by_batch(batch_id)

            cluster_details = []
            for cluster in clusters:
                cluster_id = cluster['id']
                details = BatchService.get_cluster_with_details(cluster_id)

                if details.get('outline') and isinstance(details['outline'], str):
                    try:
                        details['outline'] = json.loads(details['outline'])
                    except:
                        pass

                cluster_details.append({
                    'cluster': cluster,
                    'details': details
                })

            return {
                'batch': batch,
                'keywords': keywords,
                'clusters': clusters,
                'cluster_details': cluster_details
            }

        except Exception as e:
            logger.error(f"Failed to fetch report data: {e}", exc_info=True)
            return None

    def _format_report_data(self, data: Dict, user_name: str) -> Dict:
        """Format raw data for PDF generation"""
        batch = data['batch']
        keywords = data['keywords']
        clusters = data['clusters']
        cluster_details = data['cluster_details']

        total_keywords = len(keywords)
        raw_keywords = [kw['raw_keyword'] for kw in keywords]
        cleaned_keywords = [kw['cleaned_keyword'] for kw in keywords]
        duplicates_removed = total_keywords - len(set(raw_keywords))

        created_at = batch.get('created_at', '')
        if created_at:
            try:
                created_dt = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                created_at = created_dt.strftime('%Y-%m-%d %H:%M:%S UTC')
            except:
                pass

        formatted_clusters = []
        for item in cluster_details:
            cluster = item['cluster']
            details = item['details']

            cluster_keywords = [
                kw['cleaned_keyword'] for kw in keywords
                if kw.get('cluster_id') == cluster['cluster_number']
            ]

            formatted_cluster = {
                'number': cluster['cluster_number'] + 1,
                'representative': cluster['representative_keyword'],
                'keywords_count': cluster['keywords_count'],
                'keywords': cluster_keywords[:50],
                'post_idea': details.get('post_idea'),
                'outline': details.get('outline'),
                'search_results': details.get('search_results', [])[:5]
            }

            formatted_clusters.append(formatted_cluster)

        return {
            'report_title': f'Content Strategy Report - {batch["id"][:8]}',
            'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC'),
            'user_name': user_name,
            'batch_id': batch['id'],
            'batch_created_at': created_at,
            'batch_status': batch.get('status', 'unknown').upper(),
            'total_keywords': total_keywords,
            'total_clusters': len(clusters),
            'duplicates_removed': duplicates_removed,
            'raw_keywords': raw_keywords[:100],
            'cleaned_keywords': cleaned_keywords[:100],
            'clusters': formatted_clusters
        }

    def cleanup_old_reports(self):
        """Delete reports older than REPORT_RETENTION_DAYS"""
        try:
            retention_days = settings.REPORT_RETENTION_DAYS
            cutoff_date = datetime.now() - timedelta(days=retention_days)

            deleted_count = 0
            for pdf_file in self.reports_dir.glob('report_*.pdf'):
                file_mtime = datetime.fromtimestamp(pdf_file.stat().st_mtime)
                if file_mtime < cutoff_date:
                    pdf_file.unlink()
                    deleted_count += 1

            if deleted_count > 0:
                logger.info(f"Cleaned up {deleted_count} old reports")

        except Exception as e:
            logger.error(f"Failed to cleanup old reports: {e}", exc_info=True)

    def get_report_path(self, batch_id: str) -> Optional[str]:
        """Find existing report for batch"""
        try:
            reports = list(self.reports_dir.glob(f'report_{batch_id[:8]}_*.pdf'))
            if reports:
                reports.sort(key=lambda p: p.stat().st_mtime, reverse=True)
                return str(reports[0])
            return None

        except Exception as e:
            logger.error(f"Failed to find report for batch {batch_id}: {e}")
            return None
