from app.services.keyword_processor import KeywordProcessor
from app.services.batch_service import BatchService
from app.services.slack_service import SlackService
from app.services.embedding_service import get_embedding_service
from app.services.clustering_service import ClusteringService
from app.services.slack_formatting_service import SlackFormattingService
from app.services.report_service import ReportService
import logging
import threading
import numpy as np
from datetime import datetime

logger = logging.getLogger(__name__)

# Initialize services
keyword_processor = KeywordProcessor()
embedding_service = get_embedding_service()
clustering_service = ClusteringService()
slack_formatter = SlackFormattingService()
report_service = ReportService()

def register_modal_handlers(app):
    """Register all modal submission handlers"""
    
    @app.view("keyword_input_modal")
    def handle_modal_submission(ack, body, client, view):
        """Handle modal submission - process keywords"""
        ack()
        
        user_id, channel_id = view['private_metadata'].split('|')
        
        # Extract input values
        values = view['state']['values']
        keywords_text = values['keywords_input']['keywords_text'].get('value', '')
        files = values['file_input']['csv_file'].get('files', [])
        
        # Send immediate acknowledgment with progress message
        initial_msg = client.chat_postMessage(
            channel=channel_id,
            **slack_formatter.create_progress_message(
                step="Initializing",
                current=0,
                total=5,
                message="Starting keyword processing...",
                user_id=user_id
            )
        )
        initial_ts = initial_msg['ts']  # Save timestamp for updates
        
        # Process in background thread
        thread = threading.Thread(
            target=process_keywords_sync,
            args=(user_id, channel_id, keywords_text, files, client, initial_ts)
        )
        thread.start()

