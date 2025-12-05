"""Unit tests for the Mail Summarizer system."""

import tempfile
import os
import json
import pytest
from pathlib import Path
from datetime import datetime
import sys

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from mail_parser import parse_eml_file, extract_body, EmailData, EmailParseError
from summarizer import FallbackSummarizer, get_summarizer
from mail_summarizer import discover_eml_files, process_email_file, setup_logging


class TestEmailParser:
    """Unit tests for email parser module."""
    
    def test_parse_plain_text_email(self):
        """Test parsing a simple plain text email."""
        eml_content = """From: sender@example.com
To: recipient@example.com
Subject: Test Subject
Date: Thu, 5 Dec 2025 10:30:00 +0000
Content-Type: text/plain; charset="utf-8"

This is the email body.
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.eml', delete=False, encoding='utf-8') as f:
            f.write(eml_content)
            temp_file = f.name
        
        try:
            email_data = parse_eml_file(temp_file)
            
            assert email_data.subject == "Test Subject"
            assert email_data.sender == "sender@example.com"
            assert email_data.body == "This is the email body."
            assert email_data.date is not None
        finally:
            os.unlink(temp_file)
    
    def test_parse_html_email(self):
        """Test parsing an HTML email with tag stripping."""
        eml_content = """From: sender@example.com
Subject: HTML Email
Date: Thu, 5 Dec 2025 10:30:00 +0000
Content-Type: text/html; charset="utf-8"

<html>
<body>
<p>This is <b>bold</b> text.</p>
<p>This is <i>italic</i> text.</p>
</body>
</html>
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.eml', delete=False, encoding='utf-8') as f:
            f.write(eml_content)
            temp_file = f.name
        
        try:
            email_data = parse_eml_file(temp_file)
            
            assert email_data.subject == "HTML Email"
            assert email_data.sender == "sender@example.com"
            # HTML tags should be stripped
            assert "<html>" not in email_data.body
            assert "<b>" not in email_data.body
            assert "bold" in email_data.body
            assert "italic" in email_data.body
        finally:
            os.unlink(temp_file)
    
    def test_parse_multipart_email(self):
        """Test parsing a multipart email (prefers plain text)."""
        eml_content = """From: sender@example.com
Subject: Multipart Email
Date: Thu, 5 Dec 2025 10:30:00 +0000
MIME-Version: 1.0
Content-Type: multipart/alternative; boundary="boundary123"

--boundary123
Content-Type: text/plain; charset="utf-8"

This is plain text.

--boundary123
Content-Type: text/html; charset="utf-8"

<html><body>This is HTML.</body></html>

--boundary123--
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.eml', delete=False, encoding='utf-8') as f:
            f.write(eml_content)
            temp_file = f.name
        
        try:
            email_data = parse_eml_file(temp_file)
            
            assert email_data.subject == "Multipart Email"
            # Should prefer plain text over HTML
            assert email_data.body == "This is plain text."
        finally:
            os.unlink(temp_file)
    
    def test_parse_email_with_missing_headers(self):
        """Test parsing email with missing optional headers (uses defaults)."""
        eml_content = """From: sender@example.com
Content-Type: text/plain; charset="utf-8"

Body without subject or date.
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.eml', delete=False, encoding='utf-8') as f:
            f.write(eml_content)
            temp_file = f.name
        
        try:
            email_data = parse_eml_file(temp_file)
            
            # Should use default values
            assert email_data.subject == "No Subject"
            assert email_data.sender == "sender@example.com"
            assert email_data.body == "Body without subject or date."
            # Date should be generated
            assert email_data.date is not None
        finally:
            os.unlink(temp_file)
    
    def test_parse_malformed_email_raises_error(self):
        """Test that malformed email raises EmailParseError."""
        eml_content = "This is not a valid email format"
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.eml', delete=False, encoding='utf-8') as f:
            f.write(eml_content)
            temp_file = f.name
        
        try:
            with pytest.raises(EmailParseError):
                parse_eml_file(temp_file)
        finally:
            os.unlink(temp_file)
    
    def test_parse_empty_email_raises_error(self):
        """Test that empty email file raises EmailParseError."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.eml', delete=False, encoding='utf-8') as f:
            f.write("")
            temp_file = f.name
        
        try:
            with pytest.raises(EmailParseError):
                parse_eml_file(temp_file)
        finally:
            os.unlink(temp_file)
    
    def test_parse_nonexistent_file_raises_error(self):
        """Test that nonexistent file raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError):
            parse_eml_file("/nonexistent/path/to/file.eml")


