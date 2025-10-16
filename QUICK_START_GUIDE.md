# Quick Start Guide - Real-Time Slack Integration & PDF Reports

## 🚀 Installation & Setup

### 1. Install New Dependencies

```bash
pip install -r requirements.txt
```

**Note:** WeasyPrint may require additional system dependencies:
- **Windows:** Usually auto-installs GTK3+ on first use
- **Linux:** `sudo apt-get install libpango-1.0-0 libpangoft2-1.0-0`
- **macOS:** `brew install pango`

### 2. Database Migration

If you haven't already, run the database migration:

1. Open Supabase Dashboard → SQL Editor
2. Run `create_tables_simple.sql` or `database_migration.sql`
3. Verify tables created with: `python verify_database.py`

### 3. Environment Configuration

Your `.env` file should already have the basic configuration. Optional email settings:

```bash
# Optional: Email Report Delivery
SENDGRID_API_KEY=your_sendgrid_api_key_here
SENDGRID_FROM_EMAIL=noreply@yourdomain.com
```

### 4. Start the Bot

```bash
python main.py
```

Expected output:
```
🚀 Starting Content Pipeline Slackbot...
🔌 Using Socket Mode for connection
✅ All handlers registered
✅ Bot is running! Press Ctrl+C to stop.
```

---

## 📋 Testing Checklist

### ✅ Test 1: Basic Processing with Progress Tracking

1. In Slack, type: `/process-keywords`
2. Paste test keywords:
   ```
   SEO optimization
   content marketing
   blog writing tips
   keyword research
   digital marketing
   ```
3. **Expected Behavior:**
   - Modal opens for input
   - Progress message appears showing steps 0-5
   - Message updates in real-time (no multiple messages)
   - Final results displayed with formatted blocks
   - PDF report uploaded automatically
   - Processing time shown

---

### ✅ Test 2: View Recent Batches

1. Type: `/list-batches`
2. **Expected Behavior:**
   - Shows list of your recent batches
   - Each batch shows: ID, status, keywords count, creation date
   - Status indicators use emojis (⏳, 🧹, 🧠, ✅)
   - "View" button for each batch

---

### ✅ Test 3: View Batch Details

1. Copy a batch ID from `/list-batches`
2. Type: `/view-batch <batch_id>`
3. **Expected Behavior:**
   - Detailed batch information displayed
   - Shows clusters with representative keywords
   - Displays first 5 clusters
   - Shows creation date and status

---

### ✅ Test 4: PDF Report Verification

After processing completes:

1. **Check Slack:** PDF should be uploaded automatically
2. **Download PDF** and verify:
   - ✅ Cover page with batch info
   - ✅ Executive summary with statistics
   - ✅ Keywords tables (raw and cleaned)
   - ✅ Cluster sections with:
     - Keywords list
     - Post ideas (title, description, key points)
     - Content outlines (intro, sections, conclusion)
     - Top search results
   - ✅ Professional formatting and styling
   - ✅ Page numbers in footer

3. **Check Reports Directory:**
   ```bash
   ls reports/
   ```
   Should show: `report_<batch_id>_<timestamp>.pdf`

---

### ✅ Test 5: Email Report (Optional)

**Only if SendGrid is configured:**

1. Type: `/email-report <batch_id> your@email.com`
2. **Expected Behavior:**
   - "Sending report..." message appears
   - Email sent confirmation
   - Check your inbox:
     - ✅ Professional email template
     - ✅ PDF attached
     - ✅ Batch ID in email
     - ✅ Report summary

**Without email address:**
```
/email-report <batch_id>
```
Uses your Slack profile email automatically.

---

## 🎯 Feature Highlights

### 🔄 Real-Time Progress Updates

Watch the progress bar update live:
```
┌─────────────────────────────────┐
│ Processing: Clustering Keywords │
├─────────────────────────────────┤
│ Generating embeddings and       │
│ clustering 150 keywords...      │
│                                 │
│ Progress: 2/5 (40%)            │
│ ████████░░░░░░░░░░░░ 40%      │
│                                 │
│ Last updated: 14:32:15         │
└─────────────────────────────────┘
```

### 📊 Comprehensive PDF Reports

Professional reports with:
- Cover page and executive summary
- All keywords (raw and cleaned)
- Detailed cluster analysis
- AI-generated post ideas
- Content outlines with structure
- Top-ranking content references
- Print-optimized design

### 💬 Enhanced Slack Messages

- Rich formatted blocks
- Interactive buttons
- Visual progress bars
- User mentions
- Error handling with context
- Consistent emoji usage

### 📧 Email Delivery (Optional)

- Professional HTML emails
- PDF attachments
- Auto-detect Slack email
- Delivery confirmation

