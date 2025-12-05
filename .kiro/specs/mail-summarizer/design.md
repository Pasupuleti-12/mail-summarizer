# Design Document

## Overview

The Mail Summarizer system is a Python-based CLI application that processes .eml email files, generates summaries using either OpenAI's API or a local fallback mechanism, and stores results as JSON files. The system integrates with Kiro's agent hook system to enable automatic processing when new email files are saved.

The architecture follows a modular design with clear separation between email parsing, summarization logic, file I/O, and logging. This enables easy testing, maintenance, and potential future extensions.

## Architecture

The system consists of four main components:

1. **CLI Orchestrator** (`mail_summarizer.py`): Entry point that handles command-line arguments, coordinates the workflow, and manages the overall execution
2. **Email Parser** (`mail_parser.py`): Responsible for reading and parsing .eml files, extracting metadata and body content
3. **Summarizer** (`summarizer.py`): Provides two summarization strategies (OpenAI and fallback) with a common interface
4. **Kiro Agent Hook**: JSON configuration that triggers the CLI orchestrator on file save events

### Component Interaction Flow

```
User/Hook → CLI Orchestrator → Email Parser → Extract metadata & body
                ↓
         Summarizer (OpenAI/Fallback) → Generate summary
                ↓
         File Writer → Save JSON summary
                ↓
         Logger → Append to kiro-log.txt
```

## Components and Interfaces

### 1. CLI Orchestrator (`src/mail_summarizer.py`)

**Responsibilities:**
- Parse command-line arguments
- Discover .eml files in input directory
- Coordinate parsing and summarization workflow
- Handle output directory creation
- Manage logging

**Interface:**
```python
def main(args: argparse.Namespace) -> None
def process_email_file(file_path: str, summarizer: Summarizer, output_dir: str) -> dict
def setup_logging() -> logging.Logger
```

**Command-line Arguments:**
- `--input-dir, -i`: Input directory containing .eml files (required)
- `--output-dir, -o`: Output directory for summaries (default: "summaries")
- `--provider`: Summarization provider ("openai" or "fallback", auto-detected if not specified)
- `--write-kiro`: Flag to enable Kiro-specific logging format

### 2. Email Parser (`src/mail_parser.py`)

**Responsibilities:**
- Read .eml files from disk
- Parse email headers (subject, from, date)
- Extract email body (plain text preferred, HTML as fallback)
- Handle malformed emails gracefully

**Interface:**
```python
class EmailData:
    subject: str
    sender: str
    date: str
    body: str

def parse_eml_file(file_path: str) -> EmailData
def extract_body(message: email.message.Message) -> str
```

**Implementation Notes:**
- Use Python's built-in `email` library for parsing
- Handle multipart messages by extracting text/plain parts
- Fall back to text/html if plain text unavailable
- Strip HTML tags from HTML content for summarization

### 3. Summarizer (`src/summarizer.py`)

**Responsibilities:**
- Provide abstract interface for summarization
- Implement OpenAI-based summarization
- Implement deterministic fallback summarization
- Handle API errors gracefully

**Interface:**
```python
class Summarizer(ABC):
    @abstractmethod
    def summarize(self, text: str) -> str
        pass

class OpenAISummarizer(Summarizer):
    def __init__(self, api_key: str)
    def summarize(self, text: str) -> str

class FallbackSummarizer(Summarizer):
    def summarize(self, text: str) -> str

def get_summarizer(provider: str = None) -> Summarizer
```

**OpenAI Implementation:**
- Use `openai` Python library
- Model: `gpt-3.5-turbo` (cost-effective for summaries)
- System prompt: "Summarize the following email in 1-3 sentences."
- Max tokens: 150
- Temperature: 0.3 (more deterministic)

**Fallback Implementation:**
- Extract first 3 sentences from email body
- If body is shorter, use entire body
- Truncate to ~200 characters maximum
- Simple, deterministic, no external dependencies

### 4. Kiro Agent Hook

**Configuration File:** `.kiro/hooks/on-save-mail-summarize.json`

