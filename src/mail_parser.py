"""Email parser module for extracting metadata and content from .eml files."""

import email
from email.message import Message
from dataclasses import dataclass
from datetime import datetime
from html.parser import HTMLParser
from typing import Optional


class HTMLTextExtractor(HTMLParser):
    """Simple HTML parser to extract text content from HTML."""
    
    def __init__(self):
        super().__init__()
        self.text_parts = []
    
    def handle_data(self, data):
        self.text_parts.append(data)
    
    def get_text(self):
        return ''.join(self.text_parts)


@dataclass
class EmailData:
    """Data class representing parsed email information."""
    subject: str
    sender: str
    date: str
    body: str


class EmailParseError(Exception):
    """Exception raised when email parsing fails."""
    pass


def strip_html_tags(html_content: str) -> str:
    """
    Strip HTML tags from content and return plain text.
    
    Args:
        html_content: HTML string to process
        
    Returns:
        Plain text with HTML tags removed
    """
    try:
        parser = HTMLTextExtractor()
        parser.feed(html_content)
        return parser.get_text()
    except Exception:
        # If HTML parsing fails, return the content as-is
        return html_content


def extract_body(message: Message) -> str:
    """
    Extract email body content from a message, handling multipart messages.
    
    Prefers plain text content, falls back to HTML with tags stripped.
    
    Args:
        message: Email message object
        
    Returns:
        Email body as plain text
        
    Raises:
        EmailParseError: If body cannot be extracted
    """
    body = ""
    
    if message.is_multipart():
        # Handle multipart messages
        plain_text_part = None
        html_part = None
        
        for part in message.walk():
            content_type = part.get_content_type()
            
            if content_type == "text/plain":
                plain_text_part = part
                break  # Prefer plain text, so break immediately
            elif content_type == "text/html" and html_part is None:
                html_part = part
        
        # Use plain text if available, otherwise fall back to HTML
        if plain_text_part:
            try:
                body = plain_text_part.get_payload(decode=True).decode('utf-8', errors='replace')
            except Exception as e:
                raise EmailParseError(f"Failed to decode plain text part: {e}")
        elif html_part:
            try:
                html_content = html_part.get_payload(decode=True).decode('utf-8', errors='replace')
                body = strip_html_tags(html_content)
            except Exception as e:
                raise EmailParseError(f"Failed to decode HTML part: {e}")
        else:
            # No text or HTML parts found
            body = ""
    else:
        # Handle non-multipart messages
        content_type = message.get_content_type()
        
        try:
            payload = message.get_payload(decode=True)
            if payload:
                body = payload.decode('utf-8', errors='replace')
                
                # If it's HTML, strip tags
                if content_type == "text/html":
                    body = strip_html_tags(body)
            else:
                body = ""
        except Exception as e:
            raise EmailParseError(f"Failed to decode message body: {e}")
    
    return body.strip()


def parse_eml_file(file_path: str) -> EmailData:
    """
    Parse an .eml file and extract email metadata and body.
    
    Args:
        file_path: Path to the .eml file
        
    Returns:
        EmailData object with parsed information
        
    Raises:
        EmailParseError: If file cannot be read or parsed
        FileNotFoundError: If file does not exist
    """
    try:
        with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
            content = f.read()
            
            # Check if file is empty
            if not content or content.strip() == '':
                raise EmailParseError("Email file is empty")
            
            # Check for valid email headers
            # Valid emails must have at least one standard email header
            # Common email headers: From, To, Subject, Date, Message-ID, etc.
            standard_headers = ['from:', 'to:', 'subject:', 'date:', 'message-id:', 
                              'content-type:', 'mime-version:', 'received:']
            
            # Convert content to lowercase for case-insensitive header checking
            content_lower = content.lower()
            lines = content.split('\n')
            
            # Check if at least one standard email header exists
            has_valid_header = False
            for header in standard_headers:
                if content_lower.startswith(header) or f'\n{header}' in content_lower:
                    has_valid_header = True
                    break
            
            if not has_valid_header:
                raise EmailParseError("Email file does not contain valid email headers")
            
            # Parse the message
            message = email.message_from_string(content)
            
    except FileNotFoundError:
        raise FileNotFoundError(f"Email file not found: {file_path}")
    except EmailParseError:
        raise
    except Exception as e:
        raise EmailParseError(f"Failed to read email file {file_path}: {e}")
    
    # Extract subject with default
    subject = message.get('Subject', 'No Subject')
    if not subject or subject.strip() == '':
        subject = 'No Subject'
    
    # Extract sender with default
    sender = message.get('From', 'Unknown')
    if not sender or sender.strip() == '':
        sender = 'Unknown'
    
    # Extract and parse date
    date_str = message.get('Date')
    if date_str:
        try:
            # Parse the email date format
            date_tuple = email.utils.parsedate_to_datetime(date_str)
            # Convert to ISO 8601 format
            date = date_tuple.isoformat()
        except Exception:
            # If parsing fails, use current timestamp
            date = datetime.now().isoformat()
    else:
        # If no date header, use current timestamp
        date = datetime.now().isoformat()
    
    # Extract body
    try:
        body = extract_body(message)
    except EmailParseError:
        # If body extraction fails, use empty string
        body = ""
    
    return EmailData(
        subject=subject,
        sender=sender,
        date=date,
        body=body
    )