class TestFallbackSummarizer:
    """Unit tests for fallback summarizer."""
    
    def test_summarize_short_text(self):
        """Test summarizing short text (less than 3 sentences)."""
        summarizer = FallbackSummarizer()
        text = "This is a short email."
        
        summary = summarizer.summarize(text)
        
        assert summary == "This is a short email."
        assert len(summary) <= 200
    
    def test_summarize_three_sentences(self):
        """Test summarizing text with exactly 3 sentences."""
        summarizer = FallbackSummarizer()
        text = "First sentence. Second sentence. Third sentence. Fourth sentence."
        
        summary = summarizer.summarize(text)
        
        # Should take first 3 sentences
        assert "First sentence" in summary
        assert "Second sentence" in summary
        assert "Third sentence" in summary
        assert "Fourth sentence" not in summary
    
    def test_summarize_long_text_truncates(self):
        """Test that very long text is truncated to max_chars."""
        summarizer = FallbackSummarizer()
        # Create a very long sentence
        text = "This is a very long sentence " * 50
        
        summary = summarizer.summarize(text)
        
        # Should be truncated to approximately 200 chars
        assert len(summary) <= 210  # Allow some buffer for truncation logic
        assert summary.endswith("...")
    
    def test_summarize_empty_text(self):
        """Test summarizing empty text."""
        summarizer = FallbackSummarizer()
        text = ""
        
        summary = summarizer.summarize(text)
        
        assert summary == "Empty email body."
    
    def test_summarize_whitespace_only(self):
        """Test summarizing whitespace-only text."""
        summarizer = FallbackSummarizer()
        text = "   \n\t  "
        
        summary = summarizer.summarize(text)
        
        assert summary == "Empty email body."
    
    def test_summarize_multiple_punctuation(self):
        """Test handling of multiple punctuation marks."""
        summarizer = FallbackSummarizer()
        text = "What is this?! Amazing! Really?"
        
        summary = summarizer.summarize(text)
        
        # Should handle multiple punctuation correctly
        assert "What is this" in summary or "Amazing" in summary


class TestSummarizerFactory:
    """Unit tests for summarizer factory function."""
    
    def test_get_fallback_summarizer_explicit(self):
        """Test getting fallback summarizer explicitly."""
        summarizer = get_summarizer(provider='fallback')
        
        assert isinstance(summarizer, FallbackSummarizer)
    
    def test_get_fallback_summarizer_no_api_key(self):
        """Test auto-detection falls back when no API key."""
        # Save original env var
        original_key = os.environ.get('OPENAI_API_KEY')
        
        try:
            # Remove API key
            if 'OPENAI_API_KEY' in os.environ:
                del os.environ['OPENAI_API_KEY']
            
            summarizer = get_summarizer()
            
            assert isinstance(summarizer, FallbackSummarizer)
        finally:
            # Restore original env var
            if original_key:
                os.environ['OPENAI_API_KEY'] = original_key
    
    def test_get_openai_summarizer_without_key_raises_error(self):
        """Test that requesting OpenAI without API key raises ValueError."""
        # Save original env var
        original_key = os.environ.get('OPENAI_API_KEY')
        
        try:
            # Remove API key
            if 'OPENAI_API_KEY' in os.environ:
                del os.environ['OPENAI_API_KEY']
            
            with pytest.raises(ValueError, match="OPENAI_API_KEY"):
                get_summarizer(provider='openai')
        finally:
            # Restore original env var
            if original_key:
                os.environ['OPENAI_API_KEY'] = original_key
    
    def test_get_summarizer_invalid_provider(self):
        """Test that invalid provider raises ValueError."""
        with pytest.raises(ValueError, match="Invalid provider"):
            get_summarizer(provider='invalid_provider')


