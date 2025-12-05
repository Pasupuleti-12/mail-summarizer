# Mail Summarizer

A Python-based CLI tool that automatically processes email files (.eml format) and generates concise summaries using either OpenAI's API or a local fallback mechanism. The system integrates with Kiro's agent hook system to enable automatic processing when new email files are saved.

## Features

- 📧 Parse .eml email files and extract metadata (subject, sender, date, body)
- 🤖 Generate summaries using OpenAI GPT-3.5-turbo or deterministic fallback
- 📁 Batch process entire directories of emails
- 💾 Save summaries as structured JSON files
- 📝 Comprehensive logging to `.kiro/kiro-log.txt`
- ⚡ Automatic processing via Kiro Agent Hooks on file save
- 🛡️ Graceful error handling - continues processing even if individual files fail

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up Environment (Optional - for OpenAI)

If you want to use OpenAI for summarization, set your API key:

**Windows (Command Prompt):**
```cmd
set OPENAI_API_KEY=your-api-key-here
```

**Windows (PowerShell):**
```powershell
$env:OPENAI_API_KEY="your-api-key-here"
```

**Linux/Mac:**
```bash
export OPENAI_API_KEY=your-api-key-here
```

For persistent configuration, create a `.env` file (see `.env.example`):
```
OPENAI_API_KEY=your-api-key-here
```

**Note:** If no API key is provided, the system automatically uses the fallback summarizer.

### 3. Run the Summarizer

Process all emails in a directory:

```bash
python src/mail_summarizer.py -i examples/incoming_emails -o summaries
```

## CLI Usage

### Basic Command

```bash
python src/mail_summarizer.py --input-dir <input_path> [options]
```

### Options

| Option | Short | Description | Default |
|--------|-------|-------------|---------|
| `--input-dir` | `-i` | Directory containing .eml files (required) | - |
| `--output-dir` | `-o` | Directory for output JSON summaries | `summaries` |
| `--provider` | - | Summarization provider: `openai` or `fallback` | Auto-detect |
| `--write-kiro` | - | Enable Kiro-specific logging format | False |

### Examples

**Process emails with OpenAI:**
```bash
python src/mail_summarizer.py -i examples/incoming_emails -o summaries --provider openai
```

**Process emails with fallback summarizer:**
```bash
python src/mail_summarizer.py -i examples/incoming_emails -o summaries --provider fallback
```

**Custom output directory:**
```bash
python src/mail_summarizer.py -i my_emails -o my_summaries
```

## Provider Notes

### OpenAI Summarizer

- **Model:** GPT-3.5-turbo
- **Quality:** High-quality, context-aware summaries
- **Requirements:** Valid `OPENAI_API_KEY` environment variable
- **Cost:** ~$0.002 per email (varies by length)
- **Configuration:** 
  - Max tokens: 150
  - Temperature: 0.3 (more deterministic)
  - System prompt: "Summarize the following email in 1-3 sentences."

### Fallback Summarizer

- **Method:** Deterministic sentence extraction
- **Quality:** Basic but reliable
- **Requirements:** None - works offline
- **Cost:** Free
- **Behavior:** Extracts first 3 sentences (max ~200 characters)

### Provider Selection Logic

1. If `--provider` is specified, use that provider
2. If `OPENAI_API_KEY` is set, use OpenAI
3. Otherwise, use fallback summarizer

## Output Format

Summaries are saved as JSON files with the following structure:

```json
{
  "subject": "Q4 Planning Meeting - Action Items",
  "sender": "alice.johnson@techcorp.com",
  "date": "2025-12-05T09:15:00",
  "summary": "Alice follows up on Q4 planning with action items. Key tasks include finalizing product roadmap, submitting budget proposal, and hiring two new positions. Team members should confirm receipt of their assignments.",
  "provider": "openai",
  "source_file": "examples/incoming_emails/sample.eml",
  "generated_at": "2025-12-05T14:22:10"
}
```

## Kiro Agent Hook Integration

The system includes a Kiro Agent Hook that automatically processes emails when saved to the watched directory.

**Configuration:** `.kiro/hooks/on-save-mail-summarize.json`

**Trigger:** Automatically runs when any `.eml` file is saved in `examples/incoming_emails/`

