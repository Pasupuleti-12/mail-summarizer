# Requirements Document

## Introduction

The Mail Summarizer system processes email files stored locally in .eml format, generates concise summaries using either an LLM-based service or a local fallback mechanism, and stores the results as JSON files. The system operates through both a command-line interface and an automated Kiro Agent Hook that triggers on file save events.

## Glossary

- **Mail Summarizer System**: The complete software system responsible for parsing, summarizing, and storing email summaries
- **EML File**: A standard email message file format containing email headers and body content
- **Summary File**: A JSON-formatted file containing extracted email metadata and generated summary text
- **OpenAI Summarizer**: An LLM-based summarization service that uses the OpenAI API
- **Fallback Summarizer**: A deterministic local summarization mechanism used when OpenAI API is unavailable
- **Kiro Agent Hook**: An automated trigger mechanism that executes the summarizer when specific file events occur
- **Run Metadata**: Information about each summarization execution including timestamp, files processed, and provider used

## Requirements

### Requirement 1

**User Story:** As a user, I want to process email files from a local directory, so that I can generate summaries without manual intervention for each file.

#### Acceptance Criteria

1. WHEN the Mail Summarizer System receives a directory path containing EML Files, THEN the Mail Summarizer System SHALL parse all EML Files in that directory
2. WHEN an EML File is successfully parsed, THEN the Mail Summarizer System SHALL extract the subject line, sender address, and date fields
3. WHEN an EML File is successfully parsed, THEN the Mail Summarizer System SHALL extract the email body content for summarization
4. WHEN the Mail Summarizer System completes processing all EML Files in a directory, THEN the Mail Summarizer System SHALL generate one Summary File per EML File
5. WHEN an EML File cannot be parsed due to format errors, THEN the Mail Summarizer System SHALL log an error message and continue processing remaining files

### Requirement 2

**User Story:** As a user, I want the system to use OpenAI for summarization when available and fall back to a local summarizer otherwise, so that I can get high-quality summaries when possible while maintaining functionality without API access.

#### Acceptance Criteria

1. WHEN the OPENAI_API_KEY environment variable is set, THEN the Mail Summarizer System SHALL use the OpenAI Summarizer for generating summaries
2. WHEN the OPENAI_API_KEY environment variable is not set, THEN the Mail Summarizer System SHALL use the Fallback Summarizer for generating summaries
3. WHEN the user specifies the provider parameter as "openai", THEN the Mail Summarizer System SHALL attempt to use the OpenAI Summarizer
4. WHEN the user specifies the provider parameter as "fallback", THEN the Mail Summarizer System SHALL use the Fallback Summarizer
5. WHEN the OpenAI Summarizer fails to generate a summary, THEN the Mail Summarizer System SHALL log an error and continue processing remaining files

### Requirement 3

**User Story:** As a user, I want summaries to contain key email information and a concise description, so that I can quickly understand email content without reading the full message.

#### Acceptance Criteria

1. WHEN a Summary File is generated, THEN the Mail Summarizer System SHALL include the email subject field in the Summary File
2. WHEN a Summary File is generated, THEN the Mail Summarizer System SHALL include the sender address field in the Summary File
3. WHEN a Summary File is generated, THEN the Mail Summarizer System SHALL include the date field in the Summary File
4. WHEN a Summary File is generated, THEN the Mail Summarizer System SHALL include a summary text field containing one to three sentences describing the email body content
5. WHEN a Summary File is generated, THEN the Mail Summarizer System SHALL format the Summary File as valid JSON

### Requirement 4

**User Story:** As a user, I want to control input and output directories through command-line options, so that I can process emails from different locations and organize outputs as needed.

#### Acceptance Criteria

1. WHEN the user provides the --input-dir command-line option, THEN the Mail Summarizer System SHALL read EML Files from the specified directory path
2. WHEN the user provides the --output-dir command-line option, THEN the Mail Summarizer System SHALL write Summary Files to the specified directory path
3. WHEN the user does not provide the --output-dir option, THEN the Mail Summarizer System SHALL write Summary Files to the "summaries" directory
4. WHEN the output directory does not exist, THEN the Mail Summarizer System SHALL create the directory before writing Summary Files
5. WHEN the user provides the --provider option, THEN the Mail Summarizer System SHALL use the specified summarization provider

### Requirement 5

**User Story:** As a user, I want all summarization activities logged to a persistent file, so that I can audit system behavior and troubleshoot issues.

#### Acceptance Criteria

1. WHEN the Mail Summarizer System processes EML Files, THEN the Mail Summarizer System SHALL append Run Metadata to the .kiro/kiro-log.txt file
2. WHEN a Summary File is generated, THEN the Mail Summarizer System SHALL log the email subject, provider used, and output file path
3. WHEN an error occurs during parsing or summarization, THEN the Mail Summarizer System SHALL log the error message with the affected file path
4. WHEN the log file does not exist, THEN the Mail Summarizer System SHALL create the log file before writing entries
5. WHEN logging Run Metadata, THEN the Mail Summarizer System SHALL include a timestamp for each log entry

### Requirement 6

**User Story:** As a user, I want the system to automatically process new emails when I save them to a watched directory, so that summaries are generated without manual CLI invocation.

#### Acceptance Criteria

1. WHEN a Kiro Agent Hook is configured for the examples/incoming_emails directory, THEN the Kiro Agent Hook SHALL trigger the Mail Summarizer System when an EML File is saved
2. WHEN the Kiro Agent Hook triggers, THEN the Mail Summarizer System SHALL process the newly saved EML File
3. WHEN the Kiro Agent Hook triggers, THEN the Mail Summarizer System SHALL use the same summarization logic as the CLI interface
4. WHEN the Kiro Agent Hook completes processing, THEN the Mail Summarizer System SHALL log the execution in the same manner as CLI invocations

### Requirement 7

**User Story:** As a developer, I want to ensure no API keys or secrets are stored in the repository, so that the codebase remains secure and can be safely shared.

#### Acceptance Criteria

1. WHEN the repository is initialized, THEN the Mail Summarizer System SHALL include a .gitignore file that excludes .env files
2. WHEN the repository is initialized, THEN the Mail Summarizer System SHALL include a .gitignore file that excludes any files containing API keys
3. WHEN documentation is created, THEN the Mail Summarizer System SHALL instruct users to set the OPENAI_API_KEY as an environment variable
4. WHEN the OpenAI Summarizer is used, THEN the Mail Summarizer System SHALL read the API key from the OPENAI_API_KEY environment variable only