class TestCLIOrchestrator:
    """Unit tests for CLI orchestrator functions."""
    
    def test_discover_eml_files_finds_files(self):
        """Test discovering .eml files in a directory."""
        with tempfile.TemporaryDirectory() as temp_dir:
            input_dir = Path(temp_dir)
            
            # Create some .eml files
            (input_dir / 'email1.eml').write_text('From: test@example.com\n\nBody')
            (input_dir / 'email2.eml').write_text('From: test@example.com\n\nBody')
            # Create a non-.eml file (should be ignored)
            (input_dir / 'readme.txt').write_text('Not an email')
            
            files = discover_eml_files(input_dir)
            
            assert len(files) == 2
            assert all(f.suffix == '.eml' for f in files)
            assert any(f.name == 'email1.eml' for f in files)
            assert any(f.name == 'email2.eml' for f in files)
    
    def test_discover_eml_files_empty_directory(self):
        """Test discovering files in empty directory."""
        with tempfile.TemporaryDirectory() as temp_dir:
            input_dir = Path(temp_dir)
            
            files = discover_eml_files(input_dir)
            
            assert len(files) == 0
    
    def test_discover_eml_files_nonexistent_directory(self):
        """Test that nonexistent directory raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError):
            discover_eml_files(Path('/nonexistent/directory'))
    
    def test_process_email_file_success(self):
        """Test successful email file processing."""
        import logging
        
        with tempfile.TemporaryDirectory() as temp_dir:
            input_dir = Path(temp_dir) / 'input'
            output_dir = Path(temp_dir) / 'output'
            input_dir.mkdir()
            output_dir.mkdir()
            
            # Create a valid email file
            eml_file = input_dir / 'test.eml'
            eml_content = """From: sender@example.com
Subject: Test Email
Date: Thu, 5 Dec 2025 10:30:00 +0000
Content-Type: text/plain; charset="utf-8"

This is a test email body.
"""
            eml_file.write_text(eml_content)
            
            # Create logger
            logger = logging.getLogger('test')
            logger.setLevel(logging.CRITICAL)
            logger.handlers = []
            
            # Process the file
            summarizer = FallbackSummarizer()
            result = process_email_file(eml_file, summarizer, output_dir, logger)
            
            # Verify result
            assert result is not None
            assert result['subject'] == 'Test Email'
            assert result['sender'] == 'sender@example.com'
            assert 'summary' in result
            assert result['provider'] == 'fallback'
            
            # Verify JSON file was created
            json_file = output_dir / 'test.json'
            assert json_file.exists()
            
            # Verify JSON content
            with open(json_file, 'r', encoding='utf-8') as f:
                json_data = json.load(f)
            
            assert json_data['subject'] == 'Test Email'
            assert json_data['sender'] == 'sender@example.com'
    
    def test_process_email_file_malformed_returns_none(self):
        """Test that processing malformed email returns None."""
        import logging
        
        with tempfile.TemporaryDirectory() as temp_dir:
            input_dir = Path(temp_dir) / 'input'
            output_dir = Path(temp_dir) / 'output'
            input_dir.mkdir()
            output_dir.mkdir()
            
            # Create a malformed email file
            eml_file = input_dir / 'malformed.eml'
            eml_file.write_text('This is not a valid email')
            
            # Create logger
            logger = logging.getLogger('test')
            logger.setLevel(logging.CRITICAL)
            logger.handlers = []
            
            # Process the file
            summarizer = FallbackSummarizer()
            result = process_email_file(eml_file, summarizer, output_dir, logger)
            
            # Should return None for malformed email
            assert result is None
            
            # No JSON file should be created
            json_file = output_dir / 'malformed.json'
            assert not json_file.exists()
    
    def test_process_email_file_nonexistent_returns_none(self):
        """Test that processing nonexistent file returns None."""
        import logging
        
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir) / 'output'
            output_dir.mkdir()
            
            # Create logger
            logger = logging.getLogger('test')
            logger.setLevel(logging.CRITICAL)
            logger.handlers = []
            
            # Try to process nonexistent file
            summarizer = FallbackSummarizer()
            result = process_email_file(Path('/nonexistent/file.eml'), summarizer, output_dir, logger)
            
            # Should return None
            assert result is None


class TestFileIO:
    """Unit tests for file I/O operations."""
    
    def test_output_directory_creation(self):
        """Test that output directory is created if it doesn't exist."""
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir) / 'new_output_dir'
            
            # Directory should not exist yet
            assert not output_dir.exists()
            
            # Create it
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Now it should exist
            assert output_dir.exists()
            assert output_dir.is_dir()
    
    def test_nested_directory_creation(self):
        """Test creating nested directories."""
        with tempfile.TemporaryDirectory() as temp_dir:
            nested_dir = Path(temp_dir) / 'level1' / 'level2' / 'level3'
            
            # Create nested directories
            nested_dir.mkdir(parents=True, exist_ok=True)
            
            # All levels should exist
            assert nested_dir.exists()
            assert (Path(temp_dir) / 'level1').exists()
            assert (Path(temp_dir) / 'level1' / 'level2').exists()
    
    def test_json_output_format(self):
        """Test that JSON output has correct format."""
        with tempfile.TemporaryDirectory() as temp_dir:
            output_file = Path(temp_dir) / 'test.json'
            
            # Create sample data
            data = {
                'subject': 'Test Subject',
                'sender': 'test@example.com',
                'date': '2025-12-05T10:30:00',
                'summary': 'This is a summary.',
                'provider': 'fallback',
                'source_file': 'test.eml',
                'generated_at': datetime.now().isoformat()
            }
            
            # Write JSON
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            # Read it back
            with open(output_file, 'r', encoding='utf-8') as f:
                loaded_data = json.load(f)
            
            # Verify all fields are present
            assert loaded_data['subject'] == 'Test Subject'
            assert loaded_data['sender'] == 'test@example.com'
            assert loaded_data['summary'] == 'This is a summary.'
    
    def test_json_handles_unicode(self):
        """Test that JSON output correctly handles Unicode characters."""
        with tempfile.TemporaryDirectory() as temp_dir:
            output_file = Path(temp_dir) / 'unicode.json'
            
            # Create data with Unicode characters
            data = {
                'subject': 'Test with émojis 🎉 and spëcial çhars',
                'sender': 'tëst@example.com',
                'summary': 'Résumé with Ünicode'
            }
            
            # Write JSON
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            # Read it back
            with open(output_file, 'r', encoding='utf-8') as f:
                loaded_data = json.load(f)
            
            # Verify Unicode is preserved
            assert loaded_data['subject'] == 'Test with émojis 🎉 and spëcial çhars'
            assert loaded_data['sender'] == 'tëst@example.com'
            assert loaded_data['summary'] == 'Résumé with Ünicode'


