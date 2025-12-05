#!/usr/bin/env python3
"""
CLI orchestrator for the Mail Summarizer system.

Coordinates email parsing, summarization, and output generation.
"""

import argparse
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional
from src.mail_parser import parse_eml_file, EmailParseError

#from mail_parser import parse_eml_file, EmailParseError
from src.summarizer import get_summarizer, Summarizer

#from summarizer import get_summarizer, Summarizer


def setup_logging(write_kiro: bool = False) -> logging.Logger:
    """
    Set up logging configuration.
    
    Args:
        write_kiro: If True, also log to .kiro/kiro-log.txt
        
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger('mail_summarizer')
    logger.setLevel(logging.INFO)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_formatter = logging.Formatter('[%(levelname)s] %(message)s')
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)
    
    # Kiro log file handler
    if write_kiro:
        try:
            kiro_log_path = Path('.kiro/kiro-log.txt')
            kiro_log_path.parent.mkdir(parents=True, exist_ok=True)
            
            file_handler = logging.FileHandler(kiro_log_path, mode='a')
            file_handler.setLevel(logging.INFO)
            file_formatter = logging.Formatter('[%(asctime)s] %(message)s', 
                                              datefmt='%Y-%m-%d %H:%M:%S')
            file_handler.setFormatter(file_formatter)
            logger.addHandler(file_handler)
        except Exception as e:
            # Don't block on logging errors, just print to stderr
            print(f"Warning: Failed to set up Kiro log file: {e}", file=sys.stderr)
    
    return logger


def process_email_file(file_path: Path, summarizer: Summarizer, 
                       output_dir: Path, logger: logging.Logger) -> Optional[dict]:
    """
    Process a single email file: parse, summarize, and save output.
    
    Args:
        file_path: Path to the .eml file
        summarizer: Summarizer instance to use
        output_dir: Directory to save summary JSON files
        logger: Logger instance for logging
        
    Returns:
        Dictionary with summary data if successful, None if failed
    """
    try:
        # Parse the email file
        logger.info(f"Processing: {file_path}")
        email_data = parse_eml_file(str(file_path))
        
        # Generate summary
        summary_text = summarizer.summarize(email_data.body)
        
        # Determine provider name
        provider = summarizer.__class__.__name__.replace('Summarizer', '').lower()
        
        # Create summary dictionary
        summary_data = {
            "subject": email_data.subject,
            "sender": email_data.sender,
            "date": email_data.date,
            "summary": summary_text,
            "provider": provider,
            "source_file": str(file_path),
            "generated_at": datetime.now().isoformat()
        }
        
        # Generate output filename (same name as input, but .json extension)
        output_filename = file_path.stem + '.json'
        output_path = output_dir / output_filename
        
        # Write JSON output
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(summary_data, f, indent=2, ensure_ascii=False)
        
        # Log success
        logger.info(f'PROCESSED: {file_path.name} | Subject: "{email_data.subject}" | '
                   f'Provider: {provider} | Output: {output_path}')
        
        return summary_data
        
    except FileNotFoundError as e:
        logger.error(f'ERROR: {file_path.name} | File not found: {e}')
        return None
    except EmailParseError as e:
        logger.error(f'ERROR: {file_path.name} | Failed to parse: {e}')
        return None
    except Exception as e:
        logger.error(f'ERROR: {file_path.name} | Unexpected error: {e}')
        return None


def discover_eml_files(input_dir: Path) -> list[Path]:
    """
    Discover all .eml files in the input directory.
    
    Args:
        input_dir: Directory to search for .eml files
        
    Returns:
        List of Path objects for .eml files
    """
    if not input_dir.exists():
        raise FileNotFoundError(f"Input directory does not exist: {input_dir}")
    
    if not input_dir.is_dir():
        raise NotADirectoryError(f"Input path is not a directory: {input_dir}")
    
    # Find all .eml files
    eml_files = list(input_dir.glob('*.eml'))
    
    return sorted(eml_files)


def main():
    """Main entry point for the CLI application."""
    # Set up argument parser
    parser = argparse.ArgumentParser(
        description='Process email files and generate summaries',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument(
        '--input-dir', '-i',
        required=True,
        type=str,
        help='Input directory containing .eml files'
    )
    
    parser.add_argument(
        '--output-dir', '-o',
        type=str,
        default='summaries',
        help='Output directory for summary JSON files (default: summaries)'
    )
    
    parser.add_argument(
        '--provider',
        type=str,
        choices=['openai', 'fallback'],
        help='Summarization provider (auto-detected if not specified)'
    )
    
    parser.add_argument(
        '--write-kiro',
        action='store_true',
        help='Enable logging to .kiro/kiro-log.txt'
    )
    
    args = parser.parse_args()
    
    # Set up logging
    logger = setup_logging(write_kiro=args.write_kiro)
    
    try:
        # Convert paths
        input_dir = Path(args.input_dir)
        output_dir = Path(args.output_dir)
        
        # Discover .eml files
        logger.info(f"Scanning directory: {input_dir}")
        eml_files = discover_eml_files(input_dir)
        
        if not eml_files:
            logger.warning(f"No .eml files found in {input_dir}")
            return 0
        
        logger.info(f"Found {len(eml_files)} email file(s)")
        
        # Create output directory if it doesn't exist
        output_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Output directory: {output_dir}")
        
        # Get summarizer
        try:
            summarizer = get_summarizer(args.provider)
            provider_name = summarizer.__class__.__name__.replace('Summarizer', '')
            logger.info(f"Using {provider_name} summarizer")
        except ValueError as e:
            logger.error(f"Failed to initialize summarizer: {e}")
            return 1
        
        # Process each email file
        successful = 0
        failed = 0
        
        for eml_file in eml_files:
            result = process_email_file(eml_file, summarizer, output_dir, logger)
            if result:
                successful += 1
            else:
                failed += 1
        
        # Summary
        logger.info(f"Processing complete: {successful} successful, {failed} failed")
        
        return 0 if failed == 0 else 1
        
    except FileNotFoundError as e:
        logger.error(str(e))
        return 1
    except NotADirectoryError as e:
        logger.error(str(e))
        return 1
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return 1


if __name__ == '__main__':
    sys.exit(main())