```json
{
  "name": "Mail Summarizer on Save",
  "trigger": "onSave",
  "filePattern": "examples/incoming_emails/**/*.eml",
  "action": {
    "type": "command",
    "command": "python src/mail_summarizer.py -i examples/incoming_emails -o summaries --write-kiro"
  }
}
```

## Data Models

### EmailData
```python
@dataclass
class EmailData:
    subject: str
    sender: str
    date: str  # ISO 8601 format
    body: str
```

### Summary Output (JSON)
```json
{
  "subject": "Meeting Tomorrow",
  "sender": "john@example.com",
  "date": "2025-12-05T10:30:00",
  "summary": "John is confirming the meeting scheduled for tomorrow at 2 PM. He asks to review the quarterly report beforehand. Please confirm attendance.",
  "provider": "openai",
  "source_file": "examples/incoming_emails/email1.eml",
  "generated_at": "2025-12-05T14:22:10"
}
```

### Log Entry Format
```
[2025-12-05 14:22:10] PROCESSED: email1.eml | Subject: "Meeting Tomorrow" | Provider: openai | Output: summaries/email1.json
[2025-12-05 14:22:11] ERROR: email2.eml | Failed to parse: Invalid date format
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*


### Property 1: Complete email parsing
*For any* valid .eml file, parsing should extract all required fields: subject, sender, date, and body content.
**Validates: Requirements 1.2, 1.3**

### Property 2: One-to-one file correspondence
*For any* directory containing N valid .eml files, processing should generate exactly N summary JSON files.
**Validates: Requirements 1.4**

### Property 3: Error resilience
*For any* batch of .eml files containing both valid and malformed files, the system should log errors for malformed files and successfully process all valid files.
**Validates: Requirements 1.5, 2.5, 5.3**

### Property 4: Summary completeness
*For any* generated summary file, it should contain all required fields: subject, sender, date, summary text, provider, source_file, and generated_at.
**Validates: Requirements 3.1, 3.2, 3.3, 3.4**

### Property 5: JSON round-trip validity
*For any* generated summary file, reading and parsing it as JSON should succeed and produce a valid dictionary with all expected fields.
**Validates: Requirements 3.5**

### Property 6: Summary sentence constraint
*For any* generated summary text, it should contain between 1 and 3 sentences.
**Validates: Requirements 3.4**

### Property 7: Directory parameter handling
*For any* valid directory path provided via --input-dir or --output-dir, the system should read from or write to that exact location.
**Validates: Requirements 4.1, 4.2**

### Property 8: Output directory creation
*For any* non-existent output directory path, the system should create the directory before writing summary files.
**Validates: Requirements 4.4**

### Property 9: Provider selection
*For any* valid provider value ("openai" or "fallback") specified via --provider, the system should use that provider for summarization.
**Validates: Requirements 4.5, 2.3, 2.4**

### Property 10: Log entry completeness
*For any* processed email file, the log entry should contain a timestamp, subject, provider used, and output path.
**Validates: Requirements 5.1, 5.2, 5.5**

### Property 11: API key source restriction
*For any* OpenAI summarizer instance, the API key should be read exclusively from the OPENAI_API_KEY environment variable and never from files or hardcoded values.
**Validates: Requirements 7.4**

## Error Handling

### Parsing Errors
- **Malformed .eml files**: Log error with file path, skip file, continue processing
- **Missing required headers**: Use default values (subject: "No Subject", sender: "Unknown", date: current timestamp)
- **Encoding issues**: Attempt UTF-8, fall back to latin-1, log warning if issues persist

### Summarization Errors
- **OpenAI API failures**: Log error with details, skip file, continue processing
- **Rate limiting**: Log error, suggest using fallback provider
- **Network timeouts**: Retry once with exponential backoff, then log error and skip

### File System Errors
- **Permission denied**: Log error with clear message, exit gracefully
- **Disk full**: Log error, exit gracefully
- **Invalid paths**: Validate paths before processing, provide clear error messages

### Logging Errors
- **Log file write failures**: Print to stderr, continue processing (don't block on logging)

## Testing Strategy

The Mail Summarizer will use a dual testing approach combining unit tests and property-based tests to ensure correctness.

### Unit Testing

Unit tests will verify specific examples and integration points:

- **Email Parser**: Test parsing of sample .eml files with various formats (plain text, HTML, multipart)
- **Fallback Summarizer**: Test deterministic output for known inputs
- **CLI Argument Parsing**: Test various command-line argument combinations
- **File I/O**: Test directory creation, file writing, and path handling
- **Error Cases**: Test specific error conditions (missing files, invalid JSON, etc.)

**Framework**: `pytest`
**Location**: `tests/` directory with files matching `test_*.py`

### Property-Based Testing

Property-based tests will verify universal properties across many randomly generated inputs:

**Framework**: `hypothesis` (Python property-based testing library)
**Configuration**: Minimum 100 iterations per property test

Each property-based test will:
- Be tagged with a comment referencing the design document property: `# Feature: mail-summarizer, Property N: <property text>`
- Generate random valid inputs (email data, file paths, etc.)
- Verify the property holds across all generated inputs
- Use Hypothesis strategies for generating .eml file content, directory structures, and email metadata

