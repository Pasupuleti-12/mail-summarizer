# Implementation Plan

- [x] 1. Set up project structure and dependencies





  - Create directory structure: src/, tests/, examples/incoming_emails/, .kiro/hooks/
  - Create requirements.txt with dependencies: openai, pytest, hypothesis, pytest-mock
  - Create .gitignore to exclude .env, summaries/, __pycache__, *.pyc, .pytest_cache
  - Create .env.example with OPENAI_API_KEY placeholder
  - _Requirements: 7.1, 7.2, 7.3_

- [x] 2. Implement email parser module





  - Create src/mail_parser.py with EmailData dataclass
  - Implement parse_eml_file() function to read and parse .eml files using Python's email library
  - Implement extract_body() function to handle multipart messages and extract plain text
  - Handle HTML fallback and strip HTML tags when plain text unavailable
  - Add error handling for malformed emails with appropriate exceptions
  - _Requirements: 1.1, 1.2, 1.3, 1.5_

- [x] 2.1 Write property test for email parser






  - **Property 1: Complete email parsing**
  - **Validates: Requirements 1.2, 1.3**

- [x] 3. Implement summarizer module





  - Create src/summarizer.py with abstract Summarizer base class
  - Implement OpenAISummarizer class that uses openai library with gpt-3.5-turbo
  - Configure OpenAI with system prompt for 1-3 sentence summaries, max_tokens=150, temperature=0.3
  - Implement FallbackSummarizer class with deterministic sentence extraction (first 3 sentences, max 200 chars)
  - Implement get_summarizer() factory function that checks OPENAI_API_KEY and provider parameter
  - Add error handling for API failures with appropriate exceptions
  - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5_

- [x] 3.1 Write property test for provider selection






  - **Property 9: Provider selection**
  - **Validates: Requirements 4.5, 2.3, 2.4**

- [x] 3.2 Write property test for API key source






  - **Property 11: API key source restriction**
  - **Validates: Requirements 7.4**

- [x] 4. Implement CLI orchestrator





  - Create src/mail_summarizer.py with main() entry point
  - Implement argument parser with --input-dir, --output-dir, --provider, --write-kiro options
  - Implement directory discovery to find all .eml files in input directory
  - Implement output directory creation if it doesn't exist
  - Implement process_email_file() function to coordinate parsing, summarization, and output
  - Generate JSON summary files with all required fields: subject, sender, date, summary, provider, source_file, generated_at
  - Add error handling to continue processing on individual file failures
  - _Requirements: 1.1, 1.4, 1.5, 3.1, 3.2, 3.3, 3.4, 3.5, 4.1, 4.2, 4.3, 4.4, 4.5_

- [x] 4.1 Write property test for file correspondence






  - **Property 2: One-to-one file correspondence**
  - **Validates: Requirements 1.4**

- [x] 4.2 Write property test for error resilience






  - **Property 3: Error resilience**
  - **Validates: Requirements 1.5, 2.5, 5.3**

- [x] 4.3 Write property test for summary completeness






  - **Property 4: Summary completeness**
  - **Validates: Requirements 3.1, 3.2, 3.3, 3.4**

- [x] 4.4 Write property test for JSON validity






  - **Property 5: JSON round-trip validity**
  - **Validates: Requirements 3.5**

- [x] 4.5 Write property test for sentence constraint






  - **Property 6: Summary sentence constraint**
  - **Validates: Requirements 3.4**

- [x] 4.6 Write property test for directory handling






  - **Property 7: Directory parameter handling**
  - **Validates: Requirements 4.1, 4.2**

- [x] 4.7 Write property test for directory creation






  - **Property 8: Output directory creation**
  - **Validates: Requirements 4.4**

- [x] 5. Implement logging functionality











  - Create setup_logging() function in src/mail_summarizer.py
  - Implement log file creation at .kiro/kiro-log.txt if it doesn't exist
  - Implement log entry formatting with timestamp, subject, provider, output path
  - Implement error logging with file path and error message
  - Add append mode for log file writes
  - Handle logging errors gracefully (print to stderr, don't block processing)
  - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5_

- [x] 5.1 Write property test for log completeness





  - **Property 10: Log entry completeness**
  - **Validates: Requirements 5.1, 5.2, 5.5**

- [x] 6. Create Kiro Agent Hook configuration





  - Create .kiro/hooks/on-save-mail-summarize.json with hook configuration
  - Configure trigger type as "onSave" with file pattern "examples/incoming_emails/**/*.eml"
  - Configure action to execute: python src/mail_summarizer.py -i examples/incoming_emails -o summaries --write-kiro
  - _Requirements: 6.1, 6.2, 6.3, 6.4_

- [x] 7. Create sample data and documentation





  - Create examples/incoming_emails/sample.eml with realistic email content
  - Create README.md with quickstart instructions, CLI usage, provider notes, and environment setup
  - Document how to set OPENAI_API_KEY environment variable
  - Document CLI options and examples
  - Add troubleshooting section for common issues
  - _Requirements: 7.3_

- [x] 8. Write unit tests for core functionality






  - Write unit tests for email parser with various .eml formats (plain text, HTML, multipart)
  - Write unit tests for fallback summarizer with known inputs
  - Write unit tests for CLI argument parsing
  - Write unit tests for file I/O operations
  - Write unit tests for error cases (missing files, invalid formats)
  - _Requirements: All_

- [x] 9. Checkpoint - Ensure all tests pass





  - Ensure all tests pass, ask the user if questions arise.