def process_keywords_sync(user_id: str, channel_id: str, keywords_text: str, files: list, client, progress_ts: str = None):
    """
    Background task to process keywords (synchronous for Socket Mode)

    Args:
        user_id: Slack user ID
        channel_id: Slack channel ID
        keywords_text: Text input keywords
        files: Uploaded files
        client: Slack client
        progress_ts: Message timestamp for updating progress
    """
    start_time = datetime.now()

    try:
        raw_keywords = []
        
        # Handle file upload
        if files and len(files) > 0:
            file_info = files[0]
            file_id = file_info['id']
            url_private = file_info.get('url_private')
            
            logger.info(f"📄 Processing file: {file_id}")
            
            if url_private:
                csv_content = SlackService.download_file(file_id, url_private)
                if csv_content:
                    raw_keywords = keyword_processor.parse_csv_content(csv_content)
                else:
                    client.chat_postMessage(
                        channel=channel_id,
                        text=f"<@{user_id}> ❌ Failed to download the file. Please try again."
                    )
                    return
        
        # Handle text input
        elif keywords_text:
            logger.info("📝 Processing text input")
            raw_keywords = keyword_processor.parse_text_input(keywords_text)
        
        else:
            client.chat_postMessage(
                channel=channel_id,
                text=f"<@{user_id}> ❌ Please provide keywords either as text or file upload."
            )
            return
        
        if not raw_keywords:
            client.chat_postMessage(
                channel=channel_id,
                text=f"<@{user_id}> ❌ No valid keywords found. Please check your input format."
            )
            return
        
        # Create batch
        batch = BatchService.create_batch(user_id, channel_id, len(raw_keywords))
        batch_id = batch['id']
        
        # Update progress: Cleaning keywords
        if progress_ts:
            client.chat_update(
                channel=channel_id,
                ts=progress_ts,
                **slack_formatter.create_progress_message(
                    step="Cleaning Keywords",
                    current=1,
                    total=5,
                    message=f"Cleaning and deduplicating {len(raw_keywords)} keywords...",
                    user_id=user_id
                )
            )
        
        # Process keywords
        processed_keywords, df = keyword_processor.process_keywords(raw_keywords)
        
        if not processed_keywords:
            BatchService.update_batch_status(batch_id, 'failed')
            client.chat_postMessage(
                channel=channel_id,
                text=f"<@{user_id}> ❌ All keywords were filtered out during cleaning. Please provide valid keywords."
            )
            return
        
        # Insert into database
        keyword_records = BatchService.insert_keywords(batch_id, processed_keywords)
        BatchService.update_batch_status(batch_id, 'cleaned', len(processed_keywords))
        
        # ======== STEP 3: CLUSTERING ========

        # Update progress: Clustering
        if progress_ts:
            client.chat_update(
                channel=channel_id,
                ts=progress_ts,
                **slack_formatter.create_progress_message(
                    step="Clustering Keywords",
                    current=2,
                    total=5,
                    message=f"Generating embeddings and clustering {len(processed_keywords)} keywords...",
                    user_id=user_id
                )
            )
        
        # Generate embeddings
        normalized_texts = [kw['normalized_keyword'] for kw in processed_keywords]
        embeddings = embedding_service.generate_embeddings(normalized_texts)
        
        # Store embeddings in database
        for i, keyword_record in enumerate(keyword_records):
            embedding_list = embeddings[i].tolist()
            BatchService.update_keyword_embeddings(keyword_record['id'], embedding_list)
        
        logger.info(f"✅ Stored embeddings for {len(keyword_records)} keywords")
        
        # Cluster keywords
        if len(embeddings) >= 2:
            cluster_labels, num_clusters = clustering_service.cluster_with_hdbscan(embeddings, min_cluster_size=2)
        else:
            cluster_labels = np.array([0])
            num_clusters = 1
        
        # Update keywords with cluster assignments
        for i, keyword_record in enumerate(keyword_records):
            cluster_id = int(cluster_labels[i])
            BatchService.update_keyword_cluster(keyword_record['id'], cluster_id)
        
        # Create cluster records and find representatives
        cluster_data = {}
        for i, cluster_id in enumerate(cluster_labels):
            cluster_id = int(cluster_id)
            if cluster_id not in cluster_data:
                cluster_data[cluster_id] = {
                    'keywords': [],
                    'embeddings': [],
                    'cleaned_keywords': []
                }
            cluster_data[cluster_id]['keywords'].append(processed_keywords[i]['normalized_keyword'])
            cluster_data[cluster_id]['cleaned_keywords'].append(processed_keywords[i]['cleaned_keyword'])
            cluster_data[cluster_id]['embeddings'].append(embeddings[i])
        
        # Create cluster records with representatives
        for cluster_id, data in cluster_data.items():
            representative = clustering_service.get_cluster_representative(
                data['cleaned_keywords'],
                np.array(data['embeddings'])
            )
            
            BatchService.create_cluster(
                batch_id=batch_id,
                cluster_number=cluster_id,
                keywords_count=len(data['keywords']),
                representative_keyword=representative
            )
        
        BatchService.update_batch_status(batch_id, 'clustered', len(processed_keywords))

        # ======== STEP 4: WEB SEARCH, OUTLINE & POST IDEA GENERATION ========

        # Update progress: Content generation
        if progress_ts:
            client.chat_update(
                channel=channel_id,
                ts=progress_ts,
                **slack_formatter.create_progress_message(
                    step="Generating Content",
                    current=3,
                    total=5,
                    message=f"Researching top content and generating outlines for {len(cluster_data)} clusters...",
                    user_id=user_id
                )
            )

        from app.services.web_search_service import WebSearchService
        from app.services.outline_service import OutlineService
        from app.services.llm_service import LLMService
        from app.config import settings

        web_search = WebSearchService()
        outline_service = OutlineService()
        llm_service = LLMService()

        cluster_details = {}

        # Get cluster IDs from database
        db_clusters = BatchService.get_clusters_by_batch(batch_id)
        cluster_id_map = {c['cluster_number']: c['id'] for c in db_clusters}

        # Limit to top N clusters for performance
        clusters_to_process = sorted(cluster_data.items(),
                                     key=lambda x: len(x[1]['keywords']),
                                     reverse=True)[:settings.MAX_CLUSTERS_TO_PROCESS]

        for cluster_num, data in clusters_to_process:
            try:
                representative = data['cleaned_keywords'][0]
                db_cluster_id = cluster_id_map.get(cluster_num)

                if not db_cluster_id:
                    logger.warning(f"No database ID found for cluster {cluster_num}")
                    continue

                logger.info(f"Processing cluster {cluster_num}: {representative}")

                # 1. Web Search
                search_results = web_search.search_for_cluster(representative)
                if search_results:
                    BatchService.save_search_results(db_cluster_id, search_results)

                # 2. Generate Outline
                outline = outline_service.generate_outline(data['cleaned_keywords'], search_results)
                BatchService.save_outline(db_cluster_id, outline)

                # 3. Generate Post Idea
                post_idea = llm_service.generate_post_idea(data['cleaned_keywords'], outline)
                BatchService.save_post_idea(db_cluster_id, post_idea)

                # 4. Update cluster flags
                BatchService.update_cluster_flags(db_cluster_id,
                                                 search_completed=True,
                                                 outline_generated=True,
                                                 post_idea_generated=True)

                cluster_details[cluster_num] = {
                    'keywords': data['cleaned_keywords'],
                    'search_results': search_results[:3],  # Top 3
                    'outline': outline,
                    'post_idea': post_idea
                }

            except Exception as e:
                logger.error(f"Failed to process cluster {cluster_num}: {e}", exc_info=True)
                # Continue with other clusters

        BatchService.update_batch_status(batch_id, 'completed', len(processed_keywords))

        # ======== STEP 5: GENERATE PDF REPORT ========

        # Update progress: Generating report
        if progress_ts:
            client.chat_update(
                channel=channel_id,
                ts=progress_ts,
                **slack_formatter.create_progress_message(
                    step="Generating Report",
                    current=4,
                    total=5,
                    message="Creating comprehensive PDF report...",
                    user_id=user_id
                )
            )

        # Generate PDF report
        pdf_path = None
        try:
            pdf_path = report_service.generate_batch_report(batch_id, f"User {user_id}")
            logger.info(f"PDF report generated: {pdf_path}")
        except Exception as e:
            logger.error(f"Failed to generate PDF report: {e}", exc_info=True)

        # ======== STEP 6: BUILD COMPREHENSIVE SLACK OUTPUT ========

        # Update progress: Finalizing
        if progress_ts:
            client.chat_update(
                channel=channel_id,
                ts=progress_ts,
                **slack_formatter.create_progress_message(
                    step="Finalizing",
                    current=5,
                    total=5,
                    message="Preparing results...",
                    user_id=user_id
                )
            )

        # Calculate processing time
        processing_time = str(datetime.now() - start_time).split('.')[0]

        result_blocks = [
            {
                "type": "header",
                "text": {"type": "plain_text", "text": "✅ Complete Content Strategy Generated!"}
            },
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*Total Keywords:* {len(processed_keywords)}"},
                    {"type": "mrkdwn", "text": f"*Clusters Processed:* {len(cluster_details)}"},
                    {"type": "mrkdwn", "text": f"*Batch ID:* `{batch_id}`"}
                ]
            },
            {"type": "divider"}
        ]

        # Add each cluster with full details
        for cluster_num in sorted(cluster_details.keys()):
            details = cluster_details[cluster_num]

            # Cluster header
            keywords_preview = ', '.join(details['keywords'][:5])
            if len(details['keywords']) > 5:
                keywords_preview += f" (+{len(details['keywords']) - 5} more)"

            result_blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*📂 Cluster {cluster_num + 1}: {details['keywords'][0].title()}*\n_{keywords_preview}_"
                }
            })

            # Post Idea
            post_idea = details['post_idea']
            post_key_points = '\n'.join([f"• {p}" for p in post_idea.get('key_points', [])[:3]])

            result_blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*💡 Post Idea*\n*{post_idea['title']}*\n\n{post_idea['description']}\n\n"
                           f"*Target:* {post_idea.get('target_audience', 'General audience')}\n"
                           f"*Length:* ~{post_idea.get('estimated_word_count', 1500)} words\n\n"
                           f"*Key Points:*\n{post_key_points}"
                }
            })

            # Top Search Results
            if details['search_results']:
                search_text = "*🔍 Top Sources:*\n"
                for result in details['search_results'][:3]:
                    search_text += f"• <{result['url']}|{result['title']}>\n"

                result_blocks.append({
                    "type": "section",
                    "text": {"type": "mrkdwn", "text": search_text}
                })

            # Outline
            outline = details['outline']
            outline_text = "*📝 Content Outline:*\n\n"
            outline_text += f"_{outline.get('intro', 'N/A')}_\n\n"

            for i, section in enumerate(outline.get('sections', [])[:4], 1):  # First 4 sections
                outline_text += f"*{i}. {section['heading']}*\n"
                for sub in section.get('subheadings', [])[:2]:  # First 2 subheadings
                    outline_text += f"  • {sub}\n"
                outline_text += "\n"

            result_blocks.append({
                "type": "section",
                "text": {"type": "mrkdwn", "text": outline_text}
            })

            result_blocks.append({"type": "divider"})

        # Final message
        result_blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"✨ *All done!* Generated content strategy for {len(cluster_details)} clusters.\n"
                       f"Processing completed in {processing_time}."
            }
        })

        # Add action buttons if PDF was generated
        if pdf_path:
            result_blocks.append({
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "text": {"type": "plain_text", "text": "Download Full Report"},
                        "style": "primary",
                        "value": f"download_report_{batch_id}",
                        "action_id": "download_report"
                    }
                ]
            })

        client.chat_postMessage(
            channel=channel_id,
            blocks=result_blocks,
            text=f"✅ Generated complete content strategy for {len(cluster_details)} topics!"
        )

        # ======== STEP 7: UPLOAD PDF TO SLACK ========

        if pdf_path:
            try:
                # Upload PDF as a file to Slack
                with open(pdf_path, 'rb') as pdf_file:
                    client.files_upload_v2(
                        channel=channel_id,
                        file=pdf_file,
                        filename=f"content_strategy_report_{batch_id[:8]}.pdf",
                        title=f"Content Strategy Report - {batch_id[:8]}",
                        initial_comment=f"<@{user_id}> Here's your comprehensive content strategy report! "
                                       f"This PDF contains all {len(cluster_details)} clusters with detailed "
                                       f"post ideas, outlines, and research."
                    )
                logger.info(f"PDF report uploaded to Slack for batch {batch_id}")

                # Cleanup old reports
                report_service.cleanup_old_reports()

            except Exception as e:
                logger.error(f"Failed to upload PDF to Slack: {e}", exc_info=True)
                # Notify user about the issue but don't fail the entire process
                client.chat_postMessage(
                    channel=channel_id,
                    text=f"<@{user_id}> Note: PDF report was generated but couldn't be uploaded. "
                         f"You can access it via the database or contact support."
                )

        logger.info(f"✅ Successfully completed full pipeline for batch {batch_id}")
        
    except Exception as e:
        logger.error(f"❌ Error processing keywords: {e}", exc_info=True)

        # Send formatted error message
        error_msg = slack_formatter.create_error_message(
            user_id=user_id,
            error_message=str(e),
            batch_id=batch_id if 'batch_id' in locals() else None,
            step="Processing"
        )

        client.chat_postMessage(
            channel=channel_id,
            **error_msg
        )