**Property Test Coverage**:
- Property 1: Generate random valid .eml files, verify all fields extracted
- Property 2: Generate random directories with N files, verify N outputs
- Property 3: Generate mixed valid/invalid files, verify error handling
- Property 4: Generate random emails, verify summary completeness
- Property 5: Generate random summaries, verify JSON validity
- Property 6: Generate random email bodies, verify sentence count
- Property 7: Generate random directory paths, verify correct usage
- Property 8: Generate random non-existent paths, verify creation
- Property 9: Test all provider values, verify correct selection
- Property 10: Generate random processing runs, verify log format
- Property 11: Verify API key is never read from files

### Integration Testing

- **End-to-end CLI**: Run full CLI with sample emails, verify outputs
- **Hook simulation**: Test hook configuration triggers correct command
- **Provider switching**: Test automatic fallback when API key unavailable

### Test Data

- **Sample .eml files**: Create examples/incoming_emails/sample.eml with realistic content
- **Malformed files**: Create test files with various parsing issues
- **Edge cases**: Empty emails, very long emails, special characters, various encodings

## Implementation Notes

### Dependencies

**Core**:
- Python 3.8+
- `openai` library (for OpenAI summarizer)
- Built-in libraries: `email`, `json`, `argparse`, `logging`, `pathlib`, `os`

**Testing**:
- `pytest` (unit testing)
- `hypothesis` (property-based testing)
- `pytest-mock` (for mocking OpenAI API in tests)

### File Structure

```
.
├── src/
│   ├── mail_summarizer.py      # CLI orchestrator
│   ├── mail_parser.py           # Email parsing
│   └── summarizer.py            # Summarization logic
├── tests/
│   ├── test_mail_parser.py
│   ├── test_summarizer.py
│   ├── test_mail_summarizer.py
│   └── test_properties.py       # Property-based tests
├── examples/
│   └── incoming_emails/
│       └── sample.eml
├── summaries/                   # Generated (gitignored)
├── .kiro/
│   ├── hooks/
│   │   └── on-save-mail-summarize.json
│   └── kiro-log.txt            # Generated
├── .gitignore
├── .env.example
├── requirements.txt
└── README.md
```

### Security Considerations

1. **No secrets in code**: All API keys via environment variables
2. **Gitignore sensitive files**: .env, API key files, personal emails
3. **Input validation**: Sanitize file paths to prevent directory traversal
4. **Error messages**: Don't expose sensitive information in logs
5. **Dependencies**: Pin versions in requirements.txt, audit for vulnerabilities

### Performance Considerations

- **Batch processing**: Process files sequentially (parallel processing is future enhancement)
- **Memory**: Stream large email bodies rather than loading entirely into memory
- **API rate limits**: OpenAI has rate limits; fallback provider has no limits
- **File I/O**: Use buffered writes for logging

### Future Enhancements (Out of Scope for MVP)

- Parallel processing of multiple emails
- Email attachment handling
- Database storage instead of JSON files
- Web UI for viewing summaries
- Email filtering and categorization
- Support for additional LLM providers
- Incremental processing (skip already-summarized emails)