---

## 🛠️ Troubleshooting

### Issue: WeasyPrint Installation Fails

**Solution:**
```bash
# Windows
# Usually auto-installs, but if issues:
# Download GTK3 from https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer/releases

# Linux
sudo apt-get update
sudo apt-get install libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz0b libfribidi0

# macOS
brew install pango libffi
```

### Issue: PDF Generation Fails

**Check:**
1. Logs for specific error: `tail -f logs/app.log`
2. Templates exist: `ls app/templates/`
3. Reports directory exists: `ls reports/`
4. WeasyPrint dependencies installed

**Solution:**
```bash
# Re-create reports directory
mkdir -p reports

# Test WeasyPrint
python -c "from weasyprint import HTML; HTML(string='<h1>Test</h1>').write_pdf('test.pdf'); print('Success')"
```

### Issue: Email Not Sending

**Check:**
1. SendGrid API key configured: `echo $SENDGRID_API_KEY`
2. From email configured: `echo $SENDGRID_FROM_EMAIL`
3. API key has send permissions in SendGrid dashboard
4. Email address is valid

**Solution:**
```bash
# Verify .env has correct values
cat .env | grep SENDGRID

# Test SendGrid connection
python -c "from sendgrid import SendGridAPIClient; sg = SendGridAPIClient('<your-key>'); print('Connected')"
```

### Issue: Progress Messages Not Updating

**Likely Cause:** Message timestamp not being passed correctly

**Check:**
- Look for errors in logs about `chat.update`
- Verify Slack bot has `chat:write` permission

### Issue: Slash Commands Not Working

**Check:**
1. Bot is running: Check console for "Bot is running!"
2. Commands registered in Slack App dashboard
3. Bot has necessary permissions

**Slack App Permissions Required:**
- `commands` - Slash commands
- `chat:write` - Send messages
- `files:write` - Upload files
- `users:read` - Get user info
- `users:read.email` - Get user email (for email feature)

---

## 📈 Performance Tips

### Optimize Processing Speed

1. **Limit Clusters Processed:**
   ```bash
   # In .env
   MAX_CLUSTERS_TO_PROCESS=5  # Default: 10
   ```

2. **Reduce Search Results:**
   ```bash
   MAX_SEARCH_RESULTS=3  # Default: 5
   ```

3. **Adjust Report Retention:**
   ```bash
   REPORT_RETENTION_DAYS=3  # Default: 7
   ```

### Monitor Resources

```bash
# Check report storage
du -sh reports/

# Clean old reports manually
find reports/ -name "*.pdf" -mtime +7 -delete

# Check logs
tail -f logs/app.log
```

---

## 🎓 Usage Examples

### Example 1: Content Strategy for Blog

```
/process-keywords
```
Input:
```
machine learning basics
deep learning tutorial
neural networks explained
AI for beginners
python machine learning
tensorflow tutorial
```

**Result:** 2-3 clusters with post ideas like:
- "Complete Guide to Machine Learning Basics"
- "Deep Learning Tutorial for Beginners"
- Each with detailed outline and research

### Example 2: SEO Keyword Analysis

```
/process-keywords
```
Upload CSV with 100+ keywords

**Result:**
- Multiple clusters by topic
- Post ideas optimized for each keyword group
- Content outlines with SEO structure
- Comprehensive PDF report

### Example 3: Team Collaboration

1. Process keywords: `/process-keywords`
2. Share batch ID with team: `/view-batch abc123`
3. Email report to stakeholders: `/email-report abc123 team@company.com`

---

## ✨ Tips & Best Practices

### For Best Results

1. **Use 20-100 keywords** per batch for optimal clustering
2. **Related keywords** cluster better than random topics
3. **Check PDF report** for comprehensive strategy
4. **Save batch IDs** for future reference
5. **Configure email** for easy report sharing

### Slack Etiquette

- Use `/process-keywords` in a dedicated channel
- Don't spam multiple requests simultaneously
- Check `/list-batches` before re-processing
- Use email reports for stakeholders

### Report Usage

- **Download PDF** for offline access
- **Share with team** via email or Slack
- **Use outlines** as content templates
- **Reference sources** for research

---

## 🎉 You're Ready!

Everything is set up and ready to use. Try processing some keywords and watch the magic happen!

**Quick Start:**
```
1. /process-keywords
2. Paste or upload keywords
3. Watch real-time progress
4. Download PDF report
5. Share via /email-report (optional)
```

**Need Help?**
- Check `SLACK_AND_REPORTS_FEATURES.md` for detailed documentation
- Review error messages for troubleshooting hints
- Check logs in console for detailed error information

---

**Happy Content Creating! 🚀**