class TestErrorCases:
    """Unit tests for error handling."""
    
    def test_parser_handles_invalid_date_format(self):
        """Test that parser handles invalid date format gracefully."""
        eml_content = """From: sender@example.com
Subject: Test
Date: Invalid Date Format
Content-Type: text/plain; charset="utf-8"

Body text.
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.eml', delete=False, encoding='utf-8') as f:
            f.write(eml_content)
            temp_file = f.name
        
        try:
            email_data = parse_eml_file(temp_file)
            
            # Should still parse successfully with generated date
            assert email_data.subject == "Test"
            assert email_data.date is not None
            # Date should be in ISO format
            assert 'T' in email_data.date or '-' in email_data.date
        finally:
            os.unlink(temp_file)
    
    def test_parser_handles_missing_body(self):
        """Test that parser handles email with no body."""
        eml_content = """From: sender@example.com
Subject: No Body
Date: Thu, 5 Dec 2025 10:30:00 +0000
Content-Type: text/plain; charset="utf-8"

"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.eml', delete=False, encoding='utf-8') as f:
            f.write(eml_content)
            temp_file = f.name
        
        try:
            email_data = parse_eml_file(temp_file)
            
            # Should parse successfully with empty body
            assert email_data.subject == "No Body"
            assert email_data.body == ""
        finally:
            os.unlink(temp_file)
    
    def test_summarizer_handles_special_characters(self):
        """Test that summarizer handles special characters correctly."""
        summarizer = FallbackSummarizer()
        text = "Email with special chars: @#$%^&*()! Question? Exclamation!"
        
        summary = summarizer.summarize(text)
        
        # Should handle special characters without crashing
        assert len(summary) > 0
        assert "special chars" in summary or "@#$%^&*()" in summary