**Action:** Executes the mail summarizer with default settings

To enable the hook, ensure the configuration file exists and Kiro is running.

## Logging

All processing activities are logged to `.kiro/kiro-log.txt`:

```
[2025-12-05 14:22:10] PROCESSED: sample.eml | Subject: "Q4 Planning Meeting" | Provider: openai | Output: summaries/sample.json
[2025-12-05 14:22:11] ERROR: malformed.eml | Failed to parse: Invalid date format
```

## Troubleshooting

### Issue: "OpenAI API key not found"

**Cause:** The `OPENAI_API_KEY` environment variable is not set, but you specified `--provider openai`.

**Solution:**
- Set the environment variable (see Environment Setup above)
- Or use `--provider fallback` to use the local summarizer
- Or omit `--provider` to auto-detect (will use fallback if no key)

### Issue: "No .eml files found in directory"

**Cause:** The input directory doesn't contain any `.eml` files, or the path is incorrect.

**Solution:**
- Verify the directory path is correct
- Ensure files have `.eml` extension
- Check file permissions

### Issue: "Permission denied when writing output"

**Cause:** The output directory is not writable, or disk is full.

**Solution:**
- Check directory permissions
- Ensure sufficient disk space
- Try a different output directory

### Issue: "OpenAI API rate limit exceeded"

**Cause:** Too many API requests in a short time period.

**Solution:**
- Wait a few minutes and retry
- Use `--provider fallback` for immediate processing
- Process emails in smaller batches

### Issue: "Malformed email file"

**Cause:** The .eml file has invalid formatting or encoding issues.

**Solution:**
- The system logs the error and continues with other files
- Check the log file for specific error details
- Verify the .eml file is valid (open in email client)
- Try re-exporting the email from your email client

### Issue: "Import errors when running"

**Cause:** Dependencies not installed or Python version incompatible.

**Solution:**
```bash
pip install -r requirements.txt
```
- Ensure Python 3.8+ is installed: `python --version`

### Issue: "Summaries are too short/long"

**Cause:** Different providers have different summarization strategies.

**Solution:**
- OpenAI summaries are 1-3 sentences (configurable in code)
- Fallback summaries extract first 3 sentences (max ~200 chars)
- To customize, modify the summarizer configuration in `src/summarizer.py`

## Project Structure

```
.
├── src/
│   ├── mail_summarizer.py      # CLI orchestrator and main entry point
│   ├── mail_parser.py           # Email parsing logic
│   └── summarizer.py            # Summarization providers
├── tests/
│   └── test_properties.py       # Property-based tests
├── examples/
│   └── incoming_emails/         # Sample email files
│       ├── sample.eml           # Realistic example
│       ├── test_email.eml       # Plain text test
│       ├── test_html_email.eml  # HTML test
│       └── malformed.eml        # Error handling test
├── summaries/                   # Generated summaries (gitignored)
├── .kiro/
│   ├── hooks/
│   │   └── on-save-mail-summarize.json  # Auto-processing hook
│   └── kiro-log.txt            # Processing log
├── .env.example                 # Environment variable template
├── .gitignore                   # Excludes secrets and generated files
├── requirements.txt             # Python dependencies
└── README.md                    # This file
```

## Security Notes

- ✅ API keys are read from environment variables only
- ✅ `.env` files are excluded from version control
- ✅ No secrets are hardcoded in the codebase
- ✅ Input paths are validated to prevent directory traversal
- ✅ Error messages don't expose sensitive information

## Development

### Running Tests

```bash
# Run all tests
pytest

# Run property-based tests
pytest tests/test_properties.py

# Run with verbose output
pytest -v
```

### Adding New Providers

To add a new summarization provider:

1. Create a new class in `src/summarizer.py` that inherits from `Summarizer`
2. Implement the `summarize(text: str) -> str` method
3. Update `get_summarizer()` to support the new provider
4. Add provider-specific configuration and documentation

## License

This project is provided as-is for use with Kiro.

## Support

For issues or questions:
- Check the Troubleshooting section above
- Review logs in `.kiro/kiro-log.txt`
- Ensure all dependencies are installed
- Verify Python version compatibility (3.8+)
